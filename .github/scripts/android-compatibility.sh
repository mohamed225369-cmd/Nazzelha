#!/usr/bin/env bash
set -euo pipefail
API="$1"
OUT="$(realpath -m "$2")"
ASSETS="$(realpath "$3")"
PACKAGE=com.clipshelf.app
mkdir -p "$OUT"
CLEAN="not run"
LAUNCH="not run"
UPGRADE="not run"
UPGRADE_LAUNCH="not run"
NATIVE="not run"
finish() {
  rc=$?
  {
    echo "API: $API"
    echo "Official ARM64 clean install: $CLEAN"
    echo "Official ARM64 clean launch: $LAUNCH"
    echo "Official ARM64 upgrade: $UPGRADE"
    echo "Official ARM64 upgrade launch: $UPGRADE_LAUNCH"
    echo "Native x86_64 runtime: $NATIVE"
    echo "Native ARM64 engine: NOT TESTED (x86_64 emulator)"
    echo "Exit code: $rc"
  } | tee "$OUT/result.txt"
  if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
    printf '### Android API %s\n\n' "$API" >> "$GITHUB_STEP_SUMMARY"
    sed 's/^/- /' "$OUT/result.txt" >> "$GITHUB_STEP_SUMMARY"
  fi
}
trap finish EXIT
adb wait-for-device
adb shell getprop > "$OUT/device-properties.txt"
adb shell getprop ro.build.version.sdk | tr -d '\r' | tee "$OUT/api.txt"
grep -qx "$API" "$OUT/api.txt"
adb shell getprop ro.product.cpu.abilist | tr -d '\r' | tee "$OUT/abi.txt"
adb shell getprop ro.product.cpu.abi | tr -d '\r' | tee "$OUT/primary-abi.txt"
grep -qx x86_64 "$OUT/primary-abi.txt"
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard || true
# Run child processes with their own strict shell settings; preserve all outcomes
# even when an earlier diagnostic fails.
set +e
bash .github/scripts/android-compatibility-arm64.sh clean "$OUT/official-clean" "$ASSETS"
clean_rc=$?
set -e
if [[ -f "$OUT/official-clean/install-result.txt" ]]; then
  CLEAN="$(cat "$OUT/official-clean/install-result.txt")"
else
  CLEAN="FAIL or incomplete"
fi
if [[ "$CLEAN" == PASS ]]; then
  LAUNCH="FAIL or incomplete"
  [[ ! -f "$OUT/official-clean/launch-result.txt" ]] || LAUNCH="$(cat "$OUT/official-clean/launch-result.txt")"
fi
upgrade_rc=0
if [[ "$clean_rc" -eq 77 ]]; then
  UPGRADE="not tested: emulator does not support ARM64"
else
  # Attempt the signed upgrade even if clean launch failed.
  set +e
  bash .github/scripts/android-compatibility-arm64.sh upgrade "$OUT/official-upgrade" "$ASSETS"
  upgrade_rc=$?
  set -e
  UPGRADE="FAIL or incomplete"
  [[ ! -f "$OUT/official-upgrade/install-result.txt" ]] || UPGRADE="$(cat "$OUT/official-upgrade/install-result.txt")"
  if [[ "$UPGRADE" == PASS ]]; then
    UPGRADE_LAUNCH="FAIL or incomplete"
    [[ ! -f "$OUT/official-upgrade/launch-result.txt" ]] || UPGRADE_LAUNCH="$(cat "$OUT/official-upgrade/launch-result.txt")"
  fi
fi
# Test the same-commit native x86_64 engine on every API, never run the
# ARM64 engine through the emulator's translation layer.
if adb shell pm path "$PACKAGE" 2>/dev/null | grep -q '^package:'; then
  adb uninstall "$PACKAGE" | tee "$OUT/before-native-uninstall.txt"
  grep -xq Success "$OUT/before-native-uninstall.txt"
fi
set +e
bash .github/scripts/android-compatibility-smoke.sh "$ASSETS/native-x86_64.apk" "$OUT/native-x86_64" 0 x86_64
native_rc=$?
set -e
if [[ "$native_rc" -eq 0 ]]; then NATIVE="PASS"; else NATIVE="FAIL ($native_rc)"; fi
# A documented lack of emulator ABI is not an app pass or a failure.
# Every unexpected install/launch/upgrade/runtime failure still fails the job.
if [[ ( "$clean_rc" -eq 0 || "$clean_rc" -eq 77 ) && "$upgrade_rc" -eq 0 && "$native_rc" -eq 0 ]]; then
  exit 0
fi
exit 1
