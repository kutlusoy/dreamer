# Switchback

![Bib 17 clearing a barrier](preview.jpg)

[Film](https://raw.githubusercontent.com/kutlusoy/dreamer/modernization/werkkzeug3/samples/switchback/Switchback.mp4) · [Music](Switchback.mp3) · [Editable Dreamer score](Switchback.json)

A 120-second continuous chase through a stylized city. The runner follows an 816 m route with ten bends, 16 jumps and 20 lateral dodges. The animation uses a CPU triangle rasterizer at 768 × 432 and 24 fps. Limb motion is procedural. A depth-weighted radial blur is applied to the street before drawing the runner. Street modules and pedestrian models repeat.

Run the following from this directory on Linux with GCC, FFmpeg and the [Dreamer SoundFont dependencies](../../docs/instruments.md).

    PYTHONPATH=../.. python compose.py
    bash render.sh

The first command replaces the score and MP3. Skip it to keep the released recording. The second command replaces Switchback.mp4. The JSON opens in Studio for music editing. Its standard scenes are placeholders for the standalone city renderer. To use your own soundtrack supply a 120-second Switchback.mp3 before rendering.

Change route() for bends, lane() and jump() for movement, obstacles() for placement and runner() for costume and limb animation. Match changes to hurdle spacing in compose.py for the vibraphone cues.
