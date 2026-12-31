import unittest

import numpy as np

import dreamer
from dreamer import document, effects, font, page as pages, tracer


def chain(*kinds):
    page = pages.delete(pages.new_page(), {0, 1})
    for y, kind in enumerate(kinds):
        page, _ = pages.add(page, kind, 0, y)
    return page


def picture(page, time=1.0):
    return np.frombuffer(dreamer.frame(document.compile_document(page), 64, 36, time), "uint8").astype(int)


class EffectTests(unittest.TestCase):
    def test_every_effect_changes_the_picture(self):
        plain = picture(chain("orbit", "timeline"))
        for name, (inputs, _, _) in effects.EFFECTS.items():
            if inputs != (1, 1):
                continue
            with self.subTest(name):
                page = chain("orbit", name, "timeline")
                if name == "grade":
                    page = pages.set_param(page, 1, "saturation", 0)
                if name in ("soften", "shift", "pixelate"):
                    page = pages.set_param(page, 1, "amount", 100)
                self.assertGreater(np.abs(picture(page) - plain).max(), 3)
                self.assertTrue(dreamer.video_only(document.compile_document(page)))

    def test_animated_and_on_the_beat(self):
        page = chain("orbit", "grade", "timeline")
        page = pages.set_param(page, 1, "brightness", 1)
        page = pages.set_param(page, 1, "beat", 1)
        self.assertGreater(picture(page, 1.0).mean(), picture(page, 1.4).mean() + 20)
        page = pages.set_param(page, 1, "amount", {"keys": [[0, 0], [2, 100]]})
        self.assertGreater(picture(page, 2.0).mean(), picture(page, .0).mean() + 20)

    def test_layer_reads_two_pictures(self):
        page = pages.delete(pages.new_page(), {0, 1})
        page, _ = pages.add(page, "orbit", 0, 0)
        page, _ = pages.add(page, "aurora", 3, 0)
        page, _ = pages.add(page, "layer", 0, 1, width=6)
        page, _ = pages.add(page, "timeline", 0, 2)
        both = picture(page)
        self.assertGreater(both.sum(), picture(chain("orbit", "timeline")).sum())
        with self.assertRaisesRegex(ValueError, "cannot be turned back"):
            document.from_project(document.compile_document(page))

    def test_font(self):
        self.assertEqual(set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,!?") - set(font.GLYPHS), set())
        full = font.coverage("HI|there", 160, 90, 20, 80, 45, 1, 1)
        half = font.coverage("HI|there", 160, 90, 20, 80, 45, 1, .3)
        self.assertGreater(full.sum(), 2*half.sum())
        self.assertEqual(font.coverage("", 16, 9, 4, 8, 4, 1, 1).max(), 0)


@unittest.skipUnless(__import__("shutil").which("g++"), "needs g++")
class SceneTests(unittest.TestCase):
    def test_particles_and_light(self):
        page = pages.delete(pages.new_page(), {0, 1})
        page, sparks = pages.add(page, "particles", 0, 0)
        page = pages.set_param(page, sparks, "count", 40)
        page, lamp = pages.add(page, "light", 3, 0)
        page, _ = pages.add(page, "material", 0, 1, width=6)
        page, _ = pages.add(page, "render", 0, 2)
        page, _ = pages.add(page, "timeline", 0, 3)
        world = document.compile_document(page)["scenes"][0]["world"]
        spray, light = world["objects"]
        self.assertEqual(light["material"], {})
        first = [p for _, p in tracer.placements(spray, 0)]
        self.assertEqual(len(first), 40)
        self.assertFalse(np.allclose(first[0], tracer.placements(spray, .5)[0][1]))
        lit = picture(page)
        dark = picture(pages.set_param(page, lamp, "strength", 0))
        self.assertGreater(lit.mean(), dark.mean())
        with self.assertRaisesRegex(ValueError, "particles have no mesh"):
            mesh, _ = pages.add(pages.delete(page, {2, 3, 4}), "bend", 0, 1)
            document.evaluate(mesh["blocks"])


if __name__ == "__main__":
    unittest.main()
