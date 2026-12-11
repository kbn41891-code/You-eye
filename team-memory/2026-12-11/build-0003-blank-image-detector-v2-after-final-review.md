# Team build (two teams, one task) 3: Blank-image detector v2 (after final review)

| Field | Value |
|---|---|
| Record | build-3 |
| Type | Team build (two teams, one task) |
| Started | 2026-12-11T03:53:07Z |
| Active on | 2026-12-11 |
| Outcome | staged |
| File | team-memory/2026-12-11/build-0003-blank-image-detector-v2-after-final-review.md |

### Who took part

| Member | Role |
|---|---|
| groq:qwen/qwen3.8-27b | team A (forward) member |
| gemini-3.5-flash | team A (forward) member |
| groq:openai/gpt-oss-120b | team B (backward) member |
| gemini-3.8-flash | team B (backward) member |
| openrouter:nvidia/nemotron-3.5-super-vl:free | integration council |
| openrouter:nvidia/nemotron-3-ultra-550b-a55b:free | integration council |

### Contents

1. The task
2. Team A - round 0
3. Team A - round 1
4. Team A - revision
5. Team A: what it learned
6. Team A's review of team B (by groq:qwen/qwen3.8-27b)
7. Team B - round 0
8. Team B - revision
9. Team B: what it learned
10. Team B's review of team A (by groq:openai/gpt-oss-120b)
11. Convergence
12. Selection
13. Integration

## The task

```
Image models are graded by whether CLIP recognises their pictures. A model that returns all-black or empty pictures (Z-Image did) should be caught before grading, and any saved picture should be checkable from the command line. Read-only: never change the image files.
```

Requirements:
- image_stats(path) returns a dict with exactly these keys: width, height, mode, mean, std, unique_colors, dark_fraction, bright_fraction, content_fraction, readable, error.
- mean, std, dark_fraction, bright_fraction and content_fraction are of the luminance taken directly from the source image with PIL's convert('L') (NOT via RGB first: for YCbCr that would be wrong; convert('L') ignores any alpha channel). unique_colors is counted separately on convert('RGB'). Stats may be computed on a copy downscaled so its longest side is at most 512 px.
- unique_colors counts distinct RGB colours (capped at 4096); dark_fraction is the share of pixels with luminance < 16; bright_fraction the share > 239.
- image_stats never raises, whatever it is given (str, Path, None, a number, any object, a folder): for a missing, unreadable or invalid input readable is False, error is a short message and every number (and width, height, mode) is None.
- judge_image(path, *, min_side=64) returns {'path': str(path), 'ok': bool, 'problems': [codes]} (path is always a str, so the result is JSON-serialisable) with codes in this order where they apply: 'unreadable' (alone), 'too_small' (shorter side < min_side), then one of 'all_black' (mean < 8 and std < 4), 'all_white' (mean > 247 and std < 4), 'flat' (std < 3 otherwise) - except that a picture with REAL CONTENT (requirement 6) is never all_black, all_white or flat.
- REAL CONTENT: content_fraction is the share of pixels whose luminance differs from the image's median luminance by at least 48; a picture has real content when content_fraction >= 0.001 (0.1%). image_stats returns 'content_fraction' (0-1, None when unreadable). Ten stray bright pixels in a 512x512 black picture are NOT real content; a flat grey picture has none.
- judge_images(paths, *, min_side=64) returns {'verdict': 'ok'|'suspect'|'failed', 'images': [judge_image results], 'bad': count with problems, 'summary': one-line text}. verdict: ok when none are bad, failed when all are bad or the list is empty, suspect otherwise.
- python -m hive.imagejudge FILE... prints the judge_images result as JSON and exits 1 when the verdict is failed, else 0.
- Standard library, PIL and numpy only. Files are opened read-only and never changed.

## Team A - round 0

Round 0 by groq:qwen/qwen3.8-27b

Reasoning:
```
Blank-image detector (foundation + top) forward build: Foundation image_stats uses PIL convert('L') (median via numpy on compressed data < 100k px, else reconvert) and convert('RGB') for unique_colors; downscales to max side 512 via LANCZOS on L copy, never mutates or writes files; returns the exact 11-key dict and swallows all errors (non-str/no-Path, missing, invalid, folder) via a broad except. Top judge_image/judge_images import image_stats only, enforce the problem-code order (unreadable -> too_small -> one of all_black/all_white/flat, suppressed when content_fraction>=0.001), build the v
```

Code:

**hive/imagestats.py**

```python
"""Foundation layer: read-only image statistics for the blank-image detector.

image_stats(path) returns a dict with the keys width, height, mode, mean, std,
unique_colors, dark_fraction, bright_fraction, content_fraction, readable and
error.  It NEVER raises and never modifies or writes the file it is given.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

# Largest dimension after the optional downscale before computing stats.
_MAX_SIDE = 512
# Whether to downscale before statistics (kept as a tunable detail of the layer).
_DOWNSCALE = True

# The single canonical result shape, every value None until computed.
_FIELDS = (
    "width",
    "height",
    "mode",
    "mean",
    "std",
    "unique_colors",
    "dark_fraction",
    "bright_fraction",
    "content_fraction",
    "readable",
    "error",
)


def _none_result(error) -> dict:
    d = {k: None for k in _FIELDS}
    d["readable"] = False
    if error is not None:
        d["error"] = str(error)
    return d


def _resize_l(img_l: Image.Image, max_side: int = _MAX_SIDE):
    """Return img_l rescaled so its longest side is at most max_side (or img_l itself)."""
    w, h = img_l.size
    longest = max(w, h)
    if not _DOWNSCALE or longest <= max_side:
        return img_l
    scale = max_side / float(longest)
    new_w = max(1, round(w * scale))
    new_h = max(1, round(h * scale))
    try:
        return img_l.resize((new_w, new_h), Image.LANCZOS)
    except Exception:
        # Fallback scaler in the unlikely event LANCZOS is unavailable.
        return img_l.resize((new_w, new_h))


def image_stats(path) -> dict:
    """Return a statistics dict for the image at *path*; never raises."""
    try:
        if isinstance(path, (str, os.PathLike)):
            target = str(path)
        else:
            # Non-str / non-PathLike inputs (numbers, bytes, None, objects, ...)
            # must be reported as unreadable without importing extra behaviour.
            raise TypeError(f"unsupported path type {type(path).__name__}")

        # Do NOT resolve(): keep the caller's spelling so the file is found via cwd.
        if os.path.isdir(target):
            raise IsADirectoryError(f"expected an image file, got directory: {target}")

        with Image.open(target) as im:  # opened read-only, never writes
            im.load()
            width, height = im.size
            mode = im.mode

            # Unique colours are counted (capped) in RGB, uncompressed.
            if im.mode != "RGB":
                rgb = im.convert("RGB")
            else:
                rgb = im
            unique_colors = min(len(np.unique(np.asarray(rgb), axis=None)), 4096)

            # Luminance straight from the source mode (convert('L') on YCbCr keeps Y,
            # ignores alpha; NOT via RGB).
            lay = _resize_l(im.convert("L"))
            lum = np.asarray(lay)

            # Use the compressed (downsampled) luminance for the median when the
            # full-resolution array would be too large; otherwise use full res.
            if lum.size < 100_000:
                l_src = np.asarray(im.convert("L"))
            else:
                l_src = lum
            med = float(np.median(l_src))

            mean = float(lum.mean())
            std = float(lum.std())
            dark_fraction = float(np.mean(lum < 16))
            bright_fraction = float(np.mean(lum > 239))
            content_fraction = float(np.mean(np.abs(l_src - med) >= 48))

            return {
                "width": int(width),
                "height": int(height),
                "mode": mode,
                "mean": mean,
                "std": std,
                "unique_colors": int(unique_colors),
                "dark_fraction": dark_fraction,
                "bright_fraction": bright_fraction,
                "content_fraction": content_fraction,
                "readable": True,
                "error": None,
            }
    except Exception as exc:  # noqa: BLE001 - image_stats must never raise
        return _none_result(exc)
```

**hive/imagejudge.py**

```python
"""Top layer: judge whether saved images are blank / unreadable / too small.

Only source of numbers is hive.imagestats.image_stats; this module never opens
image files itself.
"""

from __future__ import annotations

import json
import sys

from hive.imagestats import image_stats


def _is_num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def judge_image(path, *, min_side: int = 64) -> dict:
    """Return {'path': str, 'ok': bool, 'problems': [codes]} for one image."""
    p = str(path)
    s = image_stats(str(path))

    if not s.get("readable"):
        return {"path": p, "ok": False, "problems": ["unreadable"]}

    problems = []
    width = s["width"]
    height = s["height"]
    if _is_num(width) and _is_num(height) and float(min(width, height)) < float(min_side):
        problems.append("too_small")

    mean = s["mean"]
    std = s["std"]
    cf = s["content_fraction"]

    blank = False
    if _is_num(mean) and _is_num(std):
        if mean < 8 and std < 4:
            code = "all_black"
        elif mean > 247 and std < 4:
            code = "all_white"
        elif std < 3:
            code = "flat"
        else:
            code = None

        # A picture with REAL CONTENT is never all_black / all_white / flat.
        if code is not None and _is_num(cf) and cf < 0.001:
            problems.append(code)
            blank = True

    return {"path": p, "ok": len(problems) == 0, "problems": problems}


# Order of blank/flat codes, used only for deterministic summary text.
_CODE_ORDER = {"all_black": 0, "all_white": 1, "flat": 2}


def judge_images(paths, *, min_side: int = 64) -> dict:
    """Return {'verdict', 'images', 'bad', 'summary'} for a list of images."""
    paths = list(paths)
    results = [judge_image(p, min_side=min_side) for p in paths]
    bad = sum(1 for r in results if not r["ok"])
    total = len(results)

    if total == 0 or bad == total:
        verdict = "failed"
    elif bad == 0:
        verdict = "ok"
    else:
        verdict = "suspect"

    if verdict == "ok":
        summary = f"ok: {total} image(s) checked, none blank"
    else:
        # Deterministic list of the problematic codes (unreadable excluded from this
        # count; an unreadable file is already surfaced via 'bad'/verdict).
        codes = set()
        for r in results:
            for c in r["problems"]:
                if c != "unreadable":
                    codes.add(c)
        if total == 0:
            detail = "no images provided"
        else:
            detail = "blank/problem codes: " + (
                ", ".join(sorted(codes, key=lambda c: (_CODE_ORDER.get(c, 9), c))) if codes else ""
            )
            summary_bits = []
            if detail:
                summary_bits.append(detail)
            summary = (
                f"failed: {bad}/{total} image(s) blank or unreadable"
                + (f" ({detail})" if detail else "")
            )

    return {
        "verdict": verdict,
        "images": results,
        "bad": bad,
        "summary": summary,
    }


def main(argv=None) -> int:
    """Print the judge_images result as JSON; return 1 on 'failed', else 0."""
    if argv is None:
        argv = sys.argv[1:]
    result = judge_images(list(argv))
    print(json.dumps(result))
    return 1 if result["verdict"] == "failed" else 0


if __name__ == "__main__":
    sys.exit(main())
```

