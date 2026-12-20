# Crossfire • Cinema

[Watch the 30-second widescreen cut](https://raw.githubusercontent.com/kutlusoy/dreamer/modernization/werkkzeug3/samples/crossfire/Cinema.mp4) · [Stereo mix](Cinema.mp3)

![Selected shots](Cinema.jpg)

The 1152 × 480 cut uses a three-second establishing shot, separate blade ignitions, depth-based focus, bloom and a half-speed final clash. The score is shared with the original. The soundstage script adds the hangar bed, ignition sweeps, bass hits and a stereo reverb tail. The camera and sound timelines share the last contact at 25.25 seconds.

Use the dependencies below plus DejaVu Sans and FFmpeg with drawtext. These commands replace Cinema.mp3 and Cinema.mp4.

    PYTHONPATH=../.. python score.py --cinema
    bash cinema.sh

## Original cut

[Watch the 24-second film](https://raw.githubusercontent.com/kutlusoy/dreamer/modernization/werkkzeug3/samples/crossfire/Crossfire.mp4) · [Music and effects](Crossfire.mp3) · [Studio score](Crossfire.json)

![Hangar duel](preview.jpg)

Run from this directory on Linux with GCC, FFmpeg and the [Dreamer SoundFont dependencies](../../docs/instruments.md) plus SciPy.

    g++ -std=c++17 -O2 check.cpp -o /tmp/crossfire-check && /tmp/crossfire-check
    PYTHONPATH=../.. python score.py
    bash render.sh

The checker tests both blade segments against each scheduled contact. The composer overwrites the score and mixed audio. Skip it to keep the released recording. The render script replaces the MP4.

The JSON opens the orchestration in Studio. The standalone C++ renderer supplies the visuals. The 20 times in cues.inc drive strikes, spark bursts, flashes and synthetic impact sounds. The renderer combines ray intersections for curved surfaces and reflected rays for the floor lights with triangle rasterization for coats and hangar structures. Fast movements use two temporal samples. Foot placement, joint bends and cloth motion are procedural approximations.
