# Bundled independent command-line tools

Nazzelha runs these unmodified executables as separate processes. License texts and notices from the upstream archives are retained in tools/licenses. No system-wide installation is performed.

- yt-dlp 2026.11.23: https://github.com/yt-dlp/yt-dlp/releases/tag/2026.11.23 ; source https://github.com/yt-dlp/yt-dlp/tree/2026.11.23 . See upstream THIRD_PARTY_LICENSES.txt for official frozen executable dependencies.
- FFmpeg and FFprobe N-129419-gf45a79f629: yt-dlp's static GPL builds, https://github.com/yt-dlp/FFmpeg-Builds/releases/tag/autobuild-2026-12-01-04-42 . FFmpeg source: https://github.com/FFmpeg/FFmpeg/tree/f45a79f629 . Exact build scripts, patches and external library source recipes: https://github.com/yt-dlp/FFmpeg-Builds/tree/autobuild-2026-12-01-04-42 . The -buildconf output and upstream archive notices identify build configuration and third-party libraries. Corresponding source and build instructions are available at these upstream locations without charge. GPL terms apply to the FFmpeg binaries; their distribution does not restrict recipients' GPL rights.
- Deno v2.9.8: https://github.com/denoland/deno/releases/tag/v2.9.8 ; source, license and dependency manifests https://github.com/denoland/deno/tree/v2.9.8 .
- Python, Tcl/Tk and PyInstaller runtime: see upstream license files included by the packaging tool and https://pyinstaller.org/en/stable/license.html .

The SHA-256 digests of the exact upstream binary downloads are pinned in fetch_engine.py. Keep the upstream notices, source references, and licenses with redistributions. If an upstream asset is retired, update the pinned version and hash together, and rerun all tests.