"""Shared contract tests for BADE task: blank-image detector (both teams must pass these; neither may edit them)."""
import json
import subprocess
import sys

import numpy as np
from PIL import Image

from hive.imagejudge import judge_image, judge_images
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


# ---- v2 (after the final review of upgrade #2: Manus found these; the spec was at fault for the third) ----
def test_path_objects_and_bad_inputs(tmp_path):
    from pathlib import Path
    r = judge_image(Path(noise(tmp_path)))
    assert isinstance(r["path"], str) and r["ok"] is True
    json.dumps(judge_images([Path(tmp_path / "missing.png")]))   # must be JSON-serialisable
    for bad in (None, 42, object(), b"\0bad", str(tmp_path)):   # never raises, whatever it is given
        s = image_stats(bad)
        assert s["readable"] is False and s["error"]
        assert judge_image(bad)["problems"] == ["unreadable"]


def test_sparse_content_rule(tmp_path):
    """Real content = at least 0.1% of pixels differ from the median luminance by 48 or more. A dark picture with it is never blank;
    without it, 10 stray bright pixels in 512x512 do not stop a black picture being all_black."""
    a = np.zeros((512, 512, 3))
    a[np.arange(10) * 40, np.arange(10) * 40] = 255
    assert judge_image(img(tmp_path, "ten.png", a))["problems"] == ["all_black"]
    b = np.zeros((512, 512, 3))
    idx = np.arange(300)
    b[(idx * 37) % 512, (idx * 101) % 512] = 255   # 300 stars = 0.11% of pixels
    assert judge_image(img(tmp_path, "stars.png", b))["ok"] is True
    w = np.full((512, 512, 3), 255)
    w[(idx * 37) % 512, (idx * 101) % 512] = 0   # dark marks on white count too
    assert judge_image(img(tmp_path, "ink.png", w))["ok"] is True


def test_luminance_comes_from_the_source_mode(tmp_path):
    p = tmp_path / "y.tif"
    Image.new("YCbCr", (64, 64), (0, 0, 0)).save(p)   # Y=0: black luminance, though not black once made RGB
    s = image_stats(str(p))
    assert s["mean"] < 1 and s["dark_fraction"] == 1.0
    assert judge_image(str(p))["problems"] == ["all_black"]
