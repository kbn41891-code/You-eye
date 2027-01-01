# The engine for the AI that lives on the phone: llama.cpp (MIT) at , built for 64-bit phones.
# sh engine.sh <llama.cpp folder> <Android NDK folder> <output folder>; then build the app with AI=<output folder> sh build.sh ...
set -e; L=$1; N=$2; O=$3/arm64-v8a; B=$3/work; T=$N/toolchains/llvm/prebuilt/linux-x86_64
cmake -G Ninja -S "$L" -B "$B" -DCMAKE_TOOLCHAIN_FILE=$N/build/cmake/android.toolchain.cmake -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-28 -DANDROID_STL=c++_shared -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON -DGGML_BACKEND_DL=ON -DGGML_CPU_ALL_VARIANTS=ON -DGGML_NATIVE=OFF -DGGML_OPENMP=OFF -DLLAMA_CURL=OFF
ninja -C "$B" llama-server; mkdir -p "$O"; cp "$B/bin/llama-server" "$O/libllama-server.so"; cp -L "$B"/bin/*.so "$O/"; cp $T/sysroot/usr/lib/aarch64-linux-android/libc++_shared.so "$O/"; $T/bin/llvm-strip "$O"/*.so
