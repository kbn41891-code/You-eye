#!/bin/bash
# Install the app on the emulator, open it, and fail if it crashes or stops responding. Used by CI.
set -u
APK="$1"; OUT=phone-test; mkdir -p "$OUT"
adb install -r "$APK" > "$OUT/install.txt" 2>&1 || { cat "$OUT/install.txt"; exit 1; }
adb logcat -c
adb shell am start -W -n com.youeye.hive/.MainActivity > "$OUT/start.txt" 2>&1
sleep 40
adb shell pidof com.youeye.hive > "$OUT/pid.txt" 2>&1
adb exec-out screencap -p > "$OUT/screen.png" 2>/dev/null
adb logcat -d > "$OUT/logcat.txt"
grep -E "FATAL EXCEPTION|ANR in com.youeye|AndroidRuntime|com.youeye.hive" "$OUT/logcat.txt" | head -80 > "$OUT/problems.txt"
cat "$OUT/start.txt"; echo "--- pid:"; cat "$OUT/pid.txt"; echo "--- problems:"; cat "$OUT/problems.txt"
if grep -qE "FATAL EXCEPTION|ANR in com.youeye" "$OUT/logcat.txt" || [ ! -s "$OUT/pid.txt" ]; then
  echo "APP CRASHED OR STOPPED RESPONDING"; exit 1
fi
echo "app is running"
