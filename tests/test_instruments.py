import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import dreamer
from dreamer import instruments, native


class InstrumentTests(unittest.TestCase):
    def test_catalogue(self):
        patches = list(instruments.PATCHES.values())
        self.assertEqual([p.program for p in patches[:128]], list(range(128)))
        self.assertEqual([p.drum for p in patches[128:175]], list(range(35,82)))
        for name in instruments.PATCHES:
            d = dreamer.plan("1 second "+name.replace("_", " "))
            self.assertEqual(d["score"]["tracks"][0]["instrument"], name)
            dreamer.validate(d)

    def test_voice_and_notes(self):
        d = dreamer.plan('2 seconds violin flöte koto say "My piano"')
        tracks = d["score"]["tracks"]
        self.assertEqual([t["instrument"] for t in tracks], ["violin","flute","koto"])
        self.assertEqual(len(d["score"]["events"]), 1)
        self.assertIn("#define TRACKS", native.header(d))
        for bad in ([0,1,-1,70], [0,1,77,0], [1,float("nan"),42,42], [0,0,44,80]):
            tracks[0]["notes"] = [bad]
            with self.assertRaises(ValueError):
                dreamer.validate(d)

    def test_user_presets(self):
        from dreamer.soundfont import preset_map
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"mapping.json"
            with patch.dict(os.environ, DREAMER_SF2_MAP=str(path)):
                path.write_text('{"oud":[2,17]}')
                self.assertEqual(preset_map()["oud"], [2,17])
                path.write_text('{"oud":[0,128]}')
                with self.assertRaises(ValueError):
                    preset_map()

    def test_pan_and_duration(self):
        d = dreamer.plan("2 seconds 120 BPM cello")
        d["score"]["tracks"][0].update(pan=-100, notes=[[1,2,60,99],[1,1,67,84]])
        audio = np.vstack(list(instruments.blocks(d)))
        self.assertFalse(audio[:24000].any())
        self.assertFalse(audio[72000:].any())
        self.assertFalse(audio[:,1].any())
        self.assertTrue(audio[24000:72000,0].any())

    @unittest.skipUnless(os.getenv("DREAMER_TEST_SF2"), "Requires FluidSynth and GM bank")
    def test_soundfont_catalogue(self):
        d = dreamer.plan("1 second soundfont piano")
        keys = list(instruments.PATCHES)
        for start in range(0,len(keys),32):
            d["score"]["tracks"] = [
                dict(instrument=k, level=60, pan=0, notes=[[0,.5,60,90]])
                for k in keys[start:start+32]]
            dreamer.validate(d)
            audio = next(instruments.blocks(d))
            self.assertTrue(np.isfinite(audio).all() and audio.any())
        d["score"]["levels"]["voice"] = 0
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"sample.h"
            native.voice_header(d, path)
            self.assertIn("SAMPLE_GAIN 100",path.read_text())
