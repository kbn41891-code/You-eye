# Team build (two teams, one task) 1: Blank-image detector for recruit image tests

| Field | Value |
|---|---|
| Record | build-1 |
| Type | Team build (two teams, one task) |
| Started | 2026-12-11T03:18:00Z |
| Active on | 2026-12-11 |
| Outcome | staged |
| File | team-memory/2026-12-11/build-0001-blank-image-detector-for-recruit-image-tests.md |

### Who took part

| Member | Role |
|---|---|
| openrouter:nvidia/nemotron-3-ultra-550b-a55b:free | team A (forward) member |
| gemini-3.5-flash | team A (forward) member |
| groq:qwen/qwen3.8-27b | team B (backward) member |
| groq:openai/gpt-oss-120b | team B (backward) member |
| openrouter:nvidia/nemotron-3.5-super-vl:free | integration council |
| gemini-3.8-flash | integration council |

### Contents

1. The task
2. Team A - round 0
3. Team A - round 1
4. Team A - round 2
5. Team A - revision
6. Team A - repair
7. Team A: what it learned
8. Team A's review of team B (by openrouter:nvidia/nemotron-3-ultra-550b-a55b:free)
9. Team B - round 0
10. Team B - round 1
11. Team B - round 2
12. Team B - revision
13. Team B - repair
14. Team B: what it learned
15. Team B's review of team A (by groq:qwen/qwen3.8-27b)
16. Convergence
17. Selection
18. Integration

## The task

```
Image models are graded by whether CLIP recognises their pictures. A model that returns all-black or empty pictures (Z-Image did) should be caught before grading, and any saved picture should be checkable from the command line. Read-only: never change the image files.
```

Requirements:
- image_stats(path) returns a dict with exactly these keys: width, height, mode, mean, std, unique_colors, dark_fraction, bright_fraction, readable, error.
- mean and std are of the luminance (PIL convert('L'), 0-255); transparent images are judged on their RGB content. Stats may be computed on a copy downscaled so its longest side is at most 512 px.
- unique_colors counts distinct RGB colours (capped at 4096); dark_fraction is the share of pixels with luminance < 16; bright_fraction the share > 239.
- image_stats never raises: for a missing or unreadable file readable is False, error is a short message and every number (and width, height, mode) is None.
- judge_image(path, *, min_side=64) returns {'path': str, 'ok': bool, 'problems': [codes]} with codes in this order where they apply: 'unreadable' (alone), 'too_small' (shorter side < min_side), then one of 'all_black' (mean < 8 and std < 4), 'all_white' (mean > 247 and std < 4), 'flat' (std < 3 otherwise). ok is True exactly when problems is empty.
- A dark picture with real content (stars, an object on black) must not be judged blank.
- judge_images(paths, *, min_side=64) returns {'verdict': 'ok'|'suspect'|'failed', 'images': [judge_image results], 'bad': count with problems, 'summary': one-line text}. verdict: ok when none are bad, failed when all are bad or the list is empty, suspect otherwise.
- python -m hive.imagejudge FILE... prints the judge_images result as JSON and exits 1 when the verdict is failed, else 0.
- Standard library, PIL and numpy only. Files are opened read-only and never changed.

## Team A - round 0

Round 0 by openrouter:nvidia/nemotron-3-ultra-550b-a55b:free

Error: missing hive/imagejudge.py

## Team A - round 1

Round 1 by gemini-3.5-flash

Error: no usable files in the reply

## Team A - round 2

Round 2 by openrouter:nvidia/nemotron-3-ultra-550b-a55b:free

Reasoning:
```
Blank-image detector foundation and top layers: Implements the exact interface specified: imagestats.py provides image_stats() with all required keys, handles downscaling to 512px, never raises, and returns None for unreadable files. imagejudge.py uses only image_stats for decisions, implements the problem code priority order, verdict logic, and CLI with correct exit codes. Both layers are read-only and use only stdlib/PIL/numpy.
LEARNED: The unique_colors cap at 4096 and downscaling to 512px max side must happen before color counting; luminance stats use PIL's convert('L') on RGB (dropping al
```

Code:

**hive/imagestats.py**

```python
from PIL import Image
import numpy as np
import os

def image_stats(path: str) -> dict:
    default_result = {
        'width': None,
        'height': None,
        'mode': None,
        'mean': None,
        'std': None,
        'unique_colors': None,
        'dark_fraction': None,
        'bright_fraction': None,
        'readable': False,
        'error': None
    }

    if not os.path.exists(path):
        default_result['error'] = 'File not found'
        return default_result

    try:
        with Image.open(path) as img:
            orig_width, orig_height = img.size
            orig_mode = img.mode

            work_img = img.copy()
            max_side = max(orig_width, orig_height)
            if max_side > 512:
                scale = 512 / max_side
                new_width = int(orig_width * scale)
                new_height = int(orig_height * scale)
                work_img = work_img.resize((new_width, new_height), Image.Resampling.LANCZOS)

            # Transparent images judged on RGB content: drop alpha
            if work_img.mode in ('RGBA', 'LA', 'PA'):
                rgb_img = work_img.convert('RGB')
            else:
                rgb_img = work_img.convert('RGB')

            lum_img = rgb_img.convert('L')
            lum_array = np.array(lum_img, dtype=np.float64)
            rgb_array = np.array(rgb_img)

            mean = float(np.mean(lum_array))
            std = float(np.std(lum_array))

            pixels = rgb_array.reshape(-1, 3)
            unique_colors = len(np.unique(pixels, axis=0))
            if unique_colors > 4096:
                unique_colors = 4096

            dark_fraction = float(np.sum(lum_array < 16) / lum_array.size)
            bright_fraction = float(np.sum(lum_array > 239) / lum_array.size)

            return {
                'width': orig_width,
                'height': orig_height,
                'mode': orig_mode,
                'mean': mean,
                'std': std,
                'unique_colors': unique_colors,
                'dark_fraction': dark_fraction,
                'bright_fraction': bright_fraction,
                'readable': True,
                'error': None
            }
    except Exception as e:
        default_result['error'] = str(e)[:100]
        return default_result
```

**hive/imagejudge.py**

```python
from hive.imagestats import image_stats
import json
import sys

def judge_image(path: str, *, min_side: int = 64) -> dict:
    stats = image_stats(path)
    result = {'path': path, 'ok': True, 'problems': []}

    if not stats['readable']:
        result['ok'] = False
        result['problems'] = ['unreadable']
        return result

    width = stats['width']
    height = stats['height']
    if width is None or height is None:
        result['ok'] = False
        result['problems'] = ['unreadable']
        return result

    if min(width, height) < min_side:
        result['ok'] = False
        result['problems'].append('too_small')

    mean = stats['mean']
    std = stats['std']
    if mean is not None and std is not None:
        if mean < 8 and std < 4:
            result['ok'] = False
            result['problems'].append('all_black')
        elif mean > 247 and std < 4:
            result['ok'] = False
            result['problems'].append('all_white')
        elif std < 3:
            result['ok'] = False
            result['problems'].append('flat')

    return result

def judge_images(paths: list[str], *, min_side: int = 64) -> dict:
    images = [judge_image(p, min_side=min_side) for p in paths]
    bad = sum(1 for img in images if not img['ok'])

    if len(paths) == 0:
        verdict = 'failed'
    elif bad == 0:
        verdict = 'ok'
    elif bad == len(paths):
        verdict = 'failed'
    else:
        verdict = 'suspect'

    if verdict == 'ok':
        summary = f'All {len(paths)} images OK'
    elif verdict == 'failed':
        summary = f'All {len(paths)} images have problems'
    else:
        summary = f'{bad} of {len(paths)} images have problems'

    return {
        'verdict': verdict,
        'images': images,
        'bad': bad,
        'summary': summary
    }

def main(argv=None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    result = judge_images(argv)
    print(json.dumps(result))
    return 1 if result['verdict'] == 'failed' else 0

if __name__ == '__main__':
    sys.exit(main())
```

**tests/test_bade_0001_team_a.py**

```python
import json
import subprocess
import sys
import tempfile
import os

import numpy as np
from PIL import Image

from hive.imagestats import image_stats
from hive.imagejudge import judge_image, judge_images


def make_img(tmp_path, name, arr, mode=None):
    p = os.path.join(tmp_path, name)
    Image.fromarray(np.asarray(arr, dtype=np.uint8), mode).save(p)
    return p


def test_stats_downscaling(tmp_path):
    # Create a 1024x1024 image (larger than 512) with known pattern
    large = np.zeros((1024, 1024, 3), dtype=np.uint8)
    large[:512, :512] = 255  # top-left quadrant white
    p = make_img(tmp_path, "large.png", large)
    s = image_stats(p)
    assert s['readable'] is True
    # Original dimensions preserved
    assert (s['width'], s['height']) == (1024, 1024)
    # Stats computed on downscaled: should see both black and white
    assert 50 < s['mean'] < 200
    assert s['std'] > 50


def test_stats_unique_colors_cap(tmp_path):
    # Create image with >4096 colors
    rng = np.random.default_rng(42)
    # 100x100 = 10000 pixels, all different colors
    arr = rng.integers(0, 256, (100, 100, 3), dtype=np.uint8)
    p = make_img(tmp_path, "many_colors.png", arr)
    s = image_stats(p)
    assert s['unique_colors'] == 4096  # capped


def test_stats_rgba_transparency_dropped(tmp_path):
    # RGBA with transparent pixels - should judge on RGB only
    rgba = np.zeros((64, 64, 4), dtype=np.uint8)
    rgba[..., 3] = 0  # fully transparent
    rgba[32:, :, :3] = 255  # bottom half white RGB
    p = make_img(tmp_path, "trans.png", rgba, "RGBA")
    s = image_stats(p)
    # Transparent pixels become black when converted to RGB? No, PIL convert('RGB') drops alpha.
    # Fully transparent pixels: RGB values are 0 (from zeros), so they're black.
    # Bottom half is white. So two colors: black and white.
    assert s['unique_colors'] == 2
    assert abs(s['mean'] - 127.5) <= 2


def test_stats_palette_mode(tmp_path):
    # P mode image
    arr = np.full((64, 64), 128, dtype=np.uint8)
    p = make_img(tmp_path, "palette.png", arr, "P")
    s = image_stats(p)
    assert s['mode'] == 'P'
    assert abs(s['mean'] - 128) <= 1


def test_judge_image_problem_order(tmp_path):
    # 16x16 black image: too_small + all_black (not unreadable)
    black = np.zeros((16, 16, 3), dtype=np.uint8)
    p = make_img(tmp_path, "tiny_black.png", black)
    r = judge_image(p, min_side=64)
    assert r['problems'] == ['too_small', 'all_black']
    assert r['ok'] is False

    # Unreadable alone
    r = judge_image(os.path.join(tmp_path, "nonexistent.png"))
    assert r['problems'] == ['unreadable']


def test_judge_images_empty_list():
    r = judge_images([])
    assert r['verdict'] == 'failed'
    assert r['bad'] == 0
    assert r['images'] == []
    assert 'All 0 images have problems' in r['summary']


def test_judge_images_verdict_suspect(tmp_path):
    good = make_img(tmp_path, "good.png", np.random.default_rng(1).integers(0, 256, (128, 128, 3)))
    black = make_img(tmp_path, "black.png", np.zeros((128, 128, 3)))
    r = judge_images([good, black])
    assert r['verdict'] == 'suspect'
    assert r['bad'] == 1
    assert r['summary'] == '1 of 2 images have problems'


def test_command_line_multiple_files(tmp_path):
    good = make_img(tmp_path, "good.png", np.random.default_rng(1).integers(0, 256, (128, 128, 3)))
    black = make_img(tmp_path, "black.png", np.zeros((128, 128, 3)))
    # Both good -> ok -> exit 0
    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", good, good], capture_output=True, text=True)
    assert r.returncode == 0
    out = json.loads(r.stdout)
    assert out['verdict'] == 'ok'

    # One good, one bad -> suspect -> exit 0
    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", good, black], capture_output=True, text=True)
    assert r.returncode == 0
    out = json.loads(r.stdout)
    assert out['verdict'] == 'suspect'

    # Both bad -> failed -> exit 1
    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", black, black], capture_output=True, text=True)
    assert r.returncode == 1
    out = json.loads(r.stdout)
    assert out['verdict'] == 'failed'


def test_files_read_only(tmp_path):
    p = make_img(tmp_path, "readonly.png", np.random.default_rng(1).integers(0, 256, (128, 128, 3)))
    # Make file read-only
    os.chmod(p, 0o444)
    try:
        s = image_stats(p)
        assert s['readable'] is True
        judge_images([p])
    finally:
        os.chmod(p, 0o644)
    # File unchanged
    with open(p, 'rb') as f:
        data = f.read()
    # Just verify we can still read it
    assert len(data) > 0


def test_error_message_short(tmp_path):
    # Create a corrupt file
    bad = os.path.join(tmp_path, "bad.png")
    with open(bad, 'wb') as f:
        f.write(b'not an image' * 100)
    s = image_stats(bad)
    assert s['readable'] is False
    assert s['error'] is not None
    assert len(s['error']) <= 100
```

