#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -f "$work/duel"; rmdir "$work"' EXIT
g++ -std=c++17 -O3 -march=native duel.cpp -o "$work/duel"
"$work/duel" | ffmpeg -y -v error -stats -f rawvideo -s 800x450 -pix_fmt rgb24 -r 24 -i - -i Crossfire.mp3 -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p -c:a aac -b:a 224k -movflags +faststart Crossfire.mp4