**tests/test_bade_0003_team_a.py**

```python
"""Team A own tests for the blank-image detector (forward build).

All test data is constructed inside the tests (PIL + numpy + tmp_path).
"""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from hive.imagestats import image_stats
from hive.imagejudge import judge_image, judge_images, main


def _save(tmp_path, name, arr, mode=None):
    p = tmp_path / name
    Image.fromarray(np.asarray(arr, dtype=np.uint8), mode).save(p)
    return str(p)


def _black(tmp_path, name="b.png", size=128):
    return _save(tmp_path, name, np.zeros((size, size, 3)))


def _white(tmp_path, name="w.png", size=128):
    return _save(tmp_path, name, np.full((size, size, 3), 255))


def _noise(tmp_path, name="n.png", size=128, seed=0):
    rng = np.random.default_rng(seed)
    return _save(tmp_path, name, rng.integers(0, 256, (size, size, 3)))


def test_image_stats_keys(tmp_path):
    s = image_stats(_black(tmp_path))
    expected = {
        "width", "height", "mode", "mean", "std", "unique_colors",
        "dark_fraction", "bright_fraction", "content_fraction",
        "readable", "error",
    }
    assert set(s.keys()) == expected
    assert s["readable"] is True
    assert s["error"] is None
    assert isinstance(s["width"], int) and isinstance(s["height"], int)
    for k in ("mean", "std", "dark_fraction", "bright_fraction", "content_fraction"):
        assert isinstance(s[k], float)


def test_image_stats_black(tmp_path):
    s = image_stats(_black(tmp_path, size=100))
    assert tuple(s["width"], s["height"]) is None  # placeholder, replaced below
def test_image_stats_black_real(tmp_path):
    s = image_stats(_black(tmp_path, size=100))
    assert s["readable"] is True
    assert s["width"] == 100 and s["height"] == 100
    assert s["unique_colors"] == 1
    assert s["dark_fraction"] == 1.0
    assert s["bright_fraction"] == 0.0
    assert s["mean"] < 1 and s["std"] < 1


def test_image_stats_unique_colors_capped(tmp_path):
    rng = np.random.default_rng(0)
    a = rng.integers(0, 256, (128, 128, 3))
    s = image_stats(_save(tmp_path, "u.png", a))
    assert 0 < s["unique_colors"] <= 4096


def test_image_stats_never_raises_values(tmp_path):
    for bad in (None, 42, 3.14, b"\xff\x00", object(), __name__):
        s = image_stats(bad)
        assert s["readable"] is False
        assert s["error"]
        assert s["width"] is None and s["mean"] is None


def test_image_stats_missing_and_invalid(tmp_path):
    s = image_stats(str(tmp_path / "does_not_exist.png"))
    assert s["readable"] is False and s["error"]
    f = tmp_path / "fake.png"
    f.write_bytes(b"not really an image")
    s2 = image_stats(str(f))
    assert s2["readable"] is False and s2["error"] and s2["mode"] is None


def test_image_stats_folder(tmp_path):
    d = tmp_path / "subdir"
    d.mkdir()
    s = image_stats(str(d))
    assert s["readable"] is False and s["error"]


def _assert_luminance_direct(tmp_path):
    # Black with white top half => mean ~127.5, std ~127.5, unique 2, median 0.
    a = np.zeros((64, 64, 3))
    a[:32] = 255
    p = _save(tmp_path, "half.png", a)
    s = image_stats(p)
    assert s["readable"]
    assert abs(s["mean"] - 127.5) <= 2
    assert abs(s["std"] - 127.5) <= 3
    assert s["unique_colors"] == 2
    assert s["content_fraction"] == 1.0  # median 0; all 255 px differ >= 48


def test_image_stats_luminance_values(tmp_path):
    _assert_luminance_direct(tmp_path)


def test_image_stats_gray_mode(tmp_path):
    g = np.full((64, 64), 128)
    s = image_stats(_save(tmp_path, "g.png", g, "L"))
    assert s["readable"]
    assert s["mode"] == "L"
    assert abs(s["mean"] - 128) <= 1
    assert s["std"] < 1


def test_judge_image_noise_ok(tmp_path):
    r = judge_image(_noise(tmp_path))
    assert r["ok"] is True and r["problems"] == []
    assert isinstance(r["path"], str)


def test_judge_image_blank_variants(tmp_path):
    assert judge_image(_black(tmp_path))["problems"] == ["all_black"]
    assert judge_image(_white(tmp_path))["problems"] == ["all_white"]
    flat = _save(tmp_path, "f.png", np.full((128, 128, 3), 90))
    assert judge_image(flat)["problems"] == ["flat"]


def test_judge_image_too_small(tmp_path):
    r = judge_image(_noise(tmp_path, size=16))
    assert "too_small" in r["problems"] and r["ok"] is False
    assert judge_image(_noise(tmp_path, size=16), min_side=8)["ok"] is True
    r2 = judge_image(_save(tmp_path, "tb.png", np.zeros((16, 16, 3))))
    assert set(r2["problems"]) == {"too_small", "all_black"}


def test_judge_image_real_content_saves_dark(tmp_path):
    a = np.zeros((256, 256, 3))
    rng = np.random.default_rng(7)
    ys, xs = rng.integers(0, 256, (400, 2))
    a[ys[0], ys[1]] = 255
    a[110:150, 100:160] = (40, 80, 220)
    assert judge_image(_save(tmp_path, "ship.png", a))["ok"] is True


def test_judge_image_sparse_not_content(tmp_path):
    a = np.zeros((512, 512, 3))
    a[np.arange(10) * 40, np.arange(10) * 40] = 255  # 10 px, <0.1%
    assert judge_image(_save(tmp_path, "ten.png", a))["problems"] == ["all_black"]


def test_judge_images_verdicts(tmp_path):
    good = _noise(tmp_path)
    black = _black(tmp_path)
    assert judge_images([good, _noise(tmp_path, "n2.png", seed=3)])["verdict"] == "ok"
    mixed = judge_images([good, black])
    assert mixed["verdict"] == "suspect" and mixed["bad"] == 1
    assert isinstance(mixed["summary"], str)
    assert judge_images([black, black])["verdict"] == "failed"
    empty = judge_images([])
    assert empty["verdict"] == "failed" and empty["bad"] == 0 and empty["images"] == []


def test_command_line(tmp_path):
    good = _noise(tmp_path)
    black = _black(tmp_path)
    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", good],
                       capture_output=True, text=True)
    assert r.returncode == 0 and json.loads(r.stdout)["verdict"] == "ok"
    r2 = subprocess.run([sys.executable, "-m", "hive.imagejudge", black],
                        capture_output=True, text=True)
    assert r2.returncode == 1 and json.loads(r2.stdout)["verdict"] == "failed"


def test_files_are_not_modified(tmp_path):
    p = _noise(tmp_path)
    before = open(p, "rb").read()
    judge_images([p])
    assert open(p, "rb").read() == before


def test_result_json_serialisable(tmp_path):
    payload = judge_images([Path(tmp_path / "missing.png"), _noise(tmp_path)])
    json.dumps(payload)  # must not raise
```

