"""Independent research for observers (first of all the apprentice): look things up and test code before judging.

Tools, all free and keyless:
  SEARCH: <query>        MDN (web platform reference), Stack Overflow and Wikipedia
  OPEN: <url>            read a page from those sites (text only, trimmed)
  RUN_JS: <code>         run a short JavaScript snippet in Node (5 s limit, temporary folder, no network
                         or file-system writes outside it) and see its output or error

The observer works in short steps: each reply is one tool request, or its final NOTE. Every step, source and result
is kept, so the note's claims can be traced and the hive can judge (and the apprentice learn from) the research too.
"""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import tempfile
import urllib.parse
import urllib.request

ALLOWED_HOSTS = ("developer.mozilla.org", "stackoverflow.com", "en.wikipedia.org")
MAX_STEPS = 4
UA = {"User-Agent": "youeye-hive-research/1.0"}

RESEARCH_SYSTEM = """You hold an OBSERVER seat in the You-eye hive and can do your own research before you judge.
Each reply is exactly ONE of these:
SEARCH: <short query>            (MDN web docs, Stack Overflow, Wikipedia)
OPEN: <url from a search result>
RUN_JS:
<a short JavaScript snippet that prints with console.log>
NOTE: <your final note: a factual error you can show, a missed weakness or risk, a better idea, or a check to run;
under 150 words; name the sources or test results it rests on>
Research only what would change your note. If you have nothing that adds value, reply: NOTE: NOTHING TO ADD"""


def _get(url: str, timeout: float = 20) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read(2_000_000)


def _text(raw: str) -> str:
    raw = re.sub(r"(?is)<(script|style|nav|header|footer)[^>]*>.*?</\1>", " ", raw)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw))).strip()


def search(query: str, n: int = 3) -> list[dict]:
    q, out = urllib.parse.quote(query[:200]), []
    try:
        for d in json.loads(_get(f"https://developer.mozilla.org/api/v1/search?q={q}&locale=en-US"))["documents"][:n]:
            out.append({"source": "MDN", "title": d["title"], "url": "https://developer.mozilla.org" + d["mdn_url"],
                        "snippet": d.get("summary", "")[:300]})
    except Exception:
        pass
    try:
        import gzip
        raw = _get(f"https://api.stackexchange.com/2.3/search/advanced?order=desc&sort=relevance&q={q}"
                   f"&site=stackoverflow&pagesize={n}&filter=default")
        raw = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw
        for it in json.loads(raw).get("items", [])[:n]:
            out.append({"source": "Stack Overflow", "title": html.unescape(it["title"]), "url": it["link"],
                        "snippet": f"score {it.get('score')}, answered: {it.get('is_answered')}"})
    except Exception:
        pass
    try:
        for it in json.loads(_get(f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={q}"
                                  f"&format=json&srlimit=2"))["query"]["search"]:
            out.append({"source": "Wikipedia", "title": it["title"],
                        "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(it["title"].replace(" ", "_")),
                        "snippet": _text(it.get("snippet", ""))[:300]})
    except Exception:
        pass
    return out


def open_page(url: str, limit: int = 3000) -> str:
    host = urllib.parse.urlparse(url).hostname or ""
    if urllib.parse.urlparse(url).scheme != "https" or not any(host == h or host.endswith("." + h) for h in ALLOWED_HOSTS):
        return f"refused: only {', '.join(ALLOWED_HOSTS)} can be opened"
    try:
        text = _text(_get(url).decode("utf-8", "replace"))
    except Exception as e:
        return f"could not open: {type(e).__name__}"
    m = re.search(r"(?i)\b(syntax|description|answer)\b", text)  # skip site chrome where possible
    return text[(m.start() if m and m.start() < 4000 else 0):][:limit]


def run_js(code: str, timeout: float = 5) -> str:
    node = shutil.which("node")
    if not node:
        return "node is not installed here"
    with tempfile.TemporaryDirectory() as d:
        path = f"{d}/snippet.js"
        open(path, "w").write(code[:4000])
        # Node's permission model: reads and writes only inside the temp folder, no child processes, no workers.
        try:
            # No network: every request goes to a proxy address that does not exist (the hive's keys are added by
            # the machine's network proxy, so test code must never reach it).
            dead = "http://127.0.0.1:9"
            env = {"PATH": "/usr/bin:/bin", "NODE_USE_ENV_PROXY": "1", "HTTPS_PROXY": dead, "HTTP_PROXY": dead,
                   "https_proxy": dead, "http_proxy": dead, "NO_PROXY": ""}
            p = subprocess.run([node, "--permission", f"--allow-fs-read={d}", f"--allow-fs-write={d}", path],
                               capture_output=True, text=True, timeout=timeout, cwd=d, env=env)
        except subprocess.TimeoutExpired:
            return f"timed out after {timeout:.0f} s"
    err = [l for l in p.stderr.splitlines() if re.search(r"Error|error:", l)]
    out = p.stdout + (f"\nERROR: {(err or p.stderr.strip().splitlines() or ['exit ' + str(p.returncode)])[0].strip()}"
                      if p.returncode else "")
    return out.strip()[:1500] or "(no output)"


def parse(reply: str) -> tuple[str, str]:
    """The tool requested in a reply, and its argument."""
    r = reply.strip()
    m = re.match(r"(?is)^\W*(SEARCH|OPEN|RUN_JS|NOTE)\s*:\s*(.*)", r)
    if not m:
        return "NOTE", r  # free text counts as the final note
    tool, arg = m.group(1).upper(), m.group(2).strip()
    if tool == "RUN_JS":
        arg = re.sub(r"^```\w*\n?|```\s*$", "", arg).strip()
    return tool, arg


def observe(provider, question_block: str, max_steps: int = MAX_STEPS) -> dict:
    """Let an observer research, then write its note. Returns the note and the full research trail."""
    trail, transcript = [], question_block
    for step in range(max_steps + 1):
        final = step == max_steps
        reply = provider.complete(RESEARCH_SYSTEM, transcript + ("\n\nNo more research: write your NOTE now." if final else ""),
                                  max_tokens=500).text
        tool, arg = parse(reply)
        if tool == "NOTE" or final:
            note = arg if tool == "NOTE" else reply.strip()
            return {"note": note, "research": trail}
        if tool == "SEARCH":
            res = search(arg)
            result = "\n".join(f"- [{r['source']}] {r['title']} | {r['url']} | {r['snippet']}" for r in res) or "no results"
        elif tool == "OPEN":
            result = open_page(arg)
        else:
            result = run_js(arg)
        trail.append({"tool": tool, "input": arg[:500], "result": result[:1500]})
        transcript += f"\n\nYOU: {tool}: {arg[:600]}\nRESULT:\n{result}"
    return {"note": "", "research": trail}
