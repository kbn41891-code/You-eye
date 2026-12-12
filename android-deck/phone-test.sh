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
adb shell pm grant com.youeye.deck android.permission.POST_NOTIFICATIONS 2>/dev/null || true
adb shell am broadcast -a android.intent.action.CLOSE_SYSTEM_DIALOGS >/dev/null 2>&1 || true
adb logcat -c
# The widget's background-check call (which crashed 1.8 on Android 16) also runs on the app's first start,
# so this test covers it. (The shell may not send widget or boot broadcasts itself: Android refuses them.)
adb shell am start -W -n com.youeye.deck/.MainActivity > "$OUT/start.txt" 2>&1
fail=0
for t in 5 15 30 45; do
  sleep $(( t - ${prev:-0} )); prev=$t
  adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1
  adb shell cat /sdcard/ui.xml > "$OUT/ui-$t.xml" 2>/dev/null
  adb exec-out screencap -p > "$OUT/screen-$t.png" 2>/dev/null
  if grep -qiE "Command Deck (isn.t responding|keeps stopping|has stopped)" "$OUT/ui-$t.xml"; then echo "at ${t}s: Command Deck dialog on screen"; fail=1
  elif grep -qiE "isn.t responding" "$OUT/ui-$t.xml"; then
    # The emulator's own system or another app froze (seen on slow CI machines): tap Wait, bring Command Deck back.
    echo "at ${t}s: $(grep -oiE 'text="[^"]*isn.t responding"' "$OUT/ui-$t.xml" | head -1) (not Command Deck): tapping Wait"
    b=$(grep -oE 'text="Wait"[^>]*bounds="\[[0-9]+,[0-9]+\]\[[0-9]+,[0-9]+\]"' "$OUT/ui-$t.xml" | grep -oE '[0-9]+' | tail -4 | tr '\n' ' ')
    set -- $b; [ $# = 4 ] && adb shell input tap $(( ($1 + $3) / 2 )) $(( ($2 + $4) / 2 ))
    sleep 3; adb shell am start -n com.youeye.deck/.MainActivity >/dev/null 2>&1
  fi
done
# Final look after any system dialogs were dismissed.
sleep 10
adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1
adb shell cat /sdcard/ui.xml > "$OUT/ui-final.xml" 2>/dev/null
adb exec-out screencap -p > "$OUT/screen-final.png" 2>/dev/null
grep -qiE "Command Deck (isn.t responding|keeps stopping|has stopped)" "$OUT/ui-final.xml" && { echo "final: Command Deck dialog on screen"; fail=1; }
adb shell pidof com.youeye.deck > "$OUT/pid.txt" 2>&1
adb shell dumpsys activity exit-info com.youeye.deck > "$OUT/exit-info.txt" 2>&1
adb logcat -d > "$OUT/logcat.txt"
# On a freeze, keep Android's own report of what every thread was doing (the main thread's stack shows the cause).
adb root >/dev/null 2>&1; sleep 2
adb shell 'ls /data/anr/ 2>/dev/null' > "$OUT/anr-files.txt" 2>&1
for f in $(adb shell 'ls /data/anr/ 2>/dev/null' | tr -d '\r' | grep -E '^(anr_|traces)'); do adb shell "cat /data/anr/$f" > "$OUT/$f.txt" 2>/dev/null; done
uptime > "$OUT/host-load.txt"; nproc >> "$OUT/host-load.txt"
grep -E "FATAL EXCEPTION|ANR in com.youeye.deck|AndroidRuntime" "$OUT/logcat.txt" | head -80 > "$OUT/problems.txt"
cat "$OUT/start.txt"; echo "--- pid:"; cat "$OUT/pid.txt"; echo "--- problems:"; cat "$OUT/problems.txt"
echo "--- last screen text:"; grep -oE 'text="[^"]+"' "$OUT/ui-final.xml" | head -20
# Only Command Deck's own crashes count (the test tool, uiautomator, sometimes crashes by itself: run 48791053247).
grep -A2 "FATAL EXCEPTION" "$OUT/logcat.txt" | grep -q "Process: com.youeye.deck" && { echo "Command Deck crashed"; fail=1; }
grep -q "ANR in com.youeye.deck" "$OUT/logcat.txt" && { echo "Command Deck froze"; fail=1; }
grep -q "reason=6 (ANR)\|reason=4 (APP CRASH" "$OUT/exit-info.txt" && { echo "exit-info records an ANR or crash"; fail=1; }
[ -s "$OUT/pid.txt" ] || { echo "app not running"; fail=1; }
# Our own screen must be showing: the deck page.
grep -qE 'package="com.youeye.deck"' "$OUT/ui-final.xml" || { echo "Command Deck screen is not in front"; fail=1; }
[ $fail = 0 ] || { echo "APP CRASHED, FROZE OR IS NOT SHOWING"; exit 1; }
echo "app is running and showing its own screen"
# Deck-specific: the bundled page must have loaded (its buttons are on screen).
grep -q "Save Colab X-Ray script" "$OUT/ui-final.xml" || { echo "deck page did not load"; exit 1; }
echo "deck page loaded"