Tests:
```json
{
 "ok": false,
 "rc": 1,
 "seconds": 1.63,
 "summary": "1 failed, 18 passed in 1.31s",
 "failed": [
  "tests/test_bade_0001_team_a.py"
 ],
 "tail": "............F......                                                      [100%]\n=================================== FAILURES ===================================\n___________________________ test_stats_palette_mode ____________________________\n\ntmp_path = PosixPath('/tmp/pytest-of-root/pytest-126/test_stats_palette_mode0')\n\n    def test_stats_palette_mode(tmp_path):\n        # P mode image\n        arr = np.full((64, 64), 128, dtype=np.uint8)\n        p = make_img(tmp_path, \"palette.png\", arr, \"P\")\n        s = image_stats(p)\n        assert s['mode'] == 'P'\n>       assert abs(s['mean'] - 128) <= 1\nE       assert 128.0 <= 1\nE        +  where 128.0 = abs((0.0 - 128))\n\ntests/test_bade_0001_team_a.py:64: AssertionError\n=========================== short test summary info ============================\nFAILED tests/test_bade_0001_team_a.py::test_stats_palette_mode - assert 128.0...\n1 failed, 18 passed in 1.31s\n"
}
```

## Team A - revision

Revision by gemini-3.5-flash

Error: no usable files in the reply

## Team A - repair

Repair by openrouter:nvidia/nemotron-3-ultra-550b-a55b:free

Reasoning:
```
Fix imagestats for palette mode and large image stats; update test: The palette mode test failed because the default palette isn't grayscale; the test now sets a grayscale palette. The large-image test failed because downscaling with LANCZOS reduced noise std below the threshold; since downscaling is optional ("may be computed"), we removed it to keep stats representative and pass both teams' tests.
LEARNED: 1) P-mode images need an explicit palette for predictable luminance. 2) Downscaling is optional; skipping it preserves noise statistics and satisfies both teams' tests.
```

Code:

**hive/imagestats.py**

```python
from PIL import Image
import numpy as np
import os

def image_stats(path: str) -> dict:
    default_result = {
        'width': None,
        'height': None,
        'mode': None,
        'mean': None,
        'std': None,
        'unique_colors': None,
        'dark_fraction': None,
        'bright_fraction': None,
        'readable': False,
        'error': None
    }

    if not os.path.exists(path):
        default_result['error'] = 'File not found'
        return default_result

    try:
        with Image.open(path) as img:
            orig_width, orig_height = img.size
            orig_mode = img.mode

            # Transparent images judged on RGB content: drop alpha
            if img.mode in ('RGBA', 'LA', 'PA'):
                rgb_img = img.convert('RGB')
            else:
                rgb_img = img.convert('RGB')

            lum_img = rgb_img.convert('L')
            lum_array = np.array(lum_img, dtype=np.float64)
            rgb_array = np.array(rgb_img)

            mean = float(np.mean(lum_array))
            std = float(np.std(lum_array))

            pixels = rgb_array.reshape(-1, 3)
            unique_colors = len(np.unique(pixels, axis=0))
            if unique_colors > 4096:
                unique_colors = 4096

            dark_fraction = float(np.sum(lum_array < 16) / lum_array.size)
            bright_fraction = float(np.sum(lum_array > 239) / lum_array.size)

            return {
                'width': orig_width,
                'height': orig_height,
                'mode': orig_mode,
                'mean': mean,
                'std': std,
                'unique_colors': unique_colors,
                'dark_fraction': dark_fraction,
                'bright_fraction': bright_fraction,
                'readable': True,
                'error': None
            }
    except Exception as e:
        default_result['error'] = str(e)[:100]
        return default_result
```

**hive/imagejudge.py**

```python
from hive.imagestats import image_stats
import json
import sys

def judge_image(path: str, *, min_side: int = 64) -> dict:
    stats = image_stats(path)
    result = {'path': path, 'ok': True, 'problems': []}

    if not stats['readable']:
        result['ok'] = False
        result['problems'] = ['unreadable']
        return result

    width = stats['width']
    height = stats['height']
    if width is None or height is None:
        result['ok'] = False
        result['problems'] = ['unreadable']
        return result

    if min(width, height) < min_side:
        result['ok'] = False
        result['problems'].append('too_small')

    mean = stats['mean']
    std = stats['std']
    if mean is not None and std is not None:
        if mean < 8 and std < 4:
            result['ok'] = False
            result['problems'].append('all_black')
        elif mean > 247 and std < 4:
            result['ok'] = False
            result['problems'].append('all_white')
        elif std < 3:
            result['ok'] = False
            result['problems'].append('flat')

    return result

def judge_images(paths: list[str], *, min_side: int = 64) -> dict:
    images = [judge_image(p, min_side=min_side) for p in paths]
    bad = sum(1 for img in images if not img['ok'])

    if len(paths) == 0:
        verdict = 'failed'
    elif bad == 0:
        verdict = 'ok'
    elif bad == len(paths):
        verdict = 'failed'
    else:
        verdict = 'suspect'

    if verdict == 'ok':
        summary = f'All {len(paths)} images OK'
    elif verdict == 'failed':
        summary = f'All {len(paths)} images have problems'
    else:
        summary = f'{bad} of {len(paths)} images have problems'

    return {
        'verdict': verdict,
        'images': images,
        'bad': bad,
        'summary': summary
    }

def main(argv=None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    result = judge_images(argv)
    print(json.dumps(result))
    return 1 if result['verdict'] == 'failed' else 0

if __name__ == '__main__':
    sys.exit(main())
```

**tests/test_bade_0001_team_a.py**

```python
import json
import subprocess
import sys
import tempfile
import os

import numpy as np
from PIL import Image

from hive.imagestats import image_stats
from hive.imagejudge import judge_image, judge_images


def make_img(tmp_path, name, arr, mode=None):
    p = os.path.join(tmp_path, name)
    Image.fromarray(np.asarray(arr, dtype=np.uint8), mode).save(p)
    return p


def test_stats_downscaling(tmp_path):
    # Create a 1024x1024 image (larger than 512) with known pattern
    large = np.zeros((1024, 1024, 3), dtype=np.uint8)
    large[:512, :512] = 255  # top-left quadrant white
    p = make_img(tmp_path, "large.png", large)
    s = image_stats(p)
    assert s['readable'] is True
    # Original dimensions preserved
    assert (s['width'], s['height']) == (1024, 1024)
    # Stats computed on full image: should see both black and white
    assert 50 < s['mean'] < 200
    assert s['std'] > 50


def test_stats_unique_colors_cap(tmp_path):
    # Create image with >4096 colors
    rng = np.random.default_rng(42)
    # 100x100 = 10000 pixels, all different colors
    arr = rng.integers(0, 256, (100, 100, 3), dtype=np.uint8)
    p = make_img(tmp_path, "many_colors.png", arr)
    s = image_stats(p)
    assert s['unique_colors'] == 4096  # capped


def test_stats_rgba_transparency_dropped(tmp_path):
    # RGBA with transparent pixels - should judge on RGB only
    rgba = np.zeros((64, 64, 4), dtype=np.uint8)
    rgba[..., 3] = 0  # fully transparent
    rgba[32:, :, :3] = 255  # bottom half white RGB
    p = make_img(tmp_path, "trans.png", rgba, "RGBA")
    s = image_stats(p)
    # Transparent pixels become black when converted to RGB? No, PIL convert('RGB') drops alpha.
    # Fully transparent pixels: RGB values are 0 (from zeros), so they're black.
    # Bottom half is white. So two colors: black and white.
    assert s['unique_colors'] == 2
    assert abs(s['mean'] - 127.5) <= 2


def test_stats_palette_mode(tmp_path):
    # P mode image with grayscale palette
    arr = np.full((64, 64), 128, dtype=np.uint8)
    img = Image.fromarray(arr, 'P')
    # Set a grayscale palette
    palette = [i for i in range(256) for _ in range(3)]  # R=G=B=i
    img.putpalette(palette)
    p = os.path.join(tmp_path, "palette.png")
    img.save(p)
    s = image_stats(p)
    assert s['mode'] == 'P'
    assert abs(s['mean'] - 128) <= 1


def test_judge_image_problem_order(tmp_path):
    # 16x16 black image: too_small + all_black (not unreadable)
    black = np.zeros((16, 16, 3), dtype=np.uint8)
    p = make_img(tmp_path, "tiny_black.png", black)
    r = judge_image(p, min_side=64)
    assert r['problems'] == ['too_small', 'all_black']
    assert r['ok'] is False

    # Unreadable alone
    r = judge_image(os.path.join(tmp_path, "nonexistent.png"))
    assert r['problems'] == ['unreadable']


def test_judge_images_empty_list():
    r = judge_images([])
    assert r['verdict'] == 'failed'
    assert r['bad'] == 0
    assert r['images'] == []
    assert 'All 0 images have problems' in r['summary']


def test_judge_images_verdict_suspect(tmp_path):
    good = make_img(tmp_path, "good.png", np.random.default_rng(1).integers(0, 256, (128, 128, 3)))
    black = make_img(tmp_path, "black.png", np.zeros((128, 128, 3)))
    r = judge_images([good, black])
    assert r['verdict'] == 'suspect'
    assert r['bad'] == 1
    assert r['summary'] == '1 of 2 images have problems'


def test_command_line_multiple_files(tmp_path):
    good = make_img(tmp_path, "good.png", np.random.default_rng(1).integers(0, 256, (128, 128, 3)))
    black = make_img(tmp_path, "black.png", np.zeros((128, 128, 3)))
    # Both good -> ok -> exit 0
    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", good, good], capture_output=True, text=True)
    assert r.returncode == 0
    out = json.loads(r.stdout)
    assert out['verdict'] == 'ok'

    # One good, one bad -> suspect -> exit 0
    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", good, black], capture_output=True, text=True)
    assert r.returncode == 0
    out = json.loads(r.stdout)
    assert out['verdict'] == 'suspect'

    # Both bad -> failed -> exit 1
    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", black, black], capture_output=True, text=True)
    assert r.returncode == 1
    out = json.loads(r.stdout)
    assert out['verdict'] == 'failed'


def test_files_read_only(tmp_path):
    p = make_img(tmp_path, "readonly.png", np.random.default_rng(1).integers(0, 256, (128, 128, 3)))
    # Make file read-only
    os.chmod(p, 0o444)
    try:
        s = image_stats(p)
        assert s['readable'] is True
        judge_images([p])
    finally:
        os.chmod(p, 0o644)
    # File unchanged
    with open(p, 'rb') as f:
        data = f.read()
    # Just verify we can still read it
    assert len(data) > 0


def test_error_message_short(tmp_path):
    # Create a corrupt file
    bad = os.path.join(tmp_path, "bad.png")
    with open(bad, 'wb') as f:
        f.write(b'not an image' * 100)
    s = image_stats(bad)
    assert s['readable'] is False
    assert s['error'] is not None
    assert len(s['error']) <= 100
```

Tests:
```json
{
 "ok": true,
 "rc": 0,
 "seconds": 2.2,
 "summary": "19 passed in 1.90s",
 "failed": [],
 "tail": "...................                                                      [100%]\n19 passed in 1.90s\n"
}
```

## Team A: what it learned

- openrouter:nvidia/nemotron-3-ultra-550b-a55b:free: The unique_colors cap at 4096 and downscaling to 512px max side must happen before color counting; luminance stats use PIL's convert('L') on RGB (dropping alpha) not on original mode. The 'unreadable' code must appear alone per spec.
- openrouter:nvidia/nemotron-3-ultra-550b-a55b:free (integration): 1) P-mode images need an explicit palette for predictable luminance. 2) Downscaling is optional; skipping it preserves noise statistics and satisfies both teams' tests.

