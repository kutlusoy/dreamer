# Dreamer sample gallery

![Four shots from Meridian](meridian/preview.jpg)

[New Meridian camera test with CPU ray tracing](meridian/ray/)

[Ascend • twin drive rings and a concert hall fanfare](meridian/ray/#ascend--alternate-vessel-and-fanfare)

[Ascend under a darker sky](meridian/ray/#ascend-under-a-darker-sky)

Download media directly from each folder or play it locally after cloning. The JSON files are editable Dreamer projects. Open them in Studio to explore individual parts.

| Sample | Listen or watch | Project and source |
| --- | --- | --- |
| Crossfire · 30 / 24 s | [Cinema](crossfire/Cinema.mp4) · [Original](crossfire/Crossfire.mp4) · [Music and effects](crossfire/Crossfire.mp3) | [Score](crossfire/Crossfire.json) · [Hangar duel renderer](crossfire/) |
| Switchback · 120 s | [Neon Focus](switchback/Neon-focus.mp4) · [Neon](switchback/Neon.mp4) · [Velocity](switchback/Velocity.mp4) · [Sprint](switchback/Sprint.mp4) · [Original](switchback/Switchback.mp4) · [MP3](switchback/Switchback.mp3) | [Score](switchback/Switchback.json) · [Animation and build notes](switchback/) |
| Meridian · 32 s | [Download MP4 · 7 MB](https://raw.githubusercontent.com/kutlusoy/dreamer/modernization/werkkzeug3/samples/meridian/Meridian-mobile.mp4) · [Original](meridian/Meridian.mp4) · [Overture MP3](meridian/Overture.mp3) · [WAV](meridian/Overture.wav) | [Score](meridian/Meridian.json) · [3D renderer and build notes](meridian/) |
| First Light · 43 s | [MP3](first-light/First-Light.mp3) · [WAV](first-light/First-Light.wav) | [Score](first-light/First-Light.json) · [Composer](first-light/compose.py) |
| Black Tide · 59 s | [MP3](black-tide/Black-Tide.mp3) · [WAV](black-tide/Black-Tide.wav) | [Score](black-tide/Black-Tide.json) · [Composer](black-tide/compose.py) |
| Voices | [Classic](voices/ensemble-classic.mp3) · [Piper + WORLD](voices/ensemble-piper-world.mp3) · [All MP3 and WAV pairs](voices/) | [Ensemble](../examples/ensemble.json) · [Choir](../examples/choir.json) · [Renderer](voices/render.py) |
| Choir styles | [Comparison](choir/comparison.wav) · [Full choir](choir/full.wav) | [Five arrangements](choir/) |
| Instruments | [Film](instruments/demo.mp4) · [Synth](instruments/synth.wav) · [SoundFont](instruments/soundfont.wav) | [Both projects](instruments/) |
| Ensemble | [Film](ensemble/demo.mp4) · [WAV](ensemble/soundtrack.wav) | [Project](ensemble/project.json) |
| Song | [Film](song/song.mp4) · [WAV](song/soundtrack.wav) | [Project](song/song.json) |
| Orbit | [Film](orbit/demo.mp4) | [Project](orbit/example.json) |

## Reproduce the samples

Use a fresh checkout for regeneration. Scripts overwrite their generated projects and media. Save any edits elsewhere first.

- For First Light and Black Tide, follow the [SoundFont setup](../docs/instruments.md) and install FFmpeg. From the repository root run `bash samples/render.sh first-light` or `bash samples/render.sh black-tide`.
- For Meridian, follow the [film instructions](meridian/README.md). Studio plays the score with placeholder scenes. The separate C++ renderer creates the spacecraft sequence.
- For the isolated voices, follow the [optional CPU voice setup](../docs/choir.md). From samples/voices run `PYTHONPATH=../.. python render.py` for WAV output. The recordings used en_US Lessac medium and Ryan medium. See the [Lessac](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/lessac/medium/MODEL_CARD) and [Ryan](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/ryan/medium/MODEL_CARD) model cards for dataset terms. Models are external.
- The other projects use the shared [Dreamer renderer](../dreamer/engine.py). See [production instructions](../AGENTS.md). Audio may vary with the installed SoundFont or voice version.
