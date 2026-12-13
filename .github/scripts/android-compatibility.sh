#!/usr/bin/env bash
set -euo pipefail
API="$1"
OUT="$(realpath -m "$2")"
ASSETS="$(realpath "$3")"
PACKAGE=com.clipshelf.app
mkdir -p "$OUT"
MODE="not-yet-selected"
UPGRADE="not-run"
trap 'rc=$?; {
  echo "API: $API"
  echo "Mode: $MODE"
  echo "Official ARM64 upgrade: $UPGRADE"
  echo "Exit code: $rc"
} | tee "$OUT/result.txt"
if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
  printf "### Android API %s\n\n- Package tested: %s\n- Official ARM64 upgrade: %s\n- Exit code: %s\n" "$API" "$MODE" "$UPGRADE" "$rc" >> "$GITHUB_STEP_SUMMARY"
fi' EXIT

adb wait-for-device
adb shell getprop > "$OUT/device-properties.txt"
adb shell getprop ro.build.version.sdk | tr -d '\r' | tee "$OUT/api.txt"
grep -qx "$API" "$OUT/api.txt"
adb shell getprop ro.product.cpu.abilist | tr -d '\r' | tee "$OUT/abi.txt"
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard || true
# Prefer the unchanged, signed, published ARM64 APK. A native x86_64 image
# with no ARM64 translation is an emulator limitation, not a device result.
if grep -qw arm64-v8a "$OUT/abi.txt"; then
  MODE="official signed ARM64 APK"
  APK="$ASSETS/current-arm64.apk"
  ABI="arm64-v8a"
else
  set +e
  adb install "$ASSETS/current-arm64.apk" > "$OUT/arm64-install-attempt.txt" 2>&1
  result=$?
  set -e
  cat "$OUT/arm64-install-attempt.txt"
  if grep -xq Success "$OUT/arm64-install-attempt.txt"; then
    # An inconsistent reported ABI list is not proof of translation.
    # Record the surprising install; test the native build for runtime.
    adb uninstall "$PACKAGE"
    echo "ARM64 package installation accepted; ARM64 runtime ABI not advertised." >> "$OUT/arm64-install-attempt.txt"
  elif grep -Eq 'INSTALL_FAILED_NO_MATCHING_ABIS|INSTALL_FAILED_CPU_ABI_INCOMPATIBLE' "$OUT/arm64-install-attempt.txt"; then
    echo "Official ARM64 package cannot run on this x86 emulator (ABI mismatch)." >> "$OUT/arm64-install-attempt.txt"
  else
    echo "Unexpected official APK install failure (exit $result). Do not hide it with a fallback."
    exit 1
  fi
  MODE="same-commit native x86_64 test APK; ARM64 runtime unverified"
  APK="$ASSETS/native-x86_64.apk"
  ABI="x86_64"
fi
bash .github/scripts/android-compatibility-smoke.sh "$APK" "$OUT/clean" 0 "$ABI"
if [[ "$ABI" == arm64-v8a ]]; then
  UPGRADE="failed or incomplete"
  mkdir -p "$OUT/upgrade"
  adb uninstall "$PACKAGE" | tee "$OUT/upgrade/uninstall.txt"
  adb install "$ASSETS/previous-arm64.apk" 2>&1 | tee "$OUT/upgrade/previous-install.txt"
  grep -xq Success "$OUT/upgrade/previous-install.txt"
  adb shell dumpsys package "$PACKAGE" > "$OUT/upgrade/previous-package.txt"
  grep -Eq 'versionCode=14([[:space:]]|$)' "$OUT/upgrade/previous-package.txt"
  # Do not force downgrade or clear application data.
  adb install -r "$ASSETS/current-arm64.apk" 2>&1 | tee "$OUT/upgrade/update-install.txt"
  grep -xq Success "$OUT/upgrade/update-install.txt"
  adb shell dumpsys package "$PACKAGE" > "$OUT/upgrade/current-package.txt"
  grep -Eq 'versionCode=15([[:space:]]|$)' "$OUT/upgrade/current-package.txt"
  adb logcat -c
  adb shell am start -W -n "$PACKAGE/.MainActivity" | tee "$OUT/upgrade/launch.txt"
  grep -Eq '^Status:[[:space:]]+ok' "$OUT/upgrade/launch.txt"
  sleep 5
  adb shell pidof "$PACKAGE" | tee "$OUT/upgrade/pid.txt"
  grep -Eq '[0-9]' "$OUT/upgrade/pid.txt"
  adb logcat -d -b crash > "$OUT/upgrade/crash.txt"
  ! grep -E "Process: $PACKAGE([, ]|$)" "$OUT/upgrade/crash.txt"
  adb exec-out screencap -p > "$OUT/upgrade/screen.png"
  UPGRADE="PASS: published v0.5.9 to v0.6.0, adb install -r"
else
  UPGRADE="not tested: ARM64 runtime unsupported by emulator"
fi
echo "PASS: compatibility smoke completed for $MODE"
