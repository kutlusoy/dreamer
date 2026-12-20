#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -f "$work/city"; rmdir "$work"' EXIT
g++ -std=c++17 -O3 -march=native city.cpp -o "$work/city"
"$work/city" | ffmpeg -y -loglevel error -stats -f rawvideo -pix_fmt rgb24 -s 768x432 -r 24 -i - -i Switchback.mp3 -c:v libx264 -preset veryfast -b:v 2350k -maxrate 2900k -bufsize 4800k -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart Switchback.mp4
