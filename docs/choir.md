# Choir profiles and musical styles

![Dreamer vocal sequencer showing eight independently editable parts](images/choir.png)

Open [choir.dreamer](../examples/choir.dreamer) in Studio or use the keyword composer.

```text
12 seconds baroque crescendo satb "Hear the light"
12 seconds 96 BPM classical legato soprano+alto+baritone "We rise as one"
12 seconds rock forte full choir "Raise your voice"
```

In **Vocal sequencer**, select a preset or tick the desired parts in **Sections**. Use **+ Voice at playhead** to create a chord, or **Revoice selected** to replace one row. Each part becomes an independent row. Edit the words, beat, length, MIDI note, level, voice and nuance. Undo restores the previous arrangement. A full choir uses eight of the 256 available events per syllable.

## Registers

These are synthetic arranging profiles built from two English Flite sources. Each singer uses a spectral envelope shift and vibrato rate. For speech the shift changes playback speed and pitch together. Range fitting shifts generated notes by octaves. You can manually override the range within MIDI 36–84.

| Profile | Suggested MIDI range | Formant factor | Vibrato Hz |
| --- | --- | --- | --- |
| soprano | 60–84 | 1.12 | 5.8 |
| mezzo | 57–79 | 1.02 | 5.4 |
| alto | 53–74 | 0.92 | 5.0 |
| contralto | 52–72 | 0.82 | 4.7 |
| countertenor | 55–76 | 1.19 | 5.7 |
| tenor | 48–69 | 1.04 | 5.2 |
| baritone | 43–64 | 0.92 | 4.8 |
| bass | 36–60 | 0.80 | 4.5 |

The choir and SATB presets use soprano, alto, tenor and bass. SSAA distributes four upper parts across soprano, mezzo, alto and contralto. TTBB uses countertenor, tenor, baritone and bass. Full choir uses all eight profiles. Sections may double the same note. For independent counterpoint, change the pitches and entrances of the generated rows.

## Expression and accompaniment

The Nuance menu applies one expression per event. Piano and forte change level and vibrato. Crescendo and diminuendo shape volume over the note. Staccato shortens the sung note. Legato softens the edges and extends the gate up to the written length. Straight removes vibrato. Natural uses the style defaults. For a swell over several words, increase Level % across rows.

In **Mixer & notes**, select a musical style and click **Apply arrangement**. This replaces instrumental levels, bass offsets and repeating melody. It preserves project tempo, lyrics, notes and voice level. The keyword composer uses the following default tempos unless you specify BPM.

| Preset | BPM | Character |
| --- | ---: | --- |
| original | 120 | Electronic pulse and arpeggios |
| baroque | 108 | Detached arpeggios, light vibrato, no drums |
| classical | 88 | Broken chords, softer attacks, no drums |
| rock | 136 | Strong drums, prominent bass and repeated fifths |
| ambient | 72 | Sparse percussion, slow attacks and wide intervals |

These presets use Dreamer's electronic instruments. They approximate arrangement and vocal phrasing rather than simulating acoustic orchestras. JSON stores the style and the editable backing patterns separately. For hand-authored projects, changing the style field alone changes phrasing and preserves written patterns.

## Experimental CPU voices

In a local Python environment install the base requirements and run
`python -m pip install -r packaging/voice-requirements.txt`.
Building pyworld from source may require a C++ compiler. Choose licensed English
[Piper voices](https://huggingface.co/rhasspy/piper-voices) with matching
`.onnx.json` files next to each `.onnx`. Set the environment before launching Studio or the CLI.

```sh
export DREAMER_PIPER_FEMALE=/path/to/female.onnx
export DREAMER_PIPER_MALE=/path/to/male.onnx
```

Select **Vocal sequencer → Vocal engine → piper-world** or set `score.vocal_engine`
to `"piper-world"`. The local prompt keyword is `piper`. Existing projects
default to `classic`. The stock container and packaged desktop build omit these
optional dependencies and models. Check Piper's GPL terms and individual model
and dataset licenses before distributing anything.

Piper runs speech inference on CPU. For pitched events WORLD stretches the
longest voiced region and resynthesizes it with a register-specific timbre and
vibrato. Use one syllable per note where possible. Eight registers share two
source voices. This experiment cannot model a singer's breathing or phrasing
across notes. Prefer WAV for auditioning because native players compress vocals.
