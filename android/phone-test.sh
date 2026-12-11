#!/bin/bash
# Install the app on the emulator, open it, and fail if it crashes, freezes ("isn't responding"),
# or never shows its own screen. Used by CI. A test that only checks the process is alive is not enough:
# version 1.7 passed that while a "not responding" box covered the screen.
set -u
APK="$1"; OUT=phone-test; mkdir -p "$OUT"
adb install -r "$APK" > "$OUT/install.txt" 2>&1 || { cat "$OUT/install.txt"; exit 1; }
# Let the emulator settle first, so a slow system UI is not mistaken for our app.
for i in $(seq 1 30); do [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ] && break; sleep 2; done
sleep 20
adb shell pm grant com.youeye.hive android.permission.POST_NOTIFICATIONS 2>/dev/null || true
adb shell am broadcast -a android.intent.action.CLOSE_SYSTEM_DIALOGS >/dev/null 2>&1 || true
adb logcat -c
# The widget runs in the same process as the app: act as if it was placed on the home screen and booted,
# so its code runs too (version 1.8 crashed here on a real Android 16 phone).
adb shell am broadcast -a android.appwidget.action.APPWIDGET_UPDATE -n com.youeye.hive/.HiveWidget --eia appWidgetIds 1 > "$OUT/widget.txt" 2>&1
adb shell am broadcast -a android.intent.action.BOOT_COMPLETED -n com.youeye.hive/.BootReceiver >> "$OUT/widget.txt" 2>&1 || true
sleep 5
adb shell am start -W -n com.youeye.hive/.MainActivity > "$OUT/start.txt" 2>&1
fail=0
for t in 5 15 30 45; do
  sleep $(( t - ${prev:-0} )); prev=$t
  adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1
  adb shell cat /sdcard/ui.xml > "$OUT/ui-$t.xml" 2>/dev/null
  adb exec-out screencap -p > "$OUT/screen-$t.png" 2>/dev/null
  if grep -qiE "Hive (isn.t responding|keeps stopping|has stopped)" "$OUT/ui-$t.xml"; then echo "at ${t}s: Hive dialog on screen"; fail=1; fi
done
adb shell pidof com.youeye.hive > "$OUT/pid.txt" 2>&1
adb shell dumpsys activity exit-info com.youeye.hive > "$OUT/exit-info.txt" 2>&1
adb logcat -d > "$OUT/logcat.txt"
grep -E "FATAL EXCEPTION|ANR in com.youeye|AndroidRuntime" "$OUT/logcat.txt" | head -80 > "$OUT/problems.txt"
cat "$OUT/start.txt"; echo "--- pid:"; cat "$OUT/pid.txt"; echo "--- problems:"; cat "$OUT/problems.txt"
echo "--- last screen text:"; grep -oE 'text="[^"]+"' "$OUT/ui-45.xml" | head -20
grep -qE "FATAL EXCEPTION|ANR in com.youeye" "$OUT/logcat.txt" && fail=1
grep -q "reason=6 (ANR)\|reason=4 (APP CRASH" "$OUT/exit-info.txt" && { echo "exit-info records an ANR or crash"; fail=1; }
[ -s "$OUT/pid.txt" ] || { echo "app not running"; fail=1; }
# Our own screen must be showing: the splash ("version"), the Hugging Face page, or the hive app.
grep -qE 'package="com.youeye.hive"' "$OUT/ui-45.xml" || { echo "Hive's screen is not in front"; fail=1; }
[ $fail = 0 ] || { echo "APP CRASHED, FROZE OR IS NOT SHOWING"; exit 1; }
echo "app is running and showing its own screen"
