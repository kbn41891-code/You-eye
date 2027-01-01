# fetches the pieces too big or not ours to keep here: speech model and libraries (Vosk, JNA), and the D8 compiler
set -e; cd "$(dirname "$0")"; mkdir -p dl; g(){ [ -s "dl/$1" ] || curl -fL -o "dl/$1" "$2"; }
g vosk.aar https://maven.aliyun.com/repository/central/com/alphacephei/vosk-android/0.3.47/vosk-android-0.3.47.aar
g jna.aar https://maven.aliyun.com/repository/central/net/java/dev/jna/jna/5.13.0/jna-5.13.0.aar
g model.zip https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
g r8.jar https://dl.google.com/android/maven2/com/android/tools/r8/8.5.35/r8-8.5.35.jar
# the helper's sentence model (all-MiniLM-L6-v2, Apache 2.0); then: python3 mkapp.py, node helper/pack.js www, cp www/helper/sayings.bin dl/, and mkapp.py again
g wits.onnx https://hf-mirror.com/Xenova/all-MiniLM-L6-v2/resolve/main/onnx/model_quantized.onnx
g vocab.txt https://hf-mirror.com/Xenova/all-MiniLM-L6-v2/resolve/main/vocab.txt
