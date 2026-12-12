# Code upgrade 3: BADE #3: Blank-image detector v2 (after final review)

| Field | Value |
|---|---|
| Record | upgrade-3 |
| Type | Code upgrade |
| Started | 2026-12-11T04:12:10Z |
| Active on | 2026-12-11 |
| Outcome | tested |
| File | team-memory/2026-12-11/upgrade-0003-bade-3-blank-image-detector-v2-after-final-revie.md |

### Who took part

| Member | Role |
|---|---|
| the team-build system | author (individual) |

### Contents

1. Why and goal
2. The code change (diff)
3. Tests

## Why and goal

Why:
```
BADE #3: Image models are graded by whether CLIP recognises their pictures. A model that returns all-black or empty pictures (Z-Image did) should be caught before grading, and any saved picture should be checkable from the command line. Read-only: never change the image files.
Selected foundation:A+top:A by council vote. Teams: A (forward): groq:qwen/qwen3.8-27b, gemini/gemini-3.5-flash; B (backward): groq:openai/gpt-oss-120b, gemini/gemini-3.8-flash
```

Goal:
```
Image models are graded by whether CLIP recognises their pictures. A model that returns all-black or empty pictures (Z-Image did) should be caught before grading, and any saved picture should be checkable from the command line. Read-only: never change the image files.
```

## The code change (diff)

