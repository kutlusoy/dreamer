import unittest

import numpy as np

from dreamer import cpp, document, page as pages, textures, tracer


def node(kind, *inputs, **params):
    return dict(type=kind, params=dict(params, **({"size": "64"} if not inputs else {})), inputs=list(inputs))


class TextureTests(unittest.TestCase):
    def test_every_operator(self):
        source = node("perlin")
        for kind, ((low, _), _, _) in textures.OPERATORS.items():
            with self.subTest(kind):
                made = node(kind, *[source]*low)
                textures.validate(made)
                image = textures.evaluate(made)
                self.assertEqual(image.shape, (64, 64, 3))
                self.assertTrue(0 <= image.min() <= image.max() <= 1)
                np.testing.assert_array_equal(image, textures.evaluate(made))

    def test_noise_tiles_and_merge(self):
        image = textures.evaluate(node("perlin", octaves=1))
        self.assertLess(np.abs(image[:, 0] - image[:, -1]).max(), .2)
        red, green = node("flat", color=[1, 0, 0]), node("flat", color=[0, 1, 0])
        np.testing.assert_allclose(textures.evaluate(node("merge", red, green))[0, 0], [1, 1, 0])

    def test_invalid(self):
        for bad in (node("merge", node("flat")), node("flat", color=[2, 0, 0]), dict(type="flat")):
            with self.assertRaises(ValueError):
                textures.validate(bad)

    def page(self):
        def block(kind, x, y, width=1, **params):
            return dict(type=kind, x=x, y=y, width=width, params=params)
        return dict(format=1, seconds=2, bpm=120, seed=1, palette="neon", blocks=[
            block("box", 0, 2), block("bricks", 1, 2, size="64"), block("cell", 2, 2, size="64"),
            block("material", 0, 3, 3), block("render", 0, 4, 3), block("timeline", 0, 5, 3)])

    def test_material_takes_color_and_bumps(self):
        project = document.compile_document(self.page())
        shape = project["scenes"][0]["world"]["objects"][0]
        self.assertEqual((shape["texture"]["type"], shape["height"]["type"]), ("bricks", "cell"))
        broken = self.page()
        broken["blocks"][0]["type"] = "perlin"
        with self.assertRaisesRegex(ValueError, "material reads shapes"):
            document.compile_document(broken)

    @unittest.skipUnless(cpp.shutil.which("g++"), "Install g++")
    def test_textured_picture(self):
        world = document.compile_document(self.page())["scenes"][0]["world"]
        painted = tracer.frame(world, 0, 48, 48, 1).astype(int)
        plain = dict(world, objects=[{k: v for k, v in world["objects"][0].items() if k not in ("texture", "height")}])
        self.assertGreater(np.abs(painted - tracer.frame(plain, 0, 48, 48, 1)).mean(), 2)
        rgb, _ = pages.render(self.page(), None, 1, 0, 32, 18, 1)
        self.assertEqual(len(rgb), 32*18*3)


if __name__ == "__main__":
    unittest.main()