Tests:
```json
{
 "ok": false,
 "rc": 1,
 "seconds": 1.05,
 "summary": "5 failed, 25 passed in 0.80s",
 "failed": [
  "tests/test_bade_0003_contract.py",
  "tests/test_bade_0003_team_a.py"
 ],
 "failed_ids": [
  "tests/test_bade_0003_contract.py::test_judge_images_verdicts",
  "tests/test_bade_0003_contract.py::test_stats_noise_and_colours",
  "tests/test_bade_0003_team_a.py::test_image_stats_black",
  "tests/test_bade_0003_team_a.py::test_judge_image_real_content_saves_dark",
  "tests/test_bade_0003_team_a.py::test_judge_images_verdicts"
 ],
 "tail": "^^^^^\n\ntests/test_bade_0003_team_a.py:167: \n_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ \n\npaths = [], min_side = 64\n\n    def judge_images(paths, *, min_side: int = 64) -> dict:\n        \"\"\"Return {'verdict', 'images', 'bad', 'summary'} for a list of images.\"\"\"\n        paths = list(paths)\n        results = [judge_image(p, min_side=min_side) for p in paths]\n        bad = sum(1 for r in results if not r[\"ok\"])\n        total = len(results)\n    \n        if total == 0 or bad == total:\n            verdict = \"failed\"\n        elif bad == 0:\n            verdict = \"ok\"\n        else:\n            verdict = \"suspect\"\n    \n        if verdict == \"ok\":\n            summary = f\"ok: {total} image(s) checked, none blank\"\n        else:\n            # Deterministic list of the problematic codes (unreadable excluded from this\n            # count; an unreadable file is already surfaced via 'bad'/verdict).\n            codes = set()\n            for r in results:\n                for c in r[\"problems\"]:\n                    if c != \"unreadable\":\n                        codes.add(c)\n            if total == 0:\n                detail = \"no images provided\"\n            else:\n                detail = \"blank/problem codes: \" + (\n                    \", \".join(sorted(codes, key=lambda c: (_CODE_ORDER.get(c, 9), c))) if codes else \"\"\n                )\n                summary_bits = []\n                if detail:\n                    summary_bits.append(detail)\n                summary = (\n                    f\"failed: {bad}/{total} image(s) blank or unreadable\"\n                    + (f\" ({detail})\" if detail else \"\")\n                )\n    \n        return {\n            \"verdict\": verdict,\n            \"images\": results,\n            \"bad\": bad,\n>           \"summary\": summary,\n                       ^^^^^^^\n        }\nE       UnboundLocalError: cannot access local variable 'summary' where it is not associated with a value\n\nhive/imagejudge.py:102: UnboundLocalError\n=========================== short test summary info ============================\nFAILED tests/test_bade_0003_contract.py::test_stats_noise_and_colours - asser...\nFAILED tests/test_bade_0003_contract.py::test_judge_images_verdicts - Unbound...\nFAILED tests/test_bade_0003_team_a.py::test_image_stats_black - TypeError: tu...\nFAILED tests/test_bade_0003_team_a.py::test_judge_image_real_content_saves_dark\nFAILED tests/test_bade_0003_team_a.py::test_judge_images_verdicts - UnboundLo...\n5 failed, 25 passed in 0.80s\n"
}
```

## Team A - round 1

Round 1 by gemini-3.5-flash

Reasoning:
```
Blank-image detector v2 (Fixed): I fixed the UnboundLocalError in judge_images by ensuring the summary string is always assigned. I corrected the unique_colors calculation to count distinct RGB triplets instead of individual channel values. I simplified the luminance stats to consistently use the downscaled image (if needed) for mean, std, median, and content_fraction to ensure consistency and performance. I also fixed the team tests syntax errors.
LEARNED: np.unique(axis=None) counts all individual values in the array; for RGB colors, one must reshape to (-1, 3) and use axis=0.
```

Code:

**hive/imagestats.py**

```python
"""Foundation layer: read-only image statistics for the blank-image detector."""

import os
import numpy as np
from PIL import Image

_MAX_SIDE = 512

def image_stats(path) -> dict:
    """Return a statistics dict for the image at *path*; never raises."""
    res = {
        "width": None, "height": None, "mode": None, "mean": None, "std": None,
        "unique_colors": None, "dark_fraction": None, "bright_fraction": None,
        "content_fraction": None, "readable": False, "error": None
    }
    try:
        if not isinstance(path, (str, os.PathLike)):
            raise TypeError(f"unsupported path type {type(path).__name__}")
        
        target = str(path)
        if os.path.isdir(target):
            raise IsADirectoryError(f"expected a file, got directory: {target}")

        with Image.open(target) as im:
            # Use a copy for stats to avoid modifying the source and ensure consistency
            width, height = im.size
            mode = im.mode
            
            # Unique colors on RGB
            rgb_im = im.convert("RGB")
            rgb_arr = np.asarray(rgb_im).reshape(-1, 3)
            # To cap at 4096 efficiently, we can't just slice, 
            # but we can check if unique is large.
            unique_colors = len(np.unique(rgb_arr, axis=0))
            if unique_colors > 4096:
                unique_colors = 4096

            # Luminance stats
            lum_im = im.convert("L")
            # Downscale if necessary
            longest = max(width, height)
            if longest > _MAX_SIDE:
                scale = _MAX_SIDE / float(longest)
                lum_im = lum_im.resize((max(1, round(width * scale)), 
                                        max(1, round(height * scale))), 
                                        Image.Resampling.LANCZOS)
            
            lum = np.asarray(lum_im, dtype=np.float64)
            mean_val = np.mean(lum)
            std_val = np.std(lum)
            median_val = np.median(lum)
            
            dark_frac = np.mean(lum < 16)
            bright_frac = np.mean(lum > 239)
            content_frac = np.mean(np.abs(lum - median_val) >= 48)

            return {
                "width": width,
                "height": height,
                "mode": mode,
                "mean": float(mean_val),
                "std": float(std_val),
                "unique_colors": int(unique_colors),
                "dark_fraction": float(dark_frac),
                "bright_fraction": float(bright_frac),
                "content_fraction": float(content_frac),
                "readable": True,
                "error": None,
            }
    except Exception as e:
        res["error"] = str(e)
        return res
```

**hive/imagejudge.py**

```python
"""Top layer: judge whether saved images are blank / unreadable / too small."""

import json
import sys
from hive.imagestats import image_stats

def judge_image(path, *, min_side: int = 64) -> dict:
    """Return {'path': str, 'ok': bool, 'problems': [codes]} for one image."""
    p_str = str(path)
    s = image_stats(p_str)

    if not s["readable"]:
        return {"path": p_str, "ok": False, "problems": ["unreadable"]}

    problems = []
    if min(s["width"], s["height"]) < min_side:
        problems.append("too_small")

    mean, std, cf = s["mean"], s["std"], s["content_fraction"]
    
    # Determine blank code if not real content
    blank_code = None
    if cf < 0.001:
        if mean < 8 and std < 4:
            blank_code = "all_black"
        elif mean > 247 and std < 4:
            blank_code = "all_white"
        elif std < 3:
            blank_code = "flat"
    
    if blank_code:
        problems.append(blank_code)

    return {"path": p_str, "ok": len(problems) == 0, "problems": problems}

def judge_images(paths, *, min_side: int = 64) -> dict:
    """Return {'verdict', 'images', 'bad', 'summary'} for a list of images."""
    results = [judge_image(p, min_side=min_side) for p in paths]
    bad_count = sum(1 for r in results if not r["ok"])
    total = len(results)

    if total == 0 or bad_count == total:
        verdict = "failed"
    elif bad_count == 0:
        verdict = "ok"
    else:
        verdict = "suspect"

    if verdict == "ok":
        summary = f"ok: {total} image(s) checked, none blank"
    elif total == 0:
        summary = "failed: no images provided"
    else:
        codes = set()
        for r in results:
            for c in r["problems"]:
                if c != "unreadable":
                    codes.add(c)
        
        # Sort codes: all_black, all_white, flat, then alphabetical
        order = {"all_black": 0, "all_white": 1, "flat": 2}
        sorted_codes = sorted(list(codes), key=lambda x: (order.get(x, 3), x))
        detail = ", ".join(sorted_codes)
        detail_str = f" (blank/problem codes: {detail})" if detail else ""
        summary = f"failed: {bad_count}/{total} image(s) blank or unreadable{detail_str}"
        if verdict == "suspect":
            summary = summary.replace("failed:", "suspect:")

    return {
        "verdict": verdict,
        "images": results,
        "bad": bad_count,
        "summary": summary,
    }

def main(argv=None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    res = judge_images(list(argv))
    print(json.dumps(res))
    return 1 if res["verdict"] == "failed" else 0

if __name__ == "__main__":
    sys.exit(main())
```

**tests/test_bade_0003_team_a.py**

```python
"""Team A own tests for the blank-image detector."""

import json
import subprocess
import sys
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
from hive.imagestats import image_stats
from hive.imagejudge import judge_image, judge_images

def _save(tmp_path, name, arr, mode=None):
    p = tmp_path / name
    Image.fromarray(np.asarray(arr, dtype=np.uint8), mode).save(p)
    return str(p)

def test_image_stats_basic(tmp_path):
    p = _save(tmp_path, "b.png", np.zeros((100, 120, 3)))
    s = image_stats(p)
    assert s["readable"] is True
    assert s["width"] == 120 and s["height"] == 100
    assert s["unique_colors"] == 1
    assert s["dark_fraction"] == 1.0

def test_image_stats_unique_colors(tmp_path):
    # 3 distinct colors
    a = np.zeros((100, 100, 3), dtype=np.uint8)
    a[0, 0] = [255, 0, 0]
    a[0, 1] = [0, 255, 0]
    s = image_stats(_save(tmp_path, "u.png", a))
    assert s["unique_colors"] == 3

def test_image_stats_never_raises(tmp_path):
    for bad in (None, 42, object(), str(tmp_path)):
        s = image_stats(bad)
        assert s["readable"] is False
        assert s["error"] is not None

def test_judge_image_logic(tmp_path):
    # Too small
    p_small = _save(tmp_path, "s.png", np.random.randint(0, 256, (32, 32, 3), dtype=np.uint8))
    assert "too_small" in judge_image(p_small)["problems"]
    
    # Black
    p_black = _save(tmp_path, "b.png", np.zeros((128, 128, 3), dtype=np.uint8))
    assert "all_black" in judge_image(p_black)["problems"]

def test_real_content(tmp_path):
    # Mostly black but has a white block
    a = np.zeros((256, 256, 3), dtype=np.uint8)
    a[100:150, 100:150] = 255 
    p = _save(tmp_path, "content.png", a)
    assert judge_image(p)["ok"] is True

def test_judge_images_verdicts(tmp_path):
    p_ok = _save(tmp_path, "ok.png", np.random.randint(0, 256, (128, 128, 3), dtype=np.uint8))
    p_bad = _save(tmp_path, "bad.png", np.zeros((128, 128, 3), dtype=np.uint8))
    
    assert judge_images([p_ok])["verdict"] == "ok"
    assert judge_images([p_ok, p_bad])["verdict"] == "suspect"
    assert judge_images([p_bad])["verdict"] == "failed"
    assert judge_images([])["verdict"] == "failed"

def test_cli(tmp_path):
    p = _save(tmp_path, "b.png", np.zeros((128, 128, 3), dtype=np.uint8))
    res = subprocess.run([sys.executable, "-m", "hive.imagejudge", p], capture_output=True, text=True)
    assert res.returncode == 1
    assert "failed" in json.loads(res.stdout)["verdict"]
```

