# Use the built-in prompt parser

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

The prompt also determines the seed. Save the plan as a `.dreamer` file to keep the same seed while editing individual settings.

```sh
python dreamer.py --prompt "8 seconds fire tunnel 135 BPM" --plan > fire.json
python -m dreamer.document pack fire.json fire.dreamer
python dreamer.py --spec fire.dreamer --width 1920 --height 1080 --fps 60 --output fire.mp4
```

`--spec` reads `.dreamer` files as well. See [example.dreamer](../examples/example.dreamer) for a complete one. Run `python dreamer.py --help` for options.

## Python API

```python
from dreamer import plan, render

demo = plan("Aurora 90 BPM")
demo["scenes"].append("orbit")
render(demo, "night.mp4", width=1280, height=720, fps=30)
```

## Performance and testing

NumPy processes each frame in strips. Worker threads render frames in parallel while FFmpeg encodes the video. Dreamer picks a worker count based on CPU availability and frame size. Try `--workers 2` to limit memory use on machines with many cores. Higher resolutions and frame rates take longer to render.

Studio and the CLI use the same Python renderer. Only the Assistant tab of Studio talks to a model server.

Run `python -m unittest` to test prompt parsing, validation and MP4 export.
