"""Editable beat-based score and offline English speech vocoder."""
import json
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler

import numpy as np

RATE = 48000
LEVELS = dict(drums=100, bass=100, lead=100, voice=85)


def default():
    return dict(levels=LEVELS.copy(), chords=[0, -4, -2, -5],
                melody=[0, 7, 12, 15, 19, 12, 7, 10], events=[])


def validate(score):
    def bounded(x, low, high):
        return type(x) in (float, int) and low <= x <= high

    if not isinstance(score, dict) or score.keys() != default().keys():
        raise ValueError("Expected levels, chords, melody and events")
    levels = score["levels"]
    if (not isinstance(levels, dict) or levels.keys() != LEVELS.keys()
            or any(type(v) != int or not 0 <= v <= 100 for v in levels.values())):
        raise ValueError("Set drums, bass, lead and voice to integers from 0 to 100")
    for key in ("chords", "melody"):
        notes = score[key]
        if (not isinstance(notes, list) or not 1 <= len(notes) <= 64
                or any(type(n) != int or not -24 <= n <= 24 for n in notes)):
            raise ValueError(f"{key} needs 1–64 integer offsets from -24 to 24")
    events = score["events"]
    if not isinstance(events, list) or len(events) > 256:
        raise ValueError("Maximum 256 vocal events")
    for e in events:
        if (not isinstance(e, dict) or set(e) != {"mode", "text", "beat", "beats", "note"}
                or e["mode"] not in ("sing", "say") or not isinstance(e["text"], str)
                or not e["text"].strip() or len(e["text"]) > 120 or not e["text"].isascii()
                or not e["text"].isprintable() or not bounded(e["beat"], 0, 2200)
                or not bounded(e["beats"], .125, 16) or type(e["note"]) != int
                or not 36 <= e["note"] <= 84):
            raise ValueError("Check vocal text (English ASCII), mode, timing and MIDI note")


def keywords(prompt, project):
    s = default()
    beat = 0
    for mode, line in re.findall(r'\b(say|sing|sprich|singe?)\s*[: ]?\s*"([^"]+)"', prompt, re.I):
        spoken = mode.lower() in ("say", "sprich")
        for i, word in enumerate([line] if spoken else line.split()):
            length = min(16, max(2, len(word.split()))) if spoken else 1
            note = 57 + project["seed"] % 5 + [0, 3, 7, 5][i % 4]
            s["events"].append(dict(mode="say" if spoken else "sing", text=word,
                                    beat=beat, beats=length, note=note))
            beat += length
    return s


def generate(prompt, model):
    if not isinstance(model, str) or not re.fullmatch(r'[\w.:-]{1,100}', model):
        raise ValueError("Enter an installed Ollama model name")
    guide = (Path(__file__).resolve().parents[1] / "AGENTS.md").read_text(encoding="utf-8")
    # Container instructions are for coding agents, not the Studio JSON composer.
    guide = guide.split("## Project format", 1)[-1]
    payload = dict(model=model, stream=False, format="json", prompt=prompt,
                   system=guide + "\nReturn only one complete Dreamer JSON project including score. "
                   "Compose an original arrangement. Do not execute commands or return Markdown.")
    request = Request("http://127.0.0.1:11434/api/generate", json.dumps(payload).encode(),
                      {"Content-Type": "application/json"})
    try:
        with build_opener(ProxyHandler({})).open(request, timeout=180) as response:
            return json.loads(json.load(response)["response"])
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise ValueError("Check local Ollama, model name and JSON output") from exc


def speech(text):
    # Keep user text out of FFmpeg's filter expression.
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "line.txt").write_text(text, encoding="ascii")
        try:
            raw = subprocess.check_output(
                ["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                 "flite=textfile=line.txt:voice=slt", "-t", "24", "-ar", str(RATE),
                 "-ac", "1", "-f", "f32le", "-"], cwd=tmp, timeout=30)
        except (OSError, subprocess.SubprocessError) as exc:
            raise RuntimeError("Voice needs FFmpeg with the flite filter and slt voice") from exc
    x = np.frombuffer(raw, "<f4")
    active = np.flatnonzero(abs(x) > .005)
    if not active.size:
        raise ValueError("Voice text produced no speech")
    return x[active[0]:active[-1]+1]


def sing(x, note, count):
    # Transfer the time-varying spectral envelope to a pitched sawtooth.
    size, hop = 2048, 512
    window = np.hanning(size)
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, size//2), size)[::hop]
    spectrum = abs(np.fft.rfft(frames * window))
    bands = np.arange(0, size//2, 8)
    envelope = np.sqrt(np.add.reduceat(spectrum**2, bands, axis=1))
    output = np.zeros(count + size)
    t = np.arange(count + size) / RATE
    pitch = 440 * 2**((note-69)/12)
    carrier = ((pitch*t + .04*np.sin(2*np.pi*5*t)) % 1) - .5
    scale = len(frames) / max(1, count/hop)
    for start in range(0, count, hop):
        idx = min(len(frames)-1, int(start/hop*scale))
        block = np.fft.rfft(carrier[start:start+size]*window)
        energy = np.sqrt(np.add.reduceat(abs(block)**2, bands))
        gain = np.repeat(envelope[idx]/(energy+.01), 8)
        block[:-1] *= gain
        block[-1] = 0
        output[start:start+size] += np.fft.irfft(block)*window
    return output[size//2:size//2+count]


def vocals(project, score):
    track = np.zeros(RATE*project["seconds"], dtype="f")
    samples = RATE*60/project["bpm"]
    cache = {}
    for e in score["events"]:
        start = round(e["beat"]*samples)
        count = min(round(e["beats"]*samples), len(track)-start)
        if count <= 0:
            continue
        text = e["text"]
        if text not in cache:
            cache[text] = speech(text)
        x = cache[text]
        if e["mode"] == "sing":
            x = sing(x, e["note"], count)
        else:
            x = x[:count]
        fade = np.minimum(1, np.minimum(np.arange(len(x)), np.arange(len(x))[::-1])/240)
        track[start:start+len(x)] += fade*x*(.18/max(.01, np.sqrt(np.mean(x*x))))
    return track