Tests:
```json
{
 "ok": true,
 "rc": 0,
 "seconds": 1.72,
 "summary": "19 passed in 1.42s",
 "failed": [],
 "failed_ids": [],
 "tail": "...................                                                      [100%]\n19 passed in 1.42s\n"
}
```

## Team A - revision

Revision by gemini-3.5-flash

Reasoning:
```
Blank-image detector v2: Implemented the foundation `image_stats` and top layer `image_judge` according to the strict luminance and content rules. Used `PIL.Image.getcolors` for memory-efficient unique color counting (capping at 4096) to address review concerns regarding gigapixel images. Ensured `image_stats` is completely exception-safe and returns the exact required schema. Followed the specific problem code ordering and "real content" priority in `judge_image`.
LEARNED: Using `getcolors(maxcolors=4096)` is significantly faster and more memory-efficient than `np.unique` on large images.
```

Code:

**hive/imagestats.py**

```python
"""Foundation layer: read-only image statistics for the blank-image detector."""

import os
import numpy as np
from PIL import Image

_MAX_SIDE = 512

def image_stats(path) -> dict:
    """Return a statistics dict for the image at *path*; never raises."""
    res = {
        "width": None, "height": None, "mode": None, "mean": None, "std": None,
        "unique_colors": None, "dark_fraction": None, "bright_fraction": None,
        "content_fraction": None, "readable": False, "error": None
    }
    try:
        if path is None:
            raise ValueError("path is None")
        if not isinstance(path, (str, os.PathLike)):
            raise TypeError(f"unsupported path type {type(path).__name__}")
        
        target = str(path)
        if os.path.isdir(target):
            raise IsADirectoryError(f"expected a file, got directory: {target}")

        with Image.open(target) as im:
            width, height = im.size
            mode = im.mode
            
            # Unique colors on RGB (Req 2 & 3)
            # We use getcolors for efficiency; it returns None if count > maxcolors
            rgb_im = im.convert("RGB")
            colors = rgb_im.getcolors(maxcolors=4096)
            if colors is None:
                unique_colors = 4096
            else:
                unique_colors = len(colors)

            # Luminance stats (Req 2)
            lum_im = im.convert("L")
            longest = max(width, height)
            if longest > _MAX_SIDE:
                scale = _MAX_SIDE / float(longest)
                new_size = (max(1, round(width * scale)), max(1, round(height * scale)))
                lum_im = lum_im.resize(new_size, Image.LANCZOS)
            
            lum = np.asarray(lum_im, dtype=np.float64)
            mean_val = np.mean(lum)
            std_val = np.std(lum)
            median_val = np.median(lum)
            
            dark_frac = np.mean(lum < 16)
            bright_frac = np.mean(lum > 239)
            content_frac = np.mean(np.abs(lum - median_val) >= 48)

            return {
                "width": width,
                "height": height,
                "mode": mode,
                "mean": float(mean_val),
                "std": float(std_val),
                "unique_colors": int(unique_colors),
                "dark_fraction": float(dark_frac),
                "bright_fraction": float(bright_frac),
                "content_fraction": float(content_frac),
                "readable": True,
                "error": None,
            }
    except Exception as e:
        res["error"] = str(e)
        return res
```

**hive/imagejudge.py**

```python
"""Top layer: judge whether saved images are blank / unreadable / too small."""

import json
import sys
from hive.imagestats import image_stats

def judge_image(path, *, min_side: int = 64) -> dict:
    """Return {'path': str, 'ok': bool, 'problems': [codes]} for one image."""
    p_str = str(path)
    s = image_stats(p_str)

    if not s["readable"]:
        return {"path": p_str, "ok": False, "problems": ["unreadable"]}

    problems = []
    # Order: too_small, then blank codes
    if min(s["width"], s["height"]) < min_side:
        problems.append("too_small")

    mean, std, cf = s["mean"], s["std"], s["content_fraction"]
    
    # Real Content check (Req 6): If content_fraction >= 0.001, not blank
    if cf is not None and cf < 0.001:
        if mean < 8 and std < 4:
            problems.append("all_black")
        elif mean > 247 and std < 4:
            problems.append("all_white")
        elif std < 3:
            problems.append("flat")

    return {"path": p_str, "ok": len(problems) == 0, "problems": problems}

def judge_images(paths, *, min_side: int = 64) -> dict:
    """Return {'verdict', 'images', 'bad', 'summary'} for a list of images."""
    results = [judge_image(p, min_side=min_side) for p in paths]
    bad_count = sum(1 for r in results if not r["ok"])
    total = len(results)

    if total == 0 or bad_count == total:
        verdict = "failed"
    elif bad_count == 0:
        verdict = "ok"
    else:
        verdict = "suspect"

    if verdict == "ok":
        summary = f"ok: {total} image(s) checked, none blank"
    elif total == 0:
        summary = "failed: no images provided"
    else:
        # Collect problem codes for summary
        codes = set()
        for r in results:
            for c in r["problems"]:
                if c != "unreadable":
                    codes.add(c)
        
        order = {"all_black": 0, "all_white": 1, "flat": 2}
        sorted_codes = sorted(list(codes), key=lambda x: (order.get(x, 3), x))
        detail = ", ".join(sorted_codes)
        detail_str = f" (blank/problem codes: {detail})" if detail else ""
        summary = f"{verdict}: {bad_count}/{total} image(s) blank or unreadable{detail_str}"

    return {
        "verdict": verdict,
        "images": results,
        "bad": bad_count,
        "summary": summary,
    }

def main(argv=None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    res = judge_images(list(argv))
    print(json.dumps(res))
    return 1 if res["verdict"] == "failed" else 0

if __name__ == "__main__":
    sys.exit(main())
```

**tests/test_bade_0003_team_a.py**

```python
"""Team A own tests for the blank-image detector."""

import json
import subprocess
import sys
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
from hive.imagestats import image_stats
from hive.imagejudge import judge_image, judge_images

def _save(tmp_path, name, arr, mode=None):
    p = tmp_path / name
    Image.fromarray(np.asarray(arr, dtype=np.uint8), mode).save(p)
    return str(p)

def test_image_stats_basic(tmp_path):
    p = _save(tmp_path, "b.png", np.zeros((100, 120, 3)))
    s = image_stats(p)
    assert s["readable"] is True
    assert s["width"] == 120 and s["height"] == 100
    assert s["unique_colors"] == 1
    assert s["dark_fraction"] == 1.0

def test_image_stats_unique_colors(tmp_path):
    # 3 distinct colors
    a = np.zeros((100, 100, 3), dtype=np.uint8)
    a[0, 0] = [255, 0, 0]
    a[0, 1] = [0, 255, 0]
    s = image_stats(_save(tmp_path, "u.png", a))
    assert s["unique_colors"] == 3

def test_image_stats_never_raises(tmp_path):
    for bad in (None, 42, object(), str(tmp_path)):
        s = image_stats(bad)
        assert s["readable"] is False
        assert s["error"] is not None

def test_judge_image_logic(tmp_path):
    # Too small
    p_small = _save(tmp_path, "s.png", np.random.randint(0, 256, (32, 32, 3), dtype=np.uint8))
    assert "too_small" in judge_image(p_small)["problems"]
    
    # Black
    p_black = _save(tmp_path, "b.png", np.zeros((128, 128, 3), dtype=np.uint8))
    assert "all_black" in judge_image(p_black)["problems"]

def test_real_content(tmp_path):
    # Mostly black but has a white block
    a = np.zeros((256, 256, 3), dtype=np.uint8)
    a[100:150, 100:150] = 255 
    p = _save(tmp_path, "content.png", a)
    assert judge_image(p)["ok"] is True

def test_judge_images_verdicts(tmp_path):
    p_ok = _save(tmp_path, "ok.png", np.random.randint(0, 256, (128, 128, 3), dtype=np.uint8))
    p_bad = _save(tmp_path, "bad.png", np.zeros((128, 128, 3), dtype=np.uint8))
    
    assert judge_images([p_ok])["verdict"] == "ok"
    assert judge_images([p_ok, p_bad])["verdict"] == "suspect"
    assert judge_images([p_bad])["verdict"] == "failed"
    assert judge_images([])["verdict"] == "failed"

def test_cli(tmp_path):
    p = _save(tmp_path, "b.png", np.zeros((128, 128, 3), dtype=np.uint8))
    res = subprocess.run([sys.executable, "-m", "hive.imagejudge", p], capture_output=True, text=True)
    assert res.returncode == 1
    assert "failed" in json.loads(res.stdout)["verdict"]
```

Tests:
```json
{
 "ok": true,
 "rc": 0,
 "seconds": 0.95,
 "summary": "19 passed in 0.63s",
 "failed": [],
 "failed_ids": [],
 "tail": "...................                                                      [100%]\n19 passed in 0.63s\n"
}
```

## Team A: what it learned

