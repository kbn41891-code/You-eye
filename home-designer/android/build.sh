#!/bin/bash
# Builds the test app: ./build.sh <out folder>. DEBUG=1 makes one that can be inspected. Needs Java 17+, ANDROID_HOME with platform 34 and build-tools 34.0.0, and the internet for two files on the first run.
set -euo pipefail
A=$(cd "$(dirname "$0")" && pwd); W=$(dirname "$A"); O=$(mkdir -p "$1" && cd "$1" && pwd); T="$ANDROID_HOME/build-tools/34.0.0"; J="$ANDROID_HOME/platforms/android-34/android.jar"; X="$O/work"
rm -rf "$X"; mkdir -p "$X"/{assets/www,classes,dex,gen}
[ -s "$O/three.min.js" ] || curl -fsSL https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js -o "$O/three.min.js"
[ -s "$O/figtree.woff2" ] || curl -fsSL https://cdn.jsdelivr.net/npm/@fontsource-variable/figtree@5/files/figtree-latin-wght-normal.woff2 -o "$O/figtree.woff2"
cp "$O/three.min.js" "$O/figtree.woff2" "$X/assets/www/"; cp "$A/grab.js" "$X/assets/"
for f in $(grep -o '<script src="[a-z]*\.js"' "$W/index.html" | cut -d'"' -f2); do cp "$W/$f" "$X/assets/www/"; done
cp -r "$W/voice" "$X/assets/www/"; rm -f "$X/assets/www/voice/"*.{md,py,cjs}
echo "@font-face{font-family:Figtree;src:url(figtree.woff2) format('woff2');font-weight:300 900}" > "$X/assets/www/font.css"
sed -e 's#https://fonts.googleapis.com/css2[^"]*#font.css#' -e '/rel="preconnect"/d' -e 's#https://cdnjs[^"]*three.min.js#three.min.js#' "$W/index.html" > "$X/assets/www/index.html"
! grep -nE '(src|href)="https?:' "$X/assets/www/index.html"
"$T/aapt2" compile --dir "$A/res" -o "$X/res.zip"
"$T/aapt2" link ${DEBUG:+--debug-mode} -o "$X/a.apk" -I "$J" --manifest "$A/AndroidManifest.xml" -A "$X/assets" --java "$X/gen" "$X/res.zip"
javac -nowarn -parameters -source 17 -target 17 -cp "$J" -d "$X/classes" $(find "$A/java" "$X/gen" -name '*.java') 2>&1 | grep -v 'Picked up\|warning' || true
"$T/d8" --release --lib "$J" --min-api 26 --output "$X/dex" $(find "$X/classes" -name '*.class')
(cd "$X/dex" && zip -q "$X/a.apk" classes.dex)
"$T/zipalign" -f 4 "$X/a.apk" "$X/b.apk"
"$T/apksigner" sign --ks "$A/test-signing.jks" --ks-pass pass:testing --out "$O/HomeBuilderTest.apk" "$X/b.apk"
"$T/apksigner" verify "$O/HomeBuilderTest.apk"; ls -l "$O/HomeBuilderTest.apk"
