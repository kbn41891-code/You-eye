#!/usr/bin/env bash
# Run from any directory inside a GitHub Codespace or Linux development shell.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ANDROID_HOME="${ANDROID_HOME:-$HOME/android-sdk}"
export ANDROID_HOME ANDROID_SDK_ROOT="$ANDROID_HOME"
export PATH="$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$PATH"

echo "== Server and adult-agent tests =="
cd "$ROOT/server"
npm ci
npm test
node --test ../social/adult-agents.test.js ../social/adult-props.test.js

echo "== JavaScript syntax checks =="
node --check ../social/room.js
node --check ../social/adult-agents.js
node --check ../social/adult-props.js
node --check ../page/site/body/whole.js
node --check ../page/site/body/fig.js
node --check src/room.js

echo "== Assemble Android app =="
cd "$ROOT/android"
bash get.sh
python3 mkapp.py
python3 ../social/mksocial.py www

BUILD_TOOLS="$ANDROID_HOME/build-tools/35.0.0"
ANDROID_JAR="$ANDROID_HOME/platforms/android-35/android.jar"
export BUILD_TOOLS ANDROID_JAR

KEY="$HOME/.face2face-debug.jks"
if [ ! -s "$KEY" ]; then
  keytool -genkeypair -v -keystore "$KEY" -storepass android -keypass android \
    -alias face2face -keyalg RSA -keysize 2048 -validity 10000 \
    -dname "CN=Face2Face Debug,O=Face2Face,C=US"
fi

OUT="$ROOT/FaceToFace-debug.apk"
KEY="$KEY" PASS=android bash build.sh "arm64-v8a armeabi-v7a" "$OUT"
"$BUILD_TOOLS/apksigner" verify --verbose "$OUT"
"$BUILD_TOOLS/apksigner" verify --print-certs "$OUT"

echo
echo "SUCCESS: $OUT"
echo "This is a debug-signed APK. It will not update an installation signed with a different key."