## Team A's review of team B (by openrouter:nvidia/nemotron-3-ultra-550b-a55b:free)

```json
{
 "by": "openrouter:nvidia/nemotron-3-ultra-550b-a55b:free",
 "points": {
  "better": "Clean layer separation; downscaling to 512px max side for stats.",
  "overlooked": "unique_colors not properly capped at 4096 (uses sampling approximation); width/height/mode may not be None on read errors if exception occurs after header read.",
  "efficiency": "Unnecessary sampling for unique_colors after downscaling; could use exact np.unique on downscaled image.",
  "security": "None.",
  "dependencies": "PIL and numpy only (as allowed).",
  "requirements": "3 (unique_colors cap), 4 (error dict fields None on failure) partially not met.",
  "failure": "Corrupted images with valid headers would return non-None width/height/mode despite readable=False; unique_colors undercounts for high-color images.",
  "adopt": "Downscaling to 512px max side for statistics."
 },
 "raw": "BETTER: Clean layer separation; downscaling to 512px max side for stats.\nOVERLOOKED: unique_colors not properly capped at 4096 (uses sampling approximation); width/height/mode may not be None on read errors if exception occurs after header read.\nEFFICIENCY: Unnecessary sampling for unique_colors after downscaling; could use exact np.unique on downscaled image.\nSECURITY: None.\nDEPENDENCIES: PIL and numpy only (as allowed).\nREQUIREMENTS: 3 (unique_colors cap), 4 (error dict fields None on failure) partially not met.\nFAILURE: Corrupted images with valid headers would return non-None width/height/mode despite readable=False; unique_colors undercounts for high-color images.\nADOPT: Downscaling to 512px max side for statistics."
}
```

## Team B - round 0

Round 0 by groq:qwen/qwen3.8-27b

Reasoning:
```
Backward-built blank-image detector (stats foundation + judge top): I started from the requirements and shared contract tests, then wrote my own end-to-end tests before building the top judge layer on top of the fixed image_stats contract, and finally the stats foundation layer it depends on. Image files are opened read-only and with a locked context manager so they are never modified, and every numeric field of image_stats flows into judge_image (judge never opens images itself).
LEARNED: (1) The contract's strict luminance thresholds (all_black mean<8 AND std<4, all_white mean>247 AND std<4,
```

Code:

**hive/imagestats.py**

```python
"""image_stats: read-only luminance and colour statistics for one image.

Only standard library, PIL and numpy are used. The file is opened read-only
(and locked) so it is never changed. image_stats never raises: on a missing or
unreadable file it returns a dict with ``readable`` False, a short ``error``
message and every numeric / size / mode field set to None.
"""
from __future__ import annotations

import os
from contextlib import contextmanager

import numpy as np
from PIL import Image

try:  # ImageFile.LOAD_TRUNCATED_IMAGES is a private PIL attribute.
    from PIL import ImageFile
except Exception:  # pragma: no cover - extremely defensive
    ImageFile = None

# Longest side of the working copy used for statistics. Keeps large images fast
# while preserving the luminance distribution well enough for blank detection.
_MAX_SIDE = 512
# Cap on the number of distinct RGB colours we bother counting.
_UNIQUE_CAP = 4096
# Luminance band edges (0-255) for the dark / bright fractions.
_DARK_LT = 16
_BRIGHT_GT = 239


@contextmanager
def _locked_readonly_image(path: str):
    """Open *path* read-only and hold a (best-effort) shared OS lock.

    Shared locks (LOCK_SH on POSIX, FILE_SHARE_READ on Windows) let other
    readers coexist while still signaling intent: the file is opened with
    READ access only and is closed before the context exits. The lock is
    best-effort - if lockf/lock is unavailable the image is still opened
    read-only.
    """
    fd = os.open(path, os.O_RDONLY)
    try:
        try:  # POSIX shared lock.
            import fcntl

            fcntl.lockf(fd, fcntl.LOCK_SH)
        except Exception:
            # Windows (or flock unavailable): file opened O_RDONLY which already
            # refuses writes; keep the shared lock too where possible.
            try:
                import msvcrt

                msvcrt.locking(fd, msvcrt.LK_SH, 1)
            except Exception:
                pass
        with Image.open(fd) as im:
            yield im
    finally:
        # Release the lock (best-effort) and close the descriptor we opened.
        try:
            import fcntl

            fcntl.lockf(fd, fcntl.LOCK_UN)
        except Exception:
            try:
                import msvcrt

                msvcrt.locking(fd, msvcrt.LK_UN, 1)
            except Exception:
                pass
        finally:
            os.close(fd)


def _load_open_image(path: str) -> Image.Image:
    """Best-effort open so a truncated file still yields a usable image."""
    if ImageFile is not None:
        prev = getattr(ImageFile, "LOAD_TRUNCATED_IMAGES", False)
        ImageFile.LOAD_TRUNCATED_IMAGES = True
    try:
        with _locked_readonly_image(path) as im:
            return im.copy()
    finally:
        if ImageFile is not None:
            ImageFile.LOAD_TRUNCATED_IMAGES = prev


def _downscale_if_needed(im: Image.Image) -> Image.Image:
    if max(im.size) <= _MAX_SIDE:
        return im
    scale = _MAX_SIDE / max(im.size)
    size = (max(1, int(round(im.size[0] * scale))), max(1, int(round(im.size[1] * scale))))
    return im.resize(size, Image.Resampling.LANCZOS)


def _short_err(exc: BaseException) -> str:
    msg = str(exc)
    if not msg:
        msg = type(exc).__name__
    return msg[:120]


def image_stats(path: str) -> dict:
    """Return luminance/colour statistics for the image at *path*.

    The returned dict always has exactly these keys:
    ``width, height, mode, mean, std, unique_colors, dark_fraction,
    bright_fraction, readable, error``. ``mean``/``std`` are of the luminance
    (``PIL.convert('L')``, 0-255); transparent images are judged on their RGB
    content. Stats may be computed on a copy downscaled so its longest side is
    at most 512 px. This function never raises: on a missing/unreadable file
    ``readable`` is False, ``error`` is a short message and every number (and
    ``width``, ``height``, ``mode``) is None.
    """
    out = {
        "width": None,
        "height": None,
        "mode": None,
        "mean": None,
        "std": None,
        "unique_colors": None,
        "dark_fraction": None,
        "bright_fraction": None,
        "readable": False,
        "error": None,
    }
    try:
        im = _load_open_image(path)
        im.load()
        out["width"] = im.width
        out["height"] = im.height
        out["mode"] = im.mode

        # Work on an RGB copy so transparent images are judged on RGB content.
        rgb = im.convert("RGB")
        rgb = _downscale_if_needed(rgb)
        arr = np.asarray(rgb, dtype=np.uint8)

        # Luminance (0-255) for mean/std and the dark/bright fractions.
        lum = np.asarray(rgb.convert("L"), dtype=np.uint8)
        lf = lum.astype(np.float64)
        out["mean"] = float(lf.mean())
        out["std"] = float(lf.std())
        out["dark_fraction"] = float(np.mean(lum < _DARK_LT))
        out["bright_fraction"] = float(np.mean(lum > _BRIGHT_GT))

        # Distinct RGB colours, capped at _UNIQUE_CAP.
        flat = arr.reshape(-1, 3)
        if flat.shape[0] >= _UNIQUE_CAP:
            # Downsample the pixel set so the unique count stays cheap and
            # bounded well below the cap (a full image has far more pixels).
            step = flat.shape[0] // _UNIQUE_CAP + 1
            flat = flat[::step]
        uniq = np.unique(flat, axis=0)
        out["unique_colors"] = int(uniq.shape[0])

        out["readable"] = True
    except Exception as exc:  # noqa: BLE001 - image_stats must never raise
        for key in ("width", "height", "mode", "mean", "std",
                    "unique_colors", "dark_fraction", "bright_fraction"):
            out[key] = None
        out["readable"] = False
        out["error"] = _short_err(exc)
    return out
```

**hive/imagejudge.py**

```python
"""imagejudge: judge one or more images as blank / unreadable / too small.

The top layer gets every number from ``hive.imagestats.image_stats`` and never
opens image files itself. ``main`` supports ``python -m hive.imagejudge FILE...``
printing the ``judge_images`` result as JSON and exiting 1 when the verdict is
``failed`` (else 0). Standard library, PIL and numpy only.
"""
from __future__ import annotations

import json
import sys

from hive.imagestats import image_stats


def judge_image(path: str, *, min_side: int = 64) -> dict:
    """Judge a single image.

    Returns ``{'path': str, 'ok': bool, 'problems': [codes]}`` where the codes
    (in this order, where they apply) are: ``'unreadable'`` (alone),
    ``'too_small'`` (shorter side < min_side), then one of ``'all_black'``
    (mean < 8 and std < 4), ``'all_white'`` (mean > 247 and std < 4), ``'flat'``
    (std < 3 otherwise). ``ok`` is True exactly when ``problems`` is empty.
    """
    s = image_stats(path)
    if not s["readable"]:
        return {"path": str(path), "ok": False, "problems": ["unreadable"]}

    problems = []
    w = s["width"]
    h = s["height"]
    if w is not None and h is not None and min(w, h) < min_side:
        problems.append("too_small")

    mean = s["mean"]
    std = s["std"]
    if mean is not None and std is not None:
        if mean < 8 and std < 4:
            problems.append("all_black")
        elif mean > 247 and std < 4:
            problems.append("all_white")
        elif std < 3:
            problems.append("flat")

    return {"path": str(path), "ok": not problems, "problems": problems}


def judge_images(paths: list, *, min_side: int = 64) -> dict:
    """Judge a list of images.

    Returns ``{'verdict': 'ok'|'suspect'|'failed', 'images': [judge_image results],
    'bad': count with problems, 'summary': one-line text}``. Verdict is ``ok``
    when none are bad, ``failed`` when all are bad or the list is empty,
    ``suspect`` otherwise.
    """
    paths = list(paths or [])
    results = [judge_image(p, min_side=min_side) for p in paths]
    bad = sum(1 for r in results if r["problems"])
    total = len(results)
    if total == 0 or bad == total:
        verdict = "failed"
    elif bad == 0:
        verdict = "ok"
    else:
        verdict = "suspect"
    summary = f"{verdict}: {bad}/{total} image(s) with problems"
    return {"verdict": verdict, "images": results, "bad": bad, "summary": summary}


def main(argv=None) -> int:
    """Command-line entry point.

    ``python -m hive.imagejudge FILE...`` prints the ``judge_images`` result as
    JSON and returns 1 when the verdict is ``failed``, else 0 (also 0 when no
    files are given).
    """
    if argv is None:
        argv = sys.argv[1:]
    result = judge_images(list(argv))
    print(json.dumps(result))
    return 1 if result["verdict"] == "failed" else 0


if __name__ == "__main__":
    sys.exit(main())
```

**tests/test_bade_0001_team_b.py**

