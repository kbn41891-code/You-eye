"""The creator's on/off switch for every council member (creator, 2026-12-12: "I want to be able to turn on and off
every seat, council seat, observer", from a drop-down panel with boxes in the phone app).

- A member switched OFF is not asked anywhere: the cloud minds (`council.default_minds`), the local full members
  and observers (`seats.local_members`), and Manus's senior seat (relay). Nothing else changes: seats, scores and
  records stay as they are, and switching back ON restores the member at once.
- The phone sends {"type": "switch", "name", "on"} through the encrypted relay; the runner (or a live cloud
  session) applies it here and records it in the ledger. The phone also sends its current off-list with every
  cloud question, so a switch counts immediately even before the runner's next pass.
- The roster (every member, its role and whether it is on) goes to the app in the inbox snapshot.

Written only by the hive (runner or live worker), never by Claude sessions (CLAUDE.md rule 6).
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "registry" / "council" / "switches.json"
NAME = re.compile(r"[\w./:@+~-]{1,120}")
SENIOR = ["manus/max"]


def load(path: Path | None = None) -> dict:
    try:
        d = json.loads((path or FILE).read_text())
        return {"off": dict(d.get("off") or {}), "log": list(d.get("log") or [])}
    except (OSError, ValueError):
        return {"off": {}, "log": []}


def off_set(path: Path | None = None) -> set[str]:
    return set(load(path)["off"])


def valid_name(name) -> bool:
    return isinstance(name, str) and bool(NAME.fullmatch(name))


def set_on(name: str, on: bool, *, by: str = "creator", ledger=None, path: Path | None = None) -> dict:
    if not valid_name(name):
        raise ValueError(f"bad member name: {name!r}")
    p = path or FILE
    d = load(p)
    was_on = name not in d["off"]
    if on:
        d["off"].pop(name, None)
    else:
        d["off"][name] = {"at": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), "by": by}
    d["log"] = (d["log"] + [{"name": name, "on": bool(on), "by": by, "ts": time.time()}])[-200:]
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1, sort_keys=True) + "\n")
    if ledger is not None and was_on != bool(on):
        ledger.add("decision", f"Creator switched council member {name} {'ON' if on else 'OFF'}",
                   body="From the phone app's council panel. Seat, scores and records are unchanged.",
                   division="creator", actor=by, actor_type="human", data={"member": name, "on": bool(on)})
    return {"ok": True, "name": name, "on": bool(on)}


def cloud_mind_names() -> list[str]:
    """Every verified free text model the cloud council can draw on, named as council.default_minds names them."""
    from .gemini_provider import DEFAULT_CHAIN
    from .pool import load as pool_load
    rows = [r for r in pool_load() if r["status"] == "passed" and r["capability"] == "text"]
    ids = {r["id"] for r in rows if r["provider"] == "gemini"}
    out = [f"gemini/{m}" for m in DEFAULT_CHAIN if m in ids]
    out += sorted(r["id"] for r in rows if r["provider"] not in ("gemini", "local"))
    out += ["local-qwen"] if any(r["provider"] == "local" for r in rows) else []
    return out


def roster(ledger=None, path: Path | None = None) -> list[dict]:
    """Every member with its role and switch state, for the app's council panel."""
    off = off_set(path)
    out = []
    try:
        out += [{"name": n, "role": "cloud mind"} for n in cloud_mind_names()]
    except Exception:   # noqa: BLE001 - no model list yet: the panel still shows seats and observers
        pass
    if ledger is not None:
        from .seats import members
        m = members(ledger)
        out += [{"name": n, "role": "seat"} for n in m["seat"]]
        out += [{"name": n, "role": "observer"} for n in m["observer"]]
    out += [{"name": n, "role": "senior"} for n in SENIOR]
    seen, rows = set(), []
    for r in out:
        if r["name"] not in seen:
            seen.add(r["name"])
            rows.append({**r, "on": r["name"] not in off})
    rows += [{"name": n, "role": "not in the hive now", "on": False} for n in sorted(off - seen)]
    return rows
