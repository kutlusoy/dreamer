# Switchback • Velocity

[Watch Velocity](https://raw.githubusercontent.com/kutlusoy/dreamer/modernization/werkkzeug3/samples/switchback/Velocity.mp4)

The current renderer covers 1,152 m at 9.6 m/s with 14 bends over two minutes. Hurdle distances scale with speed to preserve the original musical cues. The stride runs at 2.3 cycles per second. These are stylized sprint speeds, including during jumps. The main character uses shaped mesh sections in [skin.h](skin.h). Background pedestrians retain the simpler crowd models. The 16-tap directional blur and animated speed lines in [velocity.h](velocity.h) run before the foreground pass. Blur radiates from the projected course tangent and varies with depth.

## Previous versions

The Sprint source is preserved at commit b35c9ac.

[Watch Sprint](https://raw.githubusercontent.com/kutlusoy/dreamer/modernization/werkkzeug3/samples/switchback/Sprint.mp4)

The alternate cut uses a 12-frame stride at 24 fps. The stance phase compensates for forward travel along the course. Two-segment knee placement, opposing arm swings, torso twist and trailing ribbons are defined in [sprint.h](sprint.h). The camera swings between direct pursuit and rear three-quarter views. The original film remains available below. Its renderer is preserved at commit c9cf164.

![Bib 17 clearing a barrier](preview.jpg)

[Film](https://raw.githubusercontent.com/kutlusoy/dreamer/modernization/werkkzeug3/samples/switchback/Switchback.mp4) · [Music](Switchback.mp3) · [Editable Dreamer score](Switchback.json)

A 120-second continuous chase through a stylized city. The runner follows an 816 m route with ten bends, 16 jumps and 20 lateral dodges. The animation uses a CPU triangle rasterizer at 768 × 432 and 24 fps. Limb motion is procedural. A depth-weighted radial blur is applied to the street before drawing the runner. Street modules and pedestrian models repeat.

## Rendering Velocity

Run the following from this directory on Linux with GCC, FFmpeg and the [Dreamer SoundFont dependencies](../../docs/instruments.md).

    PYTHONPATH=../.. python compose.py
    bash render.sh

The first command replaces the score and MP3. Skip it to keep the released recording. The second command replaces Velocity.mp4. The JSON opens in Studio for music editing. Its standard scenes are placeholders for the standalone city renderer. To use your own soundtrack supply a 120-second Switchback.mp3 before rendering.

Change route() for bends, lane() and jump() for movement, obstacles() for placement and sprint() for costume and limb animation. Match changes to hurdle spacing in compose.py for the vibraphone cues.
