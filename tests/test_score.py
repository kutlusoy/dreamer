import io
import json
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np

import dreamer
from dreamer import document, score


class ScoreTests(unittest.TestCase):
    def test_keywords(self):
        d = dreamer.plan('orbit say "Fire tunnel" sing "Dream on"')
        dreamer.validate(d)
        self.assertEqual(d["scenes"], ["orbit"])
        self.assertEqual(d["palette"], "neon")
        self.assertEqual([e["beat"] for e in d["score"]["events"]], [0, 2, 3])
        d["score"]["events"][1]["note"] = 100
        with self.assertRaises(ValueError):
            dreamer.validate(d)

    def test_legacy(self):
        d = document.read_project("examples/example.dreamer")
        dreamer.validate(d)
        self.assertNotIn("score", d)
        with self.assertRaises(ValueError):
            score.validate(score.default() | {"melody": []})

    def test_local_model(self):
        d = document.read_project("examples/song.dreamer")
        with patch("dreamer.score.build_opener") as client:
            client.return_value.open.return_value = io.BytesIO(
                json.dumps({"response": json.dumps(d)}).encode())
            result = score.generate("Make a song", "test:1")
        dreamer.validate(result)
        self.assertEqual(result, d)

    def test_vocal_timing(self):
        d = dreamer.plan('2 seconds 120 BPM sing "Dream"')
        music = d["score"]
        music["levels"].update(drums=0, bass=0, lead=0)
        music["events"][0]["beat"] = 1
        tone = np.sin(np.arange(12000)*.03)
        with tempfile.TemporaryDirectory() as tmp, patch("dreamer.score.speech", return_value=tone):
            path = Path(tmp)/"song.wav"
            dreamer.soundtrack(d, path)
            with wave.open(str(path)) as audio:
                samples = np.frombuffer(audio.readframes(96000), "<i2").reshape(-1, 2)
            self.assertFalse(samples[:24000].any())
            self.assertTrue(samples[24000:48000].any())
            self.assertFalse(samples[48000:].any())

    def test_ensemble(self):
        d = dreamer.plan('male say "Hello" female sing "Hi" duet "One" chor "Two"')
        dreamer.validate(d)
        events = d["score"]["events"]
        self.assertEqual([e["voice"] for e in events[:4]], ["male", "female", "male", "female"])
        self.assertEqual([e["beat"] for e in events], [0,2,3,3,4,4,4,4])
        self.assertEqual(len({e["note"] for e in events[4:]}), 4)
        for key, value in [("level", 101), ("voice", "unknown"), ("level", True)]:
            with self.assertRaises(ValueError):
                score.validate(score.default() | {"events": [events[0] | {key:value}]})

    def test_voice_cache_and_mute(self):
        project = dreamer.plan('4 seconds say male "Hi" say female "Hi" say male "Hi"')
        events = project["score"]["events"]
        events.append(events[0] | {"text": "Muted", "level": 0})
        with patch("dreamer.score.speech", return_value=np.ones(4800)) as synth:
            track = score.vocals(project, project["score"])
        self.assertEqual([c.args for c in synth.call_args_list], [("Hi","male"),("Hi","female")])
        self.assertTrue(track.any())
