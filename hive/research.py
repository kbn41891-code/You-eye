"""Independent research for observers (first of all the apprentice): look things up and test code before judging.

Tools, all free and keyless:
  SEARCH: <query>        the whole web (Tavily, keyless), plus MDN, Stack Overflow, Hacker News and Wikipedia
  OPEN: <url>            read any public web page (read-only GET, text only, trimmed)
  RUN_JS: <code>         run a short JavaScript snippet in Node (10 s limit, temporary folder, no file-system access
                         outside it) with internet access through a gatekeeper
  LOOKUP: <query>        the hive's permanent memory (hive/archive.py: every chat since the app began, every debate,
                         every AI's answer and note, decisions, failures, internet lookups) and the knowledge base
                         (memory/knowledge.py: code, docs and session work), each hit with its author

Full internet, with one boundary: KEYED_HOSTS. This machine's network proxy attaches the creator's account keys to
requests for those hosts, so research can never reach them (a page could otherwise trick the apprentice into using
the creator's accounts or spending credits). Internal addresses of this machine are refused too.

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
from pathlib import Path

KEYED_HOSTS = ("api.manus.ai", "manus.im", "kaggle.com", "api.groq.com", "groq.com", "openrouter.ai", "huggingface.co",
               "hf.space", "api.mistral.ai", "mistral.ai", "generativelanguage.googleapis.com", "ntfy.sh")


def allowed_host(host: str) -> bool:
    """Any public host except the keyed ones and this machine's own addresses."""
    import ipaddress
    import socket
    host = (host or "").lower().rstrip(".")
    if not host or host == "localhost" or any(host == h or host.endswith("." + h) for h in KEYED_HOSTS):
        return False
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        try:
            ip = ipaddress.ip_address(socket.gethostbyname(host))
        except OSError:
            return True  # unresolvable here: the upstream proxy decides
    return not (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast)
MAX_STEPS = 4
UA = {"User-Agent": "youeye-hive-research/1.0"}

from .policy import CONTENT_RULE

RESEARCH_SYSTEM = """You hold an OBSERVER seat in the You-eye hive and can do your own research before you judge.
Each reply is exactly ONE of these:
SEARCH: <short query>            (the whole web, plus MDN, Stack Overflow, Hacker News, Wikipedia)
SCHOLAR: <short query>           (scientific literature: arXiv, OpenAlex, Crossref, Europe PMC, Semantic Scholar; citations,
                                  peer-review status and retractions)
COMPOUND: <chemical name>        (PubChem: formula, molar mass, structure)
OPEN: <any web page url>
LOOKUP: <query>                  (the hive's permanent memory: every chat since the app began, past debates, decisions,
                                  failures, internet lookups, code, docs, work)
RUN_JS:
<a short JavaScript snippet that prints with console.log>
NOTE: <your final note: a factual error you can show, a missed weakness or risk, a better idea, or a check to run;
under 150 words; name the sources or test results it rests on>
Research only what would change your note. If you have nothing that adds value, reply: NOTE: NOTHING TO ADD
""" + CONTENT_RULE


def _get(url: str, timeout: float = 20) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read(2_000_000)


def _text(raw: str) -> str:
    raw = re.sub(r"(?is)<(script|style|nav|header|footer)[^>]*>.*?</\1>", " ", raw)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw))).strip()


