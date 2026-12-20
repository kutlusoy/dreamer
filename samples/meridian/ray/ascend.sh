#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -s ocean.ppm || ! -s space.ppm ]]; then python textures.py; fi
work=$(mktemp -d)
trap 'rm -f "$work/ascend" "$work/video.mp4"; rmdir "$work"' EXIT
flags=()
output=Ascend.mp4
fog=0.011
if [[ ${1:-} == night ]]; then
  python night.py
  flags=(-DNIGHT_SKY)
  output=Ascend-night.mp4
  fog=0
fi
g++ -DASCEND "${flags[@]}" -O3 -march=native -fopenmp trace.cpp -o "$work/ascend"
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-2}
"$work/ascend" -1 "$fog" 0.42 | ffmpeg -v error -stats -y -f rawvideo -s 960x540 -pix_fmt rgb24 -r 24 -i - -c:v libx264 -preset veryfast -crf 17 -pix_fmt yuv420p "$work/video.mp4"
ffmpeg -v error -y -i "$work/video.mp4" -i Ascend.wav -c:v copy -c:a aac -b:a 256k -movflags +faststart "$output"
