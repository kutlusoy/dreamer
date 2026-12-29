# Dreamer

Create procedural music videos and small executable demos on your computer. Dreamer Studio and AI agents share an editable `.dreamer` project, so you can switch between prompt-based composition and manual editing.

![Tunnel, aurora and orbit scenes](docs/images/preview.jpg)
[Three ray traced samples with a film and stills](samples/README.md)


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

Open [examples/song.dreamer](examples/song.dreamer) to edit a demo with speech and singing. Vocal playback needs FFmpeg with Flite.

### Produce without a desktop

With Docker Compose v2 and Linux containers, run the bundled example from the repository root.

```sh
docker compose run --build --rm -T render --spec song.dreamer --name first-song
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
| [samples/](samples/) | Ray traced sample scenes |
| [demos/](demos/) | Your own `.dreamer` files |

Explore the [four-part choir](examples/ensemble.dreamer).

## Demo files

A `.dreamer` file holds a complete demo as a page of wired blocks. See the [format guide](docs/format.md) and the [demos folder](demos/README.md).

```sh
python -m dreamer.document render demos/welcome.dreamer output/welcome.mp4
```

## License

Dreamer is released under the [BSD 2-Clause License](LICENSE). The notice for the block wiring taken from Werkkzeug3 is included there. FFmpeg, SoundFont banks, voice models and other external dependencies have their own terms. Check them before distributing renders or executables.

Local projects and output files are ignored by Git. Coding agents should read [AGENTS.md](AGENTS.md) before generating a project.