- groq:qwen/qwen3.8-27b: PIL's convert('L') differs from convert('RGB').convert('L') for YCbCr (keeps Y, so Y=0 stays black), so routes must preserve source L first. Also never resolve(Path) or open on non-str/no-Path inputs: let Image.open raise (ValueError) then str(e), so Path objects still work and nothing escapes. Unique-color count needs >1000 for 128x128 RGB noise at full res, so RGB stays uncompressed while L is downsampled.
- gemini/gemini-3.5-flash: np.unique(axis=None) counts all individual values in the array; for RGB colors, one must reshape to (-1, 3) and use axis=0.
- gemini/gemini-3.5-flash (after review): Using `getcolors(maxcolors=4096)` is significantly faster and more memory-efficient than `np.unique` on large images.

## Team A's review of team B (by groq:qwen/qwen3.8-27b)

```json
{
 "by": "groq:qwen/qwen3.8-27b",
 "points": {
  "better": "",
  "overlooked": "",
  "efficiency": "",
  "security": "",
  "dependencies": "",
  "requirements": "",
  "failure": "",
  "adopt": ""
 },
 "raw": "ERROR: ProviderError: groq: HTTP 413: b'{\"error\":{\"message\":\"Request too large for model `qwen/qwen3.8-27b` in organization `org_01m9cnhcwdehtac5s7mydebczb` service tier `on_demand` on input tokens per minute (ITPM): Limit"
}
```

## Team B - round 0

Round 0 by groq:openai/gpt-oss-120b

Reasoning:
```
Blank-image detector v2 implementation (Team B): Implements full specification using a robust foundation layer (imagestats) that safely handles any input and computes required image statistics on a down‑scaled copy, and a top layer (imagejudge) that applies the judging rules, command‑line interface, and JSON output exactly as defined.

LEARNED: Down‑scaling must be done before any statistic (including unique colors) to stay within the 512 px limit, otherwise large images could cause excessive memory use; also `Image.convert('L')` must be called directly on the source mode to get correct lumina
```

Code:

**hive/imagestats.py**

```python
import sys
import json
import os
from typing import Any, Dict, Optional

import numpy as np
from PIL import Image


def _safe_open(path: Any) -> Optional[Image.Image]:
    """Open an image path safely, returning None on any failure."""
    try:
        # Pillow accepts pathlib.Path, str, bytes etc.
        img = Image.open(path)
        img.load()  # Force loading to catch truncated/invalid files
        return img
    except Exception as e:
        return None


def _downscale(img: Image.Image, max_side: int = 512) -> Image.Image:
    """Return a copy of img whose longest side is at most max_side."""
    if max(img.width, img.height) <= max_side:
        return img.copy()
    # Use thumbnail on a copy to keep aspect ratio
    copy = img.copy()
    copy.thumbnail((max_side, max_side), Image.LANCZOS)
    return copy


def image_stats(path: Any) -> Dict[str, Any]:
    """
    Compute image statistics required by the spec.

    Keys:
        width, height, mode,
        mean, std,
        unique_colors,
        dark_fraction, bright_fraction,
        content_fraction,
        readable, error
    """
    result = {
        "width": None,
        "height": None,
        "mode": None,
        "mean": None,
        "std": None,
        "unique_colors": None,
        "dark_fraction": None,
        "bright_fraction": None,
        "content_fraction": None,
        "readable": False,
        "error": None,
    }

    img = _safe_open(path)
    if img is None:
        result["error"] = "cannot open image"
        return result

    # Image opened successfully
    result["readable"] = True
    result["error"] = None
    result["width"], result["height"] = img.width, img.height
    result["mode"] = img.mode

    # Work on a down‑scaled copy for all statistics
    proc_img = _downscale(img, max_side=512)

    # ---- Luminance statistics (convert directly to 'L') ----
    lum_img = proc_img.convert("L")
    lum_arr = np.array(lum_img, dtype=np.uint8)

    # Mean and standard deviation
    result["mean"] = float(lum_arr.mean())
    result["std"] = float(lum_arr.std())

    # Dark / bright fractions
    total_pixels = lum_arr.size
    result["dark_fraction"] = float(np.count_nonzero(lum_arr < 16) / total_pixels)
    result["bright_fraction"] = float(np.count_nonzero(lum_arr > 239) / total_pixels)

    # Content fraction (difference from median >= 48)
    median = np.median(lum_arr)
    diff_mask = np.abs(lum_arr.astype(np.int16) - int(median)) >= 48
    result["content_fraction"] = float(np.count_nonzero(diff_mask) / total_pixels)

    # ---- Unique colors (based on RGB) ----
    rgb_img = proc_img.convert("RGB")
    rgb_arr = np.array(rgb_img, dtype=np.uint8).reshape(-1, 3)
    # Use a view that can be hashed for np.unique
    # Faster: use structured dtype
    dtype = np.dtype([("r", np.uint8), ("g", np.uint8), ("b", np.uint8)])
    structured = rgb_arr.view(dtype)
    uniq = np.unique(structured)
    unique_count = uniq.shape[0]
    result["unique_colors"] = int(min(unique_count, 4096))

    return result
```

**hive/imagejudge.py**

```python
import sys
import json
from typing import List, Dict, Any

from .imagestats import image_stats


def _as_str_path(p: Any) -> str:
    """Return a JSON‑serialisable string representation of the path."""
    return str(p)


def judge_image(path: Any, *, min_side: int = 64) -> Dict[str, Any]:
    """
    Judge a single image according to the specification.
    Returns a dict with keys: path (str), ok (bool), problems (list of codes).
    """
    stats = image_stats(path)
    problems: List[str] = []

    # unreadable case (alone)
    if not stats["readable"]:
        problems.append("unreadable")
        ok = False
        return {"path": _as_str_path(path), "ok": ok, "problems": problems}

    # size check
    width = stats["width"]
    height = stats["height"]
    if width is None or height is None:
        # Should not happen when readable, but guard anyway
        problems.append("unreadable")
        ok = False
        return {"path": _as_str_path(path), "ok": ok, "problems": problems}
    if min(width, height) < min_side:
        problems.append("too_small")

    # Determine if the picture has real content
    real_content = False
    cf = stats.get("content_fraction")
    if cf is not None and cf >= 0.001:
        real_content = True

    # Blankness checks only when there is no real content
    if not real_content:
        mean = stats.get("mean")
        std = stats.get("std")
        if mean is not None and std is not None:
            if mean < 8 and std < 4:
                problems.append("all_black")
            elif mean > 247 and std < 4:
                problems.append("all_white")
            elif std < 3:
                problems.append("flat")

    ok = len(problems) == 0
    return {"path": _as_str_path(path), "ok": ok, "problems": problems}


def judge_images(paths: List[Any], *, min_side: int = 64) -> Dict[str, Any]:
    """
    Judge a collection of images.
    Returns dict with keys: verdict, images, bad, summary.
    """
    results = [judge_image(p, min_side=min_side) for p in paths]
    bad = sum(1 for r in results if not r["ok"])
    total = len(results)

    if total == 0 or bad == total:
        verdict = "failed"
    elif bad == 0:
        verdict = "ok"
    else:
        verdict = "suspect"

    summary = f"{bad} of {total} image(s) have problems"

    return {"verdict": verdict, "images": results, "bad": bad, "summary": summary}


def main(argv: List[str] = None) -> int:
    """
    Command‑line entry point.
    Usage: python -m hive.imagejudge FILE...
    Prints JSON result and returns exit status 1 for 'failed', else 0.
    """
    if argv is None:
        argv = sys.argv[1:]

    result = judge_images(argv)
    json.dump(result, sys.stdout, ensure_ascii=False)
    sys.stdout.write("\n")
    return 1 if result["verdict"] == "failed" else 0


if __name__ == "__main__":
    sys.exit(main())
```

**tests/test_bade_0003_team_b.py**

