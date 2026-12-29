"""Headless production entry point for Dreamer agents."""
import argparse
import json
import platform
import re
import subprocess
import sys
import wave
from pathlib import Path

import dreamer
from dreamer import document
from dreamer import native
from dreamer import wz3grid


def inspect_video(path, seconds, width, height, fps):
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)])
    streams = {s["codec_type"]: s for s in json.loads(raw)["streams"]}
    video, audio = streams.get("video", {}), streams.get("audio", {})
    if (video.get("codec_name") != "h264" or audio.get("codec_name") != "aac"
            or video.get("width") != width or video.get("height") != height
            or int(video.get("nb_frames", 0)) != seconds * fps
            or audio.get("channels") != 2
            or any(abs(float(s.get("duration", -1)) - seconds) > .05
                   for s in (video, audio))):
        raise ValueError("Unexpected video or audio stream metadata")


def produce(project, root, name, formats=None, width=1280, height=720, fps=30, workers=None):
    grid = project if isinstance(project, dict) and "blocks" in project else None
    if grid is not None:
        project = wz3grid.compile_page(grid)
    dreamer.validate(project)
    native_only = {"linux", "windows"}
    if formats is None:
        formats = ["mp4", "wav"] + ([] if dreamer.video_only(project) else sorted(native_only))
    elif dreamer.video_only(project) and native_only & set(formats):
        raise ValueError("Film and 3D scenes render to video only, not to native players")
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", name):
        raise ValueError("Use a short job name with letters, digits, hyphens or underscores")
    if not set(formats) <= {"mp4", "wav", "linux", "windows", "json"}:
        raise ValueError("Unknown format")
    dest = root / name
    dest.mkdir(exist_ok=False)
    (dest / "project.json").write_text(json.dumps(project, indent=2)+"\n", encoding="utf-8")
    if grid is not None:
        (dest / "grid.json").write_text(json.dumps(grid, indent=2)+"\n", encoding="utf-8")
    seconds = project["seconds"]
    if "mp4" in formats:
        path = dest / "demo.mp4"
        dreamer.render(project, path, width, height, fps, workers)
        inspect_video(path, seconds, width, height, fps)
    if "wav" in formats:
        path = dest / "soundtrack.wav"
        dreamer.soundtrack(project, path)
        with wave.open(str(path)) as track:
            if (track.getnframes(), track.getframerate(), track.getnchannels()) != (seconds*48000, 48000, 2):
                raise ValueError("Invalid soundtrack")
    for kind, filename, target, magic in [("linux", "demo-linux", "host", b"\x7fELF"),
                                          ("windows", "demo.exe", "windows", b"MZ")]:
        if kind in formats:
            path = dest / filename
            native.build(project, path, target)
            with path.open("rb") as binary:
                if binary.read(len(magic)) != magic:
                    raise ValueError(f"Unexpected {kind} binary")
    report = dict(job=name, seconds=seconds, files={f.name: f.stat().st_size for f in dest.iterdir()})
    if "linux" in formats:
        report["linux_arch"] = platform.machine()
    (dest / "manifest.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--spec", help="Project JSON path or - for stdin")
    source.add_argument("--prompt", help="Offline keyword prompt")
    parser.add_argument("--name", required=True, help="New job directory under /output")
    parser.add_argument("--formats", nargs="+", choices=["json","mp4","wav","linux","windows"],
                        help="Default is every format the project supports")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--workers", type=int)
    args = parser.parse_args()
    try:
        if args.spec == "-":
            data = json.load(sys.stdin)
        elif args.spec and args.spec.endswith(".dreamer"):
            data = document.compile_document(document.load(args.spec))
        elif args.spec:
            data = json.loads(Path(args.spec).read_text(encoding="utf-8"))
        else:
            data = dreamer.plan(args.prompt)
        print(json.dumps(produce(data, Path("/output"), args.name, args.formats,
                                 args.width, args.height, args.fps, args.workers)))
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Production failed: {exc}\n")