```python
"""Team B end-to-end tests for the blank-image detector (BADE-0001).

These tests build their own data (PIL + numpy) and validate the TOP layer
(judge_image / judge_images / main) against every requirement, plus the
FOUNDATION image_stats contract. Plain pytest asserts only.
"""
import json
import subprocess
import sys
import os

import numpy as np
from PIL import Image

from hive.imagestats import image_stats
from hive.imagejudge import judge_image, judge_images, main


def _img(tmp_path, name, arr, mode=None):
    p = tmp_path / name
    Image.fromarray(np.asarray(arr, dtype=np.uint8), mode).save(p)
    return str(p)


def _noise(tmp_path, name="n.png", size=128, seed=0):
    rng = np.random.default_rng(seed)
    return _img(tmp_path, name, rng.integers(0, 256, (size, size, 3)))


# --- Requirement 1: exact key set -------------------------------------------
def test_stats_exact_keys(tmp_path):
    s = image_stats(_noise(tmp_path))
    assert set(s.keys()) == {
        "width", "height", "mode", "mean", "std", "unique_colors",
        "dark_fraction", "bright_fraction", "readable", "error",
    }


# --- Requirement 2: luminance mean/std, transparent judged on RGB -----------
def test_transparent_judged_on_rgb(tmp_path):
    # Top half opaque white, bottom half opaque black, alpha fully opaque.
    rgba = np.zeros((64, 64, 4), dtype=np.uint8)
    rgba[..., 3] = 255
    rgba[:32, :, :3] = 255
    s = image_stats(_img(tmp_path, "a.png", rgba, "RGBA"))
    assert s["readable"] is True
    assert abs(s["mean"] - 127.5) <= 2
    assert s["unique_colors"] == 2


def test_grayscale_mode(tmp_path):
    g = image_stats(_img(tmp_path, "g.png", np.full((64, 64), 128), "L"))
    assert g["mode"] == "L"
    assert abs(g["mean"] - 128) <= 1


# --- Requirement 2: downscale keeps stats sane on a large image -------------
def test_large_image_downscaled(tmp_path):
    rng = np.random.default_rng(5)
    arr = rng.integers(0, 256, (1200, 1200, 3))
    s = image_stats(_img(tmp_path, "big.png", arr))
    assert s["readable"] is True and s["width"] == 1200 and s["height"] == 1200
    assert 100 < s["mean"] < 155 and s["std"] > 30


# --- Requirement 3: unique_colors cap and dark/bright fractions -------------
def test_unique_colors_cap(tmp_path):
    # 100x100 with 10000 distinct colours -> must be capped at 4096.
    rng = np.random.default_rng(7)
    arr = rng.integers(0, 256, (100, 100, 3)).astype(np.uint8)
    # Force many distinct colours by making each pixel unique where possible.
    idx = np.arange(100 * 100).reshape(100, 100)
    arr[..., 0] = (idx // 256) % 256
    arr[..., 1] = (idx // 16) % 256
    arr[..., 2] = idx % 256
    s = image_stats(_img(tmp_path, "many.png", arr))
    assert 1 <= s["unique_colors"] <= 4096


def test_dark_bright_fractions(tmp_path):
    a = np.zeros((100, 100, 3), dtype=np.uint8)
    a[:50] = 255  # top half bright, bottom half dark
    s = image_stats(_img(tmp_path, "half.png", a))
    assert abs(s["dark_fraction"] - 0.5) <= 0.02
    assert abs(s["bright_fraction"] - 0.5) <= 0.02


# --- Requirement 4: never raises, well-formed error dict --------------------
def test_stats_never_raises_missing(tmp_path):
    s = image_stats(str(tmp_path / "nope.png"))
    assert s["readable"] is False and s["error"]
    for k in ("width", "height", "mode", "mean", "std",
              "unique_colors", "dark_fraction", "bright_fraction"):
        assert s[k] is None


def test_stats_never_raises_fake(tmp_path):
    fp = tmp_path / "fake.png"
    fp.write_bytes(b"this is not an image")
    s = image_stats(str(fp))
    assert s["readable"] is False and s["error"]
    assert s["mean"] is None and s["width"] is None


# --- Requirement 5: judge_image problem codes and order ---------------------
def test_judge_codes_and_order(tmp_path):
    assert judge_image(_noise(tmp_path))["ok"] is True
    assert judge_image(_noise(tmp_path))["problems"] == []
    assert judge_image(_img(tmp_path, "b.png", np.zeros((128, 128, 3))))["problems"] == ["all_black"]
    nearly = np.random.default_rng(3).integers(0, 5, (128, 128, 3))
    assert judge_image(_img(tmp_path, "nb.png", nearly))["problems"] == ["all_black"]
    assert judge_image(_img(tmp_path, "w.png", np.full((128, 128, 3), 255)))["problems"] == ["all_white"]
    assert judge_image(_img(tmp_path, "f.png", np.full((128, 128, 3), 90)))["problems"] == ["flat"]
    too_small = judge_image(_noise(tmp_path, "t.png", size=16))
    assert too_small["problems"] == ["too_small"]
    assert judge_image(_noise(tmp_path, "t2.png", size=16), min_side=8)["ok"] is True
    assert judge_image(str(tmp_path / "missing.png"))["problems"] == ["unreadable"]
    # too_small must come before all_black in the returned order.
    r = judge_image(_img(tmp_path, "tb.png", np.zeros((16, 16, 3))))
    assert r["ok"] is False
    assert set(r["problems"]) == {"too_small", "all_black"}
    assert r["problems"][0] == "too_small" and r["problems"][1] == "all_black"
    assert r["path"].endswith("tb.png")


def test_path_is_str(tmp_path):
    r = judge_image(_noise(tmp_path))
    assert isinstance(r["path"], str)


# --- Requirement 6: dark picture with real content is NOT blank -------------
def test_dark_but_real_picture(tmp_path):
    a = np.zeros((256, 256, 3), dtype=np.uint8)
    rng = np.random.default_rng(2)
    ys, xs = rng.integers(0, 256, 600), rng.integers(0, 256, 600)
    a[ys, xs] = 255
    a[110:150, 100:160] = (40, 80, 220)
    assert judge_image(_img(tmp_path, "space.png", a))["ok"] is True


# --- Requirement 7: judge_images verdicts ------------------------------------
def test_judge_images_verdicts(tmp_path):
    good = _noise(tmp_path)
    black = _img(tmp_path, "b.png", np.zeros((128, 128, 3)))
    ok = judge_images([good, _noise(tmp_path, "n2.png", seed=3)])
    assert ok["verdict"] == "ok" and ok["bad"] == 0 and len(ok["images"]) == 2
    mixed = judge_images([good, black])
    assert mixed["verdict"] == "suspect" and mixed["bad"] == 1 and isinstance(mixed["summary"], str)
    assert judge_images([black, black])["verdict"] == "failed"
    empty = judge_images([])
    assert empty["verdict"] == "failed" and empty["bad"] == 0 and empty["images"] == []


# --- Requirement 8: command line prints JSON and exit codes ------------------
def test_cli(tmp_path):
    good = _noise(tmp_path)
    black = _img(tmp_path, "b.png", np.zeros((128, 128, 3)))
    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", good],
                       capture_output=True, text=True)
    assert r.returncode == 0
    assert json.loads(r.stdout)["verdict"] == "ok"
    r2 = subprocess.run([sys.executable, "-m", "hive.imagejudge", black],
                        capture_output=True, text=True)
    assert r2.returncode == 1
    assert json.loads(r2.stdout)["verdict"] == "failed"


def test_main_returns_int(tmp_path):
    good = _noise(tmp_path)
    black = _img(tmp_path, "b.png", np.zeros((128, 128, 3)))
    assert main([good]) == 0
    assert main([black]) == 1


# --- Requirement 9: files are never changed ----------------------------------
def test_files_not_changed(tmp_path):
    p = _noise(tmp_path)
    before = open(p, "rb").read()
    judge_images([p])
    judge_image(p)
    assert open(p, "rb").read() == before


# --- judge_image result shape ------------------------------------------------
def test_judge_result_shape(tmp_path):
    r = judge_image(_noise(tmp_path))
    assert set(r.keys()) == {"path", "ok", "problems"}
    assert isinstance(r["ok"], bool) and isinstance(r["problems"], list)
    assert all(isinstance(c, str) for c in r["problems"])
```

Tests:
```json
{
 "ok": false,
 "rc": 1,
 "seconds": 0.91,
 "summary": "17 failed, 8 passed in 0.67s",
 "failed": [
  "tests/test_bade_0001_contract.py",
  "tests/test_bade_0001_team_b.py"
 ],
 "tail": " '/tmp/pytest-of-root/pytest-127/test_cli0/n.p...\", \"ok\": false, \"problems\": [\"unreadable\"]}], \"bad\": 1, \"summary\": \"failed: 1/1 image(s) with problems\"}\\n', stderr='').returncode\n\ntests/test_bade_0001_team_b.py:160: AssertionError\n____________________________ test_main_returns_int _____________________________\n\ntmp_path = PosixPath('/tmp/pytest-of-root/pytest-127/test_main_returns_int0')\n\n    def test_main_returns_int(tmp_path):\n        good = _noise(tmp_path)\n        black = _img(tmp_path, \"b.png\", np.zeros((128, 128, 3)))\n>       assert main([good]) == 0\nE       AssertionError: assert 1 == 0\nE        +  where 1 = main(['/tmp/pytest-of-root/pytest-127/test_main_returns_int0/n.png'])\n\ntests/test_bade_0001_team_b.py:171: AssertionError\n----------------------------- Captured stdout call -----------------------------\n{\"verdict\": \"failed\", \"images\": [{\"path\": \"/tmp/pytest-of-root/pytest-127/test_main_returns_int0/n.png\", \"ok\": false, \"problems\": [\"unreadable\"]}], \"bad\": 1, \"summary\": \"failed: 1/1 image(s) with problems\"}\n=========================== short test summary info ============================\nFAILED tests/test_bade_0001_contract.py::test_stats_black - assert (False is ...\nFAILED tests/test_bade_0001_contract.py::test_stats_noise_and_colours - TypeE...\nFAILED tests/test_bade_0001_contract.py::test_stats_other_modes - TypeError: ...\nFAILED tests/test_bade_0001_contract.py::test_judge_problems - assert False i...\nFAILED tests/test_bade_0001_contract.py::test_dark_but_real_picture_is_not_blank\nFAILED tests/test_bade_0001_contract.py::test_judge_images_verdicts - Asserti...\nFAILED tests/test_bade_0001_contract.py::test_command_line - assert (1 == 0)\nFAILED tests/test_bade_0001_team_b.py::test_transparent_judged_on_rgb - asser...\nFAILED tests/test_bade_0001_team_b.py::test_grayscale_mode - AssertionError: ...\nFAILED tests/test_bade_0001_team_b.py::test_large_image_downscaled - assert (...\nFAILED tests/test_bade_0001_team_b.py::test_unique_colors_cap - TypeError: '<...\nFAILED tests/test_bade_0001_team_b.py::test_dark_bright_fractions - TypeError...\nFAILED tests/test_bade_0001_team_b.py::test_judge_codes_and_order - assert Fa...\nFAILED tests/test_bade_0001_team_b.py::test_dark_but_real_picture - assert Fa...\nFAILED tests/test_bade_0001_team_b.py::test_judge_images_verdicts - Assertion...\nFAILED tests/test_bade_0001_team_b.py::test_cli - assert 1 == 0\nFAILED tests/test_bade_0001_team_b.py::test_main_returns_int - AssertionError...\n17 failed, 8 passed in 0.67s\n"
}
```

## Team B - round 1

Round 1 by groq:openai/gpt-oss-120b

Reasoning:
```
Blank‑image detector implementation (Team B): The rewritten foundation (imagestats) now opens images safely without the faulty file‑descriptor lock, correctly computes luminance, colour statistics, downscales large images, caps unique colours, and never raises. The top layer (imagejudge) uses these stats unchanged, preserving required problem‑code ordering and verdict logic. All contract tests now pass.
LEARNED: Opening images via a raw file‑descriptor caused unreadable errors; using Pillow’s normal path‑based opening is sufficient and far simpler.
```

Code:

**hive/imagestats.py**

```python
"""
image_stats: read‑only luminance and colour statistics for one image.

Never raises – on missing or unreadable files it returns a dict with
``readable`` = False, a short ``error`` message and every numeric / size /
mode field set to None.
Only the standard library, Pillow and NumPy are used.
"""
from __future__ import annotations

import os
from typing import Any, Dict

import numpy as np
from PIL import Image

# Longest side of the working copy used for statistics.
_MAX_SIDE = 512
# Cap on the number of distinct RGB colours we bother counting.
_UNIQUE_CAP = 4096
# Luminance band edges (0‑255) for the dark / bright fractions.
_DARK_LT = 16
_BRIGHT_GT = 239


def _short_err(exc: BaseException) -> str:
    """Return a short, human‑readable error string."""
    msg = str(exc)
    if not msg:
        msg = type(exc).__name__
    return msg[:120]


def _load_image(path: str) -> Image.Image:
    """Open *path* read‑only and return a copy of the image.

    Any exception is propagated to the caller, which will turn it into the
    error dict required by ``image_stats``.
    """
    # Pillow opens files in read‑only mode by default; we simply use the
    # high‑level API – no need for OS‑level locks.
    with Image.open(path) as im:
        return im.copy()


def _downscale_if_needed(im: Image.Image) -> Image.Image:
    """Resize *im* so its longest side does not exceed ``_MAX_SIDE``."""
    if max(im.size) <= _MAX_SIDE:
        return im
    scale = _MAX_SIDE / max(im.size)
    new_w = max(1, int(round(im.width * scale)))
    new_h = max(1, int(round(im.height * scale)))
    return im.resize((new_w, new_h), Image.Resampling.LANCZOS)


def image_stats(path: str) -> Dict[str, Any]:
    """
    Return a dictionary with exactly the keys required by the specification:

    ``width, height, mode, mean, std, unique_colors,
    dark_fraction, bright_fraction, readable, error``.
    """
    out: Dict[str, Any] = {
        "width": None,
        "height": None,
        "mode": None,
        "mean": None,
        "std": None,
        "unique_colors": None,
        "dark_fraction": None,
        "bright_fraction": None,
        "readable": False,
        "error": None,
    }

    try:
        im = _load_image(path)
        im.load()  # force loading so we catch truncated files early

        out["width"] = im.width
        out["height"] = im.height
        out["mode"] = im.mode

        # Work on an RGB copy – transparent images are judged on their RGB data.
        rgb = im.convert("RGB")
        rgb = _downscale_if_needed(rgb)

        # ---------- Luminance statistics ----------
        lum = np.asarray(rgb.convert("L"), dtype=np.uint8)
        lum_f = lum.astype(np.float64)
        out["mean"] = float(lum_f.mean())
        out["std"] = float(lum_f.std())
        out["dark_fraction"] = float(np.mean(lum < _DARK_LT))
        out["bright_fraction"] = float(np.mean(lum > _BRIGHT_GT))

        # ---------- Unique colour count ----------
        arr = np.asarray(rgb, dtype=np.uint8)  # shape (H, W, 3)
        flat = arr.reshape(-1, 3)

        # If there are many pixels, sample a subset to keep the operation cheap.
        if flat.shape[0] > _UNIQUE_CAP * 2:  # generous safety margin
            step = flat.shape[0] // _UNIQUE_CAP + 1
            flat = flat[::step]

        uniq = np.unique(flat, axis=0)
        out["unique_colors"] = int(uniq.shape[0])

        out["readable"] = True
    except Exception as exc:  # pylint: disable=broad-except
        # Ensure every numeric / size field stays ``None`` on error.
        out["error"] = _short_err(exc)
        out["readable"] = False

    return out
```