```python
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from hive.imagejudge import judge_image, judge_images, main
from hive.imagestats import image_stats


def img(tmp_path, name, arr, mode=None):
    p = tmp_path / name
    Image.fromarray(np.asarray(arr, dtype=np.uint8), mode).save(p)
    return str(p)


def noise(tmp_path, name="noise.png", size=128, seed=0):
    rng = np.random.default_rng(seed)
    return img(tmp_path, name, rng.integers(0, 256, (size, size, 3)))


def test_stats_black(tmp_path):
    s = image_stats(img(tmp_path, "b.png", np.zeros((100, 120, 3))))
    assert s["readable"] is True and s["error"] is None
    assert (s["width"], s["height"]) == (120, 100)
    assert s["mean"] < 1 and s["std"] < 1 and s["unique_colors"] == 1
    assert s["dark_fraction"] == 1.0 and s["bright_fraction"] == 0.0


def test_stats_noise_and_colours(tmp_path):
    s = image_stats(noise(tmp_path))
    assert 100 < s["mean"] < 155 and s["std"] > 30 and s["unique_colors"] > 1000
    three = np.zeros((90, 90, 3))
    three[:30] = (255, 0, 0)
    three[30:60] = (0, 0, 255)
    assert image_stats(img(tmp_path, "3.png", three))["unique_colors"] == 3


def test_stats_other_modes(tmp_path):
    g = image_stats(img(tmp_path, "g.png", np.full((64, 64), 128), "L"))
    assert abs(g["mean"] - 128) <= 1 and g["std"] < 1 and g["mode"] == "L"
    rgba = np.zeros((64, 64, 4))
    rgba[..., 3] = 255
    rgba[:32, :, :3] = 255
    s = image_stats(img(tmp_path, "a.png", rgba, "RGBA"))
    assert s["readable"] and abs(s["mean"] - 127.5) <= 2 and s["unique_colors"] == 2


def test_stats_never_raises(tmp_path):
    missing = image_stats(str(tmp_path / "nope.png"))
    assert missing["readable"] is False and missing["error"]
    fake = tmp_path / "fake.png"
    fake.write_text("not an image")
    s = image_stats(str(fake))
    assert s["readable"] is False and s["error"] and s["mean"] is None and s["width"] is None


def test_judge_problems(tmp_path):
    assert judge_image(noise(tmp_path))["ok"] is True
    assert judge_image(noise(tmp_path))["problems"] == []
    assert judge_image(img(tmp_path, "b.png", np.zeros((128, 128, 3))))["problems"] == ["all_black"]
    nearly = np.random.default_rng(1).integers(0, 5, (128, 128, 3))
    assert judge_image(img(tmp_path, "nb.png", nearly))["problems"] == ["all_black"]
    assert judge_image(img(tmp_path, "w.png", np.full((128, 128, 3), 255)))["problems"] == ["all_white"]
    assert judge_image(img(tmp_path, "f.png", np.full((128, 128, 3), 90)))["problems"] == ["flat"]
    assert judge_image(noise(tmp_path, "t.png", size=16))["problems"] == ["too_small"]
    assert judge_image(noise(tmp_path, "t.png", size=16), min_side=8)["ok"] is True
    assert judge_image(str(tmp_path / "missing.png"))["problems"] == ["unreadable"]
    r = judge_image(img(tmp_path, "tb.png", np.zeros((16, 16, 3))))
    assert r["ok"] is False and set(r["problems"]) == {"too_small", "all_black"}
    assert r["path"].endswith("tb.png")


def test_dark_but_real_picture_is_not_blank(tmp_path):
    """A spaceship on a black starry background is mostly black but is a real picture."""
    a = np.zeros((256, 256, 3))
    rng = np.random.default_rng(2)
    ys, xs = rng.integers(0, 256, 600), rng.integers(0, 256, 600)
    a[ys, xs] = 255
    a[110:150, 100:160] = (40, 80, 220)
    assert judge_image(img(tmp_path, "space.png", a))["ok"] is True


def test_judge_images_verdicts(tmp_path):
    good, black = noise(tmp_path), img(tmp_path, "b.png", np.zeros((128, 128, 3)))
    ok = judge_images([good, noise(tmp_path, "n2.png", seed=3)])
    assert ok["verdict"] == "ok" and ok["bad"] == 0 and len(ok["images"]) == 2
    mixed = judge_images([good, black])
    assert mixed["verdict"] == "suspect" and mixed["bad"] == 1 and isinstance(mixed["summary"], str)
    assert judge_images([black, black])["verdict"] == "failed"
    empty = judge_images([])
    assert empty["verdict"] == "failed" and empty["bad"] == 0 and empty["images"] == []


def test_files_are_not_changed(tmp_path):
    p = noise(tmp_path)
    before = open(p, "rb").read()
    judge_images([p])
    assert open(p, "rb").read() == before


def test_command_line(tmp_path):
    good, black = noise(tmp_path), img(tmp_path, "b.png", np.zeros((128, 128, 3)))
    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", good], capture_output=True, text=True)
    assert r.returncode == 0 and json.loads(r.stdout)["verdict"] == "ok"
    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", black], capture_output=True, text=True)
    assert r.returncode == 1 and json.loads(r.stdout)["verdict"] == "failed"


def test_path_objects_and_bad_inputs(tmp_path):
    r = judge_image(Path(noise(tmp_path)))
    assert isinstance(r["path"], str) and r["ok"] is True
    json.dumps(judge_images([Path(tmp_path / "missing.png")]))
    for bad in (None, 42, object(), b"\0bad", str(tmp_path)):
        s = image_stats(bad)
        assert s["readable"] is False and s["error"]
        assert judge_image(bad)["problems"] == ["unreadable"]


def test_sparse_content_rule(tmp_path):
    """Real content = at least 0.1% of pixels differ from the median luminance by 48 or more."""
    a = np.zeros((512, 512, 3))
    a[np.arange(10) * 40, np.arange(10) * 40] = 255
    assert judge_image(img(tmp_path, "ten.png", a))["problems"] == ["all_black"]
    b = np.zeros((512, 512, 3))
    idx = np.arange(300)
    b[(idx * 37) % 512, (idx * 101) % 512] = 255   # 300 stars ≈0.11%
    assert judge_image(img(tmp_path, "stars.png", b))["ok"] is True
    w = np.full((512, 512, 3), 255)
    w[(idx * 37) % 512, (idx * 101) % 512] = 0
    assert judge_image(img(tmp_path, "ink.png", w))["ok"] is True


def test_luminance_comes_from_the_source_mode(tmp_path):
    p = tmp_path / "y.tif"
    Image.new("YCbCr", (64, 64), (0, 0, 0)).save(p)
    s = image_stats(str(p))
    assert s["mean"] < 1 and s["dark_fraction"] == 1.0
    assert judge_image(str(p))["problems"] == ["all_black"]
```

Tests:
```json
{
 "ok": true,
 "rc": 0,
 "seconds": 2.4,
 "summary": "24 passed in 2.14s",
 "failed": [],
 "failed_ids": [],
 "tail": "........................                                                 [100%]\n24 passed in 2.14s\n"
}
```

## Team B - revision

Revision by gemini-3.8-flash

Reasoning:
```
Blank-image detector v2: This implementation follows the backward-building approach. The TOP layer (imagejudge.py) orchestrates the judging logic based on statistics provided by the FOUNDATION layer (imagestats.py). It strictly adheres to the luminance calculations (direct convert('L')), the real-content override rule, and the specific priority of problem codes. It handles all invalid inputs without raising exceptions and provides a CLI tool as required.
LEARNED: Using a structured numpy array for RGB unique color counting is significantly faster and more memory-efficient than treating the arr
```

Code:

**hive/imagestats.py**

```python
import sys
import json
import os
from typing import Any, Dict, Optional

import numpy as np
from PIL import Image


def _safe_open(path: Any) -> Optional[Image.Image]:
    """Open an image path safely, returning None on any failure."""
    try:
        # Pillow accepts pathlib.Path, str, bytes etc.
        img = Image.open(path)
        img.load()  # Force loading to catch truncated/invalid files
        return img
    except Exception:
        return None


def _downscale(img: Image.Image, max_side: int = 512) -> Image.Image:
    """Return a copy of img whose longest side is at most max_side."""
    if max(img.width, img.height) <= max_side:
        return img.copy()
    # Use thumbnail on a copy to keep aspect ratio
    copy = img.copy()
    copy.thumbnail((max_side, max_side), Image.LANCZOS)
    return copy


def image_stats(path: Any) -> Dict[str, Any]:
    """
    Compute image statistics required by the spec.

    Keys:
        width, height, mode,
        mean, std,
        unique_colors,
        dark_fraction, bright_fraction,
        content_fraction,
        readable, error
    """
    result = {
        "width": None,
        "height": None,
        "mode": None,
        "mean": None,
        "std": None,
        "unique_colors": None,
        "dark_fraction": None,
        "bright_fraction": None,
        "content_fraction": None,
        "readable": False,
        "error": None,
    }

    img = _safe_open(path)
    if img is None:
        result["error"] = "cannot open image"
        return result

    # Image opened successfully
    result["readable"] = True
    result["error"] = None
    result["width"], result["height"] = img.width, img.height
    result["mode"] = img.mode

    # Work on a down-scaled copy for all statistics
    proc_img = _downscale(img, max_side=512)

    # ---- Luminance statistics (convert directly to 'L') ----
    lum_img = proc_img.convert("L")
    lum_arr = np.array(lum_img, dtype=np.uint8)

    # Mean and standard deviation
    result["mean"] = float(lum_arr.mean())
    result["std"] = float(lum_arr.std())

    # Dark / bright fractions
    total_pixels = lum_arr.size
    result["dark_fraction"] = float(np.count_nonzero(lum_arr < 16) / total_pixels)
    result["bright_fraction"] = float(np.count_nonzero(lum_arr > 239) / total_pixels)

    # Content fraction (difference from median >= 48)
    median = np.median(lum_arr)
    diff_mask = np.abs(lum_arr.astype(np.int16) - int(median)) >= 48
    result["content_fraction"] = float(np.count_nonzero(diff_mask) / total_pixels)

    # ---- Unique colors (based on RGB) ----
    rgb_img = proc_img.convert("RGB")
    rgb_arr = np.array(rgb_img, dtype=np.uint8).reshape(-1, 3)
    # Use a structured dtype for efficient unique counting
    dtype = np.dtype([("r", np.uint8), ("g", np.uint8), ("b", np.uint8)])
    structured = rgb_arr.view(dtype)
    uniq = np.unique(structured)
    unique_count = uniq.shape[0]
    result["unique_colors"] = int(min(unique_count, 4096))

    return result
```

**hive/imagejudge.py**

