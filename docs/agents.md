# Clone and produce with your AI agent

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

The Studio desktop packages and macOS native player are separate host builds. See [AGENTS.md](../AGENTS.md) for the full agent workflow and project format.

## Direct a demo with an AI agent

Open this repository in a coding agent with terminal access and try this request.

> Read AGENTS.md. Make a 24-second demo at 100 BPM using the ice palette. Start with a planet, play the tunnel twice, then finish with an aurora. Save the scene plan and render ice.mp4 at 1920×1080.

The agent interprets the brief and writes a scene plan using [the agent instructions](../AGENTS.md). Your agent may need an internet connection.
