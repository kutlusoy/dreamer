# Dreamer

Dreamer turns a short prompt or JSON scene plan into an MP4 with procedural visuals and a synthesized stereo soundtrack. The animation and music share a beat clock. Rendering runs locally on your CPU and requires no API key.

![Three scenes from Dreamer showing a neon tunnel, aurora waves and a ringed planet](preview.jpg)

## Render your first demo

Install Python 3.10–3.13 and FFmpeg with libx264 and AAC support. Make sure both `ffmpeg` and `ffprobe` are on your PATH. You can install FFmpeg through Chocolatey on Windows, Homebrew on macOS or apt on Ubuntu.

Run these commands from the project directory. Depending on your installation, use `python3` on macOS or Linux, or `py` on Windows.

```sh
python -m pip install -r requirements.txt
python dreamer.py --prompt "12 seconds neon tunnel aurora orbit 120 BPM" --output demo.mp4
```

Open `demo.mp4` to watch three four-second scenes at 1280×720 and 30 fps. Choose a new filename for each render. Dreamer preserves existing files.

## Edit visually in Dreamer Studio

![Dreamer Studio with operator stack and timeline](studio.png)

After installing the dependencies above, run `python studio.py` and open [Dreamer Studio](http://127.0.0.1:8765) on the same computer. Keep the terminal running until you finish. Press Ctrl+C to stop the server.

1. Choose **Open JSON** for an existing project or enter keywords such as `12 seconds ice orbit tunnel mirror echo 120 BPM` and click **Build from keywords**. This replaces the current timeline. Undo restores the previous project.
2. Select a scene in the timeline. Change its source, add operators and adjust their strength from 0 to 100. The arrows change processing order. Duplicate a scene to try a variation.
3. Scrub or play from the current position. Audio drives the 480×270 preview, which can skip frames on slower machines. Select the far left of the scrubber to start at zero.
4. **Save JSON** downloads the editable project. Save before closing the tab. **Export MP4** renders the current project at 720p and 30 fps. For other resolutions use the CLI with the saved JSON.

Studio uses a linear stack per scene. Mirror reflects the left half, echo blends a horizontally shifted copy, invert reverses colors, and scanlines darken alternate rows. The keyword parser applies named operators to all scenes in prompt order. For different effects per scene, edit the stacks or ask an agent to write them.

## Direct a demo with an AI agent

Open this repository in a coding agent with terminal access and try this request.

> Read AGENTS.md. Make a 24-second demo at 100 BPM using the ice palette. Start with a planet, play the tunnel twice, then finish with an aurora. Save the scene plan and render ice.mp4 at 1920×1080.

The agent interprets the brief and writes a scene plan using [the agent instructions](AGENTS.md). Your agent may need an internet connection.

## Use the built-in prompt parser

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

Studio and the CLI use the same Python renderer. The editor runs on the loopback interface and requires no cloud service.

Run `python -m unittest` to test prompt parsing, validation and MP4 export.
