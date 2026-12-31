"""Neural speech with the Kokoro model, run on the CPU.

python -m dreamer.voices fetch downloads the model and the voices once.
"""
import argparse
import os
from functools import lru_cache
from pathlib import Path
from urllib.request import urlopen

import numpy as np

SOURCE = "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main/"
# Voice of a score event: Kokoro voice. Names starting with b speak British English.
VOICES = dict(female="af_heart", male="am_michael", bass="bm_george", baritone="bm_george",
              tenor="am_michael", countertenor="am_michael", contralto="bf_emma", alto="bf_emma",
              mezzo="af_heart", soprano="af_heart")


def folder():
    return Path(os.environ.get("DREAMER_KOKORO") or Path.home()/".cache/dreamer/kokoro")


def _download(url, target):
    part = target.with_name(target.name + ".part")
    with urlopen(url, timeout=60) as response, open(part, "wb") as out:
        while block := response.read(1 << 20):
            out.write(block)
    part.replace(target)


def fetch(target=None, report=print):
    """Download what is missing into the voice folder, about 330 MB."""
    target = Path(target or folder())
    target.mkdir(parents=True, exist_ok=True)
    if not (target/"kokoro.onnx").exists():
        report("Downloading the model, 326 MB")
        _download(SOURCE + "onnx/model.onnx", target/"kokoro.onnx")
    styles = {}
    for name in sorted(set(VOICES.values())):
        report(f"Downloading voice {name}")
        _download(SOURCE + f"voices/{name}.bin", target/f"{name}.bin")
        styles[name] = np.fromfile(target/f"{name}.bin", "<f4").reshape(-1, 1, 256)
        (target/f"{name}.bin").unlink()
    with open(target/"voices.npz", "wb") as out:
        np.savez(out, **styles)
    return target


@lru_cache(maxsize=1)
def _model(path):
    try:
        from kokoro_onnx import Kokoro
    except ImportError as exc:
        raise RuntimeError("Install the voice packages: pip install -r packaging/voice-requirements.txt") from exc
    if not all((path/name).is_file() for name in ("kokoro.onnx", "voices.npz")):
        raise ValueError("The Kokoro files are missing, run: python -m dreamer.voices fetch")
    return Kokoro(str(path/"kokoro.onnx"), str(path/"voices.npz"))


@lru_cache(maxsize=128)
def speak(text, voice, speed=1.0):
    """Samples and sample rate of one phrase, without silence around it."""
    name = VOICES[voice]
    x, rate = _model(folder()).create(text, voice=name, speed=speed,
                                      lang="en-gb" if name.startswith("b") else "en-us")
    active = np.flatnonzero(np.abs(x) > .003)
    if not active.size:
        raise ValueError("Voice text produced no speech")
    return np.asarray(x[max(0, active[0] - rate//50):active[-1] + rate//20], float), rate


def main(argv=None):
    parser = argparse.ArgumentParser(description="Voices for the kokoro engine.")
    parser.add_argument("command", choices=["fetch"])
    parser.add_argument("folder", nargs="?", help="default: DREAMER_KOKORO or ~/.cache/dreamer/kokoro")
    args = parser.parse_args(argv)
    print("Voices are in", fetch(args.folder))


if __name__ == "__main__":
    main()
