# Dreamer

**Experimental Werkkzeug3 branch.** [Build an operator page](modernization/README.md) with the C++20 connector or the container. See the [example grid](grid.json), [dependency inventory](modernization/projects.csv) and [Farbrausch license](modernization/wz3/LICENSE.txt).

Dreamer is a desktop editor for procedural audiovisual demos. Compose scenes and music, save editable JSON projects, and export native demos, MP4 video or WAV audio. The animation and music share a beat clock. Rendering runs locally on your CPU and requires no API key.

![Three scenes from Dreamer showing a neon tunnel, aurora waves and a ringed planet](preview.jpg)

## Clone and produce with your AI agent

Install Git and Docker with Compose v2 (Linux containers). The host needs no Python, desktop app, FFmpeg or compiler for this workflow.

```sh
git clone https://github.com/kutlusoy/dreamer.git
cd dreamer
```

Open this folder in a coding agent that can read files and run Docker commands. Give it one creative brief, for example:

> Read AGENTS.md and produce a 24-second demo in Docker. Compose an original soundtrack at 120 BPM. Begin with a spoken introduction, then sing four words in harmony. Start on an icy planet and transition into a mirrored tunnel and an aurora. Deliver the editable project, MP4, WAV and both executables.

Your agent writes the scene and music data. Compose builds and runs the renderer, checks the streams and places the finished files in a new local directory. Open its **project.json** in Dreamer Studio for manual changes, or ask your agent for another version. Nothing is published automatically.

### Try it without an agent

From the repository root run the included vocal example. On Linux, if your user or group ID differs from 1000, first set `export DREAMER_UID=$(id -u) DREAMER_GID=$(id -g)` in your shell.

```sh
docker compose run --build --rm -T render --spec song.json --name first-song --width 640 --height 360 --fps 24
```

The first build downloads Debian packages. The render job runs with networking disabled. Only the local `projects/` (read-only) and `output/` (writable) folders are mounted. The agent runs outside the container and may use its own network connection. Keep private credentials outside both folders. Docker caches the image. Use the same command without `--build` for offline runs with an existing image.

| In output/first-song/ | Contents |
| --- | --- |
| project.json | Editable Studio project |
| demo.mp4 | H.264 video with stereo AAC |
| soundtrack.wav | 48 kHz stereo mix |
| demo-linux | Linux player for the container architecture, requires SDL2 |
| demo.exe | Windows x64 player, unsigned |
| manifest.json | Completion record and file sizes in bytes |

For your own file, save it under `projects/` and use `--spec /projects/my-song.json`. Use a fresh `--name` each time. Existing jobs are protected. Pass `--formats mp4 wav` to skip native builds, `--formats json` to validate and save just the project, or `--spec -` to read JSON from standard input. JSON is always included. For a quick keyword-only job:

```sh
docker compose run --rm -T render --prompt "8 seconds ice tunnel echo 120 BPM" --name tunnel-v1 --formats mp4
```

The Studio desktop packages and macOS native player are separate host builds. See [AGENTS.md](AGENTS.md) for the full agent workflow and project format.

## Start Dreamer Studio

![Dreamer Studio desktop editor](studio.png)

Get the package for your operating system from a successful [Desktop workflow](../../actions/workflows/desktop.yml). Extract the archive and keep the application folder intact. Start Dreamer.exe on Windows, Dreamer.app on macOS, or ./Dreamer inside the Linux folder. Packages are unsigned. The editor runs in a Qt window and starts no web server. The keyword composer, editing and rendering work offline.

To run from source, use Python 3.10–3.13 and run these commands inside the project directory.

