# Start Dreamer Studio

![Dreamer Studio desktop editor](images/studio.png)

Get the package for your operating system from a successful [Desktop workflow](https://github.com/kutlusoy/dreamer/actions/workflows/desktop.yml). Extract the archive and keep the application folder intact. Start Dreamer.exe on Windows or ./Dreamer inside the Linux folder. Packages are unsigned. The editor runs in a Qt window and starts no web server. The keyword composer, editing and rendering work offline.

To run from source, use Python 3.10–3.13 and run these commands inside the project directory.

```sh
python -m pip install -r packaging/desktop-requirements.txt
python studio.py
```

Install FFmpeg with ffplay for audio preview and libx264 and AAC for MP4. Put ffmpeg, ffplay and ffprobe on PATH. Native export needs a compiler as described below. Packaged editors include Python, Qt and NumPy. Install the external media tools and compiler separately. For packaged Windows export, put zig.exe on PATH.

## The window

The top left shows the picture, below it the parameters of the selected block. The large page on the right holds the blocks. The other tabs edit the sound, the bar at the bottom is the timeline.

A block reads the blocks in the row directly above that overlap it, from left to right. The `timeline` block plays its inputs one after the other. **Open** reads and **Save** writes `.dreamer` files with the page exactly as arranged, 3D scenes included. An unfinished page can be saved too, the message above the page names what is missing and the block is outlined in red.

## Blocks

| Action | Mouse or key |
| --- | --- |
| Add a block at the cursor | A or double click, 1 to 9 for one category, or the coloured buttons |
| Select | Click, Shift click toggles, drag on empty space for a frame |
| Move | Drag or arrow keys |
| Change the width | Right drag, or drag the right edge |
| Duplicate | Ctrl drag or Ctrl+D |
| Cut, copy, paste, delete | X, C, V, Delete |
| Bypass, hide | B, H |
| Show this block in the picture | S or double click |
| Show the finished picture | T |
| Previously shown block | Backspace |
| Select the inputs | I |
| Scroll, zoom | Middle drag, Ctrl wheel |
| Zoomed out view | Y |
| Page over the full width | Tab |

Undo is Ctrl+Z, redo Ctrl+Shift+Z or Ctrl+Y as usual for your system.

## Textures

The **Texture** button (key 3) adds bitmap blocks. Showing one (S) draws the bitmap flat in the picture. Put it next to the shapes above a `material` block to paint them.

## Pages, store and load

The list left of the blocks holds the pages. Give a block a **name** in its parameters and pick that name in a `load` block on any page. Renaming a block updates its load blocks.

| Action | Key |
| --- | --- |
| Go to the block a load block reads | g |
| Go to any named block | Shift+G |
| Step through the load blocks of a block | R |
| Return from a jump | Backspace |

## Meshes

Put a mesh block under a shape, for example `box`, `extrude`, `subdivide`. Double click any of them to look at that stage.

## Parameters and animation

Select one block to edit its values. **×** restores a default. Colours have a picker. **~** animates a value: it gets a table of keyframes, and changing the value afterwards sets a key at the playhead. The list next to it sets the way between keys: `ease`, `linear`, `smooth` (through the keys without stopping) or `step`, **loop s** repeats the keys. Key times count from the start of the scene.

**Edit curve** opens the **Curves** tab. Drag keys to move them (Ctrl keeps the time), double click to add one, **Delete** removes it, the wheel zooms time, Ctrl+wheel zooms values and **F** shows everything. Clicking the empty area moves the playhead.

## Timeline

The bar at the bottom shows one clip per scene with bar numbers above. Click to move the playhead and select the block of the clip, drag a cut to move it, it snaps to half beats. A block read by the `timeline` block also has **length**, **fade**, **speed** and **from** (start time inside the scene) in its parameters. Videos follow these settings. Executables cannot be exported from a demo with clips.

## Preview and camera

Showing a shape, material or move block renders just those shapes with an automatic camera. Camera and sky blocks show the picture of their render block. In a 3D picture drag to orbit, right drag to pan and use the wheel to zoom. This free view is not saved until **Set camera** writes it into the camera block, as a key if the camera is animated.

**Fast**, **Draft** and **Standard** set the preview quality. Playback and dragging always use Fast. 3D previews and exports need g++ when Studio runs from source, packaged editors bring the compiled tracer.

## Play and export

Scrub or play from the timeline. **File** exports MP4 at 1280×720 and 30 fps, WAV, or an executable. Executables are not available for 3D scenes. For other sizes use the command line.

## Compose a music video from one prompt

Type a description into the field at the top and click **Compose**. This replaces the page, Undo brings the old one back. Without a model the keyword composer understands lines such as `12 seconds ice orbit tunnel mirror echo 120 BPM`.

For free-form descriptions, start Ollama on this computer with a locally installed text model. In Studio select **Ollama**, enter the model name exactly as listed by `ollama list`, and click **Compose**. Try this prompt.

> Create a 24-second ice-blue music video at 100 BPM. Start with a spoken welcome over an orbit scene. Write an original four-word sung refrain and harmonize the final word. Switch to an aurora for the refrain. Use a gentle bass and quiet lead.

Studio sends the prompt and project instructions to `127.0.0.1:11434`. Use a local model for offline operation. This generates a new project each time. Model quality varies. Dreamer validates the JSON before replacing the current project. If validation fails, simplify the prompt or try another model.

Without a model, select **Keywords** and enter this exact example using straight double quotes.

```text
8 seconds ice orbit aurora 120 BPM say "Welcome to Dreamer" sing "We are the dreamers"
```

Keywords place spoken phrases and sung words sequentially on a preset melody. For an arranged example, open [song.dreamer](../examples/song.dreamer). The **Mixer** and **Vocal sequencer** tabs let you adjust the mix, repeating bass and melody patterns, and each vocal event. Beat 0 is the beginning. Length is in beats. MIDI 60 is middle C. Overlap sung events to create harmonies. Spoken phrases stop at the end of their allotted time. Events beyond the project duration are silent.

### Solo, duet and choir

Open [ensemble.dreamer](../examples/ensemble.dreamer) to hear two spoken lines (0–4 s), two sung solos (4–8 s), a duet (8–12 s) and a four-part choir (12–16 s). For a quick keyword sketch use:

```text
12 seconds orbit male say "Can you hear me" female say "Yes" male sing "One" female sing "Two" duet "We rise" choir "We are one"
```

In **Vocal sequencer**, choose a preset and use **+ Voice at playhead** or select one note and click **Revoice selected**. Each generated part has its own row. Edit Voice, MIDI, Level %, English text, Beat and Length independently. The duet places a second note five semitones below the lead. See [choir profiles and musical styles](choir.md) for individual registers, custom ensembles and the Nuance menu. Overlapping parts are mixed before native compression, so adding parts within the same active seconds costs little extra file space. Older projects default to the female voice at 100% event level.

**Voice requirements**. Use an FFmpeg build with the `flite` filter and voices `slt` (female) and `rms` (male). Check `ffmpeg -filters` for flite. English speech feeds a digital vocoder for robotic singing. Set the voice level to 0 for instrumental playback without Flite.

Save the project to keep everything editable. WAV exports the stereo mix. MP4 combines the same mix with the visuals. You can reopen it without the original AI model.
