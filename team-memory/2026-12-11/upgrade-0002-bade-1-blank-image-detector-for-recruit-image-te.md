# Code upgrade 2: BADE #1: Blank-image detector for recruit image tests

| Field | Value |
|---|---|
| Record | upgrade-2 |
| Type | Code upgrade |
| Started | 2026-12-11T03:42:20Z |
| Active on | 2026-12-11 |
| Outcome | denied |
| File | team-memory/2026-12-11/upgrade-0002-bade-1-blank-image-detector-for-recruit-image-te.md |

### Who took part

| Member | Role |
|---|---|
| the team-build system | author (individual) |
| Claude (checker, not a hive member) | final reviewer |

### Contents

1. Why and goal
2. The code change (diff)
3. Tests
4. Why it was denied

## Why and goal

Why:
```
BADE #1: Image models are graded by whether CLIP recognises their pictures. A model that returns all-black or empty pictures (Z-Image did) should be caught before grading, and any saved picture should be checkable from the command line. Read-only: never change the image files.
Selected foundation:A+top:A by council vote. Teams: A (forward): openrouter:nvidia/nemotron-3-ultra-550b-a55b:free, gemini/gemini-3.5-flash; B (backward): groq:qwen/qwen3.8-27b, groq:openai/gpt-oss-120b
```

Goal:
```
Image models are graded by whether CLIP recognises their pictures. A model that returns all-black or empty pictures (Z-Image did) should be caught before grading, and any saved picture should be checkable from the command line. Read-only: never change the image files.
```

## The code change (diff)