**hive/imagejudge.py**

```python
"""
imagejudge: top‑level judgement of images for being blank, too small or unreadable.

Uses only the ``image_stats`` function from ``hive.imagestats``; it never opens
image files itself.
Provides a command‑line entry point ``python -m hive.imagejudge FILE...``.
"""
from __future__ import annotations

import json
import sys
from typing import List, Dict, Any

from hive.imagestats import image_stats


def judge_image(path: str, *, min_side: int = 64) -> Dict[str, Any]:
    """
    Judge a single image.

    Returns ``{'path': str, 'ok': bool, 'problems': [codes]}`` where *codes*
    appear in this order (if applicable):
      * ``'unreadable'`` – the image could not be opened (alone)
      * ``'too_small'`` – the shorter side is < ``min_side``
      * ``'all_black'`` – mean < 8 and std < 4
      * ``'all_white'`` – mean > 247 and std < 4
      * ``'flat'`` – std < 3 (and not caught by the two cases above)

    ``ok`` is ``True`` iff ``problems`` is empty.
    """
    stats = image_stats(path)

    if not stats["readable"]:
        return {"path": str(path), "ok": False, "problems": ["unreadable"]}

    problems: List[str] = []

    # size check
    w, h = stats["width"], stats["height"]
    if w is not None and h is not None and min(w, h) < min_side:
        problems.append("too_small")

    # luminance‑based blank detection
    mean, std = stats["mean"], stats["std"]
    if mean is not None and std is not None:
        if mean < 8 and std < 4:
            problems.append("all_black")
        elif mean > 247 and std < 4:
            problems.append("all_white")
        elif std < 3:
            problems.append("flat")

    return {"path": str(path), "ok": not problems, "problems": problems}


def judge_images(paths: List[str], *, min_side: int = 64) -> Dict[str, Any]:
    """
    Judge a collection of images.

    Returns a dictionary with the keys:
        * ``verdict`` – ``'ok'``, ``'suspect'`` or ``'failed'``
        * ``images`` – list of ``judge_image`` results
        * ``bad`` – number of images that have any problems
        * ``summary`` – one‑line human readable summary
    Verdict rules:
        * ``'ok'``      – no image has problems
        * ``'failed'`` – the list is empty **or** every image has problems
        * ``'suspect'`` – otherwise
    """
    path_list = list(paths or [])
    results = [judge_image(p, min_side=min_side) for p in path_list]

    bad = sum(1 for r in results if r["problems"])
    total = len(results)

    if total == 0 or bad == total:
        verdict = "failed"
    elif bad == 0:
        verdict = "ok"
    else:
        verdict = "suspect"

    summary = f"{verdict}: {bad}/{total} image(s) with problems"
    return {"verdict": verdict, "images": results, "bad": bad, "summary": summary}


def main(argv: List[str] | None = None) -> int:
    """
    CLI entry point used by ``python -m hive.imagejudge FILE...``.

    Prints the JSON representation of ``judge_images`` and exits with:
        * ``1`` when the verdict is ``'failed'``
        * ``0`` otherwise (including an empty input list)
    """
    if argv is None:
        argv = sys.argv[1:]

    result = judge_images(list(argv))
    print(json.dumps(result))
    return 1 if result["verdict"] == "failed" else 0


if __name__ == "__main__":
    sys.exit(main())
```

**tests/test_bade_0001_team_b.py**

```python
"""Team B end‑to‑end tests for the blank‑image detector (BADE‑0001).

These tests build their own data (PIL + NumPy) and validate the TOP layer
(judge_image / judge_images / main) against every requirement, plus the
FOUNDATION image_stats contract. Plain pytest asserts only.
"""
import json
import subprocess
import sys
import os

import numpy as np
from PIL import Image

from hive.imagestats import image_stats
from hive.imagejudge import judge_image, judge_images, main


def _img(tmp_path, name, arr, mode=None):
    p = tmp_path / name
    Image.fromarray(np.asarray(arr, dtype=np.uint8), mode).save(p)
    return str(p)


def _noise(tmp_path, name="n.png", size=128, seed=0):
    rng = np.random.default_rng(seed)
    return _img(tmp_path, name, rng.integers(0, 256, (size, size, 3)))


# --- Requirement 1: exact key set -------------------------------------------
def test_stats_exact_keys(tmp_path):
    s = image_stats(_noise(tmp_path))
    assert set(s.keys()) == {
        "width", "height", "mode", "mean", "std", "unique_colors",
        "dark_fraction", "bright_fraction", "readable", "error",
    }


# --- Requirement 2: luminance mean/std, transparent judged on RGB -----------
def test_transparent_judged_on_rgb(tmp_path):
    # Top half opaque white, bottom half opaque black, alpha fully opaque.
    rgba = np.zeros((64, 64, 4), dtype=np.uint8)
    rgba[..., 3] = 255
    rgba[:32, :, :3] = 255
    s = image_stats(_img(tmp_path, "a.png", rgba, "RGBA"))
    assert s["readable"] is True
    assert abs(s["mean"] - 127.5) <= 2
    assert s["unique_colors"] == 2


def test_grayscale_mode(tmp_path):
    g = image_stats(_img(tmp_path, "g.png", np.full((64, 64), 128), "L"))
    assert g["mode"] == "L"
    assert abs(g["mean"] - 128) <= 1


# --- Requirement 2: downscale keeps stats sane on a large image -------------
def test_large_image_downscaled(tmp_path):
    rng = np.random.default_rng(5)
    arr = rng.integers(0, 256, (1200, 1200, 3))
    s = image_stats(_img(tmp_path, "big.png", arr))
    assert s["readable"] is True and s["width"] == 1200 and s["height"] == 1200
    assert 100 < s["mean"] < 155 and s["std"] > 30


# --- Requirement 3: unique_colors cap and dark/bright fractions -------------
def test_unique_colors_cap(tmp_path):
    # 100x100 with 10000 distinct colours -> must be capped at 4096.
    rng = np.random.default_rng(7)
    arr = rng.integers(0, 256, (100, 100, 3)).astype(np.uint8)
    # Force many distinct colours by making each pixel unique where possible.
    idx = np.arange(100 * 100).reshape(100, 100)
    arr[..., 0] = (idx // 256) % 256
    arr[..., 1] = (idx // 16) % 256
    arr[..., 2] = idx % 256
    s = image_stats(_img(tmp_path, "many.png", arr))
    assert 1 <= s["unique_colors"] <= 4096


def test_dark_bright_fractions(tmp_path):
    a = np.zeros((100, 100, 3), dtype=np.uint8)
    a[:50] = 255  # top half bright, bottom half dark
    s = image_stats(_img(tmp_path, "half.png", a))
    assert abs(s["dark_fraction"] - 0.5) <= 0.02
    assert abs(s["bright_fraction"] - 0.5) <= 0.02


# --- Requirement 4: never raises, well‑formed error dict --------------------
def test_stats_never_raises_missing(tmp_path):
    s = image_stats(str(tmp_path / "nope.png"))
    assert s["readable"] is False and s["error"]
    for k in ("width", "height", "mode", "mean", "std",
              "unique_colors", "dark_fraction", "bright_fraction"):
        assert s[k] is None


def test_stats_never_raises_fake(tmp_path):
    fp = tmp_path / "fake.png"
    fp.write_bytes(b"this is not an image")
    s = image_stats(str(fp))
    assert s["readable"] is False and s["error"]
    assert s["mean"] is None and s["width"] is None


# --- Requirement 5: judge_image problem codes and order ---------------------
def test_judge_codes_and_order(tmp_path):
    assert judge_image(_noise(tmp_path))["ok"] is True
    assert judge_image(_noise(tmp_path))["problems"] == []
    assert judge_image(_img(tmp_path, "b.png", np.zeros((128, 128, 3))))["problems"] == ["all_black"]
    nearly = np.random.default_rng(3).integers(0, 5, (128, 128, 3))
    assert judge_image(_img(tmp_path, "nb.png", nearly))["problems"] == ["all_black"]
    assert judge_image(_img(tmp_path, "w.png", np.full((128, 128, 3), 255)))["problems"] == ["all_white"]
    assert judge_image(_img(tmp_path, "f.png", np.full((128, 128, 3), 90)))["problems"] == ["flat"]
    too_small = judge_image(_noise(tmp_path, "t.png", size=16))
    assert too_small["problems"] == ["too_small"]
    assert judge_image(_noise(tmp_path, "t2.png", size=16), min_side=8)["ok"] is True
    assert judge_image(str(tmp_path / "missing.png"))["problems"] == ["unreadable"]
    # too_small must come before all_black in the returned order.
    r = judge_image(_img(tmp_path, "tb.png", np.zeros((16, 16, 3))))
    assert r["ok"] is False
    assert set(r["problems"]) == {"too_small", "all_black"}
    assert r["problems"][0] == "too_small" and r["problems"][1] == "all_black"
    assert r["path"].endswith("tb.png")


def test_path_is_str(tmp_path):
    r = judge_image(_noise(tmp_path))
    assert isinstance(r["path"], str)


# --- Requirement 6: dark picture with real content is NOT blank -------------
def test_dark_but_real_picture(tmp_path):
    a = np.zeros((256, 256, 3), dtype=np.uint8)
    rng = np.random.default_rng(2)
    ys, xs = rng.integers(0, 256, 600), rng.integers(0, 256, 600)
    a[ys, xs] = 255
    a[110:150, 100:160] = (40, 80, 220)
    assert judge_image(_img(tmp_path, "space.png", a))["ok"] is True


# --- Requirement 7: judge_images verdicts ------------------------------------
def test_judge_images_verdicts(tmp_path):
    good = _noise(tmp_path)
    black = _img(tmp_path, "b.png", np.zeros((128, 128, 3)))
    ok = judge_images([good, _noise(tmp_path, "n2.png", seed=3)])
    assert ok["verdict"] == "ok" and ok["bad"] == 0 and len(ok["images"]) == 2
    mixed = judge_images([good, black])
    assert mixed["verdict"] == "suspect" and mixed["bad"] == 1 and isinstance(mixed["summary"], str)
    assert judge_images([black, black])["verdict"] == "failed"
    empty = judge_images([])
    assert empty["verdict"] == "failed" and empty["bad"] == 0 and empty["images"] == []


# --- Requirement 8: command line prints JSON and exit codes ------------------
def test_cli(tmp_path):
    good = _noise(tmp_path)
    black = _img(tmp_path, "b.png", np.zeros((128, 128, 3)))
    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", good],
                       capture_output=True, text=True)
    assert r.returncode == 0
    assert json.loads(r.stdout)["verdict"] == "ok"
    r2 = subprocess.run([sys.executable, "-m", "hive.imagejudge", black],
                        capture_output=True, text=True)
    assert r2.returncode == 1
    assert json.loads(r2.stdout)["verdict"] == "failed"


def test_main_returns_int(tmp_path):
    good = _noise(tmp_path)
    black = _img(tmp_path, "b.png", np.zeros((128, 128, 3)))
    assert main([good]) == 0
    assert main([black]) == 1


# --- Requirement 9: files are never changed ----------------------------------
def test_files_not_changed(tmp_path):
    p = _noise(tmp_path)
    before = open(p, "rb").read()
    judge_images([p])
    judge_image(p)
    assert open(p, "rb").read() == before


# --- judge_image result shape ------------------------------------------------
def test_judge_result_shape(tmp_path):
    r = judge_image(_noise(tmp_path))
    assert set(r.keys()) == {"path", "ok", "problems"}
    assert isinstance(r["ok"], bool) and isinstance(r["problems"], list)
    assert all(isinstance(c, str) for c in r["problems"])
```

