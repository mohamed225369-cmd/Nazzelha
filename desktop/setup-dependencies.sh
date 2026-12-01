#!/usr/bin/env sh
set -eu
# Debian/Ubuntu only. Other distros: install FFmpeg with your package manager.
if ! command -v apt-get >/dev/null 2>&1; then
  echo "Install ffmpeg and ffprobe using your distribution's package manager."
  exit 1
fi
sudo apt-get update
sudo apt-get install ffmpeg
echo "For Deno, use https://docs.deno.com/runtime/getting_started/installation/ and ensure deno is on PATH."
echo "Restart Nazzelha after setup."
