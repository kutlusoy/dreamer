import unittest

import numpy as np

import dreamer
from dreamer import cpp, document, page as pages


class PageTests(unittest.TestCase):
    def test_editing(self):
        start = pages.new_page()
        page, i = pages.add(start, "mirror", 10, 0)
        self.assertEqual((len(start["blocks"]), len(page["blocks"])), (2, 3))
        with self.assertRaisesRegex(ValueError, "no room"):
            pages.add(page, "invert", 11, 0)
        with self.assertRaisesRegex(ValueError, "no room"):
            pages.move(page, {i}, -8, 1)
        page = pages.move(page, {i}, 1, 0)
        self.assertEqual(pages.at(page, 12, 0), i)
        page = pages.update(pages.update(page, i, width=5, bypass=True), i, bypass=False)
        self.assertNotIn("bypass", page["blocks"][i])
        page = pages.set_param(page, i, "amount", 40)
        with self.assertRaises(ValueError):
            pages.set_param(page, i, "amount", 400)
        self.assertNotIn("params", pages.set_param(page, i, "amount", None)["blocks"][i])
        copied, chosen = pages.paste(page, [page["blocks"][i]], 0, 5)
        self.assertEqual(copied["blocks"][min(chosen)]["y"], 5)
        self.assertEqual(len(pages.delete(copied, chosen)["blocks"]), 3)

    def test_keys(self):
        value = dict(keys=[[0, 1], [2, 3]], loop=4)
        self.assertEqual(pages.set_key(value, 6, 5)["keys"], [[0, 1], [2, 5]])
        self.assertEqual(pages.set_key(value, 1, 9)["keys"], [[0, 1], [1, 9], [2, 3]])
        self.assertEqual(value["keys"], [[0, 1], [2, 3]])

    def test_pages_and_names(self):
        page = pages.add_page(pages.new_page(), "art")
        page, source = pages.add(page, "aurora", 2, 0, name="art")
        self.assertIsNone(pages.at(page, 2, 0))
        self.assertEqual(pages.at(page, 2, 0, "art"), source)
        page = pages.rename(page, source, "sky")
        page = pages.delete(page, {0})
        page, link = pages.add(page, "load", 2, 1, width=4)
        page = pages.set_param(page, link, "from", "sky")
        self.assertEqual(document.compile_document(page)["scenes"][0]["source"], "aurora")
        self.assertEqual(document.follow(page["blocks"], link), source - 1)
        renamed = pages.rename(page, source - 1, "clouds")
        self.assertEqual(renamed["blocks"][link]["params"], {"from": "clouds"})
        self.assertEqual(pages.references(renamed, "clouds"), [link])
        with self.assertRaisesRegex(ValueError, "already named"):
            pages.rename(renamed, link, "clouds")
        copied, chosen = pages.paste(renamed, [renamed["blocks"][source - 1]], 20, 0, "art")
        self.assertNotIn("name", copied["blocks"][min(chosen)])
        self.assertEqual(pages.page_names(pages.rename_page(renamed, "art", "pictures")), ["main", "pictures"])
        self.assertIn("no usable block", pages.analyze(pages.delete_page(renamed, "art"))[1])
        document.check_page(renamed)

    def test_named_loop_is_reported(self):
        page = pages.new_page()
        page["blocks"] += [dict(type="load", x=20, y=0, width=2, params={"from": "b"}),
                           dict(type="store", x=20, y=1, width=2, name="b")]
        self.assertIn("loop", pages.analyze(page)[1])

    def test_broken_page_names_the_block(self):
        page = pages.delete(pages.new_page(), {0})
        project, message, block = pages.analyze(page)
        self.assertEqual((project, block), (None, 0))
        self.assertIn("inputs", message)
        dreamer.validate(pages.fallback(page))
        document.check_page(page)
        with self.assertRaises(ValueError):
            document.to_bytes(page)
        self.assertTrue(document.to_bytes(page, draft=True))

    def test_orbit_keeps_the_distance(self):
        camera = dict(position=[0, 0, 5], target=[0, 0, 0])
        turned = pages.orbit(camera, yaw=np.pi/2)
        np.testing.assert_allclose(turned["position"], [5, 0, 0], atol=1e-3)
        np.testing.assert_allclose(pages.orbit(camera, zoom=.5)["position"], [0, 0, 2.5], atol=1e-3)

    def test_picture_of_an_effect_block(self):
        page = pages.new_page()
        rgb, camera = pages.render(page, pages.analyze(page)[0], 0, 2, 32, 18, 1)
        self.assertEqual((len(rgb), camera), (32*18*3, None))

    @unittest.skipUnless(cpp.shutil.which("g++"), "Install g++")
    def test_picture_of_3d_blocks(self):
        page = document.load("samples/orrery/orrery.dreamer")
        project = pages.analyze(page)[0]
        kinds = {b["type"]: i for i, b in enumerate(page["blocks"])}
        for kind in ("sphere", "material", "camera", "render"):
            with self.subTest(kind):
                rgb, camera = pages.render(page, project, kinds[kind], 1, 32, 18, 1)
                self.assertEqual(len(rgb), 32*18*3)
                self.assertIn("position", camera)
        view = dict(position=[0, 9, 1], target=[0, 0, 0])
        self.assertEqual(pages.render(page, project, None, 1, 32, 18, 1, view)[1]["position"], [0, 9, 1])


if __name__ == "__main__":
    unittest.main()
