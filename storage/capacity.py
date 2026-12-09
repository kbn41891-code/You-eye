"""Capacity report (storage spec section 16).

Keeps the categories the spec requires separate and never adds unlike things together:
file/object storage, database storage and local disk are reported in their own sections.
"Verified" capacity comes only from back ends that are actually connected and tested;
everything taken from the registry is "advertised".

Run:  python3 -m storage.capacity
"""
from __future__ import annotations

import importlib.util
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "registry" / "tools" / "registry.py"
TARGETS_GB = [("initial", 100), ("expanded", 250), ("advanced", 500), ("stretch", 1000)]


def _load_registry():
    spec = importlib.util.spec_from_file_location("registry", REGISTRY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.load()


def build_report(verified_remote_gb: dict[str, float] | None = None, local_root: str | Path = ROOT) -> dict:
    """verified_remote_gb: provider id -> capacity in GB proven by a passed connection test."""
    verified_remote_gb = verified_remote_gb or {}
    entries = [e for e in _load_registry() if e["category"] in ("storage", "database")]
    files = [e for e in entries if e["category"] == "storage" and e["storage"]["counts_toward_target"]]

    def gb(e):
        return e["storage"]["advertised_free_gb"]

    def total(rows):
        return round(sum(gb(e) for e in rows if gb(e) is not None), 2)

    permanent = [e for e in files if e["storage"]["permanence"] == "permanent_free"]
    conditional = [e for e in files if e["storage"]["permanence"] in ("conditional", "promotional", "trial")]
    automatable = [e for e in files if e["storage"]["automation"] == "possible"]
    not_automatable = [e for e in entries if e["category"] == "storage"
                       and e["storage"]["automation"] in ("not_possible", "limited")]
    unknown_size = [e["id"] for e in files if gb(e) is None]
    disk = shutil.disk_usage(local_root)
    verified_total = round(sum(verified_remote_gb.values()), 2)
    return {
        "file_storage": {
            "advertised_total_gb": total(files),
            "advertised_permanent_free_gb": total(permanent),
            "advertised_conditional_or_temporary_gb": total(conditional),
            "advertised_and_automatable_gb": total(automatable),
            "verified_provisioned_gb": verified_total,
            "providers_counted": len([e for e in files if gb(e) is not None]),
            "providers_size_unknown": unknown_size,
            "unavailable_to_agents": {e["id"]: gb(e) for e in not_automatable},
            "requiring_payment_gb": 0.0,
        },
        "database_storage_gb_advertised": {e["id"]: gb(e) for e in entries if e["category"] == "database"},
        "local_disk": {"total_gb": round(disk.total / 1e9, 1), "free_gb": round(disk.free / 1e9, 1),
                       "note": "Local disk is reported separately and is not part of the distributed target."},
        "targets": {name: {"target_gb": t,
                           "advertised_and_automatable_covers": total(automatable) >= t,
                           "verified_covers": verified_total >= t} for name, t in TARGETS_GB},
    }


def main() -> int:
    r = build_report()
    f = r["file_storage"]
    print("FILE / OBJECT STORAGE (counts toward the distributed target)")
    print(f"  Advertised total ............... {f['advertised_total_gb']:>7} GB  ({f['providers_counted']} providers)")
    print(f"    permanent free ............... {f['advertised_permanent_free_gb']:>7} GB")
    print(f"    conditional / temporary ...... {f['advertised_conditional_or_temporary_gb']:>7} GB")
    print(f"  Advertised AND agent-usable .... {f['advertised_and_automatable_gb']:>7} GB")
    print(f"  VERIFIED provisioned ........... {f['verified_provisioned_gb']:>7} GB  (only tested connections count)")
    print(f"  Requiring payment .............. {f['requiring_payment_gb']:>7} GB  (paid services blocked by default)")
    print(f"  Size not yet researched ........ {', '.join(f['providers_size_unknown']) or '-'}")
    print(f"  Not usable by agents ........... " +
          ", ".join(f"{k} ({v} GB)" for k, v in f["unavailable_to_agents"].items()))
    print("\nDATABASE STORAGE (separate unit; never added to file storage)")
    for k, v in r["database_storage_gb_advertised"].items():
        print(f"  {k:<16} {'unknown' if v is None else str(v) + ' GB'}")
    d = r["local_disk"]
    print(f"\nLOCAL DISK  {d['free_gb']} GB free of {d['total_gb']} GB  ({d['note']})")
    print("\nTARGETS")
    for name, t in r["targets"].items():
        print(f"  {name:<9} {t['target_gb']:>5} GB   advertised+usable covers: "
              f"{'yes' if t['advertised_and_automatable_covers'] else 'no ':<3}   verified covers: "
              f"{'yes' if t['verified_covers'] else 'no'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
