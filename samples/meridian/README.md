# Meridian
Run from samples/meridian in the Dreamer checkout.
On Linux install Dreamer's Python requirements, scipy, Pillow, DejaVu Sans, g++, FFmpeg, FluidSynth and TimGM6mb as the default GM bank. Run from this directory.

    python sky.py
    bash video.sh
    PYTHONPATH=../.. python music.py
    ffmpeg -y -i flight.mp4 -i mix.wav -c:v copy -c:a aac -b:a 256k -movflags +faststart Meridian.mp4

Meridian.json holds the editable score. Skip music.py to preserve Studio edits and use a Studio WAV export in place of mix.wav for the final command. This omits the added room impulse and warp sounds. The movie uses the separate flight.cpp renderer in place of the project's placeholder scenes. Edit frame() for camera cues and ship() for geometry.