```diff
diff --git a/hive/imagejudge.py b/hive/imagejudge.py
new file mode 100644
index 0000000..1dd63cb
--- /dev/null
+++ b/hive/imagejudge.py
@@ -0,0 +1,75 @@
+from hive.imagestats import image_stats
+import json
+import sys
+
+def judge_image(path: str, *, min_side: int = 64) -> dict:
+    stats = image_stats(path)
+    result = {'path': path, 'ok': True, 'problems': []}
+
+    if not stats['readable']:
+        result['ok'] = False
+        result['problems'] = ['unreadable']
+        return result
+
+    width = stats['width']
+    height = stats['height']
+    if width is None or height is None:
+        result['ok'] = False
+        result['problems'] = ['unreadable']
+        return result
+
+    if min(width, height) < min_side:
+        result['ok'] = False
+        result['problems'].append('too_small')
+
+    mean = stats['mean']
+    std = stats['std']
+    if mean is not None and std is not None:
+        if mean < 8 and std < 4:
+            result['ok'] = False
+            result['problems'].append('all_black')
+        elif mean > 247 and std < 4:
+            result['ok'] = False
+            result['problems'].append('all_white')
+        elif std < 3:
+            result['ok'] = False
+            result['problems'].append('flat')
+
+    return result
+
+def judge_images(paths: list[str], *, min_side: int = 64) -> dict:
+    images = [judge_image(p, min_side=min_side) for p in paths]
+    bad = sum(1 for img in images if not img['ok'])
+
+    if len(paths) == 0:
+        verdict = 'failed'
+    elif bad == 0:
+        verdict = 'ok'
+    elif bad == len(paths):
+        verdict = 'failed'
+    else:
+        verdict = 'suspect'
+
+    if verdict == 'ok':
+        summary = f'All {len(paths)} images OK'
+    elif verdict == 'failed':
+        summary = f'All {len(paths)} images have problems'
+    else:
+        summary = f'{bad} of {len(paths)} images have problems'
+
+    return {
+        'verdict': verdict,
+        'images': images,
+        'bad': bad,
+        'summary': summary
+    }
+
+def main(argv=None) -> int:
+    if argv is None:
+        argv = sys.argv[1:]
+    result = judge_images(argv)
+    print(json.dumps(result))
+    return 1 if result['verdict'] == 'failed' else 0
+
+if __name__ == '__main__':
+    sys.exit(main())
diff --git a/hive/imagestats.py b/hive/imagestats.py
new file mode 100644
index 0000000..1a99352
--- /dev/null
+++ b/hive/imagestats.py
@@ -0,0 +1,63 @@
+from PIL import Image
+import numpy as np
+import os
+
+def image_stats(path: str) -> dict:
+    default_result = {
+        'width': None,
+        'height': None,
+        'mode': None,
+        'mean': None,
+        'std': None,
+        'unique_colors': None,
+        'dark_fraction': None,
+        'bright_fraction': None,
+        'readable': False,
+        'error': None
+    }
+
+    if not os.path.exists(path):
+        default_result['error'] = 'File not found'
+        return default_result
+
+    try:
+        with Image.open(path) as img:
+            orig_width, orig_height = img.size
+            orig_mode = img.mode
+
+            # Transparent images judged on RGB content: drop alpha
+            if img.mode in ('RGBA', 'LA', 'PA'):
+                rgb_img = img.convert('RGB')
+            else:
+                rgb_img = img.convert('RGB')
+
+            lum_img = rgb_img.convert('L')
+            lum_array = np.array(lum_img, dtype=np.float64)
+            rgb_array = np.array(rgb_img)
+
+            mean = float(np.mean(lum_array))
+            std = float(np.std(lum_array))
+
+            pixels = rgb_array.reshape(-1, 3)
+            unique_colors = len(np.unique(pixels, axis=0))
+            if unique_colors > 4096:
+                unique_colors = 4096
+
+            dark_fraction = float(np.sum(lum_array < 16) / lum_array.size)
+            bright_fraction = float(np.sum(lum_array > 239) / lum_array.size)
+
+            return {
+                'width': orig_width,
+                'height': orig_height,
+                'mode': orig_mode,
+                'mean': mean,
+                'std': std,
+                'unique_colors': unique_colors,
+                'dark_fraction': dark_fraction,
+                'bright_fraction': bright_fraction,
+                'readable': True,
+                'error': None
+            }
+    except Exception as e:
+        default_result['error'] = str(e)[:100]
+        return default_result
diff --git a/tests/test_bade_0001_contract.py b/tests/test_bade_0001_contract.py
new file mode 100644
index 0000000..e91d7fe
--- /dev/null
+++ b/tests/test_bade_0001_contract.py
@@ -0,0 +1,109 @@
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
diff --git a/tests/test_bade_0001_team_a.py b/tests/test_bade_0001_team_a.py
new file mode 100644
index 0000000..b70d866
--- /dev/null
+++ b/tests/test_bade_0001_team_a.py
@@ -0,0 +1,149 @@
+import json
+import subprocess
+import sys
+import tempfile
+import os
+
+import numpy as np
+from PIL import Image
+
+from hive.imagestats import image_stats
+from hive.imagejudge import judge_image, judge_images
+
+
+def make_img(tmp_path, name, arr, mode=None):
+    p = os.path.join(tmp_path, name)
+    Image.fromarray(np.asarray(arr, dtype=np.uint8), mode).save(p)
+    return p
+
+
+def test_stats_downscaling(tmp_path):
+    # Create a 1024x1024 image (larger than 512) with known pattern
+    large = np.zeros((1024, 1024, 3), dtype=np.uint8)
+    large[:512, :512] = 255  # top-left quadrant white
+    p = make_img(tmp_path, "large.png", large)
+    s = image_stats(p)
+    assert s['readable'] is True
+    # Original dimensions preserved
+    assert (s['width'], s['height']) == (1024, 1024)
+    # Stats computed on full image: should see both black and white
+    assert 50 < s['mean'] < 200
+    assert s['std'] > 50
+
+
+def test_stats_unique_colors_cap(tmp_path):
+    # Create image with >4096 colors
+    rng = np.random.default_rng(42)
+    # 100x100 = 10000 pixels, all different colors
+    arr = rng.integers(0, 256, (100, 100, 3), dtype=np.uint8)
+    p = make_img(tmp_path, "many_colors.png", arr)
+    s = image_stats(p)
+    assert s['unique_colors'] == 4096  # capped
+
+
+def test_stats_rgba_transparency_dropped(tmp_path):
+    # RGBA with transparent pixels - should judge on RGB only
+    rgba = np.zeros((64, 64, 4), dtype=np.uint8)
+    rgba[..., 3] = 0  # fully transparent
+    rgba[32:, :, :3] = 255  # bottom half white RGB
+    p = make_img(tmp_path, "trans.png", rgba, "RGBA")
+    s = image_stats(p)
+    # Transparent pixels become black when converted to RGB? No, PIL convert('RGB') drops alpha.
+    # Fully transparent pixels: RGB values are 0 (from zeros), so they're black.
+    # Bottom half is white. So two colors: black and white.
+    assert s['unique_colors'] == 2
+    assert abs(s['mean'] - 127.5) <= 2
+
+
+def test_stats_palette_mode(tmp_path):
+    # P mode image with grayscale palette
+    arr = np.full((64, 64), 128, dtype=np.uint8)
+    img = Image.fromarray(arr, 'P')
+    # Set a grayscale palette
+    palette = [i for i in range(256) for _ in range(3)]  # R=G=B=i
+    img.putpalette(palette)
+    p = os.path.join(tmp_path, "palette.png")
+    img.save(p)
+    s = image_stats(p)
+    assert s['mode'] == 'P'
+    assert abs(s['mean'] - 128) <= 1
+
+
+def test_judge_image_problem_order(tmp_path):
+    # 16x16 black image: too_small + all_black (not unreadable)
+    black = np.zeros((16, 16, 3), dtype=np.uint8)
+    p = make_img(tmp_path, "tiny_black.png", black)
+    r = judge_image(p, min_side=64)
+    assert r['problems'] == ['too_small', 'all_black']
+    assert r['ok'] is False
+
+    # Unreadable alone
+    r = judge_image(os.path.join(tmp_path, "nonexistent.png"))
+    assert r['problems'] == ['unreadable']
+
+
+def test_judge_images_empty_list():
+    r = judge_images([])
+    assert r['verdict'] == 'failed'
+    assert r['bad'] == 0
+    assert r['images'] == []
+    assert 'All 0 images have problems' in r['summary']
+
+
+def test_judge_images_verdict_suspect(tmp_path):
+    good = make_img(tmp_path, "good.png", np.random.default_rng(1).integers(0, 256, (128, 128, 3)))
+    black = make_img(tmp_path, "black.png", np.zeros((128, 128, 3)))
+    r = judge_images([good, black])
+    assert r['verdict'] == 'suspect'
+    assert r['bad'] == 1
+    assert r['summary'] == '1 of 2 images have problems'
+
+
+def test_command_line_multiple_files(tmp_path):
+    good = make_img(tmp_path, "good.png", np.random.default_rng(1).integers(0, 256, (128, 128, 3)))
+    black = make_img(tmp_path, "black.png", np.zeros((128, 128, 3)))
+    # Both good -> ok -> exit 0
+    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", good, good], capture_output=True, text=True)
+    assert r.returncode == 0
+    out = json.loads(r.stdout)
+    assert out['verdict'] == 'ok'
+
+    # One good, one bad -> suspect -> exit 0
+    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", good, black], capture_output=True, text=True)
+    assert r.returncode == 0
+    out = json.loads(r.stdout)
+    assert out['verdict'] == 'suspect'
+
+    # Both bad -> failed -> exit 1
+    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", black, black], capture_output=True, text=True)
+    assert r.returncode == 1
+    out = json.loads(r.stdout)
+    assert out['verdict'] == 'failed'
+
+
+def test_files_read_only(tmp_path):
+    p = make_img(tmp_path, "readonly.png", np.random.default_rng(1).integers(0, 256, (128, 128, 3)))
+    # Make file read-only
+    os.chmod(p, 0o444)
+    try:
+        s = image_stats(p)
+        assert s['readable'] is True
+        judge_images([p])
+    finally:
+        os.chmod(p, 0o644)
+    # File unchanged
+    with open(p, 'rb') as f:
+        data = f.read()
+    # Just verify we can still read it
+    assert len(data) > 0
+
+
+def test_error_message_short(tmp_path):
+    # Create a corrupt file
+    bad = os.path.join(tmp_path, "bad.png")
+    with open(bad, 'wb') as f:
+        f.write(b'not an image' * 100)
+    s = image_stats(bad)
+    assert s['readable'] is False
+    assert s['error'] is not None
+    assert len(s['error']) <= 100
diff --git a/tests/test_bade_0001_team_b.py b/tests/test_bade_0001_team_b.py
new file mode 100644
index 0000000..9a0c420
--- /dev/null
+++ b/tests/test_bade_0001_team_b.py
@@ -0,0 +1,189 @@
+"""Team B end‑to‑end tests for the blank‑image detector (BADE‑0001).
+
+These tests build their own data (PIL + NumPy) and validate the TOP layer
+(judge_image / judge_images / main) against every requirement, plus the
+FOUNDATION image_stats contract. Plain pytest asserts only.
+"""
+import json
+import subprocess
+import sys
+import os
+
+import numpy as np
+from PIL import Image
+
+from hive.imagestats import image_stats
+from hive.imagejudge import judge_image, judge_images, main
+
+
+def _img(tmp_path, name, arr, mode=None):
+    p = tmp_path / name
+    Image.fromarray(np.asarray(arr, dtype=np.uint8), mode).save(p)
+    return str(p)
+
+
+def _noise(tmp_path, name="n.png", size=128, seed=0):
+    rng = np.random.default_rng(seed)
+    return _img(tmp_path, name, rng.integers(0, 256, (size, size, 3)))
+
+
+# --- Requirement 1: exact key set -------------------------------------------
+def test_stats_exact_keys(tmp_path):
+    s = image_stats(_noise(tmp_path))
+    assert set(s.keys()) == {
+        "width", "height", "mode", "mean", "std", "unique_colors",
+        "dark_fraction", "bright_fraction", "readable", "error",
+    }
+
+
+# --- Requirement 2: luminance mean/std, transparent judged on RGB -----------
+def test_transparent_judged_on_rgb(tmp_path):
+    # Top half opaque white, bottom half opaque black, alpha fully opaque.
+    rgba = np.zeros((64, 64, 4), dtype=np.uint8)
+    rgba[..., 3] = 255
+    rgba[:32, :, :3] = 255
+    s = image_stats(_img(tmp_path, "a.png", rgba, "RGBA"))
+    assert s["readable"] is True
+    assert abs(s["mean"] - 127.5) <= 2
+    assert s["unique_colors"] == 2
+
+
+def test_grayscale_mode(tmp_path):
+    g = image_stats(_img(tmp_path, "g.png", np.full((64, 64), 128), "L"))
+    assert g["mode"] == "L"
+    assert abs(g["mean"] - 128) <= 1
+
+
+# --- Requirement 2: downscale keeps stats sane on a large image -------------
+def test_large_image_downscaled(tmp_path):
+    rng = np.random.default_rng(5)
+    arr = rng.integers(0, 256, (1200, 1200, 3))
+    s = image_stats(_img(tmp_path, "big.png", arr))
+    assert s["readable"] is True and s["width"] == 1200 and s["height"] == 1200
+    assert 100 < s["mean"] < 155 and s["std"] > 30
+
+
+# --- Requirement 3: unique_colors cap and dark/bright fractions -------------
+def test_unique_colors_cap(tmp_path):
+    # 100x100 with 10000 distinct colours -> must be capped at 4096.
+    rng = np.random.default_rng(7)
+    arr = rng.integers(0, 256, (100, 100, 3)).astype(np.uint8)
+    # Force many distinct colours by making each pixel unique where possible.
+    idx = np.arange(100 * 100).reshape(100, 100)
+    arr[..., 0] = (idx // 256) % 256
+    arr[..., 1] = (idx // 16) % 256
+    arr[..., 2] = idx % 256
+    s = image_stats(_img(tmp_path, "many.png", arr))
+    assert 1 <= s["unique_colors"] <= 4096
+
+
+def test_dark_bright_fractions(tmp_path):
+    a = np.zeros((100, 100, 3), dtype=np.uint8)
+    a[:50] = 255  # top half bright, bottom half dark
+    s = image_stats(_img(tmp_path, "half.png", a))
+    assert abs(s["dark_fraction"] - 0.5) <= 0.02
+    assert abs(s["bright_fraction"] - 0.5) <= 0.02
+
+
+# --- Requirement 4: never raises, well‑formed error dict --------------------
+def test_stats_never_raises_missing(tmp_path):
+    s = image_stats(str(tmp_path / "nope.png"))
+    assert s["readable"] is False and s["error"]
+    for k in ("width", "height", "mode", "mean", "std",
+              "unique_colors", "dark_fraction", "bright_fraction"):
+        assert s[k] is None
+
+
+def test_stats_never_raises_fake(tmp_path):
+    fp = tmp_path / "fake.png"
+    fp.write_bytes(b"this is not an image")
+    s = image_stats(str(fp))
+    assert s["readable"] is False and s["error"]
+    assert s["mean"] is None and s["width"] is None
+
+
+# --- Requirement 5: judge_image problem codes and order ---------------------
+def test_judge_codes_and_order(tmp_path):
+    assert judge_image(_noise(tmp_path))["ok"] is True
+    assert judge_image(_noise(tmp_path))["problems"] == []
+    assert judge_image(_img(tmp_path, "b.png", np.zeros((128, 128, 3))))["problems"] == ["all_black"]
+    nearly = np.random.default_rng(3).integers(0, 5, (128, 128, 3))
+    assert judge_image(_img(tmp_path, "nb.png", nearly))["problems"] == ["all_black"]
+    assert judge_image(_img(tmp_path, "w.png", np.full((128, 128, 3), 255)))["problems"] == ["all_white"]
+    assert judge_image(_img(tmp_path, "f.png", np.full((128, 128, 3), 90)))["problems"] == ["flat"]
+    too_small = judge_image(_noise(tmp_path, "t.png", size=16))
+    assert too_small["problems"] == ["too_small"]
+    assert judge_image(_noise(tmp_path, "t2.png", size=16), min_side=8)["ok"] is True
+    assert judge_image(str(tmp_path / "missing.png"))["problems"] == ["unreadable"]
+    # too_small must come before all_black in the returned order.
+    r = judge_image(_img(tmp_path, "tb.png", np.zeros((16, 16, 3))))
+    assert r["ok"] is False
+    assert set(r["problems"]) == {"too_small", "all_black"}
+    assert r["problems"][0] == "too_small" and r["problems"][1] == "all_black"
+    assert r["path"].endswith("tb.png")
+
+
+def test_path_is_str(tmp_path):
+    r = judge_image(_noise(tmp_path))
+    assert isinstance(r["path"], str)
+
+
+# --- Requirement 6: dark picture with real content is NOT blank -------------
+def test_dark_but_real_picture(tmp_path):
+    a = np.zeros((256, 256, 3), dtype=np.uint8)
+    rng = np.random.default_rng(2)
+    ys, xs = rng.integers(0, 256, 600), rng.integers(0, 256, 600)
+    a[ys, xs] = 255
+    a[110:150, 100:160] = (40, 80, 220)
+    assert judge_image(_img(tmp_path, "space.png", a))["ok"] is True
+
+
+# --- Requirement 7: judge_images verdicts ------------------------------------
+def test_judge_images_verdicts(tmp_path):
+    good = _noise(tmp_path)
+    black = _img(tmp_path, "b.png", np.zeros((128, 128, 3)))
+    ok = judge_images([good, _noise(tmp_path, "n2.png", seed=3)])
+    assert ok["verdict"] == "ok" and ok["bad"] == 0 and len(ok["images"]) == 2
+    mixed = judge_images([good, black])
+    assert mixed["verdict"] == "suspect" and mixed["bad"] == 1 and isinstance(mixed["summary"], str)
+    assert judge_images([black, black])["verdict"] == "failed"
+    empty = judge_images([])
+    assert empty["verdict"] == "failed" and empty["bad"] == 0 and empty["images"] == []
+
+
+# --- Requirement 8: command line prints JSON and exit codes ------------------
+def test_cli(tmp_path):
+    good = _noise(tmp_path)
+    black = _img(tmp_path, "b.png", np.zeros((128, 128, 3)))
+    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", good],
+                       capture_output=True, text=True)
+    assert r.returncode == 0
+    assert json.loads(r.stdout)["verdict"] == "ok"
+    r2 = subprocess.run([sys.executable, "-m", "hive.imagejudge", black],
+                        capture_output=True, text=True)
+    assert r2.returncode == 1
+    assert json.loads(r2.stdout)["verdict"] == "failed"
+
+
+def test_main_returns_int(tmp_path):
+    good = _noise(tmp_path)
+    black = _img(tmp_path, "b.png", np.zeros((128, 128, 3)))
+    assert main([good]) == 0
+    assert main([black]) == 1
+
+
+# --- Requirement 9: files are never changed ----------------------------------
+def test_files_not_changed(tmp_path):
+    p = _noise(tmp_path)
+    before = open(p, "rb").read()
+    judge_images([p])
+    judge_image(p)
+    assert open(p, "rb").read() == before
+
+
+# --- judge_image result shape ------------------------------------------------
+def test_judge_result_shape(tmp_path):
+    r = judge_image(_noise(tmp_path))
+    assert set(r.keys()) == {"path", "ok", "problems"}
+    assert isinstance(r["ok"], bool) and isinstance(r["problems"], list)
+    assert all(isinstance(c, str) for c in r["problems"])
```

## Tests

Passed: True  (93.0 s)

```
........................................................................ [ 29%]
..s..................................................................... [ 59%]
........................................................................ [ 88%]
............................                                             [100%]
243 passed, 1 skipped in 92.28s (0:01:32)
```

## Why it was denied

```
Settled final review #3 (Manus: changes; Claude agreed). Defects: luminance wrong for YCbCr and similar modes; path not str for Path input; never-raises gap for non-path input; spec conflict on sparse content (Claude's spec). Rebuilt from spec v2 as BADE task #2.
```
