# Crossfire

[Watch the 24-second film](https://raw.githubusercontent.com/kutlusoy/dreamer/modernization/werkkzeug3/samples/crossfire/Crossfire.mp4) · [Music and effects](Crossfire.mp3) · [Studio score](Crossfire.json)

![Hangar duel](preview.jpg)

Run from this directory on Linux with GCC, FFmpeg and the [Dreamer SoundFont dependencies](../../docs/instruments.md) plus SciPy.

    g++ -std=c++17 -O2 check.cpp -o /tmp/crossfire-check && /tmp/crossfire-check
    PYTHONPATH=../.. python score.py
    bash render.sh

The checker tests both blade segments against each scheduled contact. The composer overwrites the score and mixed audio. Skip it to keep the released recording. The render script replaces the MP4.

The JSON opens the orchestration in Studio. The standalone C++ renderer supplies the visuals. The 20 times in cues.inc drive strikes, spark bursts, flashes and synthetic impact sounds. The renderer combines ray intersections for curved surfaces and reflected rays for the floor lights with triangle rasterization for coats and hangar structures. Fast movements use two temporal samples. Foot placement, joint bends and cloth motion are procedural approximations.
