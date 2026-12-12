# SpoofingCollection
<img src="assets/banner.jpg">

A collection of Magisk root modules and LSPosed (Xposed) modules for spoofing Android device fingerprints (manufacturer, model, build props, etc.) to appear as different devices.

> **Note (updated Dec 2026):** All spoofed values now come from real firmware dumps via `devices.json` — see [Device Profiles](#device-profiles-devicesjson).

Each sub-project targets a specific device profile and ships two components:

1. **Magisk Module** — patches `build.prop` / `system.prop` at boot via Magisk's module system.
2. **LSPosed Module** — an Xposed hook (loaded through LSPosed) that intercepts and overrides device-identifying API calls (`Build.MODEL`, `Build.MANUFACTURER`, etc.) at runtime, for apps that read these values programmatically instead of relying on system properties alone.

## Included Device Profiles
<!-- devices:start -->
| Folder | Target Device | Package |
|---|---|---|
| `S26Ultra-Spoofer` | Samsung Galaxy S26 Ultra | `com.mrx7014.s26uspoofer` |
| `OnePlus15-Spoofer` | OnePlus 15 | `com.mrx7014.oplus15spoofer` |
| `TabS10Ultra-Spoofer` | Samsung Galaxy Tab S10 Ultra | `com.mrx7014.tabs10uspoofer` |
| `Pixel10ProXL-Spoofer` | Google Pixel 10 Pro XL | `com.mrx7014.p10xlspoofer` |
| `PixelTablet-Spoofer` | Google Pixel Tablet | `com.mrx7014.gpxtabletspoofer` |
| `Xiaomi17ProMax-Spoofer` | Xiaomi 17 Pro Max | `com.mrx7014.x17pmspoofer` |
| `Nothing4aPro-Spoofer` | Nothing 4a Pro | `com.mrx7014.n4apspoofer` |
| `Xiaomi15-Spoofer` | Xiaomi 15 | `com.mrx7014.x15spoofer` |
| `Xiaomi15Ultra-Spoofer` | Xiaomi 15 Ultra | `com.mrx7014.x15uspoofer` |
| `Xiaomi15T-Spoofer` | Xiaomi 15T | `com.mrx7014.x15tspoofer` |
| `Xiaomi15TPro-Spoofer` | Xiaomi 15T Pro | `com.mrx7014.x15tpspoofer` |
| `Xiaomi17-Spoofer` | Xiaomi 17 | `com.mrx7014.x17spoofer` |
| `Xiaomi17Ultra-Spoofer` | Xiaomi 17 Ultra | `com.mrx7014.x17uspoofer` |
| `Xiaomi17T-Spoofer` | Xiaomi 17T | `com.mrx7014.x17tspoofer` |
| `Xiaomi17TPro-Spoofer` | Xiaomi 17T Pro | `com.mrx7014.x17tpspoofer` |
| `Xiaomi18Pro-Spoofer` | Xiaomi 18 Pro | `com.mrx7014.x18pspoofer` |
| `Xiaomi18ProMax-Spoofer` | Xiaomi 18 Pro Max | `com.mrx7014.x18pmspoofer` |
| `PocoF9Pro-Spoofer` | POCO F9 Pro | `com.mrx7014.pf9pspoofer` |
| `PocoF9Ultra-Spoofer` | POCO F9 Ultra | `com.mrx7014.pf9uspoofer` |
| `Leitzphone-Spoofer` | Leica Leitzphone powered by Xiaomi | `com.mrx7014.leitzspoofer` |
| `Pixel11Pro-Spoofer` | Pixel 11 Pro | `com.mrx7014.p11pspoofer` |
| `Pixel11ProXL-Spoofer` | Pixel 11 Pro XL | `com.mrx7014.p11xlspoofer` |
| `Pixel11ProFold-Spoofer` | Pixel 11 Pro Fold | `com.mrx7014.p11fspoofer` |
<!-- devices:end -->

## Repository Structure

Each device folder follows the same layout:

```
<Device>-Spoofer/
├── Module/                          # Magisk module
│   ├── META-INF/com/google/android/
│   │   ├── update-binary
│   │   └── updater-script
│   ├── customize.sh
│   ├── module.prop
│   └── system.prop
└── LSPosed/                         # Xposed/LSPosed module (Android Studio project)
    ├── app/
    │   ├── src/main/
    │   │   ├── java/com/mrx7014/.../*.java   # Hook entry point
    │   │   ├── assets/xposed_init             # Xposed module registration
    │   │   ├── res/                            # Standard Android resources
    │   │   └── AndroidManifest.xml
    │   ├── build.gradle
    │   └── proguard-rules.pro
    ├── build.gradle
    ├── settings.gradle
    ├── gradle.properties
    ├── gradlew / gradlew.bat
    └── gradle/wrapper/
```

## Device Profiles (`devices.json`)

All spoofed values live in [`devices.json`](devices.json). `Module/system.prop` and the LSPosed hook classes are generated from it — edit `devices.json`, never the generated files:

```bash
python3 tools/generate.py
```

**Adding a device:** add an entry to `devices.json` (`title`, `package`, `class`, `module`, and either a `dump` target or manual `props`), then run `tools/fetch_profiles.py` (if it has a `dump`) and `tools/generate.py`. The folder, Magisk module, LSPosed project and README table are generated; CI picks the device up from `devices.json`.

Profiles with a `dump` entry are taken from real firmware dumps on [dumps.tadiphone.dev](https://dumps.tadiphone.dev): `tools/fetch_profiles.py` reads the device's `build.prop` files and replicates what `init` does at boot (partition load order, Xiaomi per-SKU odm props, `ro.product.*` source order, derived `ro.build.fingerprint`), so the values match `getprop` on the real device. To refresh them:

```bash
python3 tools/fetch_profiles.py /tmp/dump-cache devices.json && python3 tools/generate.py
```

- `"approximate": false` — every value comes from one real release build.
- `"approximate": true` — either no dump exists yet (only manufacturer/brand/model/device/name, filled in by hand), or the regional SKU file had to be taken from another region's ROM, so the fingerprint was never released as-is.

What goes where:
- **Magisk** (system-wide, also visible to native code): only identity props — `ro.product.*` (system/system_ext/product), `marketname`, `cert`, `mod_device`, `*_for_attestation`. Vendor/odm, board and build/fingerprint props stay real, because HALs and OTA rely on them.
- **LSPosed** (only in the apps you scope): everything in the profile — `Build.*` fields including `FINGERPRINT`, `BOARD`, `HARDWARE`, `BOOTLOADER`, `USER`/`HOST`/`TIME`, `SOC_*`, `VERSION.INCREMENTAL`/`SECURITY_PATCH`; every prop through `SystemProperties.get/getInt/getLong`; the device and Bluetooth name (`Settings` `device_name`/`bluetooth_name`, `BluetoothAdapter.getName()`, default: marketname or title, override with `device_name` in `devices.json`); `build.prop`/`default.prop` opened as a file (`FileInputStream`/`FileReader`/`RandomAccessFile`/`java.nio.file.Files`) get a copy with the profile's values; `getprop <key>`, `getprop` and `cat …build.prop` started via `Runtime.exec`/`ProcessBuilder` return the profile's values too. Don't scope Google Play Services: a foreign fingerprint there conflicts with Play Integrity fixes.
- **Derived** (no dump has them, they come from the bootloader): `ro.hardware` (`qcom` on Qualcomm, codename on Pixel) and `ro.bootloader` (AP version on Samsung, `unknown` on Qualcomm OEMs).

Still visible: anything read from native code (`__system_property_get`, `fopen`) for non-identity props, shell pipelines, and — not spoofable by props at all — hardware key attestation, GPU (`GL_RENDERER`), `/proc/cpuinfo`, screen, sensors, `Build.VERSION.SDK_INT`.

## Releases

Every CI run uploads each device's APK and Magisk zip as build artifacts. Pushing a tag `v*` (e.g. `git tag v1.1.0 && git push origin v1.1.0`) also publishes them all as a GitHub Release.

## Testing in Redroid

`tools/redroid.sh <Device>-Spoofer [apk]` starts [Redroid](https://github.com/remote-android/redroid-doc) (Android 14 in Docker), installs the APK (building it if needed) and checks that the package is there. CI runs it for every device. It needs a Linux host whose kernel has binder (`sudo modprobe binder_linux devices=binder,hwbinder,vndbinder`, the module ships in `linux-modules-extra-$(uname -r)`). Docker Desktop on macOS has no binder, so use a Linux VM there. `KEEP=1` leaves the container running (`adb -s localhost:5555 shell`), and `REDROID_IMAGE` picks another Android version.

Redroid has no Magisk/LSPosed, so this only checks that the APK installs, not the hooks or `system.prop`.

## Requirements
- Rooted Android device with **Magisk**
- **LSPosed** framework installed (Zygisk or a compatible LSPosed build)
- Android Studio / Gradle for building the LSPosed APKs from source

## Installation
**Magisk module:**
1. Download `<Device>-Spoofer-Magisk-<version>.zip` from the GitHub Actions artifacts, or zip the contents of `Module/` yourself (not the `Module` folder itself).
2. Flash the zip via Magisk Manager → Modules → Install from storage.
3. Reboot.

**LSPosed module:**
1. Download `<Device>-Spoofer-<version>.apk` from the GitHub Actions artifacts, or build it with `./gradlew assembleRelease`.
2. Install the APK on your device.
3. Enable it inside the LSPosed Manager app and select the target scope (system framework / specific apps).
4. Reboot or force-stop the scoped apps for the hook to take effect.

## Notes
- Each module is scoped to a single device profile — install only the one matching the identity you want to spoof.
- The Magisk module changes persistent system properties; the LSPosed module additionally hooks runtime API calls for apps that don't rely solely on system properties.
- **Recent improvements (Dec 2026)**: LSPosed now rebuilds `http.agent` / User-Agent after spoofing (closes early-cached Dalvik UA leak), derives `ro.boot.hardware` / `ro.boot.bootloader` / `ro.boot.hardware.sku` (and Xiaomi `ro.boot.hwc`), clears foreign manufacturer property namespaces (e.g. no `ro.oplus.*` when spoofing Xiaomi), prefers in-memory `memfd` for fake `build.prop` files (avoids cache/.spoofer traces), extracts more manufacturer-specific props from dumps, selects the closest matching Android version props by `SDK_INT` when multiple dumps are available, hides the module package from `PackageManager.getInstalledPackages` / `getInstalledApplications`, makes `Build.Partition.getFingerprint()` consistent with `Build.FINGERPRINT`, spoofs `Build.SKU`/`ODM_SKU` and `getRadioVersion()`, hooks `PackageManager.hasSystemFeature` (adds target Pixel/Samsung features, hides foreign), spoofs `GLES20.glGetString(GL_RENDERER)` and `Sensor.getName`/`getVendor` by brand, extends file spoofing to `/proc/cpuinfo` and `/sys/devices/soc0/*`, aligns `File.length`/`lastModified` for prop files, properly hooks `SystemProperties.find` (API 30+), filters vendor-specific codecs from `MediaCodecList` (including `getCodecInfoAt`), spoofs `InputDevice.getName` by brand, and serves the full `getprop` sed script via memfd when possible, and derives missing `ro.soc.model` / `ro.soc.manufacturer` from `ro.board.platform`, expands package hiding to `getPackageInfo`/`getApplicationInfo`/`queryIntentActivities`/`resolveActivity`, and slightly reduces reported codec count.
- **Limitations**: This does **not** bypass Play Integrity / SafetyNet / strong device attestation. Apps that rely on those will still detect the real device. Use dedicated solutions (Play Integrity Fix, Tricky Store, etc.) for that. Native code, hardware behavior (screen, sensors, GPU renderer), and `Build.VERSION.SDK_INT` remain real.
- Use on your own device only, and be aware that spoofing device identity may violate the terms of service of some apps or services.

## License
Specify a license here (e.g., MIT) if you intend to open-source this publicly.


## Redroid (multi-device on a server)

Generate a `docker-compose.redroid.yml` with one service per profile:

```bash
python3 tools/redroid/generate_compose.py
docker compose -f docker-compose.redroid.yml up -d
```

See `tools/redroid/README.md` for details. For browser access run `python3 tools/redroid/generate_web.py` and `docker compose -f docker-compose.web.yml up -d` (dashboard on :8080).
