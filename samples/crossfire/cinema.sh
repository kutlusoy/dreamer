#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -f "$work/cinema"; rmdir "$work"' EXIT
g++ -DCINEMA -std=c++17 -O3 -march=native duel.cpp -o "$work/cinema"
"$work/cinema" | ffmpeg -y -v error -stats -f rawvideo -s 1152x480 -pix_fmt rgb24 -r 24 -i - -i Cinema.mp3 -vf "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='C R O S S F I R E':fontsize=52:fontcolor=0xffddb5:x=(w-tw)/2:y=(h-th)/2:alpha='clip((t-27.62)*5,0,1)*clip((29.96-t)*2,0,1)'" -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p -c:a aac -b:a 224k -movflags +faststart Cinema.mp4
