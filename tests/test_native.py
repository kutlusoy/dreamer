import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

import dreamer
from dreamer import native


class NativeTests(unittest.TestCase):
    def test_numeric_only(self):
        project = dreamer.plan('sing "Do not embed this"')
        self.assertNotIn("embed", native.header(project))
        project["seed"] = "invalid"
        with self.assertRaises(ValueError):
            native.header(project)

    @unittest.skipUnless(sys.platform.startswith("linux") and os.getenv("DREAMER_NATIVE"),
                         "Set DREAMER_NATIVE=1 with SDL2 development headers")
    def test_player(self):
        project = dreamer.plan("1 second tunnel orbit aurora mirror echo invert scanlines harp kick")
        project["score"]["levels"].update(drums=0, bass=0, lead=0)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            exe = folder/"demo"
            native.build(project, exe)
            subprocess.run([exe], check=True, timeout=10,
                           env=dict(os.environ, SDL_AUDIODRIVER="dummy", SDL_VIDEODRIVER="dummy"))
            (folder/"project.h").write_text(native.header(project))
            (folder/"voice.h").touch()
            probe = folder/"probe.c"
            probe.write_text("""
#define main player_main
#include "player.c"
#undef main
#include <stdio.h>
int main(void) {
    for(int i=0;i<3;i++) {
        frame((i+.5)/3);
        fwrite(pixels,1,sizeof pixels,stdout);
    }
    int16_t pcm[4800];
    sound(pcm,0,2400);
    fwrite(pcm,1,sizeof pcm,stdout);
    return 0;
}
""")
            subprocess.run(["cc", "-Inative", "-I", tmp, "-I/usr/include/SDL2", probe,
                            "-o", folder/"probe", "-lSDL2", "-lm"], check=True)
            data = subprocess.check_output([folder/"probe"])
            self.assertTrue(any(data[-9600:]))
            pixels = np.frombuffer(data[:-9600], np.uint8).reshape(3, 216, 384, 4)
            for i, image in enumerate(pixels):
                reference = dreamer.frame(project, 384, 216, (i+.5)/3)
                expected = np.frombuffer(reference, np.uint8).reshape(216, 384, 3)
                self.assertLess(np.abs(image[:, :, 2::-1].astype(float)-expected).mean(), 1)
