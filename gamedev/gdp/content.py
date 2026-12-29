"""Content packs: folders in content/, each with a pack.json. Adding or removing a folder adds or removes that content; no code changes."""
from __future__ import annotations

import json
from pathlib import Path

from .errors import BadAsset

ITEM_KINDS = {"prop", "character", "environment"}
ACTIONS = {"look", "pick_up", "sit", "open", "talk", "play_move", "music", "browse"}


def packs(folder: Path) -> list[dict]:
    out = []
    for f in sorted(Path(folder).glob("*/pack.json")):
        try:
            p = json.loads(f.read_text())
        except json.JSONDecodeError as e:
            raise BadAsset(f"{f.parent.name}/pack.json is not valid JSON: {e}") from None
        p.setdefault("id", f.parent.name)
        out.append(p)
    return out


def catalogue(folder: Path, assets: dict[str, str]) -> dict:
    """All enabled packs as the one list the game reads. assets: id -> kind of what was delivered."""
    items, seen, bad, on = [], {}, [], [p for p in packs(folder) if p.get("enabled", True)]
    names = {p["id"] for p in on}
    for p in on:
        for need in p.get("needs", []):
            if need not in names:
                bad.append(f"pack {p['id']} needs pack {need}")
        for i in p.get("items", []):
            at = f"{p['id']}/{i.get('id')}"
            if not i.get("id") or i["id"] in seen:
                bad.append(f"{at}: the id is missing or already used by {seen.get(i.get('id'))}")
                continue
            seen[i["id"]] = p["id"]
            if i.get("kind") not in ITEM_KINDS:
                bad.append(f"{at}: unknown kind {i.get('kind')}")
            if i.get("asset") not in assets:
                bad.append(f"{at}: there is no asset {i.get('asset')}")
            elif assets[i["asset"]] != i.get("kind"):
                bad.append(f"{at}: {i['asset']} is a {assets[i['asset']]}, not a {i.get('kind')}")
            wrong = set(i.get("actions", [])) - ACTIONS
            if wrong:
                bad.append(f"{at}: unknown actions {', '.join(sorted(wrong))}")
            place = i.get("place", [0, 0, 0])
            items.append({"id": i["id"], "pack": p["id"], "name": i.get("name", i["id"]), "kind": i.get("kind"), "asset": i.get("asset"), "actions": i.get("actions", []),
                          "move": i.get("move", ""), "text": i.get("text", ""), "x": place[0], "y": place[1], "z": place[2], "turn": i.get("turn", 0), "player": bool(i.get("player"))})
    if bad:
        raise BadAsset("; ".join(bad))
    return {"packs": sorted(names), "items": items}