def web_search(query: str, n: int = 5) -> list[dict]:
    """Whole-web search: Tavily's keyless mode (no account, no key, so nothing can ever be charged; rate-limited)."""
    req = urllib.request.Request("https://api.tavily.com/search", method="POST",
                                 data=json.dumps({"query": query[:400], "max_results": n}).encode(),
                                 headers={**UA, "Content-Type": "application/json", "X-Tavily-Access-Mode": "keyless"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read())
    except Exception:
        return []
    return [{"source": "Web", "title": x.get("title", ""), "url": x.get("url", ""), "snippet": (x.get("content") or "")[:300]}
            for x in d.get("results", [])[:n]]


def search(query: str, n: int = 3) -> list[dict]:
    q, out = urllib.parse.quote(query[:200]), web_search(query)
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
        for it in json.loads(_get(f"https://hn.algolia.com/api/v1/search?query={q}&tags=story&hitsPerPage=2"))["hits"]:
            if it.get("url"):
                out.append({"source": "Hacker News", "title": it.get("title", ""), "url": it["url"],
                            "snippet": f"{it.get('points', 0)} points, {it.get('num_comments', 0)} comments"})
    except Exception:
        pass
    return out + wikipedia(query, 2)


def wikipedia(query: str, n: int = 2) -> list[dict]:
    """Wikipedia articles matching the query, each with its search snippet."""
    q = urllib.parse.quote(query[:200])
    try:
        return [{"source": "Wikipedia", "title": it["title"],
                 "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(it["title"].replace(" ", "_")),
                 "snippet": _text(it.get("snippet", ""))[:300]}
                for it in json.loads(_get(f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={q}"
                                          f"&format=json&srlimit={int(n)}"))["query"]["search"]]
    except Exception:
        return []


def scholar(query: str, n: int = 4) -> list[dict]:
    """Scientific literature, all free and keyless: arXiv (preprints), OpenAlex (250M+ works, citation counts,
    retraction flags), Crossref (DOIs, journals), Europe PMC (medicine and biology) and Semantic Scholar. Each hit says whether it is peer reviewed
    as far as the index knows; a preprint is a claim, not established science."""
    q, out = urllib.parse.quote(query[:300]), []
    try:
        import xml.etree.ElementTree as ET
        ns = {"a": "http://www.w3.org/2005/Atom"}
        feed = ET.fromstring(_get(f"https://export.arxiv.org/api/query?search_query=all:{q}&max_results={n}"
                                  "&sortBy=relevance"))
        for e in feed.findall("a:entry", ns):
            out.append({"source": "arXiv (preprint, not peer reviewed)", "title": " ".join(e.findtext("a:title", "", ns).split()),
                        "url": e.findtext("a:id", "", ns), "year": e.findtext("a:published", "", ns)[:4],
                        "snippet": " ".join(e.findtext("a:summary", "", ns).split())[:300]})
    except Exception:
        pass
    try:
        d = json.loads(_get(f"https://api.openalex.org/works?search={q}&per-page={n}"
                            "&select=id,doi,display_name,publication_year,cited_by_count,is_retracted,type,primary_location"))
        for w in d.get("results", []):
            loc = (w.get("primary_location") or {}).get("source") or {}
            out.append({"source": "OpenAlex" + (" - RETRACTED" if w.get("is_retracted") else ""),
                        "title": w.get("display_name") or "", "url": w.get("doi") or w.get("id", ""),
                        "year": str(w.get("publication_year") or ""),
                        "snippet": f"{w.get('type')}, {loc.get('display_name') or 'unknown venue'}, "
                                   f"cited {w.get('cited_by_count', 0)} times"})
    except Exception:
        pass
    try:
        d = json.loads(_get(f"https://api.crossref.org/works?query={q}&rows={n}"
                            "&select=DOI,title,container-title,issued,type,is-referenced-by-count"))
        for it in d.get("message", {}).get("items", []):
            year = ((it.get("issued") or {}).get("date-parts") or [[""]])[0][0]
            out.append({"source": "Crossref", "title": (it.get("title") or [""])[0],
                        "url": "https://doi.org/" + it.get("DOI", ""), "year": str(year or ""),
                        "snippet": f"{it.get('type')}, {(it.get('container-title') or ['?'])[0]}, "
                                   f"cited {it.get('is-referenced-by-count', 0)} times"})
    except Exception:
        pass
    try:   # medicine, biology, health: PubMed journals and bioRxiv/medRxiv preprints
        from .scout import europepmc_new
        for p in europepmc_new(query, n):
            out.append({"source": "Europe PMC" + (" - RETRACTED" if p["retracted"] else ""),
                        "title": p["title"], "url": p["url"], "year": p["published"][:4],
                        "snippet": f"{p['source']}; {'peer reviewed' if p['peer_reviewed'] else 'preprint, not peer reviewed'}"})
    except Exception:
        pass
    try:
        d = json.loads(_get(f"https://api.semanticscholar.org/graph/v1/paper/search?query={q}&limit={n}"
                            "&fields=title,year,citationCount,venue,externalIds,tldr"))
        for it in d.get("data", []) or []:
            ids = it.get("externalIds") or {}
            url = ("https://doi.org/" + ids["DOI"]) if ids.get("DOI") else f"https://www.semanticscholar.org/paper/{it['paperId']}"
            out.append({"source": "Semantic Scholar", "title": it.get("title", ""), "url": url,
                        "year": str(it.get("year") or ""),
                        "snippet": ((it.get("tldr") or {}).get("text") or "")[:200]
                                   + f" ({it.get('venue') or 'no venue'}, cited {it.get('citationCount', 0)})"})
    except Exception:
        pass
    return out


def compound(name: str) -> str:
    """Chemical data from PubChem (NIH, free): formula, molar mass, IUPAC name, and its GHS hazard summary link."""
    try:
        d = json.loads(_get("https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/"
                            f"{urllib.parse.quote(name[:100])}/property/MolecularFormula,MolecularWeight,IUPACName,"
                            "XLogP,CanonicalSMILES/JSON"))
        p = d["PropertyTable"]["Properties"][0]
        return (f"{name}: {p.get('MolecularFormula')}, M = {p.get('MolecularWeight')} g/mol, IUPAC {p.get('IUPACName')}, "
                f"XLogP {p.get('XLogP')}, SMILES {p.get('CanonicalSMILES') or p.get('ConnectivitySMILES')}; "
                f"source https://pubchem.ncbi.nlm.nih.gov/compound/{p['CID']}")
    except Exception as e:
        return f"PubChem has no entry for {name!r} ({type(e).__name__})"


def open_page(url: str, limit: int = 3000) -> str:
    u = urllib.parse.urlparse(url)
    if u.scheme not in ("http", "https") or not allowed_host(u.hostname or ""):
        return "refused: this address is off limits (the creator's keyed accounts, or this machine itself)"
    try:
        text = _text(_get(url).decode("utf-8", "replace"))
    except Exception as e:
        return f"could not open: {type(e).__name__}"
    m = re.search(r"(?i)\b(syntax|description|answer)\b", text)  # skip site chrome where possible
    return text[(m.start() if m and m.start() < 4000 else 0):][:limit]


class Gatekeeper:
    """A local proxy for test code: tunnels HTTPS (CONNECT) and plain HTTP to the machine's upstream proxy, refusing
    keyed hosts and internal addresses. Started once per process."""
    _port = None

    @classmethod
    def port(cls) -> int:
        if cls._port:
            return cls._port
        import os
        import socket
        import threading
        upstream = urllib.parse.urlparse(os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or "")
        srv = socket.socket(); srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("127.0.0.1", 0)); srv.listen(16)

        def pipe(a, b):
            try:
                while (data := a.recv(65536)):
                    b.sendall(data)
            except OSError:
                pass
            finally:
                for x in (a, b):
                    try:
                        x.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass

        def handle(c):
            try:
                head = b""
                while b"\r\n\r\n" not in head and len(head) < 65536:
                    chunk = c.recv(4096)
                    if not chunk:
                        return c.close()
                    head += chunk
                line = head.split(b"\r\n", 1)[0].decode("latin-1")
                method, target = line.split(" ")[:2]
                host = target.split(":")[0] if method == "CONNECT" else (urllib.parse.urlparse(target).hostname or "")
                if not allowed_host(host):
                    c.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n"); return c.close()
                if upstream.hostname:
                    u = socket.create_connection((upstream.hostname, upstream.port or 80), timeout=30)
                    u.sendall(head)  # the upstream proxy speaks the same protocol: forward as is
                else:
                    port = int(target.split(":")[1]) if method == "CONNECT" else (urllib.parse.urlparse(target).port or 80)
                    u = socket.create_connection((host, port), timeout=30)
                    if method == "CONNECT":
                        c.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
                    else:
                        u.sendall(head)
                threading.Thread(target=pipe, args=(u, c), daemon=True).start()
                pipe(c, u)
            except Exception:
                try:
                    c.close()
                except OSError:
                    pass

        def serve():
            while True:
                c, _ = srv.accept()
                threading.Thread(target=handle, args=(c,), daemon=True).start()

        threading.Thread(target=serve, daemon=True).start()
        cls._port = srv.getsockname()[1]
        return cls._port


