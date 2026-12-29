# Dreamer

Create procedural music videos and small executable demos on your computer. Dreamer Studio and AI agents share an editable JSON project, so you can switch between prompt-based composition and manual editing.

![Tunnel, aurora and orbit scenes](docs/images/preview.jpg)
[Browse the sample gallery with source files, recordings and films](samples/README.md)


## Get started

| Goal | Start here |
| --- | --- |
| Edit visuals, music and vocals in a desktop window | [Studio setup and controls](docs/studio.md) |
| Arrange vocal sections and musical styles | [Choir and expression](docs/choir.md) |
| Compose instrumental parts | [Instrument editor and catalogue](docs/instruments.md) |
| Give a creative brief to a coding agent | [Agent and Docker workflow](docs/agents.md) |
| Render locally or use Python | [CLI and Python API](docs/cli.md) |
| Build a small standalone player | [Native export](docs/native.md) |

### Run Studio from source

Use Python 3.10–3.13. Install FFmpeg with ffplay for audio preview and video export. Run these commands from the repository root.

```sh
python -m pip install -r packaging/desktop-requirements.txt
python studio.py
```

Open [examples/song.json](examples/song.json) to edit a demo with speech and singing. Vocal playback needs FFmpeg with Flite.

### Produce without a desktop

With Docker Compose v2 and Linux containers, run the bundled example from the repository root.

```sh
docker compose run --build --rm -T render --spec song.json --name first-song
```

Find the editable project and exports under `output/first-song/`. The image includes the examples at its working directory. Use a fresh job name each time. See [container setup](docs/agents.md) for Linux user IDs and custom project paths.

## Repository map

| Directory | Contents |
| --- | --- |
| [dreamer/](dreamer/) | Python renderer, score, editor and export commands |
| [native/](native/) | C source for the real-time player |
| [examples/](examples/) | Editable sample projects |
| [docs/](docs/) | Guides and screenshots |
| [tests/](tests/) | Automated tests, run with `python -m unittest` |
| [packaging/](packaging/) | Desktop dependencies and PyInstaller build |
| [projects/](projects/) | Local inputs mounted read-only in Docker |
| [output/](output/) | Local render results |
| [modernization/](modernization/) | Experimental Werkkzeug3 port, inventory and license |

Try the [operator grid](modernization/README.md) with [grid.json](examples/grid.json) or explore the [four-part choir](examples/ensemble.json).

## Demo files

A `.dreamer` file holds a complete demo as a page of wired blocks. See the [format guide](docs/format.md) and the [demos folder](demos/README.md).

```sh
python -m dreamer.document render demos/welcome.dreamer output/welcome.mp4
```

## Film scenes

Besides `tunnel`, `aurora` and `orbit`, a project can use `duel` (hangar fight), `chase` (night run through the city) and `flyby` (spacecraft and planet). Try [films.json](examples/films.json).

```sh
python dreamer.py --spec examples/films.json --output films.mp4
```

They need g++ (GCC) outside Docker. A film starts with its scene, runs at its own speed and loops after 24, 120 or 12 seconds. Palette, BPM and seed do not change its picture, and the soundtrack still comes from the project score. Film scenes export to video only, not to native players.

## License

Dreamer is released under the [BSD 2-Clause License](LICENSE). The adapted Werkkzeug3 code keeps its [own notice](modernization/wz3/LICENSE.txt). FFmpeg, SoundFont banks, voice models and other external dependencies have their own terms. Check them before distributing renders or executables.

Local projects and output files are ignored by Git. Coding agents should read [AGENTS.md](AGENTS.md) before generating a project.
