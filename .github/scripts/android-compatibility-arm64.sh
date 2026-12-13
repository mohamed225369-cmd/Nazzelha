#!/usr/bin/env bash
set -euo pipefail
MODE="$1"
OUT="$(realpath -m "$2")"
ASSETS="$(realpath "$3")"
PACKAGE=com.clipshelf.app
mkdir -p "$OUT"
capture() {
  adb logcat -d -v threadtime > "$OUT/logcat.txt" 2>&1 || true
  adb logcat -d -b crash > "$OUT/crash.txt" 2>&1 || true
  adb shell dumpsys package "$PACKAGE" > "$OUT/package.txt" 2>&1 || true
  adb exec-out screencap -p > "$OUT/screen.png" 2>/dev/null || true
}
trap capture EXIT
if adb shell pm path "$PACKAGE" 2>/dev/null | grep -q '^package:'; then
  adb uninstall "$PACKAGE" | tee "$OUT/uninstall.txt"
  grep -xq Success "$OUT/uninstall.txt"
fi
adb logcat -c
install_apk() {
  local apk="$1" log="$2"; shift 2
  adb install "$@" "$apk" 2>&1 | tee "$OUT/$log"
  grep -xq Success "$OUT/$log"
}
check_version() {
  adb shell dumpsys package "$PACKAGE" > "$OUT/$2"
  grep -Eq "versionCode=$1([[:space:]]|$)" "$OUT/$2"
}
if [[ "$MODE" == clean ]]; then
  # The install result is recorded before starting any activity or engine.
  set +e
  adb install "$ASSETS/current-arm64.apk" > "$OUT/install.txt" 2>&1
  rc=$?
  set -e
  cat "$OUT/install.txt"
  if [[ "$rc" -ne 0 ]]; then
    if ! adb shell getprop ro.product.cpu.abilist | grep -qw arm64-v8a &&
       grep -Eq 'INSTALL_FAILED_NO_MATCHING_ABIS|INSTALL_FAILED_CPU_ABI_INCOMPATIBLE' "$OUT/install.txt"; then
      echo "UNSUPPORTED EMULATOR ABI" > "$OUT/install-result.txt"
      exit 77
    fi
    echo "FAIL" > "$OUT/install-result.txt"
    exit 1
  fi
  grep -xq Success "$OUT/install.txt"
  check_version 15 current-package.txt
  echo "PASS" > "$OUT/install-result.txt"
elif [[ "$MODE" == upgrade ]]; then
  install_apk "$ASSETS/previous-arm64.apk" previous-install.txt
  check_version 14 previous-package.txt
  install_apk "$ASSETS/current-arm64.apk" update-install.txt -r
  check_version 15 current-package.txt
  echo "PASS" > "$OUT/install-result.txt"
else
  exit 2
fi
# Separate launch result: do not initialize yt-dlp or FFmpeg here.
adb shell am start -W -n "$PACKAGE/.MainActivity" | tee "$OUT/launch.txt"
grep -Eq '^Status:[[:space:]]+ok' "$OUT/launch.txt"
sleep 5
adb shell pidof "$PACKAGE" | tee "$OUT/pid.txt"
grep -Eq '[0-9]' "$OUT/pid.txt"
adb logcat -d -b crash > "$OUT/crash.txt"
if grep -E "Process: $PACKAGE([, ]|$)" "$OUT/crash.txt"; then
  echo "FAIL" > "$OUT/launch-result.txt"
  exit 1
fi
echo "PASS" > "$OUT/launch-result.txt"
