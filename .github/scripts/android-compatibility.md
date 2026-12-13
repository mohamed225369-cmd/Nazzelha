# Published Android compatibility check

Independent diagnostic for existing release v0.6.0, Android API 29–35. No build, signing, application source or public release change. Inputs are verified by SHA-256, signature, version, minSdk and ABI. The native x86_64 test APK comes from the successful workflow at the exact release source commit.

Each x86_64 emulator separately reports:

1. Fresh installation of the exact published signed ARM64 APK, and a lightweight launch check. Neither test initializes the native media engine.
2. Actual signed upgrade v0.5.9 to v0.6.0 using adb install -r, and a lightweight launch check, even when clean launch fails. A missing ARM64 ABI on the emulator is explicitly recorded as unsupported, not a successful installation.
3. Fresh installation and full smoke of the matching x86_64 build: bundled engine version, navigation, themes, share import, optional floating icon start/stop.

The first diagnostic run found that ARM64 translation on several x86_64 emulator images accepted APK installation but could not start the ARM64 FFmpeg-linked engine (ELF architecture mismatch). That translation problem is why engine checks now always use the native x86_64 build. Install, launch, upgrade and runtime results are reported separately; unexpected failures are not suppressed. A successful native x86_64 smoke is not proof of ARM64 engine operation. Android 10 on a real ARM64 device such as Samsung A51 remains unverified. No actual external media download is tested. All diagnostic logs/screenshots are retained. The native input artifact expires 2027-03-03; refresh pinned inputs for subsequent releases.