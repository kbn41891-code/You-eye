"""Live check of the creator's Gemini key: one generate call, one Files API round trip,
one File Search round trip. Everything created is deleted again.

  python -m hive.gemini_check [--model gemini-4-hydrogen]
"""
from __future__ import annotations

import argparse
import io
import sys
import time

from .gemini_provider import DEFAULT_MODEL, GeminiProvider, client


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="hive.gemini_check")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    a = ap.parse_args(argv)
    from google.genai import types
    c, ok = client(), True

    def step(label, fn):
        nonlocal ok
        t = time.time()
        try:
            print(f"PASSED {label}: {fn()} ({time.time() - t:.1f}s)")
        except Exception as e:  # report every failure, keep going
            ok = False
            print(f"FAILED {label}: {str(e)[:300]}")

    def generate():
        r = GeminiProvider(a.model, client_=c).complete("Answer tersely.", "Reply with exactly: PONG", max_tokens=200)
        assert "PONG" in r.text, r.text
        return f"{a.model} said {r.text.strip()!r}, {r.input_tokens}+{r.output_tokens} tokens"

    def files():
        f = c.files.upload(file=io.BytesIO(b"Probe: the secret word is LANTERN."),
                           config=types.UploadFileConfig(mime_type="text/plain", display_name="youeye-check"))
        try:
            r = c.models.generate_content(model=a.model, contents=[f, "What is the secret word? One word."])
            assert "LANTERN" in (r.text or "").upper(), r.text
            return f"uploaded, read back by the model, expires {f.expiration_time:%Y-%m-%d %H:%M} UTC"
        finally:
            c.files.delete(name=f.name)

    def file_search():
        from memory.gemini_tiers import wait_op
        s = c.file_search_stores.create(config={"display_name": "youeye-check"})
        try:
            wait_op(c, c.file_search_stores.upload_to_file_search_store(
                file_search_store_name=s.name, file=io.BytesIO(b"Owner codename: HERON."),
                config={"mime_type": "text/plain", "display_name": "check"}))
            r = c.models.generate_content(model=a.model, contents="What is the owner codename? One word.",
                                          config=types.GenerateContentConfig(tools=[types.Tool(
                                              file_search=types.FileSearch(file_search_store_names=[s.name]))]))
            assert "HERON" in (r.text or "").upper(), r.text
            return "indexed, retrieved with grounding"
        finally:
            c.file_search_stores.delete(name=s.name, config={"force": True})

    step("generate", generate)
    step("files api (short-term memory)", files)
    step("file search (long-term memory)", file_search)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
