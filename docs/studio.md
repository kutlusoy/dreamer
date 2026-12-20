# Start Dreamer Studio

![Dreamer Studio desktop editor](images/studio.png)

Get the package for your operating system from a successful [Desktop workflow](https://github.com/kutlusoy/dreamer/actions/workflows/desktop.yml). Extract the archive and keep the application folder intact. Start Dreamer.exe on Windows, Dreamer.app on macOS, or ./Dreamer inside the Linux folder. Packages are unsigned. The editor runs in a Qt window and starts no web server. The keyword composer, editing and rendering work offline.

To run from source, use Python 3.10–3.13 and run these commands inside the project directory.

```sh
python -m pip install -r packaging/desktop-requirements.txt
python studio.py
```

Install FFmpeg with ffplay for audio preview and libx264 and AAC for MP4. Put ffmpeg, ffplay and ffprobe on PATH. Native export needs a compiler as described below. Packaged editors include Python, Qt and NumPy. Install the external media tools and compiler separately. For packaged Windows export, put zig.exe on PATH.

## Edit a project

1. Choose **Open JSON** for an existing project or enter keywords such as `12 seconds ice orbit tunnel mirror echo 120 BPM` and click **Compose**. This replaces the current timeline. Undo restores the previous project.
2. Select a scene in the timeline. Change its source, add operators and adjust their strength from 0 to 100. The arrows change processing order. Duplicate a scene to try a variation.
3. Scrub or play from the current position. A playback timer drives the 480×270 preview, which can skip frames on slower machines. Select the far left of the scrubber to start at zero.
4. **Save JSON** writes the editable project to disk. **MP4** renders the current project at 720p and 30 fps. For other resolutions use the CLI with the saved JSON.

Studio uses a linear stack per scene. Mirror reflects the left half, echo blends a horizontally shifted copy, invert reverses colors, and scanlines darken alternate rows. The keyword parser applies named operators to all scenes in prompt order. For different effects per scene, edit the stacks or ask an agent to write them.

## Compose a music video from one prompt

For free-form descriptions, start Ollama on this computer with a locally installed text model. In Studio select **Ollama**, enter the model name exactly as listed by `ollama list`, and click **Compose**. Try this prompt.

> Create a 24-second ice-blue music video at 100 BPM. Start with a spoken welcome over an orbit scene. Write an original four-word sung refrain and harmonize the final word. Switch to an aurora for the refrain. Use a gentle bass and quiet lead.

Studio sends the prompt and project instructions to `127.0.0.1:11434`. Use a local model for offline operation. This generates a new project each time. Model quality varies. Dreamer validates the JSON before replacing the current project. If validation fails, simplify the prompt or try another model.

Without a model, select **Keywords** and enter this exact example using straight double quotes.

```text
8 seconds ice orbit aurora 120 BPM say "Welcome to Dreamer" sing "We are the dreamers"
```

Keywords place spoken phrases and sung words sequentially on a preset melody. For an arranged example, open [song.json](../examples/song.json). The **Mixer & notes** and **Vocal sequencer** panels lets you adjust the mix, repeating bass and melody patterns, and each vocal event. Beat 0 is the beginning. Length is in beats. MIDI 60 is middle C. Overlap sung events to create harmonies. Spoken phrases stop at the end of their allotted time. Events beyond the project duration are silent.

### Solo, duet and choir

Open [ensemble.json](../examples/ensemble.json) to hear two spoken lines (0–4 s), two sung solos (4–8 s), a duet (8–12 s) and a four-part choir (12–16 s). For a quick keyword sketch use:

```text
12 seconds orbit male say "Can you hear me" female say "Yes" male sing "One" female sing "Two" duet "We rise" choir "We are one"
```

In **Vocal sequencer**, choose a preset and use **+ Voice at playhead** or select one note and click **Revoice selected**. Each generated part has its own row. Edit Voice, MIDI, Level %, English text, Beat and Length independently. The duet places a second note five semitones below the lead. See [choir profiles and musical styles](choir.md) for individual registers, custom ensembles and the Nuance menu. Overlapping parts are mixed before native compression, so adding parts within the same active seconds costs little extra file space. Older projects default to the female voice at 100% event level.

**Voice requirements**. Use an FFmpeg build with the `flite` filter and voices `slt` (female) and `rms` (male). Check `ffmpeg -filters` for flite. English speech feeds a digital vocoder for robotic singing. Set voice to 0 for instrumental playback without Flite.

Save JSON to keep everything editable. WAV exports the stereo mix. MP4 combines the same mix with the visuals. You can reopen JSON without the original AI model.
