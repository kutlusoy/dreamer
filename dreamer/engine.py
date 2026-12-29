"""Offline audiovisual demo renderer."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from dreamer import score, instruments, films, tracer

EFFECTS = {"tunnel": "tunnel|warp", "aurora": "aurora|polarlicht|welle|wave",
           "orbit": "orbit|planet|eclipse|finsternis",
           "duel": "duel|duell|lightsaber|lichtschwert",
           "chase": "chase|verfolgung|parkour",
           "flyby": "flyby|spaceship|raumschiff"}
COLORS = {"neon": [[16, 185, 255], [255, 36, 149]],
          "fire": [[255, 49, 12], [255, 197, 50]],
          "ice": [[50, 93, 255], [62, 255, 202]]}


def plan(prompt):
    p = re.sub(r'"[^"]*"', '', prompt.lower())
    hits = [(m.start(), name) for name, pattern in EFFECTS.items()
            for m in re.finditer(pattern, p)]
    tempo = re.search(r'(\d+)\s*bpm', p)
    duration = re.search(r'(\d+)\s*(?:s\b|sek|sec)', p)
    scenes = [name for _, name in sorted(hits)] or ["tunnel", "aurora", "orbit"]
    ops = [{"type": m[0], "amount": OPERATORS[m[0]]}
           for m in re.finditer(r"\b(?:" + "|".join(OPERATORS) + r")\b", p)]
    if ops:
        scenes = [dict(source=name, ops=[op.copy() for op in ops]) for name in scenes]
    project = dict(seconds=int(duration[1]) if duration else 12,
                bpm=int(tempo[1]) if tempo else 120,
                seed=int(hashlib.sha256(prompt.lower().encode()).hexdigest()[:7], 16),
                palette="fire" if re.search("feuer|fire|gold|orange", p) else
                "ice" if re.search(r"eis|\bice\b|türkis|cyan", p) else "neon",
                scenes=scenes)
    project["score"] = score.keywords(prompt, project)
    return project


OPERATORS = {"mirror": 100, "echo": 45, "invert": 100, "scanlines": 40}


def stack(scene):
    if isinstance(scene, str):
        return {"source": scene, "ops": []}
    return scene


def validate(d):
    limits = dict(seconds=(1, 600), bpm=(40, 220), seed=(0, 2**32-1))
    if not isinstance(d, dict) or set(d) - {"score"} != set(limits) | {"palette", "scenes"}:
        raise ValueError("Expected seconds, bpm, seed, palette, scenes")
    if "score" in d:
        score.validate(d["score"])
    for k, (lo, hi) in limits.items():
        if type(d[k]) != int or not lo <= d[k] <= hi:
            raise ValueError(f"{k} must be an integer in {lo}..{hi}")
    if (d["palette"] not in list(COLORS) or type(d["scenes"]) != list
            or not 1 <= len(d["scenes"]) <= 64):
        raise ValueError("Invalid palette or scenes")
    for item in d["scenes"]:
        node = stack(item)
        traced = isinstance(node, dict) and node.get("source") == "trace"
        if traced:
            tracer.validate(node.get("world"))
        if (not isinstance(node, dict)
                or set(node) != {"source", "ops"} | ({"world"} if traced else set())
                or node["source"] not in [*EFFECTS, "trace"]
                or not isinstance(node["ops"], list) or len(node["ops"]) > 12):
            raise ValueError("Expected a source and up to 12 operators per scene")
        for op in node["ops"]:
            if (not isinstance(op, dict) or set(op) != {"type", "amount"}
                    or op["type"] not in list(OPERATORS)
                    or type(op["amount"]) != int or not 0 <= op["amount"] <= 100):
                raise ValueError("Invalid operator or amount (0–100)")


def video_only(d):
    """Films and 3D scenes have no counterpart in the native player."""
    return any(stack(s)["source"] in (*films.FILMS, "trace") for s in d["scenes"])


def apply_ops(image, ops):
    for op in ops:
        amount = np.float32(op["amount"] / 100)
        if not amount:
            continue
        kind = op["type"]
        if kind == "scanlines":
            image[1::2] = image[1::2] * (1 - amount)
            continue
        if kind == "mirror":
            half = image.shape[1] // 2
            target = image[:, -half:]
            effect = image[:, :half][:, ::-1]
        else:
            target = image
            effect = (255 - image if kind == "invert" else
                      np.roll(image, image.shape[1] // 14, axis=1))
        target[:] = target * (1 - amount) + effect * amount
    return image


def soundtrack(d, path):
    music = d.get("score", score.default())
    levels = {k: v/100 for k, v in music["levels"].items()}
    tracks = instruments.blocks(d) if music.get("tracks") else None
    voice = score.vocals(d, music) if music["events"] and levels["voice"] else None
    rng = np.random.default_rng(d["seed"])
    root = 55 * 2**((d["seed"] % 5) / 12)
    with wave.open(str(path), "wb") as out:
        out.setparams((2, 2, 48000, 0, "NONE", ""))
        for sec in range(d["seconds"]):
            t = sec + np.arange(48000) / 48000
            b = t * d["bpm"] / 60
            u = b % 1 * 60 / d["bpm"]
            kick = np.sin(2*np.pi*(47*u + 3*(1-np.exp(-42*u)))) * np.exp(-10*u)
            hat = rng.normal(size=t.size)*np.exp(-45*((b+.5)%1))
            chord = np.take(music["chords"], (b//4).astype(int)%len(music["chords"]))
            freq = root * 2**(chord/12)
            bass = np.sin(2*np.pi*freq*u)*np.sin(np.pi*(b%1))**2
            note = np.take(music["melody"], (b*2).astype(int)%len(music["melody"]))
            v = b%0.5 * 60/d["bpm"]
            phase = 2*np.pi*freq*4*2**(note/12)*v
            env = np.sin(np.pi*(b*2%1))*np.exp(-8*v)
            fade = np.minimum(1, (d["seconds"]-t)*2)
            mix = levels["drums"]*(.65*kick + .085*hat) + levels["bass"]*.32*bass
            if voice is not None:
                mix += levels["voice"] * voice[sec*48000:(sec+1)*48000]
            stereo = np.stack([mix+levels["lead"]*.44*env*np.sin(phase*k) for k in (.998,1.002)], axis=1)
            if tracks is not None:
                stereo += next(tracks)
            out.writeframes((29000*fade[:,None]*np.tanh(stereo)).astype("<i2").tobytes())


def frame(d, w, h, t):
    sin, cos, exp = np.sin, np.cos, np.exp
    b = t*d["bpm"]/60
    pulse = exp(-6*(b%1))
    pos = t/d["seconds"]*len(d["scenes"])
    node = stack(d["scenes"][int(pos)])
    scene = node["source"]
    if scene in films.FILMS or scene == "trace":
        slot = d["seconds"]/len(d["scenes"])
        local = (pos - int(pos))*slot
        if scene == "trace":
            output = tracer.frame(node["world"], local, w, h, d["seed"] + round(t*1000))
        else:
            output = films.frame(scene, local, w, h)
        gain = min(1, local*2, (slot - local)*2)
        if gain < 1:
            output = (output*np.float32(max(0, gain))).astype("uint8")
        return apply_ops(output, node["ops"]).tobytes()
    a = .35*t + d["seed"]%100
    c, e = np.array(COLORS[d["palette"]], dtype="f")
    output = np.empty((h,w,3), dtype="uint8")
    x = (np.arange(w,dtype="f")+.5-w/2)*2/h
    for i in range(0,h,128):
        y = (np.arange(i,min(h,i+128),dtype="f")[:,None]+.5-h/2)*2/h
        r = np.sqrt(x*x+y*y+.0001)
        if scene == "tunnel":
            X, Y = x-.24*sin(a*2), y-.17*cos(a*3)
            R = np.sqrt(X*X+Y*Y+.001)
            angle = np.arctan2(Y,X)+a+.38*sin(4*R-a)
            z = 5/R+4*b
            lines = exp(-22*np.abs(sin(9*angle)))
            rings = exp(-9*np.abs(sin(z)))
            light = (.15+lines+rings)*(1-exp(-6*R)) + .9*exp(-7*R)
            hue = .5+.5*cos(3*angle+z*.3)
        elif scene == "aurora":
            light = 0
            for j in range(6):
                v = y+.36*sin(2*x+a+j*.3)+.19*cos(4*x-3*a+j*.24)
                light += .12*exp(-6*abs(v))+.45*exp(-95*abs(v))
            hue = .5+.5*sin(3*x+2*a+y)
        else:
            angle = np.arctan2(y,x)
            R = r-.48-.018*pulse
            corona = sin(17*angle+a*8)+cos(31*angle-a*6)+sin(57*angle+3*a)
            light = exp(-38*abs(R)) + (R>0)*exp(-6*R)*(.57+.14*corona)
            ring = np.sqrt((x+.32*y)**2+((y-.24*x)*5)**2)
            light += (y>.24*x-(R>0)*2)*exp(-13*abs(ring-.92))*(.6+.4*cos(94*ring-4*b))
            hue = .5+.5*cos(angle+a)
        stars = np.maximum(0, sin(x*391+y*127)*cos(x*79-y*433)-.996)*180
        gain = min(1, (pos%1)*14, (1-pos%1)*14)
        rgb = c+(e-c)*hue[...,None]
        intensity = (light*(1+.35*pulse)+stars+.045*exp(-r))*gain
        output[i:i+128] = np.clip(rgb*intensity[...,None]+[3,4,13],0,255)
    return apply_ops(output, node["ops"]).tobytes()


def render(d, output, width=1280, height=720, fps=30, workers=None):
    validate(d)
    if any(n%2 or n<2 or n>8192 for n in (width,height)) or not 1<=fps<=120:
        raise ValueError("Use even dimensions 2..8192 and 1..120 fps")
    cores = len(os.sched_getaffinity(0)) if hasattr(os,"sched_getaffinity") else os.cpu_count() or 1
    if any(stack(s)["source"] == "trace" for s in d["scenes"]):
        workers = 1  # the tracer already uses every core
    workers = workers or min(cores, max(1, 128000000//(width*height*3)))
    if workers < 1:
        raise ValueError("Invalid workers")
    with tempfile.TemporaryDirectory() as tmp:
        audio = Path(tmp)/"music.wav"
        soundtrack(d, audio)
        cmd = ["ffmpeg","-v","error","-n","-f","rawvideo","-pix_fmt","rgb24",
               "-s",f"{width}x{height}","-r",str(fps),"-i","pipe:0","-i",str(audio),
               "-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p",
               "-c:a","aac","-b:a","192k","-movflags","+faststart",str(Path(output).resolve())]
        count = fps*d["seconds"]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as ff, ThreadPoolExecutor(workers) as pool:
            jobs = {}
            for n in range(count+workers):
                if n<count:
                    jobs[n] = pool.submit(frame,d,width,height,n/fps)
                if n>=workers:
                    ff.stdin.write(jobs.pop(n-workers).result())
        if ff.returncode:
            raise RuntimeError("FFmpeg failed")


def main():
    parser = argparse.ArgumentParser(description="Render a procedural music video locally.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--prompt", help='English or German keywords, e.g. "8 seconds fire tunnel 135 BPM"')
    source.add_argument("--spec", help='Read a JSON scene plan from this file.', type=Path)
    parser.add_argument("--output", help='Write a new MP4 file (default demo.mp4).', default="demo.mp4")
    parser.add_argument("--plan", help='Print the validated JSON plan without rendering.', action="store_true")
    for key, default in (("width", 1280), ("height", 720)):
        parser.add_argument("--" + key, type=int, default=default,
                            help=f"Frame {key} in pixels, even, 2–8192 (default {default}).")
    parser.add_argument("--fps", type=int, default=30, help="Frames per second, 1–120 (default 30).")
    parser.add_argument("--workers", type=int, help="Render threads (default automatic).")
    args = parser.parse_args()
    if args.spec and args.spec.suffix == ".dreamer":
        from dreamer import document
        spec = document.compile_document(document.load(args.spec))
    else:
        spec = json.loads(args.spec.read_text()) if args.spec else plan(args.prompt)
    validate(spec)
    if args.plan:
        print(json.dumps(spec, indent=2))
    else:
        render(spec,args.output,args.width,args.height,args.fps,args.workers)