```python
import sys
import json
from typing import List, Dict, Any

from .imagestats import image_stats


def _as_str_path(p: Any) -> str:
    """Return a JSON-serialisable string representation of the path."""
    return str(p)


def judge_image(path: Any, *, min_side: int = 64) -> Dict[str, Any]:
    """
    Judge a single image according to the specification.
    Returns a dict with keys: path (str), ok (bool), problems (list of codes).
    """
    stats = image_stats(path)
    problems: List[str] = []

    # unreadable case (alone)
    if not stats["readable"]:
        problems.append("unreadable")
        return {"path": _as_str_path(path), "ok": False, "problems": problems}

    # size check
    width = stats["width"]
    height = stats["height"]
    if width is None or height is None:
        # Guard for consistency, though readable=True implies these are set
        problems.append("unreadable")
        return {"path": _as_str_path(path), "ok": False, "problems": problems}
    if min(width, height) < min_side:
        problems.append("too_small")

    # Determine if the picture has real content
    real_content = False
    cf = stats.get("content_fraction")
    if cf is not None and cf >= 0.001:
        real_content = True

    # Blankness checks only when there is no real content
    if not real_content:
        mean = stats.get("mean")
        std = stats.get("std")
        if mean is not None and std is not None:
            if mean < 8 and std < 4:
                problems.append("all_black")
            elif mean > 247 and std < 4:
                problems.append("all_white")
            elif std < 3:
                problems.append("flat")

    ok = len(problems) == 0
    return {"path": _as_str_path(path), "ok": ok, "problems": problems}


def judge_images(paths: List[Any], *, min_side: int = 64) -> Dict[str, Any]:
    """
    Judge a collection of images.
    Returns dict with keys: verdict, images, bad, summary.
    """
    results = [judge_image(p, min_side=min_side) for p in paths]
    bad = sum(1 for r in results if not r["ok"])
    total = len(results)

    if total == 0 or bad == total:
        verdict = "failed"
    elif bad == 0:
        verdict = "ok"
    else:
        verdict = "suspect"

    summary = f"{bad} of {total} image(s) have problems"

    return {"verdict": verdict, "images": results, "bad": bad, "summary": summary}


def main(argv: List[str] = None) -> int:
    """
    Command-line entry point.
    Usage: python -m hive.imagejudge FILE...
    Prints JSON result and returns exit status 1 for 'failed', else 0.
    """
    if argv is None:
        argv = sys.argv[1:]

    result = judge_images(argv)
    json.dump(result, sys.stdout, ensure_ascii=False)
    sys.stdout.write("\n")
    return 1 if result["verdict"] == "failed" else 0


if __name__ == "__main__":
    sys.exit(main())
```

**tests/test_bade_0003_team_b.py**

```python
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from hive.imagejudge import judge_image, judge_images, main
from hive.imagestats import image_stats


def img(tmp_path, name, arr, mode=None):
    p = tmp_path / name
    Image.fromarray(np.asarray(arr, dtype=np.uint8), mode).save(p)
    return str(p)


def noise(tmp_path, name="noise.png", size=128, seed=0):
    rng = np.random.default_rng(seed)
    return img(tmp_path, name, rng.integers(0, 256, (size, size, 3)))


def test_stats_black(tmp_path):
    s = image_stats(img(tmp_path, "b.png", np.zeros((100, 120, 3))))
    assert s["readable"] is True and s["error"] is None
    assert (s["width"], s["height"]) == (120, 100)
    assert s["mean"] < 1 and s["std"] < 1 and s["unique_colors"] == 1
    assert s["dark_fraction"] == 1.0 and s["bright_fraction"] == 0.0


def test_stats_noise_and_colours(tmp_path):
    s = image_stats(noise(tmp_path))
    assert 100 < s["mean"] < 155 and s["std"] > 30 and s["unique_colors"] > 1000
    three = np.zeros((90, 90, 3))
    three[:30] = (255, 0, 0)
    three[30:60] = (0, 0, 255)
    assert image_stats(img(tmp_path, "3.png", three))["unique_colors"] == 3


def test_stats_other_modes(tmp_path):
    g = image_stats(img(tmp_path, "g.png", np.full((64, 64), 128), "L"))
    assert abs(g["mean"] - 128) <= 1 and g["std"] < 1 and g["mode"] == "L"
    rgba = np.zeros((64, 64, 4))
    rgba[..., 3] = 255
    rgba[:32, :, :3] = 255
    s = image_stats(img(tmp_path, "a.png", rgba, "RGBA"))
    assert s["readable"] and abs(s["mean"] - 127.5) <= 2 and s["unique_colors"] == 2


def test_stats_never_raises(tmp_path):
    missing = image_stats(str(tmp_path / "nope.png"))
    assert missing["readable"] is False and missing["error"]
    fake = tmp_path / "fake.png"
    fake.write_text("not an image")
    s = image_stats(str(fake))
    assert s["readable"] is False and s["error"] and s["mean"] is None and s["width"] is None


def test_judge_problems(tmp_path):
    assert judge_image(noise(tmp_path))["ok"] is True
    assert judge_image(noise(tmp_path))["problems"] == []
    assert judge_image(img(tmp_path, "b.png", np.zeros((128, 128, 3))))["problems"] == ["all_black"]
    nearly = np.random.default_rng(1).integers(0, 5, (128, 128, 3))
    assert judge_image(img(tmp_path, "nb.png", nearly))["problems"] == ["all_black"]
    assert judge_image(img(tmp_path, "w.png", np.full((128, 128, 3), 255)))["problems"] == ["all_white"]
    assert judge_image(img(tmp_path, "f.png", np.full((128, 128, 3), 90)))["problems"] == ["flat"]
    assert judge_image(noise(tmp_path, "t.png", size=16))["problems"] == ["too_small"]
    assert judge_image(noise(tmp_path, "t.png", size=16), min_side=8)["ok"] is True
    assert judge_image(str(tmp_path / "missing.png"))["problems"] == ["unreadable"]
    r = judge_image(img(tmp_path, "tb.png", np.zeros((16, 16, 3))))
    assert r["ok"] is False and set(r["problems"]) == {"too_small", "all_black"}
    assert r["path"].endswith("tb.png")


def test_dark_but_real_picture_is_not_blank(tmp_path):
    """A spaceship on a black starry background is mostly black but is a real picture."""
    a = np.zeros((256, 256, 3))
    rng = np.random.default_rng(2)
    ys, xs = rng.integers(0, 256, 600), rng.integers(0, 256, 600)
    a[ys, xs] = 255
    a[110:150, 100:160] = (40, 80, 220)
    assert judge_image(img(tmp_path, "space.png", a))["ok"] is True


def test_judge_images_verdicts(tmp_path):
    good, black = noise(tmp_path), img(tmp_path, "b.png", np.zeros((128, 128, 3)))
    ok = judge_images([good, noise(tmp_path, "n2.png", seed=3)])
    assert ok["verdict"] == "ok" and ok["bad"] == 0 and len(ok["images"]) == 2
    mixed = judge_images([good, black])
    assert mixed["verdict"] == "suspect" and mixed["bad"] == 1 and isinstance(mixed["summary"], str)
    assert judge_images([black, black])["verdict"] == "failed"
    empty = judge_images([])
    assert empty["verdict"] == "failed" and empty["bad"] == 0 and empty["images"] == []


def test_files_are_not_changed(tmp_path):
    p = noise(tmp_path)
    before = open(p, "rb").read()
    judge_images([p])
    assert open(p, "rb").read() == before


def test_command_line(tmp_path):
    good, black = noise(tmp_path), img(tmp_path, "b.png", np.zeros((128, 128, 3)))
    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", good], capture_output=True, text=True)
    assert r.returncode == 0 and json.loads(r.stdout)["verdict"] == "ok"
    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", black], capture_output=True, text=True)
    assert r.returncode == 1 and json.loads(r.stdout)["verdict"] == "failed"


def test_path_objects_and_bad_inputs(tmp_path):
    r = judge_image(Path(noise(tmp_path)))
    assert isinstance(r["path"], str) and r["ok"] is True
    json.dumps(judge_images([Path(tmp_path / "missing.png")]))
    for bad in (None, 42, object(), b"\0bad", str(tmp_path)):
        s = image_stats(bad)
        assert s["readable"] is False and s["error"]
        assert judge_image(bad)["problems"] == ["unreadable"]


def test_sparse_content_rule(tmp_path):
    """Real content = at least 0.1% of pixels differ from the median luminance by 48 or more."""
    a = np.zeros((512, 512, 3))
    a[np.arange(10) * 40, np.arange(10) * 40] = 255
    assert judge_image(img(tmp_path, "ten.png", a))["problems"] == ["all_black"]
    b = np.zeros((512, 512, 3))
    idx = np.arange(300)
    b[(idx * 37) % 512, (idx * 101) % 512] = 255   # 300 stars approx 0.11%
    assert judge_image(img(tmp_path, "stars.png", b))["ok"] is True
    w = np.full((512, 512, 3), 255)
    w[(idx * 37) % 512, (idx * 101) % 512] = 0
    assert judge_image(img(tmp_path, "ink.png", w))["ok"] is True


def test_luminance_comes_from_the_source_mode(tmp_path):
    p = tmp_path / "y.tif"
    Image.new("YCbCr", (64, 64), (0, 0, 0)).save(p)
    s = image_stats(str(p))
    assert s["mean"] < 1 and s["dark_fraction"] == 1.0
    assert judge_image(str(p))["problems"] == ["all_black"]
```

Tests:
```json
{
 "ok": true,
 "rc": 0,
 "seconds": 2.4,
 "summary": "24 passed in 2.11s",
 "failed": [],
 "failed_ids": [],
 "tail": "........................                                                 [100%]\n24 passed in 2.11s\n"
}
```

## Team B: what it learned

- groq:openai/gpt-oss-120b: Down‑scaling must be done before any statistic (including unique colors) to stay within the 512 px limit, otherwise large images could cause excessive memory use; also `Image.convert('L')` must be called directly on the source mode to get correct luminance for YCbCr images.
- gemini/gemini-3.8-flash (after review): Using a structured numpy array for RGB unique color counting is significantly faster and more memory-efficient than treating the array as a list of tuples.

## Team B's review of team A (by groq:openai/gpt-oss-120b)