```sh
python -m pip install -r desktop-requirements.txt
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

Keywords place spoken phrases and sung words sequentially on a preset melody. For an arranged example, open [song.json](song.json). The **Soundtrack** panel lets you adjust the mix, repeating bass and melody patterns, and each vocal event. Beat 0 is the beginning. Length is in beats. MIDI 60 is middle C. Overlap sung events to create harmonies. Spoken phrases stop at the end of their allotted time. Events beyond the project duration are silent.

### Solo, duet and choir

Open [ensemble.json](ensemble.json) to hear two spoken lines (0–4 s), two sung solos (4–8 s), a duet (8–12 s) and a four-part choir (12–16 s). For a quick keyword sketch use:

```text
12 seconds orbit male say "Can you hear me" female say "Yes" male sing "One" female sing "Two" duet "We rise" choir "We are one"
```

In **Vocal sequencer**, choose a preset and use **+ Voice at playhead** or select one note and click **Revoice selected**. Each generated part has its own row. Edit Voice, MIDI, Level %, English text, Beat and Length independently. The duet places a second note five semitones below the lead. The choir uses four notes with two distinct voice models. For spoken lines either ensemble plays the two voices together. Overlapping parts are mixed before native compression, so adding parts within the same active seconds costs little extra file space. Older projects default to the female voice at 100% event level.

**Voice requirements**. Use an FFmpeg build with the `flite` filter and voices `slt` (female) and `rms` (male). Check `ffmpeg -filters` for flite. English speech feeds a digital vocoder for robotic singing. Set voice to 0 for instrumental playback without Flite.

Save JSON to keep everything editable. WAV exports the stereo mix. MP4 combines the same mix with the visuals. You can reopen JSON without the original AI model.

## Direct a demo with an AI agent

Open this repository in a coding agent with terminal access and try this request.

> Read AGENTS.md. Make a 24-second demo at 100 BPM using the ice palette. Start with a planet, play the tunnel twice, then finish with an aurora. Save the scene plan and render ice.mp4 at 1920×1080.

The agent interprets the brief and writes a scene plan using [the agent instructions](AGENTS.md). Your agent may need an internet connection.

## Use the built-in prompt parser

For CLI-only use, install `python -m pip install -r requirements.txt`.

```sh
python dreamer.py --prompt "12 seconds neon tunnel aurora orbit 120 BPM" --output demo.mp4
```

The offline parser matches English and German keywords. List scenes in playback order. Each gets an equal share of the total duration.

| Setting | English examples | Default |
| --- | --- | --- |
| Scenes | tunnel, aurora, orbit | All three in that order |
| Palette | neon, ice, fire | neon |
| Duration | 8 seconds | 12 seconds |
| Tempo | 135 BPM | 120 BPM |

The prompt also determines the seed. Save the JSON plan to keep the same seed while editing individual settings.

```sh
python dreamer.py --prompt "8 seconds fire tunnel 135 BPM" --plan > fire.json
python dreamer.py --spec fire.json --width 1920 --height 1080 --fps 60 --output fire.mp4
```

See [example.json](example.json) for a complete plan. Run `python dreamer.py --help` for options.

## Python API

```python
from dreamer import plan, render

demo = plan("Aurora 90 BPM")
demo["scenes"].append("orbit")
render(demo, "night.mp4", width=1280, height=720, fps=30)
```

## Performance and testing

NumPy processes each frame in strips. Worker threads render frames in parallel while FFmpeg encodes the video. Dreamer picks a worker count based on CPU availability and frame size. Try `--workers 2` to limit memory use on machines with many cores. Higher resolutions and frame rates take longer to render.

Studio and the CLI use the same Python renderer. Only the optional Ollama composer calls a local service.

Run `python -m unittest` to test prompt parsing, validation and MP4 export.

## Build a native demo

In Studio choose **This OS** or **Windows x64**, then **Build executable**. The first compilation may take a minute. You can also build directly from a saved project.

| Target | Build requirements | Playback requirements |
| --- | --- | --- |
| Windows x64 | Zig 0.13 or x86_64-w64-mingw32-gcc on the build host | Windows 10/11 x64 system libraries |
| Linux | C compiler and SDL2 headers (Ubuntu packages build-essential and libsdl2-dev) | Compatible Linux with SDL2, libc and libm |
| macOS (experimental) | Xcode command line tools and Homebrew sdl2 | Compatible Mac with SDL2 |

```sh
python -m pip install ziglang==0.13.0
python native.py song.json dreamer.exe --target windows
```

On Linux or macOS build for the current machine with `python native.py example.json demo` and launch with `./demo`. Press Escape to quit. The demo exits after one playthrough. Builds are unsigned. Keep the original JSON for edits.

The player generates 384×216 frames and stereo instruments at runtime. It scales the image to the window and uses short audio buffers. Speech and singing require Flite at build time only. The player embeds 8 kHz mono vocal samples with 4-bit quantization and a scale per 32 samples, skipping silent seconds. Muting voice removes this data. Expect differences from MP4 in sharpness, percussion, vocal fidelity and frame rate. No Python, FFmpeg or AI model is needed for playback.

Measured file sizes in bytes for the bundled examples (Zig 0.13 Windows cross-build and Linux x64 GCC). These exclude shared system libraries and do not measure RAM use.

| Project | Windows x64 | Linux x64 |
| --- | ---: | ---: |
| example.json | 43,520 | 18,816 |
| song.json | 65,024 | 39,296 |

The Linux player was tested with SDL dummy drivers. Windows binaries were cross-compiled and inspected. Windows playback and macOS builds remain unverified. More vocal material and different compilers can increase the file size beyond 64 KiB.
