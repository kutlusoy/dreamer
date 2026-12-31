import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from dreamer import choir, score, voices


def tone(text, voice, speed=1.0):
    return np.sin(np.arange(int(24000/speed))*.06), 24000


class VoiceTests(unittest.TestCase):
    def test_every_voice_is_mapped(self):
        self.assertLessEqual(set(choir.REGISTERS) | {"female", "male"}, set(voices.VOICES))

    def test_missing_files_are_explained(self):
        with tempfile.TemporaryDirectory() as tmp:
            voices._model.cache_clear()
            with self.assertRaisesRegex((ValueError, RuntimeError), "fetch|voice packages"):
                voices._model(Path(tmp))

    @unittest.skipUnless(__import__("importlib").util.find_spec("pyworld"), "needs the voice packages")
    def test_long_sentences_are_spoken_faster(self):
        music = score.default() | dict(vocal_engine="kokoro", events=[
            dict(mode="say", text="Hello", beat=0, beats=1.6, note=60)])
        score.validate(music)
        with patch("dreamer.voices.speak", side_effect=tone) as speak:
            track = score.vocals(dict(seconds=2, bpm=120), music)
        self.assertEqual(len(speak.call_args_list), 2)
        self.assertGreater(speak.call_args_list[-1].args[2], 1.2)
        self.assertGreater(np.abs(track).max(), .05)


if __name__ == "__main__":
    unittest.main()