def run_js(code: str, timeout: float = 10) -> str:
    node = shutil.which("node")
    if not node:
        return "node is not installed here"
    import os
    gate = f"http://127.0.0.1:{Gatekeeper.port()}"
    env = {"PATH": "/usr/bin:/bin", "NODE_USE_ENV_PROXY": "1", "HTTPS_PROXY": gate, "HTTP_PROXY": gate,
           "https_proxy": gate, "http_proxy": gate, "NO_PROXY": ""}
    ca = "/root/.ccr/ca-bundle.crt"
    if os.path.exists(ca):
        env["NODE_EXTRA_CA_CERTS"] = ca
    with tempfile.TemporaryDirectory() as d:
        path = f"{d}/snippet.js"
        open(path, "w").write(code[:4000])
        # Node's permission model: file access only inside the temp folder, no child processes, no workers.
        try:
            p = subprocess.run([node, "--permission", f"--allow-fs-read={d}", f"--allow-fs-write={d}", path],
                               capture_output=True, text=True, timeout=timeout, cwd=d, env=env)
        except subprocess.TimeoutExpired:
            return f"timed out after {timeout:.0f} s"
    err = [l for l in p.stderr.splitlines() if re.search(r"Error|error:", l)]
    out = p.stdout + (f"\nERROR: {(err or p.stderr.strip().splitlines() or ['exit ' + str(p.returncode)])[0].strip()}"
                      if p.returncode else "")
    return out.strip()[:1500] or "(no output)"


