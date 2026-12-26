#!/usr/bin/env bash
# Boot Redroid (Android in Docker), install a device's LSPosed APK and check it landed.
# Usage: tools/redroid.sh <Device>-Spoofer [apk]   (builds the APK if none is given or found)
# Needs: Linux host with binder (binder_linux module), docker, adb.
# ponytail: install smoke test only; Redroid has no Magisk/LSPosed, so hooks and system.prop aren't exercised.
set -euo pipefail

DEV=${1:?usage: tools/redroid.sh <Device>-Spoofer [apk]}
APK=${2:-}
IMAGE=${REDROID_IMAGE:-redroid/redroid:14.0.0-latest}
PORT=${REDROID_PORT:-5555}
NAME=redroid-spoofer
cd "$(dirname "$0")/.."

[ -d "devices/$DEV/LSPosed" ] || { echo "no such device folder: $DEV" >&2; exit 1; }
PKG=com.mrx7014.$(python3 -c "import json,sys; print(json.load(open('devices.json'))[sys.argv[1]]['package'])" "$DEV")

# Redroid needs binder from the host kernel; Docker Desktop's LinuxKit kernel has none.
if [ "$(uname -s)" = Linux ] && ! grep -q binder /proc/filesystems; then
  sudo modprobe binder_linux devices=binder,hwbinder,vndbinder
fi
docker run --rm --privileged alpine grep -q binder /proc/filesystems || {
  echo "docker host kernel has no binder: run on Linux (modprobe binder_linux) or a VM with it" >&2; exit 1; }

if [ -z "$APK" ]; then
  APK=$(find "devices/$DEV/LSPosed/app/build/outputs/apk/release" -name '*.apk' 2>/dev/null | head -n1)
  if [ -z "$APK" ]; then
    (cd "devices/$DEV/LSPosed" && chmod +x gradlew && ./gradlew assembleRelease)
    APK=$(find "devices/$DEV/LSPosed/app/build/outputs/apk/release" -name '*.apk' | head -n1)
  fi
fi

docker rm -f "$NAME" >/dev/null 2>&1 || true
docker run -d --rm --privileged --name "$NAME" -p "$PORT:5555" "$IMAGE" >/dev/null
trap '[ -n "${KEEP:-}" ] || docker rm -f "$NAME" >/dev/null' EXIT

S=localhost:$PORT
for _ in $(seq 120); do
  adb connect "$S" >/dev/null 2>&1 || true
  [ "$(adb -s "$S" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ] && break
  sleep 2
done
[ "$(adb -s "$S" shell getprop sys.boot_completed | tr -d '\r')" = 1 ] || {
  echo "Redroid didn't boot" >&2; docker logs "$NAME" | tail -50 >&2; exit 1; }

adb -s "$S" install -r "$APK"
adb -s "$S" shell pm path "$PKG" | grep -q package: || { echo "$PKG not installed" >&2; exit 1; }
echo "OK: $PKG installed on $(adb -s "$S" shell getprop ro.build.version.release | tr -d '\r') ($IMAGE)"
[ -z "${KEEP:-}" ] || echo "KEEP set: container $NAME left running, adb -s $S shell"
