#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/$1"
export PYTHONPATH=../..
case "$1" in
  first-light) title=First-Light; fx='aecho=0.8:0.88:43|79|127:0.16|0.11|0.07,loudnorm=I=-16:TP=-1.5:LRA=14,afade=t=out:st=41:d=2' ;;
  black-tide) title=Black-Tide; fx='aecho=0.8:0.88:47|87|137:0.15|0.1|0.08,loudnorm=I=-15:TP=-1.5:LRA=14,afade=t=out:st=56:d=3' ;;
  *) exit 2 ;;
esac
python compose.py
ffmpeg -loglevel error -y -i raw.wav -af "$fx" -ar 48000 "$title.wav"
ffmpeg -loglevel error -y -i "$title.wav" -b:a 256k "$title.mp3"