```diff
diff --git a/hive/imagejudge.py b/hive/imagejudge.py
new file mode 100644
index 0000000..c088cf0
--- /dev/null
+++ b/hive/imagejudge.py
@@ -0,0 +1,79 @@
+"""Top layer: judge whether saved images are blank / unreadable / too small."""
+
+import json
+import sys
+from hive.imagestats import image_stats
+
+def judge_image(path, *, min_side: int = 64) -> dict:
+    """Return {'path': str, 'ok': bool, 'problems': [codes]} for one image."""
+    p_str = str(path)
+    s = image_stats(p_str)
+
+    if not s["readable"]:
+        return {"path": p_str, "ok": False, "problems": ["unreadable"]}
+
+    problems = []
+    # Order: too_small, then blank codes
+    if min(s["width"], s["height"]) < min_side:
+        problems.append("too_small")
+
+    mean, std, cf = s["mean"], s["std"], s["content_fraction"]
+    
+    # Real Content check (Req 6): If content_fraction >= 0.001, not blank
+    if cf is not None and cf < 0.001:
+        if mean < 8 and std < 4:
+            problems.append("all_black")
+        elif mean > 247 and std < 4:
+            problems.append("all_white")
+        elif std < 3:
+            problems.append("flat")
+
+    return {"path": p_str, "ok": len(problems) == 0, "problems": problems}
+
+def judge_images(paths, *, min_side: int = 64) -> dict:
+    """Return {'verdict', 'images', 'bad', 'summary'} for a list of images."""
+    results = [judge_image(p, min_side=min_side) for p in paths]
+    bad_count = sum(1 for r in results if not r["ok"])
+    total = len(results)
+
+    if total == 0 or bad_count == total:
+        verdict = "failed"
+    elif bad_count == 0:
+        verdict = "ok"
+    else:
+        verdict = "suspect"
+
+    if verdict == "ok":
+        summary = f"ok: {total} image(s) checked, none blank"
+    elif total == 0:
+        summary = "failed: no images provided"
+    else:
+        # Collect problem codes for summary
+        codes = set()
+        for r in results:
+            for c in r["problems"]:
+                if c != "unreadable":
+                    codes.add(c)
+        
+        order = {"all_black": 0, "all_white": 1, "flat": 2}
+        sorted_codes = sorted(list(codes), key=lambda x: (order.get(x, 3), x))
+        detail = ", ".join(sorted_codes)
+        detail_str = f" (blank/problem codes: {detail})" if detail else ""
+        summary = f"{verdict}: {bad_count}/{total} image(s) blank or unreadable{detail_str}"
+
+    return {
+        "verdict": verdict,
+        "images": results,
+        "bad": bad_count,
+        "summary": summary,
+    }
+
+def main(argv=None) -> int:
+    if argv is None:
+        argv = sys.argv[1:]
+    res = judge_images(list(argv))
+    print(json.dumps(res))
+    return 1 if res["verdict"] == "failed" else 0
+
+if __name__ == "__main__":
+    sys.exit(main())
diff --git a/hive/imagestats.py b/hive/imagestats.py
new file mode 100644
index 0000000..d8ebc3b
--- /dev/null
+++ b/hive/imagestats.py
@@ -0,0 +1,71 @@
+"""Foundation layer: read-only image statistics for the blank-image detector."""
+
+import os
+import numpy as np
+from PIL import Image
+
+_MAX_SIDE = 512
+
+def image_stats(path) -> dict:
+    """Return a statistics dict for the image at *path*; never raises."""
+    res = {
+        "width": None, "height": None, "mode": None, "mean": None, "std": None,
+        "unique_colors": None, "dark_fraction": None, "bright_fraction": None,
+        "content_fraction": None, "readable": False, "error": None
+    }
+    try:
+        if path is None:
+            raise ValueError("path is None")
+        if not isinstance(path, (str, os.PathLike)):
+            raise TypeError(f"unsupported path type {type(path).__name__}")
+        
+        target = str(path)
+        if os.path.isdir(target):
+            raise IsADirectoryError(f"expected a file, got directory: {target}")
+
+        with Image.open(target) as im:
+            width, height = im.size
+            mode = im.mode
+            
+            # Unique colors on RGB (Req 2 & 3)
+            # We use getcolors for efficiency; it returns None if count > maxcolors
+            rgb_im = im.convert("RGB")
+            colors = rgb_im.getcolors(maxcolors=4096)
+            if colors is None:
+                unique_colors = 4096
+            else:
+                unique_colors = len(colors)
+
+            # Luminance stats (Req 2)
+            lum_im = im.convert("L")
+            longest = max(width, height)
+            if longest > _MAX_SIDE:
+                scale = _MAX_SIDE / float(longest)
+                new_size = (max(1, round(width * scale)), max(1, round(height * scale)))
+                lum_im = lum_im.resize(new_size, Image.LANCZOS)
+            
+            lum = np.asarray(lum_im, dtype=np.float64)
+            mean_val = np.mean(lum)
+            std_val = np.std(lum)
+            median_val = np.median(lum)
+            
+            dark_frac = np.mean(lum < 16)
+            bright_frac = np.mean(lum > 239)
+            content_frac = np.mean(np.abs(lum - median_val) >= 48)
+
+            return {
+                "width": width,
+                "height": height,
+                "mode": mode,
+                "mean": float(mean_val),
+                "std": float(std_val),
+                "unique_colors": int(unique_colors),
+                "dark_fraction": float(dark_frac),
+                "bright_fraction": float(bright_frac),
+                "content_fraction": float(content_frac),
+                "readable": True,
+                "error": None,
+            }
+    except Exception as e:
+        res["error"] = str(e)
+        return res
diff --git a/tests/test_bade_0003_contract.py b/tests/test_bade_0003_contract.py
new file mode 100644
index 0000000..df5918f
--- /dev/null
+++ b/tests/test_bade_0003_contract.py
@@ -0,0 +1,144 @@
+"""Shared contract tests for BADE task: blank-image detector (both teams must pass these; neither may edit them)."""
+import json
+import subprocess
+import sys
+
+import numpy as np
+from PIL import Image
+
+from hive.imagejudge import judge_image, judge_images
+from hive.imagestats import image_stats
+
+
+def img(tmp_path, name, arr, mode=None):
+    p = tmp_path / name
+    Image.fromarray(np.asarray(arr, dtype=np.uint8), mode).save(p)
+    return str(p)
+
+
+def noise(tmp_path, name="noise.png", size=128, seed=0):
+    rng = np.random.default_rng(seed)
+    return img(tmp_path, name, rng.integers(0, 256, (size, size, 3)))
+
+
+def test_stats_black(tmp_path):
+    s = image_stats(img(tmp_path, "b.png", np.zeros((100, 120, 3))))
+    assert s["readable"] is True and s["error"] is None
+    assert (s["width"], s["height"]) == (120, 100)
+    assert s["mean"] < 1 and s["std"] < 1 and s["unique_colors"] == 1
+    assert s["dark_fraction"] == 1.0 and s["bright_fraction"] == 0.0
+
+
+def test_stats_noise_and_colours(tmp_path):
+    s = image_stats(noise(tmp_path))
+    assert 100 < s["mean"] < 155 and s["std"] > 30 and s["unique_colors"] > 1000
+    three = np.zeros((90, 90, 3))
+    three[:30] = (255, 0, 0)
+    three[30:60] = (0, 0, 255)
+    assert image_stats(img(tmp_path, "3.png", three))["unique_colors"] == 3
+
+
+def test_stats_other_modes(tmp_path):
+    g = image_stats(img(tmp_path, "g.png", np.full((64, 64), 128), "L"))
+    assert abs(g["mean"] - 128) <= 1 and g["std"] < 1 and g["mode"] == "L"
+    rgba = np.zeros((64, 64, 4))
+    rgba[..., 3] = 255
+    rgba[:32, :, :3] = 255
+    s = image_stats(img(tmp_path, "a.png", rgba, "RGBA"))
+    assert s["readable"] and abs(s["mean"] - 127.5) <= 2 and s["unique_colors"] == 2
+
+
+def test_stats_never_raises(tmp_path):
+    missing = image_stats(str(tmp_path / "nope.png"))
+    assert missing["readable"] is False and missing["error"]
+    fake = tmp_path / "fake.png"
+    fake.write_text("not an image")
+    s = image_stats(str(fake))
+    assert s["readable"] is False and s["error"] and s["mean"] is None and s["width"] is None
+
+
+def test_judge_problems(tmp_path):
+    assert judge_image(noise(tmp_path))["ok"] is True
+    assert judge_image(noise(tmp_path))["problems"] == []
+    assert judge_image(img(tmp_path, "b.png", np.zeros((128, 128, 3))))["problems"] == ["all_black"]
+    nearly = np.random.default_rng(1).integers(0, 5, (128, 128, 3))
+    assert judge_image(img(tmp_path, "nb.png", nearly))["problems"] == ["all_black"]
+    assert judge_image(img(tmp_path, "w.png", np.full((128, 128, 3), 255)))["problems"] == ["all_white"]
+    assert judge_image(img(tmp_path, "f.png", np.full((128, 128, 3), 90)))["problems"] == ["flat"]
+    assert judge_image(noise(tmp_path, "t.png", size=16))["problems"] == ["too_small"]
+    assert judge_image(noise(tmp_path, "t.png", size=16), min_side=8)["ok"] is True
+    assert judge_image(str(tmp_path / "missing.png"))["problems"] == ["unreadable"]
+    r = judge_image(img(tmp_path, "tb.png", np.zeros((16, 16, 3))))
+    assert r["ok"] is False and set(r["problems"]) == {"too_small", "all_black"}
+    assert r["path"].endswith("tb.png")
+
+
+def test_dark_but_real_picture_is_not_blank(tmp_path):
+    """A spaceship on a black starry background is mostly black but is a real picture."""
+    a = np.zeros((256, 256, 3))
+    rng = np.random.default_rng(2)
+    ys, xs = rng.integers(0, 256, 600), rng.integers(0, 256, 600)
+    a[ys, xs] = 255
+    a[110:150, 100:160] = (40, 80, 220)
+    assert judge_image(img(tmp_path, "space.png", a))["ok"] is True
+
+
+def test_judge_images_verdicts(tmp_path):
+    good, black = noise(tmp_path), img(tmp_path, "b.png", np.zeros((128, 128, 3)))
+    ok = judge_images([good, noise(tmp_path, "n2.png", seed=3)])
+    assert ok["verdict"] == "ok" and ok["bad"] == 0 and len(ok["images"]) == 2
+    mixed = judge_images([good, black])
+    assert mixed["verdict"] == "suspect" and mixed["bad"] == 1 and isinstance(mixed["summary"], str)
+    assert judge_images([black, black])["verdict"] == "failed"
+    empty = judge_images([])
+    assert empty["verdict"] == "failed" and empty["bad"] == 0 and empty["images"] == []
+
+
+def test_files_are_not_changed(tmp_path):
+    p = noise(tmp_path)
+    before = open(p, "rb").read()
+    judge_images([p])
+    assert open(p, "rb").read() == before
+
+
+def test_command_line(tmp_path):
+    good, black = noise(tmp_path), img(tmp_path, "b.png", np.zeros((128, 128, 3)))
+    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", good], capture_output=True, text=True)
+    assert r.returncode == 0 and json.loads(r.stdout)["verdict"] == "ok"
+    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", black], capture_output=True, text=True)
+    assert r.returncode == 1 and json.loads(r.stdout)["verdict"] == "failed"
+
+
+# ---- v2 (after the final review of upgrade #2: Manus found these; the spec was at fault for the third) ----
+def test_path_objects_and_bad_inputs(tmp_path):
+    from pathlib import Path
+    r = judge_image(Path(noise(tmp_path)))
+    assert isinstance(r["path"], str) and r["ok"] is True
+    json.dumps(judge_images([Path(tmp_path / "missing.png")]))   # must be JSON-serialisable
+    for bad in (None, 42, object(), b"\0bad", str(tmp_path)):   # never raises, whatever it is given
+        s = image_stats(bad)
+        assert s["readable"] is False and s["error"]
+        assert judge_image(bad)["problems"] == ["unreadable"]
+
+
+def test_sparse_content_rule(tmp_path):
+    """Real content = at least 0.1% of pixels differ from the median luminance by 48 or more. A dark picture with it is never blank;
+    without it, 10 stray bright pixels in 512x512 do not stop a black picture being all_black."""
+    a = np.zeros((512, 512, 3))
+    a[np.arange(10) * 40, np.arange(10) * 40] = 255
+    assert judge_image(img(tmp_path, "ten.png", a))["problems"] == ["all_black"]
+    b = np.zeros((512, 512, 3))
+    idx = np.arange(300)
+    b[(idx * 37) % 512, (idx * 101) % 512] = 255   # 300 stars = 0.11% of pixels
+    assert judge_image(img(tmp_path, "stars.png", b))["ok"] is True
+    w = np.full((512, 512, 3), 255)
+    w[(idx * 37) % 512, (idx * 101) % 512] = 0   # dark marks on white count too
+    assert judge_image(img(tmp_path, "ink.png", w))["ok"] is True
+
+
+def test_luminance_comes_from_the_source_mode(tmp_path):
+    p = tmp_path / "y.tif"
+    Image.new("YCbCr", (64, 64), (0, 0, 0)).save(p)   # Y=0: black luminance, though not black once made RGB
+    s = image_stats(str(p))
+    assert s["mean"] < 1 and s["dark_fraction"] == 1.0
+    assert judge_image(str(p))["problems"] == ["all_black"]
diff --git a/tests/test_bade_0003_team_a.py b/tests/test_bade_0003_team_a.py
new file mode 100644
index 0000000..5a8f8fd
--- /dev/null
+++ b/tests/test_bade_0003_team_a.py
@@ -0,0 +1,69 @@
+"""Team A own tests for the blank-image detector."""
+
+import json
+import subprocess
+import sys
+from pathlib import Path
+import numpy as np
+import pytest
+from PIL import Image
+from hive.imagestats import image_stats
+from hive.imagejudge import judge_image, judge_images
+
+def _save(tmp_path, name, arr, mode=None):
+    p = tmp_path / name
+    Image.fromarray(np.asarray(arr, dtype=np.uint8), mode).save(p)
+    return str(p)
+
+def test_image_stats_basic(tmp_path):
+    p = _save(tmp_path, "b.png", np.zeros((100, 120, 3)))
+    s = image_stats(p)
+    assert s["readable"] is True
+    assert s["width"] == 120 and s["height"] == 100
+    assert s["unique_colors"] == 1
+    assert s["dark_fraction"] == 1.0
+
+def test_image_stats_unique_colors(tmp_path):
+    # 3 distinct colors
+    a = np.zeros((100, 100, 3), dtype=np.uint8)
+    a[0, 0] = [255, 0, 0]
+    a[0, 1] = [0, 255, 0]
+    s = image_stats(_save(tmp_path, "u.png", a))
+    assert s["unique_colors"] == 3
+
+def test_image_stats_never_raises(tmp_path):
+    for bad in (None, 42, object(), str(tmp_path)):
+        s = image_stats(bad)
+        assert s["readable"] is False
+        assert s["error"] is not None
+
+def test_judge_image_logic(tmp_path):
+    # Too small
+    p_small = _save(tmp_path, "s.png", np.random.randint(0, 256, (32, 32, 3), dtype=np.uint8))
+    assert "too_small" in judge_image(p_small)["problems"]
+    
+    # Black
+    p_black = _save(tmp_path, "b.png", np.zeros((128, 128, 3), dtype=np.uint8))
+    assert "all_black" in judge_image(p_black)["problems"]
+
+def test_real_content(tmp_path):
+    # Mostly black but has a white block
+    a = np.zeros((256, 256, 3), dtype=np.uint8)
+    a[100:150, 100:150] = 255 
+    p = _save(tmp_path, "content.png", a)
+    assert judge_image(p)["ok"] is True
+
+def test_judge_images_verdicts(tmp_path):
+    p_ok = _save(tmp_path, "ok.png", np.random.randint(0, 256, (128, 128, 3), dtype=np.uint8))
+    p_bad = _save(tmp_path, "bad.png", np.zeros((128, 128, 3), dtype=np.uint8))
+    
+    assert judge_images([p_ok])["verdict"] == "ok"
+    assert judge_images([p_ok, p_bad])["verdict"] == "suspect"
+    assert judge_images([p_bad])["verdict"] == "failed"
+    assert judge_images([])["verdict"] == "failed"
+
+def test_cli(tmp_path):
+    p = _save(tmp_path, "b.png", np.zeros((128, 128, 3), dtype=np.uint8))
+    res = subprocess.run([sys.executable, "-m", "hive.imagejudge", p], capture_output=True, text=True)
+    assert res.returncode == 1
+    assert "failed" in json.loads(res.stdout)["verdict"]
diff --git a/tests/test_bade_0003_team_b.py b/tests/test_bade_0003_team_b.py
new file mode 100644
index 0000000..9efc33c
--- /dev/null
+++ b/tests/test_bade_0003_team_b.py
@@ -0,0 +1,141 @@
+import json
+import subprocess
+import sys
+from pathlib import Path
+
+import numpy as np
+from PIL import Image
+
+from hive.imagejudge import judge_image, judge_images, main
+from hive.imagestats import image_stats
+
+
+def img(tmp_path, name, arr, mode=None):
+    p = tmp_path / name
+    Image.fromarray(np.asarray(arr, dtype=np.uint8), mode).save(p)
+    return str(p)
+
+
+def noise(tmp_path, name="noise.png", size=128, seed=0):
+    rng = np.random.default_rng(seed)
+    return img(tmp_path, name, rng.integers(0, 256, (size, size, 3)))
+
+
+def test_stats_black(tmp_path):
+    s = image_stats(img(tmp_path, "b.png", np.zeros((100, 120, 3))))
+    assert s["readable"] is True and s["error"] is None
+    assert (s["width"], s["height"]) == (120, 100)
+    assert s["mean"] < 1 and s["std"] < 1 and s["unique_colors"] == 1
+    assert s["dark_fraction"] == 1.0 and s["bright_fraction"] == 0.0
+
+
+def test_stats_noise_and_colours(tmp_path):
+    s = image_stats(noise(tmp_path))
+    assert 100 < s["mean"] < 155 and s["std"] > 30 and s["unique_colors"] > 1000
+    three = np.zeros((90, 90, 3))
+    three[:30] = (255, 0, 0)
+    three[30:60] = (0, 0, 255)
+    assert image_stats(img(tmp_path, "3.png", three))["unique_colors"] == 3
+
+
+def test_stats_other_modes(tmp_path):
+    g = image_stats(img(tmp_path, "g.png", np.full((64, 64), 128), "L"))
+    assert abs(g["mean"] - 128) <= 1 and g["std"] < 1 and g["mode"] == "L"
+    rgba = np.zeros((64, 64, 4))
+    rgba[..., 3] = 255
+    rgba[:32, :, :3] = 255
+    s = image_stats(img(tmp_path, "a.png", rgba, "RGBA"))
+    assert s["readable"] and abs(s["mean"] - 127.5) <= 2 and s["unique_colors"] == 2
+
+
+def test_stats_never_raises(tmp_path):
+    missing = image_stats(str(tmp_path / "nope.png"))
+    assert missing["readable"] is False and missing["error"]
+    fake = tmp_path / "fake.png"
+    fake.write_text("not an image")
+    s = image_stats(str(fake))
+    assert s["readable"] is False and s["error"] and s["mean"] is None and s["width"] is None
+
+
+def test_judge_problems(tmp_path):
+    assert judge_image(noise(tmp_path))["ok"] is True
+    assert judge_image(noise(tmp_path))["problems"] == []
+    assert judge_image(img(tmp_path, "b.png", np.zeros((128, 128, 3))))["problems"] == ["all_black"]
+    nearly = np.random.default_rng(1).integers(0, 5, (128, 128, 3))
+    assert judge_image(img(tmp_path, "nb.png", nearly))["problems"] == ["all_black"]
+    assert judge_image(img(tmp_path, "w.png", np.full((128, 128, 3), 255)))["problems"] == ["all_white"]
+    assert judge_image(img(tmp_path, "f.png", np.full((128, 128, 3), 90)))["problems"] == ["flat"]
+    assert judge_image(noise(tmp_path, "t.png", size=16))["problems"] == ["too_small"]
+    assert judge_image(noise(tmp_path, "t.png", size=16), min_side=8)["ok"] is True
+    assert judge_image(str(tmp_path / "missing.png"))["problems"] == ["unreadable"]
+    r = judge_image(img(tmp_path, "tb.png", np.zeros((16, 16, 3))))
+    assert r["ok"] is False and set(r["problems"]) == {"too_small", "all_black"}
+    assert r["path"].endswith("tb.png")
+
+
+def test_dark_but_real_picture_is_not_blank(tmp_path):
+    """A spaceship on a black starry background is mostly black but is a real picture."""
+    a = np.zeros((256, 256, 3))
+    rng = np.random.default_rng(2)
+    ys, xs = rng.integers(0, 256, 600), rng.integers(0, 256, 600)
+    a[ys, xs] = 255
+    a[110:150, 100:160] = (40, 80, 220)
+    assert judge_image(img(tmp_path, "space.png", a))["ok"] is True
+
+
+def test_judge_images_verdicts(tmp_path):
+    good, black = noise(tmp_path), img(tmp_path, "b.png", np.zeros((128, 128, 3)))
+    ok = judge_images([good, noise(tmp_path, "n2.png", seed=3)])
+    assert ok["verdict"] == "ok" and ok["bad"] == 0 and len(ok["images"]) == 2
+    mixed = judge_images([good, black])
+    assert mixed["verdict"] == "suspect" and mixed["bad"] == 1 and isinstance(mixed["summary"], str)
+    assert judge_images([black, black])["verdict"] == "failed"
+    empty = judge_images([])
+    assert empty["verdict"] == "failed" and empty["bad"] == 0 and empty["images"] == []
+
+
+def test_files_are_not_changed(tmp_path):
+    p = noise(tmp_path)
+    before = open(p, "rb").read()
+    judge_images([p])
+    assert open(p, "rb").read() == before
+
+
+def test_command_line(tmp_path):
+    good, black = noise(tmp_path), img(tmp_path, "b.png", np.zeros((128, 128, 3)))
+    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", good], capture_output=True, text=True)
+    assert r.returncode == 0 and json.loads(r.stdout)["verdict"] == "ok"
+    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", black], capture_output=True, text=True)
+    assert r.returncode == 1 and json.loads(r.stdout)["verdict"] == "failed"
+
+
+def test_path_objects_and_bad_inputs(tmp_path):
+    r = judge_image(Path(noise(tmp_path)))
+    assert isinstance(r["path"], str) and r["ok"] is True
+    json.dumps(judge_images([Path(tmp_path / "missing.png")]))
+    for bad in (None, 42, object(), b"\0bad", str(tmp_path)):
+        s = image_stats(bad)
+        assert s["readable"] is False and s["error"]
+        assert judge_image(bad)["problems"] == ["unreadable"]
+
+
+def test_sparse_content_rule(tmp_path):
+    """Real content = at least 0.1% of pixels differ from the median luminance by 48 or more."""
+    a = np.zeros((512, 512, 3))
+    a[np.arange(10) * 40, np.arange(10) * 40] = 255
+    assert judge_image(img(tmp_path, "ten.png", a))["problems"] == ["all_black"]
+    b = np.zeros((512, 512, 3))
+    idx = np.arange(300)
+    b[(idx * 37) % 512, (idx * 101) % 512] = 255   # 300 stars approx 0.11%
+    assert judge_image(img(tmp_path, "stars.png", b))["ok"] is True
+    w = np.full((512, 512, 3), 255)
+    w[(idx * 37) % 512, (idx * 101) % 512] = 0
+    assert judge_image(img(tmp_path, "ink.png", w))["ok"] is True
+
+
+def test_luminance_comes_from_the_source_mode(tmp_path):
+    p = tmp_path / "y.tif"
+    Image.new("YCbCr", (64, 64), (0, 0, 0)).save(p)
+    s = image_stats(str(p))
+    assert s["mean"] < 1 and s["dark_fraction"] == 1.0
+    assert judge_image(str(p))["problems"] == ["all_black"]
```

## Tests

Passed: True  (120.5 s)

```
........................................................................ [ 29%]
..s..................................................................... [ 59%]
........................................................................ [ 88%]
............................                                             [100%]
243 passed, 1 skipped in 117.88s (0:01:57)
```
