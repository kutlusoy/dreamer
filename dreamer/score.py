"""Editable beat-based score and offline English speech vocoder."""
import json
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler

import numpy as np

from dreamer import choir, instruments

RATE = 48000
LEVELS = dict(drums=100, bass=100, lead=100, voice=85)


def default():
    return dict(levels=LEVELS.copy(), chords=[0, -4, -2, -5],
                melody=[0, 7, 12, 15, 19, 12, 7, 10], events=[])


def validate(score):
    def bounded(x, low, high):
        return type(x) in (float, int) and low <= x <= high

    if not isinstance(score, dict) or set(score) - {"style", "tracks", "bank", "vocal_engine"} != default().keys():
        raise ValueError("Expected levels, chords, melody and events")
    if score.get("style", "original") not in tuple(choir.STYLES):
        raise ValueError("Unknown musical style")
    if score.get("vocal_engine", "classic") not in ("classic", "piper-world"):
        raise ValueError("Unknown vocal engine")
    instruments.validate(score)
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
        if (not isinstance(e, dict) or e.get("voice", "female") not in tuple(VOICES)
                or type(e.get("level", 100)) != int or not 0 <= e.get("level", 100) <= 100
                or e.get("nuance", "natural") not in tuple(choir.NUANCES)
                or set(e) - {"voice", "level", "nuance"} != {"mode", "text", "beat", "beats", "note"}
                or e["mode"] not in ("sing", "say") or not isinstance(e["text"], str)
                or not e["text"].strip() or len(e["text"]) > 120 or not e["text"].isascii()
                or not e["text"].isprintable() or not bounded(e["beat"], 0, 2200)
                or not bounded(e["beats"], .125, 16) or type(e["note"]) != int
                or not 36 <= e["note"] <= 84):
            raise ValueError("Check vocal text (English ASCII), mode, timing, note, voice and level")


VOICES = {"female": "slt", "male": "rms"}
VOICES.update({k: VOICES[v.model] for k, v in choir.REGISTERS.items()})
ENSEMBLES = {
    "duet": [("male", -5), ("female", 0)],
}


def parts(event, group):
    """Expand a preset to independent editable notes, keeping intervals intact."""
    if group == "choir":
        group = "satb"
    if not isinstance(group, str) or group in choir.REGISTERS or group in choir.GROUPS:
        return choir.voices(event, group)
    if group not in ENSEMBLES:
        return [dict(event, voice=group)]
    notes = ENSEMBLES[group]
    root = min(84 - max(n for _, n in notes), max(36 - min(n for _, n in notes), event["note"]))
    level = round(event.get("level", 100) / len(notes)**.5)
    return [dict(event, note=root + offset, voice=voice, level=level)
            for voice, offset in notes]


def keywords(prompt, project):
    s = default()
    beat = 0
    words = re.sub(r'"[^"]*"', '', prompt.lower())
    aliases = {"männlich": "male", "weiblich": "female", "duett": "duet", "chor": "satb",
               "choir": "satb", "sopran": "soprano", "alt": "alto", "bariton": "baritone",
               "kontraalt": "contralto", "mezzosopran": "mezzo", "vollchor": "full choir"}
    styles = {"barock": "baroque", "klassik": "classical", **{k:k for k in choir.STYLES}}
    tokens = re.findall(r"\w+", words)
    style = next((styles[k] for k in tokens if k in styles), None)
    if style:
        choir.arrange(s, style)
        if not re.search(r"\d+\s*bpm", words):
            project["bpm"] = choir.STYLES[style].bpm
    if "piper" in tokens:
        s["vocal_engine"] = "piper-world"
    tracks = instruments.sketch(words, project)
    if tracks:
        s["tracks"] = tracks
        s["bank"] = "soundfont" if "soundfont" in tokens else "synth"
        s["levels"]["lead"] = 0
    nuance = next((k for k in tokens if k in choir.NUANCES), None)
    names = "|".join([*aliases, *VOICES, "duet", *choir.GROUPS])
    cast = rf"(?:{names})(?:\+(?:{names})){{0,7}}"
    pattern = (rf'\b(?:({cast})\s+)?(?:(say|sing|sprich|singe?)\b\s*)?'
               rf'(?:({cast})\b)?\s*:?\s*"([^"]+)"')
    for before, mode, after, line in re.findall(pattern, prompt, re.I):
        if not (before or mode or after):
            continue
        name = (before or after or "female").lower()
        group = aliases.get(name, name)
        if "+" in name:
            group = [aliases.get(k, k) for k in name.split("+")]
            if not all(k in choir.REGISTERS for k in group):
                raise ValueError("Combine named choir sections only")
        spoken = mode.lower() in ("say", "sprich")
        for i, word in enumerate([line] if spoken else line.split()):
            length = min(16, max(2, len(word.split()))) if spoken else 1
            note = 57 + project["seed"] % 5 + [0, 3, 7, 5][i % 4]
            if group == "male":
                note -= 12
            event = dict(mode="say" if spoken else "sing", text=word,
                         beat=beat, beats=length, note=note)
            if nuance:
                event["nuance"] = nuance
            s["events"].extend(parts(event, group))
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


