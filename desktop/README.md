# Nazzelha Desktop 0.1.1

All-in-one portable x86-64 release for Windows 10/11 and modern glibc Linux desktops (built on Ubuntu 22.04; other distros not guaranteed). Extract the entire archive. Start Nazzelha.exe on Windows or ./Nazzelha on Linux (do not move the executable away from its accompanying files). Windows builds are unsigned and may trigger SmartScreen. Verify the SHA-256 file before opening. Linux requires a graphical desktop.

Features: official yt-dlp engine, public single videos/Reels/Shorts from YouTube, Instagram, TikTok and Facebook, strict URL validation, actual source format IDs, video+audio/video-only/audio-only modes, MP3 conversion with FFmpeg, output folder selection, per-stream progress/cancel, dark/light theme. No browser cookies, private content, playlist/batch support, or desktop auto-updater in this version. Live extractor support depends on the platform and link; download only authorized media.

All required media tools are included in the same archive: yt-dlp, FFmpeg, FFprobe and Deno. No separate setup script, Python installation, system PATH modification, admin permission or package manager is required. Extract the entire archive into one directory, then start the app. Keep its tools/ and _internal/ directories alongside the executable. If any tool is missing, extract the official archive again rather than downloading random binaries. The package uses its bundled tools exclusively.

Source development (Python 3.12 + Tk): python fetch_engine.py; python -m unittest discover -v; python app.py. Packaging: python -m pip install pyinstaller==6.22.3; python package.py (Linux needs xvfb).

See THIRD_PARTY.md and tools/licenses for exact upstream versions, corresponding source/build references and notices. This release is separate from Android's release stream and must not replace its latest update manifest.

CI gates: pinned upstream hashes and tool version checks, source unit tests, extracted-package GUI startup, Deno JavaScript execution, actual local fixture download, MP3 conversion and separate video/audio stream merging, media stream verification via bundled FFprobe, then desktop-only GitHub release. No system media tool is installed or used by CI. Live third-party extractor behavior still requires authorized media testing.