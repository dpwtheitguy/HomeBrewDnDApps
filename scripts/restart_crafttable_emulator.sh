#!/usr/bin/env bash
# Restart the saved AVD and reopen its desktop mirror; never wipe user data.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
serial="${1:-emulator-5582}"
case "$serial" in
  emulator-5582) avd=armory_qa_api29; port=5582 ;;
  emulator-5584) avd=armory_api29; port=5584 ;;
  *) echo "Use emulator-5582 (visible workshop) or emulator-5584 (QA)." >&2; exit 2 ;;
esac
adb_bin="${ADB:-adb}"
local_tools="$root/.cache/android-tools"
mkdir -p "$root/outputs"
previous_boot=""
if "$adb_bin" -s "$serial" get-state >/dev/null 2>&1; then
  previous_boot="$("$adb_bin" -s "$serial" shell cat /proc/sys/kernel/random/boot_id 2>/dev/null | tr -d '\r')"
  "$adb_bin" -s "$serial" reboot
else
  nohup env ANDROID_AVD_HOME="$local_tools/avds" "$local_tools/sdk/emulator/emulator" \
    -avd "$avd" -port "$port" -no-window -no-audio -gpu swiftshader_indirect -no-snapshot \
    >"$root/outputs/$serial.log" 2>&1 </dev/null &
fi
ready=false
for ((attempt=0; attempt<90; attempt++)); do
  boot="$("$adb_bin" -s "$serial" shell cat /proc/sys/kernel/random/boot_id 2>/dev/null | tr -d '\r' || true)"
  completed="$("$adb_bin" -s "$serial" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)"
  if [[ "$completed" == 1 && -n "$boot" && "$boot" != "$previous_boot" ]]; then ready=true; break; fi
  sleep 2
done
if [[ "$ready" != true ]]; then echo "Emulator did not finish booting; saved data was not cleared." >&2; exit 1; fi
"$adb_bin" -s "$serial" shell input keyevent KEYCODE_WAKEUP
"$adb_bin" -s "$serial" shell wm dismiss-keyguard
if ! "$adb_bin" -s "$serial" shell pm path org.kahns.crafttable | tr -d '\r' | rg -q '^package:'; then
  "$adb_bin" -s "$serial" install -r "$root/builds/kahns-crafttable-latest-debug.apk"
fi
"$adb_bin" -s "$serial" shell am start -W -n org.kahns.crafttable/.MainActivity
printf 'Crafttable reopened on %s; its saved workshop is retained.\n' "$serial"
if ! pgrep -f "scrcpy --serial $serial " >/dev/null; then
  # Keep the GUI in the calling session; detached child processes may be reaped
  # by the desktop agent after a short-lived orchestration command completes.
  exec "$local_tools/scrcpy/scrcpy" --serial "$serial" --no-audio --always-on-top \
    --window-title "Kahn’s Crafttable — Android" --window-x 100 --window-y 100 \
    --window-width 1200 --window-height 750
fi
