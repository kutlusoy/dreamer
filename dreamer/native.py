"""Compile validated Dreamer projects into small native players."""
import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import dreamer
from dreamer import score, instruments


def numbers(values):
    return "{" + ",".join(str(int(v)) for v in values) + "}"


def header(d):
    dreamer.validate(d)
    if dreamer.uses_films(d):
        raise ValueError("Film scenes render to video only, not to native players")
    m = d.get("score", score.default())
    lines = [f'#define SECONDS {d["seconds"]}', f'#define BPM {d["bpm"]}',
             f'#define SEED {d["seed"]}u',
             'static const int colors[2][3]={' +
             ','.join(map(numbers, dreamer.COLORS[d["palette"]])) + '};']
    for name in ("chords", "melody"):
        lines.append(f'static const signed char {name}[]={numbers(m[name])};')
    lines.append('static const int levels[]=' +
                 numbers(m['levels'][k] for k in ('drums', 'bass', 'lead', 'voice')) + ';')
    lines.append('static const unsigned char scenes[][25]={')
    for item in d['scenes']:
        scene = dreamer.stack(item)
        row = [["tunnel", "aurora", "orbit"].index(scene["source"])]
        for op in scene["ops"]:
            row.extend([1 + ["mirror", "echo", "invert", "scanlines"].index(op["type"]),
                        op["amount"]])
        lines.append(numbers(row) + ',')
    lines.append('};')
    if m.get("tracks") and m.get("bank","synth") == "synth":
        notes = sorted(instruments.events(d))
        if notes:
            lines += ["#define TRACKS 1",
                      "static const struct Note { int start, end; unsigned char patch, drum, key, vel, level; signed char pan; } notes[]={"]
            for start, length, *fields in notes:
                lines.append(numbers([round(start*24000), round((start+length)*24000), *fields])+',')
            lines += ["};", "static const float shapes[128][3]={"]
            for program in sorted({note[2] for note in notes}):
                lines.append(f"[{program}]={{" + ",".join(map(str, instruments.shape(program))) + "},")
            lines.append("};")
    return '\n'.join(lines)


def voice_header(d, path):
    m = d.get("score", score.default())
    with path.open('w') as stream:
        sampled = m.get("tracks") and m.get("bank") == "soundfont"
        vocals = m["events"] and m["levels"]["voice"]
        if not sampled and not vocals:
            return
        audio = score.vocals(d, m) if vocals else np.zeros(48000*d["seconds"], dtype="f")
        if sampled:
            audio *= m["levels"]["voice"]/100
            for sec, block in enumerate(instruments.blocks(d)):
                audio[sec*48000:(sec+1)*48000] += block.mean(axis=1)
        stream.write("#define SAMPLE_GAIN %d\n" % (100 if sampled else m["levels"]["voice"]))
        samples = audio.reshape(-1, 8000, 6).mean(axis=2)
        pcm = np.clip(np.rint(samples*100), -127, 127).astype(np.int8)
        offsets = []
        count = 0
        stream.write('static const unsigned char voice[]={\n')
        for block in pcm:
            offsets.append(count if block.any() else -1)
            if block.any():
                # Block floating point: one scale byte and 32 signed nibbles.
                frames = block.reshape(-1, 32).astype(float)
                peak = np.maximum(1, abs(frames).max(axis=1, keepdims=True))
                codes = np.rint(frames*7/peak).astype(int) + 7
                packed = codes[:, ::2] + 16*codes[:, 1::2]
                for chunk in np.column_stack((peak, packed)).astype(int):
                    stream.write(','.join(map(str, chunk)) + ',\n')
                count += len(frames)*17
        stream.write('0};\nstatic const int offsets[]=' + numbers(offsets) + ';\n#define VOCALS 1\n')


def compiler(target):
    if target == 'windows':
        if shutil.which('x86_64-w64-mingw32-gcc'):
            return ['x86_64-w64-mingw32-gcc']
        if shutil.which('zig'):
            zig = ['zig']
        elif importlib.util.find_spec("ziglang"):
            zig = [sys.executable, '-m', 'ziglang']
        else:
            raise RuntimeError('Install Zig or run python -m pip install ziglang==0.13.0')
        return zig + ['cc', '-target', 'x86_64-windows-gnu']
    if target != 'host':
        raise ValueError('Unknown target')
    return ['cc']


def build(d, output, target='host'):
    config = header(d)
    windows = target == 'windows' or sys.platform == 'win32'
    cmd = compiler('windows' if windows else target)
    flags = ['-Wl,--subsystem,windows', '-lgdi32', '-lwinmm', '-luser32', '-s'] if windows else [
        '-I/usr/include/SDL2', '-lSDL2', '-lm', '-Wl,-x' if sys.platform == 'darwin' else '-s']
    if sys.platform == 'darwin' and not windows:
        flags += subprocess.check_output(['sdl2-config', '--cflags', '--libs'], text=True).split()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder/'project.h').write_text(config)
        voice_header(d, folder/'voice.h')
        exe = folder/('demo.exe' if windows else 'demo')
        source = Path(__file__).resolve().parents[1] / 'native/player.c'
        result = subprocess.run(cmd + ['-Os', '-std=c11', '-I', tmp, str(source),
                                       '-o', str(exe)] + flags, capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError('Native build failed. Check compiler and SDL2 headers. '+result.stderr[:600])
        with Path(output).open('xb') as dest, exe.open('rb') as src:
            shutil.copyfileobj(src, dest)
        Path(output).chmod(0o755)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--target', choices=['host', 'windows'], default='host')
    args = parser.parse_args()
    build(json.loads(args.project.read_text(encoding="utf-8")), args.output, args.target)
    print(f'{args.output} ({args.output.stat().st_size:,} bytes)')
