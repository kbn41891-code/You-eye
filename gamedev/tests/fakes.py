"""Local stand-ins, so tests need no account and spend nothing. FakeMeshy follows the published v2 spec (docs.meshy.ai/api/v2)."""
import json
import struct
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer


def tiny_glb(faces=1, height=1.0, bad_index=False, cut=0):
    """A real GLB: a strip of triangles. bad_index and cut make broken ones."""
    pts = [(i % 2, height * (i // 2) / max(1, (faces + 1) // 2), 0) for i in range(faces + 2)]
    idx = [k for i in range(faces) for k in (i, i + 1, i + 2)]
    if bad_index:
        idx[-1] = 999
    a = b"".join(struct.pack("<3f", *p) for p in pts)
    b = b"".join(struct.pack("<H", i) for i in idx)
    data = a + b + b"\0" * (-len(b) % 4)
    doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
           "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}], "buffers": [{"byteLength": len(data)}],
           "bufferViews": [{"buffer": 0, "byteLength": len(a)}, {"buffer": 0, "byteOffset": len(a), "byteLength": len(b)}],
           "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(pts), "type": "VEC3", "min": [min(p[i] for p in pts) for i in range(3)], "max": [max(p[i] for p in pts) for i in range(3)]},
                         {"bufferView": 1, "componentType": 5123, "count": len(idx), "type": "SCALAR"}]}
    j = json.dumps(doc).encode()
    j += b" " * (-len(j) % 4)
    whole = struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(data)) + struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(data), 0x004E4942) + data
    return whole[:len(whole) - cut]


class Server:
    def __init__(self, handler):
        self.http = HTTPServer(("127.0.0.1", 0), handler)
        self.url = f"http://127.0.0.1:{self.http.server_port}"
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    def close(self):
        self.http.shutdown()
        self.http.server_close()


def fake_meshy(state):
    """state: posts (list of bodies), busy (how many 429s first), fail (a task_error), polls (GETs before it is done), reject (a 400 message)"""
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, code, body, **headers):
            raw = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            for k, v in headers.items():
                self.send_header(k.replace("_", "-"), v)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def allowed(self):
            if self.headers.get("Authorization") == "Bearer good-key":
                return True
            self.send(401, {"message": "Invalid API key"})

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if not self.allowed():
                return
            if state.get("busy", 0) > 0:
                state["busy"] -= 1
                return self.send(429, {"code": "rate_limit_exceeded", "message": "slow down"}, Retry_After="1")
            if state.get("reject"):
                return self.send(400, {"code": "request_invalid", "message": state["reject"]})
            if state.get("fault"):
                return self.send(500, {"message": "oops"})
            if self.path == "/v2/text-to-3d" and body.get("should_texture", True) and "texture_model" not in body:
                return self.send(400, {"code": "request_invalid", "message": "texture_model is required"})
            state.setdefault("posts", []).append((self.path, body))
            self.send(202, {"id": f"task-{len(state['posts'])}", "status": "PENDING"}, Retry_After="1")

        def do_GET(self):
            if self.path == "/file.glb":  # signed links must be fetched without the key
                return self.send(400 if "Authorization" in self.headers else 200, state.get("glb") or tiny_glb(4))
            if not self.allowed():
                return
            if self.path == "/v2/balance":
                return self.send(200, {"balance": 1200})
            if state.get("polls", 0) > 0:
                state["polls"] -= 1
                return self.send(200, {"id": "t", "status": "IN_PROGRESS", "progress": 40, "output": None}, Retry_After="1")
            if state.get("fail"):
                return self.send(200, {"id": "t", "status": "FAILED", "consumed_credits": 0, "task_error": state["fail"], "output": None})
            self.send(200, {"id": "t", "status": "SUCCEEDED", "consumed_credits": 20, "task_error": None, "output": {"model_urls": {"glb": f"http://{self.headers['Host']}/file.glb"}}})
    return Server(H)
