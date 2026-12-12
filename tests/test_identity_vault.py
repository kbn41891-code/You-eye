"""The owner-only creator identity registry (apps/identity-vault): security tests and separation from the hive."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_server_security_with_a_simulated_passkey():
    p = subprocess.run(["node", "tests/identity_vault.test.mjs"], cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stdout + p.stderr


def test_the_hive_cannot_change_or_read_the_registry(tmp_path):
    from hive import upgrades, work
    assert any("apps/identity-vault/worker.js".startswith(x) for x in upgrades.PROTECTED if x.endswith("/"))
    with pytest.raises(ValueError):
        work.add("look", "read it", "code", files=["apps/identity-vault/worker.js"], store=tmp_path)


def test_the_hive_has_no_way_in():
    """No hive code, workflow or backup refers to the registry service or holds Cloudflare credentials."""
    for folder in ("hive", "memory", "storage", ".github"):
        for f in (ROOT / folder).rglob("*"):
            if f.is_file() and f.suffix in (".py", ".yml", ".yaml", ".js", ".cjs", ".json"):
                t = f.read_text(errors="ignore")
                if f.name in ("upgrades.py", "work.py"):   # they only list it as forbidden
                    continue
                assert "identity-vault" not in t, f
                assert not re.search(r"CLOUDFLARE_(API_)?TOKEN|CF_API_TOKEN", t), f
