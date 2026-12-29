"""Small JSON-over-HTTP helper. Keys never go into error messages."""
from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request

from .errors import Temporary


class Answer:
    def __init__(self, status: int, headers, body: bytes):
        self.status, self.headers, self.body = status, headers, body

    def json(self):
        try:
            return json.loads(self.body or b"{}")
        except json.JSONDecodeError:
            return {"message": self.body[:200].decode("utf8", "replace")}


def call(method: str, url: str, data=None, headers=None, timeout: float = 60) -> Answer:
    headers = dict(headers or {})
    if data is not None and not isinstance(data, bytes):
        data = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return Answer(r.status, r.headers, r.read())
    except urllib.error.HTTPError as e:
        return Answer(e.code, e.headers, e.read())
    except (urllib.error.URLError, socket.timeout, ConnectionError) as e:
        raise Temporary(f"no answer from {url.split('?')[0]}: {getattr(e, 'reason', e)}") from None
