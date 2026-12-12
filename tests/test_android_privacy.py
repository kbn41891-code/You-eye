"""Creator's rule (2026-12-11): the phone app never listens or watches on its own. It holds no microphone or camera
permission; voice goes through Android's own speech pop-up, only when the mic button is tapped."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_no_microphone_or_camera_permission():
    m = (ROOT / "android/app/src/main/AndroidManifest.xml").read_text()
    for perm in ("RECORD_AUDIO", "CAMERA", "CAPTURE_AUDIO_OUTPUT", "FOREGROUND_SERVICE_MICROPHONE",
                 "FOREGROUND_SERVICE_CAMERA"):
        assert perm not in m, f"{perm} needs the creator's explicit approval first"


def test_webview_never_grants_media():
    src = "\n".join(p.read_text() for p in (ROOT / "android/app/src/main/java").rglob("*.java"))
    assert "onPermissionRequest" not in src and not re.search(r"\.grant\(", src)
