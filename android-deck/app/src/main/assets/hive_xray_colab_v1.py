# Hive X-Ray Engine v1.1 — Google Colab
# Analyze only APKs you own or are authorized to inspect.
# Paste this whole file into one Colab cell and run it, then pick the .apk when asked.
# v1.1: JADX is pinned to a version that exists (v1.5.7); the old "latest/jadx-1.5.1.zip" address gave 404.
!apt-get -qq update
!apt-get -qq install -y default-jre-headless wget unzip
!wget -q -O /content/jadx.zip https://github.com/skylot/jadx/releases/download/v1.5.7/jadx-1.5.7.zip
!unzip -oq /content/jadx.zip -d /content/jadx
!chmod +x /content/jadx/bin/jadx

from google.colab import files
import os, subprocess, zipfile, json, datetime

if not os.path.exists("/content/jadx/bin/jadx"):
    raise RuntimeError("JADX did not download or unpack. Check the internet connection of this Colab and run again.")

uploaded = files.upload()
apk_names = [n for n in uploaded if n.lower().endswith(".apk")]
if not apk_names:
    raise ValueError("No .apk file uploaded.")

apk = apk_names[0]
now = datetime.datetime.now(datetime.timezone.utc)
stamp = now.strftime("%Y%m%d_%H%M%S")
out = f"/content/xray_output_{stamp}"
os.makedirs(out, exist_ok=True)

cmd = ["/content/jadx/bin/jadx", "-d", out, "--show-bad-code", apk]
result = subprocess.run(cmd, text=True, capture_output=True)
report = {
    "apk": os.path.basename(apk),
    "timestamp_utc": now.isoformat().replace("+00:00", "Z"),
    "jadx_version": "1.5.7",
    "command": "jadx -d <output> --show-bad-code <apk>",
    "return_code": result.returncode,
    "stdout": result.stdout[-12000:],
    "stderr": result.stderr[-12000:],
    "note": "JADX produces Java-like source from DEX. It does not guarantee recovery of original source or comments. "
            "A non-zero return code with output files usually means some methods could not be decompiled.",
}
with open(os.path.join(out, "xray_report.json"), "w") as f:
    json.dump(report, f, indent=2)

zip_path = out + ".zip"
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
    for root, dirs, names in os.walk(out):
        for name in names:
            full = os.path.join(root, name)
            z.write(full, os.path.relpath(full, out))
files.download(zip_path)
print(json.dumps({k: v for k, v in report.items() if k not in ("stdout", "stderr")}, indent=2))
