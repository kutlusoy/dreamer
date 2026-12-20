#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -s ocean.ppm || ! -s space.ppm ]]; then python textures.py; fi
g++ -O3 -march=native -fopenmp trace.cpp -o trace
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-2}
./trace -1 "${FOG:-0.016}" "${BLOOM:-0.38}" |
ffmpeg -v error -stats -y -f rawvideo -s 960x540 -pix_fmt rgb24 -r 24 -i - \
  -ss 20 -i ../Overture.wav -t 12 -af 'afade=t=in:d=0.45,afade=t=out:st=10.6:d=1.4' \
  -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p -c:a aac -b:a 160k \
  -movflags +faststart Meridian-ray.mp4