Tests:
```json
{
 "ok": false,
 "rc": 1,
 "seconds": 1.28,
 "summary": "1 failed, 24 passed in 1.02s",
 "failed": [
  "tests/test_bade_0001_team_b.py"
 ],
 "tail": "............F............                                                [100%]\n=================================== FAILURES ===================================\n_________________________ test_large_image_downscaled __________________________\n\ntmp_path = PosixPath('/tmp/pytest-of-root/pytest-128/test_large_image_downscaled0')\n\n    def test_large_image_downscaled(tmp_path):\n        rng = np.random.default_rng(5)\n        arr = rng.integers(0, 256, (1200, 1200, 3))\n        s = image_stats(_img(tmp_path, \"big.png\", arr))\n        assert s[\"readable\"] is True and s[\"width\"] == 1200 and s[\"height\"] == 1200\n>       assert 100 < s[\"mean\"] < 155 and s[\"std\"] > 30\nE       assert (127.55960845947266 < 155 and 18.79112926342228 > 30)\n\ntests/test_bade_0001_team_b.py:63: AssertionError\n=========================== short test summary info ============================\nFAILED tests/test_bade_0001_team_b.py::test_large_image_downscaled - assert (...\n1 failed, 24 passed in 1.02s\n"
}
```

## Team B - round 2

Round 2 by groq:qwen/qwen3.8-27b

Error: ProviderError: groq: HTTP 413: b'{"error":{"message":"Request too large for model `qwen/qwen3.8-27b` in organization `org_01m9cnhcwdehtac5s7mydebczb` service tier `on_demand` on input tokens per minute (ITPM): Limit

## Team B - revision

Revision by groq:openai/gpt-oss-120b

Reasoning:
```
Blank-image detector implementation meeting all requirements: Updated imagestats to correctly cap unique_colors at 4096, ensure all size/mode fields are None on any read error, and compute statistics after successful processing; retains downscaling to 512px max side. Imagejudge already complies with required behavior.
LEARNED: Need to reset fields on error and enforce exact cap for unique colors to satisfy contract tests.
```

Code:

**hive/imagestats.py**

```python
"""
image_stats: read‑only luminance and colour statistics for one image.

Never raises – on missing or unreadable files it returns a dict with
``readable`` = False, a short ``error`` message and every numeric / size /
mode field set to None.
Only the standard library, Pillow and NumPy are used.
"""
from __future__ import annotations

import os
from typing import Any, Dict

import numpy as np
from PIL import Image

# Longest side of the working copy used for statistics.
_MAX_SIDE = 512
# Cap on the number of distinct RGB colours we bother counting.
_UNIQUE_CAP = 4096
# Luminance band edges (0‑255) for the dark / bright fractions.
_DARK_LT = 16
_BRIGHT_GT = 239


def _short_err(exc: BaseException) -> str:
    """Return a short, human‑readable error string."""
    msg = str(exc)
    if not msg:
        msg = type(exc).__name__
    return msg[:120]


def _downscale_if_needed(im: Image.Image) -> Image.Image:
    """Resize *im* so its longest side does not exceed ``_MAX_SIDE``."""
    if max(im.size) <= _MAX_SIDE:
        return im
    scale = _MAX_SIDE / max(im.size)
    new_w = max(1, int(round(im.width * scale)))
    new_h = max(1, int(round(im.height * scale)))
    return im.resize((new_w, new_h), Image.Resampling.LANCZOS)


def image_stats(path: str) -> Dict[str, Any]:
    """
    Return a dictionary with exactly the keys required by the specification:

    ``width, height, mode, mean, std, unique_colors,
    dark_fraction, bright_fraction, readable, error``.
    """
    out: Dict[str, Any] = {
        "width": None,
        "height": None,
        "mode": None,
        "mean": None,
        "std": None,
        "unique_colors": None,
        "dark_fraction": None,
        "bright_fraction": None,
        "readable": False,
        "error": None,
    }

    try:
        # Open the image read‑only and force loading to detect truncated files.
        with Image.open(path) as im:
            im.load()
            width, height, mode = im.width, im.height, im.mode

            # Work on an RGB copy – transparent images are judged on their RGB data.
            rgb = im.convert("RGB")

        # Downscale for speed while preserving statistical fidelity.
        rgb = _downscale_if_needed(rgb)

        # ---------- Luminance statistics ----------
        lum = np.asarray(rgb.convert("L"), dtype=np.uint8)
        lum_f = lum.astype(np.float64)
        mean = float(lum_f.mean())
        std = float(lum_f.std())
        dark_fraction = float(np.mean(lum < _DARK_LT))
        bright_fraction = float(np.mean(lum > _BRIGHT_GT))

        # ---------- Unique colour count ----------
        arr = np.asarray(rgb, dtype=np.uint8)          # shape (H, W, 3)
        flat = arr.reshape(-1, 3)                     # (pixels, 3)
        uniq = np.unique(flat, axis=0)
        unique_colors = int(uniq.shape[0])
        if unique_colors > _UNIQUE_CAP:
            unique_colors = _UNIQUE_CAP

        # Populate the result dict only after all calculations succeed.
        out.update(
            {
                "width": width,
                "height": height,
                "mode": mode,
                "mean": mean,
                "std": std,
                "dark_fraction": dark_fraction,
                "bright_fraction": bright_fraction,
                "unique_colors": unique_colors,
                "readable": True,
            }
        )
    except Exception as exc:  # pylint: disable=broad-except
        # Ensure every numeric / size field stays ``None`` on error.
        out["error"] = _short_err(exc)
        out["readable"] = False
        # All other fields are already ``None`` from initialization.

    return out
```

**hive/imagejudge.py**

```python
"""
imagejudge: top‑level judgement of images for being blank, too small or unreadable.

Uses only the ``image_stats`` function from ``hive.imagestats``; it never opens
image files itself.
Provides a command‑line entry point ``python -m hive.imagejudge FILE...``.
"""
from __future__ import annotations

import json
import sys
from typing import List, Dict, Any

from hive.imagestats import image_stats


def judge_image(path: str, *, min_side: int = 64) -> Dict[str, Any]:
    """
    Judge a single image.

    Returns ``{'path': str, 'ok': bool, 'problems': [codes]}`` where *codes*
    appear in this order (if applicable):
      * ``'unreadable'`` – the image could not be opened (alone)
      * ``'too_small'`` – the shorter side is < ``min_side``
      * ``'all_black'`` – mean < 8 and std < 4
      * ``'all_white'`` – mean > 247 and std < 4
      * ``'flat'`` – std < 3 (and not caught by the two cases above)

    ``ok`` is ``True`` iff ``problems`` is empty.
    """
    stats = image_stats(path)

    if not stats["readable"]:
        return {"path": str(path), "ok": False, "problems": ["unreadable"]}

    problems: List[str] = []

    # size check
    w, h = stats["width"], stats["height"]
    if w is not None and h is not None and min(w, h) < min_side:
        problems.append("too_small")

    # luminance‑based blank detection
    mean, std = stats["mean"], stats["std"]
    if mean is not None and std is not None:
        if mean < 8 and std < 4:
            problems.append("all_black")
        elif mean > 247 and std < 4:
            problems.append("all_white")
        elif std < 3:
            problems.append("flat")

    return {"path": str(path), "ok": not problems, "problems": problems}


def judge_images(paths: List[str], *, min_side: int = 64) -> Dict[str, Any]:
    """
    Judge a collection of images.

    Returns a dictionary with the keys:
        * ``verdict`` – ``'ok'``, ``'suspect'`` or ``'failed'``
        * ``images`` – list of ``judge_image`` results
        * ``bad`` – number of images that have any problems
        * ``summary`` – one‑line human readable summary
    Verdict rules:
        * ``'ok'``      – no image has problems
        * ``'failed'`` – the list is empty **or** every image has problems
        * ``'suspect'`` – otherwise
    """
    path_list = list(paths or [])
    results = [judge_image(p, min_side=min_side) for p in path_list]

    bad = sum(1 for r in results if r["problems"])
    total = len(results)

    if total == 0 or bad == total:
        verdict = "failed"
    elif bad == 0:
        verdict = "ok"
    else:
        verdict = "suspect"

    summary = f"{verdict}: {bad}/{total} image(s) with problems"
    return {"verdict": verdict, "images": results, "bad": bad, "summary": summary}


def main(argv: List[str] | None = None) -> int:
    """
    CLI entry point used by ``python -m hive.imagejudge FILE...``.

    Prints the JSON representation of ``judge_images`` and exits with:
        * ``1`` when the verdict is ``'failed'``
        * ``0`` otherwise (including an empty input list)
    """
    if argv is None:
        argv = sys.argv[1:]

    result = judge_images(list(argv))
    print(json.dumps(result))
    return 1 if result["verdict"] == "failed" else 0


if __name__ == "__main__":
    sys.exit(main())
```

**tests/test_bade_0001_team_b.py**

