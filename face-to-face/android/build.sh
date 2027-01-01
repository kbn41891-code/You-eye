# build.sh <abis> <out.apk>
set -e; cd "$(dirname "$0")"; B=${BUILD_TOOLS:?folder with aapt2, zipalign, apksigner}/; J=${ANDROID_JAR:?path to android.jar}; q(){ grep -v "Picked up\|^warning\|^Note" || true; }
[ -d lib/vosk ] || { mkdir -p lib/vosk lib/jna; unzip -qo dl/vosk.aar -d lib/vosk; unzip -qo dl/jna.aar -d lib/jna; }
[ -d a/ear ] || { mkdir -p a; unzip -qo dl/model.zip -d a; mv a/vosk-model* a/ear; }
rm -rf out a/www; cp -r ${WWW:-www} a/www; cp grab.js a/; mkdir -p out/c out/z out/r
$B/aapt2 compile --dir res -o out/res.zip; $B/aapt2 link -o out/u.apk -I $J --manifest AndroidManifest.xml -A a --java out/r -0 mp4 out/res.zip
javac -nowarn -source 8 -target 8 -cp $J:lib/vosk/classes.jar:lib/jna/classes.jar -d out/c $(find src out/r -name '*.java') > out/javac.txt 2>&1 || { grep -A2 error out/javac.txt; echo THE CODE DID NOT COMPILE; exit 1; }
rm -f out/z/classes.dex; java -cp dl/r8.jar com.android.tools.r8.D8 --release --min-api 26 --lib $J --output out/z $(find out/c -name '*.class') lib/vosk/classes.jar lib/jna/classes.jar 2>&1 | q
[ -s out/z/classes.dex ] || { echo NO DEX; exit 1; }
for x in $1; do mkdir -p out/z/lib/$x; cp lib/vosk/jni/$x/libvosk.so lib/jna/jni/$x/libjnidispatch.so out/z/lib/$x/; [ -d "${AI:-none}/$x" ] && cp "$AI/$x"/*.so out/z/lib/$x/; done
(cd out/z && zip -qr ../u.apk classes.dex lib); $B/zipalign -f 4 out/u.apk out/a.apk; $B/apksigner sign --ks ${KEY:?path to the signing key} --ks-pass pass:${PASS:?set PASS to the key password} --out $2 out/a.apk 2>&1 | q; $B/apksigner verify $2 2>&1 | q; $B/aapt2 dump badging $2 | egrep "^package|permission|native"; ls -la $2
