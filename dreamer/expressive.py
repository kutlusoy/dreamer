"""Local neural speech and sustained-note rendering."""
import os
from functools import lru_cache

import numpy as np

from dreamer import voices


def _world():
    try:
        import pyworld
        from scipy.signal import resample_poly
    except ImportError as exc:
        raise RuntimeError("Install the voice packages: pip install -r packaging/voice-requirements.txt") from exc
    return pyworld, resample_poly


class Performer:
    """Speaks and sings with a neural voice. A key is (text, voice of the event, model)."""

    def __init__(self, rate):
        self.world, self.resample = _world()
        self.rate = rate
        self.models = {}
        self.source = lru_cache(maxsize=12)(self._source)

    def _source(self, text, model):
        try:
            from piper import PiperVoice
        except ImportError as exc:
            raise RuntimeError("Install the optional Piper, pyworld and scipy dependencies") from exc
        if model not in self.models:
            name = "DREAMER_PIPER_" + model.upper()
            if not os.getenv(name):
                raise ValueError(f"Set {name} to a local Piper ONNX voice file")
            self.models[model] = PiperVoice.load(os.environ[name], use_cuda=False)
        voice = self.models[model]
        sr = voice.config.sample_rate
        chunks = [c.audio_float_array for c in voice.synthesize(text)]
        if not chunks:
            raise ValueError("Piper produced no speech")
        x = np.concatenate(chunks).astype(float)
        active = np.flatnonzero(abs(x) > .002)
        if not active.size:
            raise ValueError("Piper produced silence")
        return x[max(0, active[0]-sr//50):active[-1]+sr//30], sr

    def render(self, key, count, note, register, depth):
        x, sr = self.source(*key)
        if note is None:
            return self.resample(x, self.rate, sr)[:count]
        f0, spectrum, noise = self.world.wav2world(x, sr)
        # Stretch the longest voiced region, preserving consonants at either end.
        edges = np.diff(np.r_[0, f0 > 0, 0])
        runs = list(zip(np.where(edges == 1)[0], np.where(edges == -1)[0]))
        if not runs:
            return self.resample(x, self.rate, sr)[:count]
        a, b = max(runs, key=lambda pair: pair[1]-pair[0])
        margin = (b-a)//5
        a, b = a+margin, b-margin
        n = int(np.ceil(count*200/self.rate))+1
        t = np.arange(n)/200
        scale = min(1, n/len(f0))
        pos = np.interp(np.arange(n), [0, a*scale, n-(len(f0)-b)*scale, n],
                        [0, a, b, len(f0)])
        i = np.minimum(pos.astype(int), len(f0)-1)
        j = np.minimum(i+1, len(f0)-1)

        def stretch(matrix):
            return matrix[i] + (matrix[j]-matrix[i])*(pos-i)[:, None]

        if register:
            axis = np.arange(spectrum.shape[1])
            spectrum = np.array([np.interp(axis/register.formant**.5, axis, row, right=1e-14)
                                 for row in spectrum])
        speed = register.rate if register else 5.1
        cents = -28*np.exp(-t/.055) + 5*np.sin(7*t+speed)
        cents += 320*depth*np.minimum(1, t/.32)*np.sin(2*np.pi*speed*t)
        pitch = np.where(f0[i] > 0, 440*2**((note-69+cents/100)/12), 0.)
        sung = self.world.synthesize(pitch, np.maximum(stretch(spectrum), 1e-14), stretch(noise), sr)
        if not np.isfinite(sung).all():
            raise ValueError("WORLD produced invalid audio")
        return self.resample(sung, self.rate, sr)[:count]


class Kokoro(Performer):
    """Keys are (text, voice of the event)."""

    def _source(self, text, voice):
        return voices.speak(text, voice)

    def render(self, key, count, note, register, depth):
        if note is not None:
            # Each voice has its own timbre, so the spectrum is only shifted a little.
            gentle = register and register._replace(formant=register.formant**.5)
            return super().render(key, count, note, gentle, depth)
        x, sr = self.source(*key)
        # Speak faster rather than losing the end of the sentence.
        need = len(x)*self.rate/sr/count
        if need > 1.02:
            x, sr = voices.speak(*key, round(min(1.5, need*1.04), 2))
        return self.resample(x, self.rate, sr)[:count]
