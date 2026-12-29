import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]


@pytest.fixture
def place(tmp_path):
    """A separate copy of the project's settings, so tests never touch real assets."""
    d = json.loads((ROOT / "pipeline.json").read_text())
    (tmp_path / "pipeline.json").write_text(json.dumps(d))
    for n in ("blender", "comfy", "content", "plans"):
        shutil.copytree(ROOT / n, tmp_path / n)
    (tmp_path / "unity").mkdir()
    return tmp_path