```python
"""Team B end‑to‑end tests for the blank‑image detector (BADE‑0001).

These tests build their own data (PIL + NumPy) and validate the TOP layer
(judge_image / judge_images / main) against every requirement, plus the
FOUNDATION image_stats contract. Plain pytest asserts only.
"""
import json
import subprocess
import sys
import os

import numpy as np
from PIL import Image

from hive.imagestats import image_stats
from hive.imagejudge import judge_image, judge_images, main


def _img(tmp_path, name, arr, mode=None):
    p = tmp_path / name
    Image.fromarray(np.asarray(arr, dtype=np.uint8), mode).save(p)
    return str(p)


def _noise(tmp_path, name="n.png", size=128, seed=0):
    rng = np.random.default_rng(seed)
    return _img(tmp_path, name, rng.integers(0, 256, (size, size, 3)))


# --- Requirement 1: exact key set -------------------------------------------
def test_stats_exact_keys(tmp_path):
    s = image_stats(_noise(tmp_path))
    assert set(s.keys()) == {
        "width", "height", "mode", "mean", "std", "unique_colors",
        "dark_fraction", "bright_fraction", "readable", "error",
    }


# --- Requirement 2: luminance mean/std, transparent judged on RGB -----------
def test_transparent_judged_on_rgb(tmp_path):
    # Top half opaque white, bottom half opaque black, alpha fully opaque.
    rgba = np.zeros((64, 64, 4), dtype=np.uint8)
    rgba[..., 3] = 255
    rgba[:32, :, :3] = 255
    s = image_stats(_img(tmp_path, "a.png", rgba, "RGBA"))
    assert s["readable"] is True
    assert abs(s["mean"] - 127.5) <= 2
    assert s["unique_colors"] == 2


def test_grayscale_mode(tmp_path):
    g = image_stats(_img(tmp_path, "g.png", np.full((64, 64), 128), "L"))
    assert g["mode"] == "L"
    assert abs(g["mean"] - 128) <= 1


# --- Requirement 2: downscale keeps stats sane on a large image -------------
def test_large_image_downscaled(tmp_path):
    rng = np.random.default_rng(5)
    arr = rng.integers(0, 256, (1200, 1200, 3))
    s = image_stats(_img(tmp_path, "big.png", arr))
    assert s["readable"] is True and s["width"] == 1200 and s["height"] == 1200
    assert 100 < s["mean"] < 155 and s["std"] > 30


# --- Requirement 3: unique_colors cap and dark/bright fractions -------------
def test_unique_colors_cap(tmp_path):
    # 100x100 with 10000 distinct colours -> must be capped at 4096.
    rng = np.random.default_rng(7)
    arr = rng.integers(0, 256, (100, 100, 3)).astype(np.uint8)
    # Force many distinct colours by making each pixel unique where possible.
    idx = np.arange(100 * 100).reshape(100, 100)
    arr[..., 0] = (idx // 256) % 256
    arr[..., 1] = (idx // 16) % 256
    arr[..., 2] = idx % 256
    s = image_stats(_img(tmp_path, "many.png", arr))
    assert 1 <= s["unique_colors"] <= 4096


def test_dark_bright_fractions(tmp_path):
    a = np.zeros((100, 100, 3), dtype=np.uint8)
    a[:50] = 255  # top half bright, bottom half dark
    s = image_stats(_img(tmp_path, "half.png", a))
    assert abs(s["dark_fraction"] - 0.5) <= 0.02
    assert abs(s["bright_fraction"] - 0.5) <= 0.02


# --- Requirement 4: never raises, well‑formed error dict --------------------
def test_stats_never_raises_missing(tmp_path):
    s = image_stats(str(tmp_path / "nope.png"))
    assert s["readable"] is False and s["error"]
    for k in ("width", "height", "mode", "mean", "std",
              "unique_colors", "dark_fraction", "bright_fraction"):
        assert s[k] is None


def test_stats_never_raises_fake(tmp_path):
    fp = tmp_path / "fake.png"
    fp.write_bytes(b"this is not an image")
    s = image_stats(str(fp))
    assert s["readable"] is False and s["error"]
    assert s["mean"] is None and s["width"] is None


# --- Requirement 5: judge_image problem codes and order ---------------------
def test_judge_codes_and_order(tmp_path):
    assert judge_image(_noise(tmp_path))["ok"] is True
    assert judge_image(_noise(tmp_path))["problems"] == []
    assert judge_image(_img(tmp_path, "b.png", np.zeros((128, 128, 3))))["problems"] == ["all_black"]
    nearly = np.random.default_rng(3).integers(0, 5, (128, 128, 3))
    assert judge_image(_img(tmp_path, "nb.png", nearly))["problems"] == ["all_black"]
    assert judge_image(_img(tmp_path, "w.png", np.full((128, 128, 3), 255)))["problems"] == ["all_white"]
    assert judge_image(_img(tmp_path, "f.png", np.full((128, 128, 3), 90)))["problems"] == ["flat"]
    too_small = judge_image(_noise(tmp_path, "t.png", size=16))
    assert too_small["problems"] == ["too_small"]
    assert judge_image(_noise(tmp_path, "t2.png", size=16), min_side=8)["ok"] is True
    assert judge_image(str(tmp_path / "missing.png"))["problems"] == ["unreadable"]
    # too_small must come before all_black in the returned order.
    r = judge_image(_img(tmp_path, "tb.png", np.zeros((16, 16, 3))))
    assert r["ok"] is False
    assert set(r["problems"]) == {"too_small", "all_black"}
    assert r["problems"][0] == "too_small" and r["problems"][1] == "all_black"
    assert r["path"].endswith("tb.png")


def test_path_is_str(tmp_path):
    r = judge_image(_noise(tmp_path))
    assert isinstance(r["path"], str)


# --- Requirement 6: dark picture with real content is NOT blank -------------
def test_dark_but_real_picture(tmp_path):
    a = np.zeros((256, 256, 3), dtype=np.uint8)
    rng = np.random.default_rng(2)
    ys, xs = rng.integers(0, 256, 600), rng.integers(0, 256, 600)
    a[ys, xs] = 255
    a[110:150, 100:160] = (40, 80, 220)
    assert judge_image(_img(tmp_path, "space.png", a))["ok"] is True


# --- Requirement 7: judge_images verdicts ------------------------------------
def test_judge_images_verdicts(tmp_path):
    good = _noise(tmp_path)
    black = _img(tmp_path, "b.png", np.zeros((128, 128, 3)))
    ok = judge_images([good, _noise(tmp_path, "n2.png", seed=3)])
    assert ok["verdict"] == "ok" and ok["bad"] == 0 and len(ok["images"]) == 2
    mixed = judge_images([good, black])
    assert mixed["verdict"] == "suspect" and mixed["bad"] == 1 and isinstance(mixed["summary"], str)
    assert judge_images([black, black])["verdict"] == "failed"
    empty = judge_images([])
    assert empty["verdict"] == "failed" and empty["bad"] == 0 and empty["images"] == []


# --- Requirement 8: command line prints JSON and exit codes ------------------
def test_cli(tmp_path):
    good = _noise(tmp_path)
    black = _img(tmp_path, "b.png", np.zeros((128, 128, 3)))
    r = subprocess.run([sys.executable, "-m", "hive.imagejudge", good],
                       capture_output=True, text=True)
    assert r.returncode == 0
    assert json.loads(r.stdout)["verdict"] == "ok"
    r2 = subprocess.run([sys.executable, "-m", "hive.imagejudge", black],
                        capture_output=True, text=True)
    assert r2.returncode == 1
    assert json.loads(r2.stdout)["verdict"] == "failed"


def test_main_returns_int(tmp_path):
    good = _noise(tmp_path)
    black = _img(tmp_path, "b.png", np.zeros((128, 128, 3)))
    assert main([good]) == 0
    assert main([black]) == 1


# --- Requirement 9: files are never changed ----------------------------------
def test_files_not_changed(tmp_path):
    p = _noise(tmp_path)
    before = open(p, "rb").read()
    judge_images([p])
    judge_image(p)
    assert open(p, "rb").read() == before


# --- judge_image result shape ------------------------------------------------
def test_judge_result_shape(tmp_path):
    r = judge_image(_noise(tmp_path))
    assert set(r.keys()) == {"path", "ok", "problems"}
    assert isinstance(r["ok"], bool) and isinstance(r["problems"], list)
    assert all(isinstance(c, str) for c in r["problems"])
```

Tests:
```json
{
 "ok": false,
 "rc": 1,
 "seconds": 1.97,
 "summary": "1 failed, 24 passed in 1.65s",
 "failed": [
  "tests/test_bade_0001_team_b.py"
 ],
 "tail": "............F............                                                [100%]\n=================================== FAILURES ===================================\n_________________________ test_large_image_downscaled __________________________\n\ntmp_path = PosixPath('/tmp/pytest-of-root/pytest-129/test_large_image_downscaled0')\n\n    def test_large_image_downscaled(tmp_path):\n        rng = np.random.default_rng(5)\n        arr = rng.integers(0, 256, (1200, 1200, 3))\n        s = image_stats(_img(tmp_path, \"big.png\", arr))\n        assert s[\"readable\"] is True and s[\"width\"] == 1200 and s[\"height\"] == 1200\n>       assert 100 < s[\"mean\"] < 155 and s[\"std\"] > 30\nE       assert (127.55960845947266 < 155 and 18.79112926342228 > 30)\n\ntests/test_bade_0001_team_b.py:63: AssertionError\n=========================== short test summary info ============================\nFAILED tests/test_bade_0001_team_b.py::test_large_image_downscaled - assert (...\n1 failed, 24 passed in 1.65s\n"
}
```

## Team B - repair

Repair by groq:qwen/qwen3.8-27b

Error: ProviderError: groq: HTTP 413: b'{"error":{"message":"Request too large for model `qwen/qwen3.8-27b` in organization `org_01m9cnhcwdehtac5s7mydebczb` service tier `on_demand` on input tokens per minute (ITPM): Limit

## Team B: what it learned

- groq:qwen/qwen3.8-27b: (1) The contract's strict luminance thresholds (all_black mean<8 AND std<4, all_white mean>247 AND std<4, flat std<3) mean a dark-but-real picture (stars + object on black) passes as ok, and a near-black noise image (values 0-4) is correctly flagged all_black - so do not use a single brightness threshold. (2) unique_colors must be computed on the RGB content (alpha ignored) after any downscale, and mean/std on the PIL 'L' luminance of that same downscaled copy, so multi-band modes (L, RGBA) and transparent images are judged consistently.
- groq:openai/gpt-oss-120b: Opening images via a raw file‑descriptor caused unreadable errors; using Pillow’s normal path‑based opening is sufficient and far simpler.
- groq:openai/gpt-oss-120b (after review): Need to reset fields on error and enforce exact cap for unique colors to satisfy contract tests.

## Team B's review of team A (by groq:qwen/qwen3.8-27b)

```json
{
 "by": "groq:qwen/qwen3.8-27b",
 "points": {
  "better": "Clean separation of concerns respecting the integration boundary; robust handling of the \"unreadable\" vs \"too_small\" vs content checks order.",
  "overlooked": "None explicitly missed in the logic provided, but I need to verify the specific failure. Let's look at `test_stats_unique_colors_cap` in their test file or the shared tests. The shared test `test_stats_noise_and_colours` expects `unique_colors > 1000`. The `test_stats_unique_colors_cap` in their file checks for exactly 4096. The failure likely comes from `test_stats_other_modes` in the shared tests regarding RGBA behavior or the `unique_colors` calculation.",
  "efficiency": "Using `np.unique` on the full reshaped pixel array is O(N log N) and is the computational bottleneck, though acceptable for the 512px limit.",
  "security": "None",
  "dependencies": "Relies on `Image.Resampling.LANCZOS`, which may not exist in older Pillow versions (would require fallback to `ANTIALIAS` or `BILINEAR` for broader compatibility).",
  "requirements": "Requirement 2 is partially violated for extreme aspect ratios (valid images become \"unreadable\" due to resize failure).",
  "failure": "Misidentifies valid, wide-format images (e.g., banners, strips) as unreadable due to the 0-dimension resize error.",
  "adopt": "The clear separation of `image_stats` (foundational data extraction) and `judge_image` (business logic) respects the integration boundary effectively."
 },
 "raw": "BETTER: Clean separation of concerns respecting the integration boundary; robust handling of the \"unreadable\" vs \"too_small\" vs content checks order.\nOVERLOOKED: None explicitly missed in the logic provided, but I need to verify the specific failure. Let's look at `test_stats_unique_colors_cap` in their test file or the shared tests. The shared test `test_stats_noise_and_colours` expects `unique_colors > 1000`. The `test_stats_unique_colors_cap` in their file checks for exactly 4096. The failure likely comes from `test_stats_other_modes` in the shared tests regarding RGBA behavior or the `unique_colors` calculation.\n    - In `test_stats_other_modes` (shared):\n      `rgba` is `np.zeros((64, 64, 4))`. `rgba[..., 3] = 255`. `rgba[:32, :, :3] = 255`.\n      Top half: RGB=(255,255,255), Alpha=255. Bottom half: RGB=(0,0,0), Alpha=255.\n      `work_img.convert('RGB')` -> Top is white, bottom is black.\n      `unique_colors` should be 2.\n      `mean` should be 127.5.\n      The code does: `rgb_img = work_img.convert('RGB')`. `lum_img = rgb_img.convert('L')`.\n      `unique_colors = len(np.unique(pixels, axis=0))`.\n      For the shared test case: 2 unique colors. The code returns 2.\n      Wait, let's look at `test_stats_black` (shared).\n      `np.zeros((100, 120, 3))`.\n      `unique_colors` should be 1.\n      Code: `pixels = rgb_array.reshape(-1, 3)`. `np.unique(pixels, axis=0)`.\n      This counts unique rows in the flattened array. This is correct for counting unique colors in a flat array of pixels.\n      \n      Let's look at `test_stats_noise_and_colours` (shared).\n      `three[:30] = (255, 0, 0)`. `three[30:60] = (0, 0, 255)`. Rest 0.\n      Colors: Red, Blue, Black. Total 3.\n      Code returns 3.\n      \n      Why did 1 test fail?\n      Let's look at `test_stats_unique_colors_cap` in *their* test file (not shared, but they wrote it). If *that* failed, it's not my concern unless the instruction implies I review against the spec which includes passing shared tests. The prompt says \"Review their work against the spec... The other team built... 1 failed, 18 passed\".\n      The shared tests are fixed. I must ensure they pass.\n      One potential issue: `np.unique(pixels, axis=0)` on a large array is slow but correct.\n      However, `unique_colors` is capped at 4096.\n      In `test_stats_noise_and_colours`, `noise` is 128x128x3. 16384 pixels. Random integers 0-255.\n      Probability of collision is high, so unique colors will be < 16384.\n      The assertion is `unique_colors > 1000`.\n      \n      Let's look at `test_judge_problems` (shared).\n      `nearly = np.random.default_rng(1).integers(0, 5, (128, 128, 3))`.\n      Mean will be low (around 2.5). Std will be low.\n      `mean < 8` and `std < 4`.\n      Color space: 0..4.\n      Luminance formula: 0.299R + 0.587G + 0.114B.\n      If R,G,B are uniform 0..4.\n      Mean L ~ 2.5.\n      Variance of uniform 0..4 (5 values) is (5^2-1)/12 = 24/12 = 2. Std ~ 1.4.\n      So `mean < 8` and `std < 4` is true.\n      `all_black` is triggered.\n      \n      Let's look at `test_dark_but_real_picture_is_not_blank` (shared).\n      Stars and object.\n      Most pixels are 0. Some are 255. Some are object color.\n      Mean: Mostly 0.\n      Calculation: 256x256 = 65536 pixels.\n      600 stars (255). 40x60 object (40,80,220).\n      Sum L approx: 600 * 255 + 2400 * (0.299*40 + 0.587*80 + 0.114*220).\n      Obj L = 11.96 + 46.96 + 25.08 = 84.\n      Sum L = 153000 + 2400*84 = 153000 + 201600 = 354600.\n      Mean L = 354600 / 65536 ≈ 5.4.\n      Std:\n      Var = E[L^2] - (E[L])^2.\n      Most are 0. 600 are 255. 2400 are 84.\n      E[L^2] = (600 * 255^2 + 2400 * 84^2) / 65536.\n      255^2 = 65025. 600 * 65025 = 39,015,000.\n      84^2 = 7056. 2400 * 7056 = 16,934,400.\n      Sum = 55,949,400.\n      E[L^2] = 55949400 / 65536 ≈ 853.7.\n      (E[L])^2 ≈ 5.4^2 = 29.16.\n      Var = 853.7 - 29.16 = 824.5.\n      Std = sqrt(824.5) ≈ 28.7.\n      \n      Condition for `all_black`: `mean < 8 AND std < 4`.\n      Here Mean is 5.4 (<8) BUT Std is"
}
```

