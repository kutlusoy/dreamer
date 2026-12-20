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

Dreamer exports video files. Real-time playback and a graphical editor are currently unavailable.

Run `python -m unittest` to test prompt parsing, validation and MP4 export.