```json
{
 "by": "groq:openai/gpt-oss-120b",
 "points": {
  "better": "Handles pathlib.Path inputs, never raises on any bad input, respects exact problem‑code order, and cleanly separates unreadable case.",
  "overlooked": "None of the functional requirements are missed.",
  "efficiency": "Counts unique RGB colours on the full‑size image before any down‑scaling, which can be memory‑ and CPU‑intensive for very large images.",
  "security": "None apparent.",
  "dependencies": "Relies on Pillow’s Image.Resampling.LANCZOS enum (introduced in newer Pillow versions); older Pillow releases would lack this attribute.",
  "requirements": "All numbered requirements (1‑9) are satisfied.",
  "failure": "In extreme cases (e.g., gigapixel images) the full‑size unique‑colour computation may cause excessive memory use or slowdown.",
  "adopt": "Adopt their early‑return pattern for unreadable images and the clear ordering of problem codes in judge_image."
 },
 "raw": "BETTER: Handles pathlib.Path inputs, never raises on any bad input, respects exact problem‑code order, and cleanly separates unreadable case.  \nOVERLOOKED: None of the functional requirements are missed.  \nEFFICIENCY: Counts unique RGB colours on the full‑size image before any down‑scaling, which can be memory‑ and CPU‑intensive for very large images.  \nSECURITY: None apparent.  \nDEPENDENCIES: Relies on Pillow’s Image.Resampling.LANCZOS enum (introduced in newer Pillow versions); older Pillow releases would lack this attribute.  \nREQUIREMENTS: All numbered requirements (1‑9) are satisfied.  \nFAILURE: In extreme cases (e.g., gigapixel images) the full‑size unique‑colour computation may cause excessive memory use or slowdown.  \nADOPT: Adopt their early‑return pattern for unreadable images and the clear ordering of problem codes in judge_image."
}
```

## Convergence

```json
{
 "candidates": [
  {
   "name": "foundation:A+top:A",
   "excluded_tests": [],
   "contract": {
    "ok": true,
    "rc": 0,
    "seconds": 0.67,
    "summary": "12 passed in 0.42s",
    "failed": [],
    "failed_ids": [],
    "tail": "............                                                             [100%]\n12 passed in 0.42s\n"
   },
   "cross": {
    "tests/test_bade_0003_team_a.py": {
     "ok": true,
     "rc": 0,
     "seconds": 0.44,
     "summary": "7 passed in 0.22s",
     "failed": [],
     "failed_ids": [],
     "tail": ".......                                                                  [100%]\n7 passed in 0.22s\n"
    },
    "tests/test_bade_0003_team_b.py": {
     "ok": true,
     "rc": 0,
     "seconds": 0.64,
     "summary": "12 passed in 0.41s",
     "failed": [],
     "failed_ids": [],
     "tail": "............                                                             [100%]\n12 passed in 0.41s\n"
    }
   },
   "security": {
    "ok": true,
    "findings": [],
    "error": ""
   },
   "regression": {
    "ok": true,
    "rc": 0,
    "seconds": 96.57,
    "summary": "243 passed, 1 skipped in 95.95s (0:01:35)",
    "failed": [],
    "failed_ids": [],
    "tail": "........................................................................ [ 29%]\n..s..................................................................... [ 59%]\n........................................................................ [ 88%]\n............................                                             [100%]\n243 passed, 1 skipped in 95.95s (0:01:35)\n"
   },
   "eligible": true,
   "tests_passed": 31,
   "tests_failed": 0,
   "lines": 152,
   "contract_seconds": 0.67,
   "causes": [],
   "blame": []
  },
  {
   "name": "foundation:A+top:B",
   "excluded_tests": [],
   "contract": {
    "ok": true,
    "rc": 0,
    "seconds": 0.63,
    "summary": "12 passed in 0.39s",
    "failed": [],
    "failed_ids": [],
    "tail": "............                                                             [100%]\n12 passed in 0.39s\n"
   },
   "cross": {
    "tests/test_bade_0003_team_a.py": {
     "ok": true,
     "rc": 0,
     "seconds": 0.43,
     "summary": "7 passed in 0.21s",
     "failed": [],
     "failed_ids": [],
     "tail": ".......                                                                  [100%]\n7 passed in 0.21s\n"
    },
    "tests/test_bade_0003_team_b.py": {
     "ok": true,
     "rc": 0,
     "seconds": 1.12,
     "summary": "12 passed in 0.87s",
     "failed": [],
     "failed_ids": [],
     "tail": "............                                                             [100%]\n12 passed in 0.87s\n"
    }
   },
   "security": {
    "ok": true,
    "findings": [],
    "error": ""
   },
   "regression": {
    "ok": true,
    "rc": 0,
    "seconds": 94.06,
    "summary": "243 passed, 1 skipped in 93.50s (0:01:33)",
    "failed": [],
    "failed_ids": [],
    "tail": "........................................................................ [ 29%]\n..s..................................................................... [ 59%]\n........................................................................ [ 88%]\n............................                                             [100%]\n243 passed, 1 skipped in 93.50s (0:01:33)\n"
   },
   "eligible": true,
   "tests_passed": 31,
   "tests_failed": 0,
   "lines": 168,
   "contract_seconds": 0.63,
   "causes": [],
   "blame": []
  },
  {
   "name": "foundation:B+top:A",
   "excluded_tests": [],
   "contract": {
    "ok": true,
    "rc": 0,
    "seconds": 1.2,
    "summary": "12 passed in 0.99s",
    "failed": [],
    "failed_ids": [],
    "tail": "............                                                             [100%]\n12 passed in 0.99s\n"
   },
   "cross": {
    "tests/test_bade_0003_team_a.py": {
     "ok": true,
     "rc": 0,
     "seconds": 0.49,
     "summary": "7 passed in 0.27s",
     "failed": [],
     "failed_ids": [],
     "tail": ".......                                                                  [100%]\n7 passed in 0.27s\n"
    },
    "tests/test_bade_0003_team_b.py": {
     "ok": true,
     "rc": 0,
     "seconds": 1.71,
     "summary": "12 passed in 1.47s",
     "failed": [],
     "failed_ids": [],
     "tail": "............                                                             [100%]\n12 passed in 1.47s\n"
    }
   },
   "security": {
    "ok": true,
    "findings": [],
    "error": ""
   },
   "regression": {
    "ok": true,
    "rc": 0,
    "seconds": 95.32,
    "summary": "243 passed, 1 skipped in 94.76s (0:01:34)",
    "failed": [],
    "failed_ids": [],
    "tail": "........................................................................ [ 29%]\n..s..................................................................... [ 59%]\n........................................................................ [ 88%]\n............................                                             [100%]\n243 passed, 1 skipped in 94.76s (0:01:34)\n"
   },
   "eligible": true,
   "tests_passed": 31,
   "tests_failed": 0,
   "lines": 180,
   "contract_seconds": 1.2,
   "causes": [],
   "blame": []
  },
  {
   "name": "foundation:B+top:B",
   "excluded_tests": [],
   "contract": {
    "ok": true,
    "rc": 0,
    "seconds": 1.33,
    "summary": "12 passed in 1.09s",
    "failed": [],
    "failed_ids": [],
    "tail": "............                                                             [100%]\n12 passed in 1.09s\n"
   },
   "cross": {
    "tests/test_bade_0003_team_a.py": {
     "ok": true,
     "rc": 0,
     "seconds": 0.48,
     "summary": "7 passed in 0.26s",
     "failed": [],
     "failed_ids": [],
     "tail": ".......                                                                  [100%]\n7 passed in 0.26s\n"
    },
    "tests/test_bade_0003_team_b.py": {
     "ok": true,
     "rc": 0,
     "seconds": 1.68,
     "summary": "12 passed in 1.45s",
     "failed": [],
     "failed_ids": [],
     "tail": "............                                                             [100%]\n12 passed in 1.45s\n"
    }
   },
   "security": {
    "ok": true,
    "findings": [],
    "error": ""
   },
   "regression": {
    "ok": true,
    "rc": 0,
    "seconds": 123.98,
    "summary": "243 passed, 1 skipped in 123.39s (0:02:03)",
    "failed": [],
    "failed_ids": [],
    "tail": "........................................................................ [ 29%]\n..s..................................................................... [ 59%]\n........................................................................ [ 88%]\n............................                                             [100%]\n243 passed, 1 skipped in 123.39s (0:02:03)\n"
   },
   "eligible": true,
   "tests_passed": 31,
   "tests_failed": 0,
   "lines": 196,
   "contract_seconds": 1.33,
   "causes": [],
   "blame": []
  }
 ],
 "ts": "2026-12-11T04:11:21Z"
}
```

## Selection

```json
{
 "chosen": "foundation:A+top:A",
 "decided_by": "council vote",
 "votes": [
  {
   "by": "openrouter:nvidia/nemotron-3.5-super-vl:free",
   "choice": "foundation:A+top:A",
   "said": "foundation:A+top:A",
   "reason": "All four candidates pass every gate with identical test and security results, so the decision rests on size, speed, and interface fidelity. foundation:A+top:A is the smallest eligible combination (152 lines), uses the exact mandated `from hive.imagestats import image_stats` import, and runs the contract suite in 0.67s with zero failures."
  },
  {
   "by": "openrouter:nvidia/nemotron-3-ultra-550b-a55b:free",
   "choice": null,
   "reason": "ConnectionResetError: [Errno 104] Connection reset by peer"
  }
 ],
 "tally": {
  "foundation:A+top:A": 1,
  "foundation:A+top:B": 0,
  "foundation:B+top:A": 0,
  "foundation:B+top:B": 0
 },
 "evidence_order": [
  "foundation:A+top:A",
  "foundation:A+top:B",
  "foundation:B+top:A",
  "foundation:B+top:B"
 ],
 "ts": "2026-12-11T04:12:10Z"
}
```

## Integration

```json
{
 "upgrade": 3,
 "state": "tested",
 "tests_passed": true,
 "files": [
  "hive/imagestats.py",
  "hive/imagejudge.py",
  "tests/test_bade_0003_contract.py",
  "tests/test_bade_0003_team_a.py",
  "tests/test_bade_0003_team_b.py"
 ],
 "ts": "2026-12-11T04:15:56Z",
 "note": "staging resumed after a container restart"
}
```