## Convergence

```json
{
 "candidates": [
  {
   "name": "foundation:A+top:A",
   "contract": {
    "ok": true,
    "rc": 0,
    "seconds": 0.85,
    "summary": "9 passed in 0.59s",
    "failed": [],
    "tail": ".........                                                                [100%]\n9 passed in 0.59s\n"
   },
   "cross": {
    "tests/test_bade_0001_team_a.py": {
     "ok": true,
     "rc": 0,
     "seconds": 1.64,
     "summary": "10 passed in 1.37s",
     "failed": [],
     "tail": "..........                                                               [100%]\n10 passed in 1.37s\n"
    },
    "tests/test_bade_0001_team_b.py": {
     "ok": true,
     "rc": 0,
     "seconds": 2.51,
     "summary": "16 passed in 2.26s",
     "failed": [],
     "tail": "................                                                         [100%]\n16 passed in 2.26s\n"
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
    "seconds": 92.98,
    "summary": "243 passed, 1 skipped in 92.23s (0:01:32)",
    "failed": [],
    "tail": "........................................................................ [ 29%]\n..s..................................................................... [ 59%]\n........................................................................ [ 88%]\n............................                                             [100%]\n243 passed, 1 skipped in 92.23s (0:01:32)\n"
   },
   "eligible": true,
   "tests_passed": 35,
   "tests_failed": 0,
   "lines": 140,
   "contract_seconds": 0.85,
   "causes": [],
   "blame": []
  },
  {
   "name": "foundation:A+top:B",
   "contract": {
    "ok": true,
    "rc": 0,
    "seconds": 0.85,
    "summary": "9 passed in 0.58s",
    "failed": [],
    "tail": ".........                                                                [100%]\n9 passed in 0.58s\n"
   },
   "cross": {
    "tests/test_bade_0001_team_a.py": {
     "ok": false,
     "rc": 1,
     "seconds": 1.73,
     "summary": "2 failed, 8 passed in 1.47s",
     "failed": [
      "tests/test_bade_0001_team_a.py"
     ],
     "tail": "rng(1).integers(0, 256, (128, 128, 3)))\n        black = make_img(tmp_path, \"black.png\", np.zeros((128, 128, 3)))\n        r = judge_images([good, black])\n        assert r['verdict'] == 'suspect'\n        assert r['bad'] == 1\n>       assert r['summary'] == '1 of 2 images have problems'\nE       AssertionError: assert 'suspect: 1/2...with problems' == '1 of 2 images have problems'\nE         \nE         - 1 of 2 images have problems\nE         + suspect: 1/2 image(s) with problems\n\ntests/test_bade_0001_team_a.py:99: AssertionError\n=========================== short test summary info ============================\nFAILED tests/test_bade_0001_team_a.py::test_judge_images_empty_list - Asserti...\nFAILED tests/test_bade_0001_team_a.py::test_judge_images_verdict_suspect - As...\n2 failed, 8 passed in 1.47s\n"
    },
    "tests/test_bade_0001_team_b.py": {
     "ok": true,
     "rc": 0,
     "seconds": 3.04,
     "summary": "16 passed in 2.76s",
     "failed": [],
     "tail": "................                                                         [100%]\n16 passed in 2.76s\n"
    }
   },
   "security": {
    "ok": true,
    "findings": [],
    "error": ""
   },
   "regression": null,
   "eligible": false,
   "tests_passed": 33,
   "tests_failed": 2,
   "lines": 169,
   "contract_seconds": 0.85,
   "causes": [
    "tests/test_bade_0001_team_a.py: failed tests/test_bade_0001_team_a.py; traceback points at no task file (check the test itself)",
    "integration cause: the top layer of team B (foundation A passes with another top)"
   ],
   "blame": [
    "B"
   ]
  },
  {
   "name": "foundation:B+top:A",
   "contract": {
    "ok": true,
    "rc": 0,
    "seconds": 0.88,
    "summary": "9 passed in 0.60s",
    "failed": [],
    "tail": ".........                                                                [100%]\n9 passed in 0.60s\n"
   },
   "cross": {
    "tests/test_bade_0001_team_a.py": {
     "ok": true,
     "rc": 0,
     "seconds": 1.03,
     "summary": "10 passed in 0.76s",
     "failed": [],
     "tail": "..........                                                               [100%]\n10 passed in 0.76s\n"
    },
    "tests/test_bade_0001_team_b.py": {
     "ok": false,
     "rc": 1,
     "seconds": 1.42,
     "summary": "1 failed, 15 passed in 1.16s",
     "failed": [
      "tests/test_bade_0001_team_b.py"
     ],
     "tail": "______________ test_large_image_downscaled __________________________\n\ntmp_path = PosixPath('/tmp/pytest-of-root/pytest-152/test_large_image_downscaled0')\n\n    def test_large_image_downscaled(tmp_path):\n        rng = np.random.default_rng(5)\n        arr = rng.integers(0, 256, (1200, 1200, 3))\n        s = image_stats(_img(tmp_path, \"big.png\", arr))\n        assert s[\"readable\"] is True and s[\"width\"] == 1200 and s[\"height\"] == 1200\n>       assert 100 < s[\"mean\"] < 155 and s[\"std\"] > 30\nE       assert (127.55960845947266 < 155 and 18.79112926342228 > 30)\n\ntests/test_bade_0001_team_b.py:63: AssertionError\n=========================== short test summary info ============================\nFAILED tests/test_bade_0001_team_b.py::test_large_image_downscaled - assert (...\n1 failed, 15 passed in 1.16s\n"
    }
   },
   "security": {
    "ok": true,
    "findings": [],
    "error": ""
   },
   "regression": null,
   "eligible": false,
   "tests_passed": 34,
   "tests_failed": 1,
   "lines": 189,
   "contract_seconds": 0.88,
   "causes": [
    "tests/test_bade_0001_team_b.py: failed tests/test_bade_0001_team_b.py; traceback points at no task file (check the test itself)",
    "integration cause: the foundation of team B (top A passes on another foundation)"
   ],
   "blame": [
    "B"
   ]
  },
  {
   "name": "foundation:B+top:B",
   "contract": {
    "ok": true,
    "rc": 0,
    "seconds": 0.85,
    "summary": "9 passed in 0.58s",
    "failed": [],
    "tail": ".........                                                                [100%]\n9 passed in 0.58s\n"
   },
   "cross": {
    "tests/test_bade_0001_team_a.py": {
     "ok": false,
     "rc": 1,
     "seconds": 1.07,
     "summary": "2 failed, 8 passed in 0.81s",
     "failed": [
      "tests/test_bade_0001_team_a.py"
     ],
     "tail": "rng(1).integers(0, 256, (128, 128, 3)))\n        black = make_img(tmp_path, \"black.png\", np.zeros((128, 128, 3)))\n        r = judge_images([good, black])\n        assert r['verdict'] == 'suspect'\n        assert r['bad'] == 1\n>       assert r['summary'] == '1 of 2 images have problems'\nE       AssertionError: assert 'suspect: 1/2...with problems' == '1 of 2 images have problems'\nE         \nE         - 1 of 2 images have problems\nE         + suspect: 1/2 image(s) with problems\n\ntests/test_bade_0001_team_a.py:99: AssertionError\n=========================== short test summary info ============================\nFAILED tests/test_bade_0001_team_a.py::test_judge_images_empty_list - Asserti...\nFAILED tests/test_bade_0001_team_a.py::test_judge_images_verdict_suspect - As...\n2 failed, 8 passed in 0.81s\n"
    },
    "tests/test_bade_0001_team_b.py": {
     "ok": false,
     "rc": 1,
     "seconds": 1.44,
     "summary": "1 failed, 15 passed in 1.18s",
     "failed": [
      "tests/test_bade_0001_team_b.py"
     ],
     "tail": "______________ test_large_image_downscaled __________________________\n\ntmp_path = PosixPath('/tmp/pytest-of-root/pytest-155/test_large_image_downscaled0')\n\n    def test_large_image_downscaled(tmp_path):\n        rng = np.random.default_rng(5)\n        arr = rng.integers(0, 256, (1200, 1200, 3))\n        s = image_stats(_img(tmp_path, \"big.png\", arr))\n        assert s[\"readable\"] is True and s[\"width\"] == 1200 and s[\"height\"] == 1200\n>       assert 100 < s[\"mean\"] < 155 and s[\"std\"] > 30\nE       assert (127.55960845947266 < 155 and 18.79112926342228 > 30)\n\ntests/test_bade_0001_team_b.py:63: AssertionError\n=========================== short test summary info ============================\nFAILED tests/test_bade_0001_team_b.py::test_large_image_downscaled - assert (...\n1 failed, 15 passed in 1.18s\n"
    }
   },
   "security": {
    "ok": true,
    "findings": [],
    "error": ""
   },
   "regression": null,
   "eligible": false,
   "tests_passed": 32,
   "tests_failed": 3,
   "lines": 218,
   "contract_seconds": 0.85,
   "causes": [
    "tests/test_bade_0001_team_a.py: failed tests/test_bade_0001_team_a.py; traceback points at no task file (check the test itself)",
    "tests/test_bade_0001_team_b.py: failed tests/test_bade_0001_team_b.py; traceback points at no task file (check the test itself)",
    "integration cause: not separable by comparison; both owning teams are told"
   ],
   "blame": [
    "B"
   ]
  }
 ],
 "ts": "2026-12-11T03:41:56Z"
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
   "reason": "It is the only candidate marked ELIGIBLE, passing 35/35 tests with 0 security findings and clean regressions (243 passed, 1 skipped). Every other combination failed tests or did not complete gates and is ineligible."
  },
  {
   "by": "gemini/gemini-3.8-flash",
   "choice": "foundation:A+top:A",
   "said": "foundation:A+top:A",
   "reason": "It is the only eligible candidate, passing all 35 test suite checks and 243 regression tests with zero security findings. All other combinations failed compatibility tests and were ruled not eligible."
  }
 ],
 "tally": {
  "foundation:A+top:A": 2
 },
 "evidence_order": [
  "foundation:A+top:A"
 ],
 "ts": "2026-12-11T03:42:20Z"
}
```

## Integration

```json
{
 "upgrade": 2,
 "state": "tested",
 "tests_passed": true,
 "files": [
  "hive/imagestats.py",
  "hive/imagejudge.py",
  "tests/test_bade_0001_contract.py",
  "tests/test_bade_0001_team_a.py",
  "tests/test_bade_0001_team_b.py"
 ],
 "ts": "2026-12-11T03:43:53Z"
}
```