ROOT = Path(__file__).resolve().parent.parent
_MEM = None


def lookup(query: str, k: int = 5) -> str:
    """Search the hive's memory: the permanent record of everything since the app was created (hive/archive.py:
    every chat, debate, decision, note, failure and internet lookup), then the knowledge base of docs and code
    (keyword + meaning). Every hit names its source and author."""
    global _MEM
    out = []
    try:
        from memory.ledger import default_ledger

        from . import archive
        led = default_ledger()
        try:
            out += [f"- {archive.label(h)}: {h['text'][:400]}" for h in archive.recall(query, k, ledger=led)]
        finally:
            led.close()
    except Exception as e:  # noqa: BLE001 - reported, not hidden
        out.append(f"(permanent record unavailable: {type(e).__name__}: {str(e)[:120]})")
    try:
        if _MEM is None:
            from memory import Memory, default_embedder
            _MEM = Memory(ROOT / ".memory", default_embedder())
        hits = _MEM.search(query, k, principal="research")
        out += [f"- [{h.name} v{h.version}, by {h.agent}] {h.text[:400]}" for h in hits]
    except Exception as e:  # the knowledge base being unavailable is reported, not hidden
        out.append(f"(knowledge base unavailable: {type(e).__name__}: {str(e)[:200]})")
    return "\n".join(out) or "no results"


def parse(reply: str) -> tuple[str, str]:
    """The tool requested in a reply, and its argument."""
    r = reply.strip()
    m = re.match(r"(?is)^\W*(SEARCH|SCHOLAR|COMPOUND|OPEN|RUN_JS|LOOKUP|NOTE)\s*:\s*(.*)", r)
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
        elif tool == "SCHOLAR":
            res = scholar(arg)
            result = "\n".join(f"- [{r['source']}] {r['title']} ({r['year']}) | {r['url']} | {r['snippet']}"
                               for r in res) or "no results"
        elif tool == "COMPOUND":
            result = compound(arg)
        elif tool == "OPEN":
            result = open_page(arg)
        elif tool == "LOOKUP":
            result = lookup(arg)
        else:
            result = run_js(arg)
        trail.append({"tool": tool, "input": arg[:500], "result": result[:1500]})
        transcript += f"\n\nYOU: {tool}: {arg[:600]}\nRESULT:\n{result}"
    return {"note": "", "research": trail}