def speech(text, voice="female"):
    # Keep user text out of FFmpeg's filter expression.
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "line.txt").write_text(text, encoding="ascii")
        try:
            raw = subprocess.check_output(
                ["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                 f"flite=textfile=line.txt:voice={VOICES[voice]}", "-t", "24", "-ar", str(RATE),
                 "-ac", "1", "-f", "f32le", "-"], cwd=tmp, timeout=30)
        except (OSError, subprocess.SubprocessError) as exc:
            raise RuntimeError(f"Voice needs FFmpeg with Flite and the {VOICES[voice]} voice") from exc
    x = np.frombuffer(raw, "<f4")
    active = np.flatnonzero(abs(x) > .005)
    if not active.size:
        raise ValueError("Voice text produced no speech")
    return x[active[0]:active[-1]+1]


def sing(x, note, count, register=None, depth=.04):
    # Transfer the time-varying spectral envelope to a pitched sawtooth.
    size, hop = 2048, 512
    window = np.hanning(size)
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, size//2), size)[::hop]
    spectrum = abs(np.fft.rfft(frames * window))
    bands = np.arange(0, size//2, 8)
    envelope = np.sqrt(np.add.reduceat(spectrum**2, bands, axis=1))
    if register:
        axis = np.arange(envelope.shape[1])
        envelope = np.array([np.interp(axis/register.formant, axis, band, right=0)
                             for band in envelope])
    output = np.zeros(count + size)
    t = np.arange(count + size) / RATE
    pitch = 440 * 2**((note-69)/12)
    carrier = ((pitch*t + depth*np.sin(2*np.pi*(register.rate if register else 5)*t)) % 1) - .5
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
    style = choir.STYLES[score.get("style", "original")]
    performer = None
    if score.get("vocal_engine") == "piper-world" and score["events"]:
        from dreamer.expressive import Performer
        performer = Performer(RATE)
    for e in score["events"]:
        start = round(e["beat"]*samples)
        count = min(round(e["beats"]*samples), len(track)-start)
        if count <= 0:
            continue
        level = e.get("level", 100)/100
        if not level:
            continue
        gain, slope, gate, vibrato = choir.NUANCES[e.get("nuance", "natural")]
        register = choir.REGISTERS.get(e.get("voice"))
        key = (e["text"], register.model if register else e.get("voice", "female"))
        note = e["note"] if e["mode"] == "sing" else None
        if note is not None:
            count = max(1, round(count*min(1, style.gate*gate)))
        if performer:
            x = performer.render(key, count, note, register, style.vibrato*vibrato)
        else:
            if key not in cache:
                cache[key] = speech(*key)
            x = cache[key]
            if note is not None:
                x = sing(x, note, count, register, style.vibrato*vibrato)
            else:
                if register:
                    x = np.interp(np.arange(0, len(x), register.formant), np.arange(len(x)), x)
                x = x[:count]
        fade = np.minimum(1, np.minimum(np.arange(len(x)), np.arange(len(x))[::-1])/240)
        fade *= np.linspace(gain, gain*slope, len(x))
        attack = style.attack_ms
        if e.get("nuance") == "legato":
            attack = max(attack, 35)
            fade *= np.minimum(1, np.arange(len(x), 0, -1)/(.04*RATE))
        if attack > 5:
            fade *= np.minimum(1, np.arange(len(x))/(attack*RATE/1000))
        track[start:start+len(x)] += level*fade*x*(.18/max(.01, np.sqrt(np.mean(x*x))))
    return track
