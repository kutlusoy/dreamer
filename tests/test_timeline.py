import unittest

import dreamer
from dreamer import document, page as pages, timeline, tracer


def two_scenes():
    page = pages.delete({**pages.new_page(), "seconds": 12}, {1})
    page, _ = pages.add(page, "aurora", 6, 1)
    return pages.add(page, "timeline", 2, 2, width=8)[0]


class TimelineTests(unittest.TestCase):
    def test_lengths(self):
        clip = lambda **c: {"clip": c}
        self.assertEqual(timeline.durations(["orbit", "orbit"], 8), [4, 4])
        self.assertEqual(timeline.durations([clip(seconds=6), "orbit", "orbit"], 10), [6, 2, 2])
        self.assertEqual(timeline.durations([clip(seconds=2), clip(seconds=2)], 8), [4, 4])
        self.assertEqual(timeline.locate([clip(seconds=6), "orbit"], 8, 7)[:2], (1, 6))
        self.assertEqual(timeline.local_time(clip(speed=2, start=1), 3), 7)
        self.assertEqual(timeline.gain(0, 4, 0, .5), 1)
        with self.assertRaisesRegex(ValueError, "speed"):
            timeline.validate(dict(speed=-1))

    def test_clips_reach_the_picture(self):
        page = two_scenes()
        sources = pages.timeline_inputs(page)
        plain = document.compile_document(page)
        page = pages.set_clip(page, sources[0], seconds=6, fade=0)
        project = document.compile_document(page)
        self.assertEqual(timeline.durations(project["scenes"], 12), [6, 6])
        self.assertTrue(dreamer.video_only(project))
        self.assertNotEqual(dreamer.frame(project, 32, 18, .01), dreamer.frame(plain, 32, 18, .01))
        moved = pages.move_boundary(page, 0, 3)
        self.assertEqual([moved["blocks"][i]["clip"]["seconds"] for i in sources], [3, 9])
        again = document.compile_document(document.from_project(project))
        self.assertEqual(again["scenes"], project["scenes"])
        self.assertNotIn("clip", pages.set_clip(page, sources[0], seconds=None, fade=None)["blocks"][sources[0]])

    def test_curves(self):
        keys = [[0, 0], [1, 1], [2, 0]]
        value = lambda curve, t: tracer.value_at(dict(keys=keys, curve=curve), t)
        self.assertEqual(value("step", .9), 0)
        self.assertEqual(value("linear", .25), .25)
        self.assertEqual(value("ease", .25), .15625)
        self.assertEqual(value("smooth", 1), 1)
        self.assertAlmostEqual(value("smooth", .5), value("smooth", 1.5))
        self.assertEqual(tracer.value_at(dict(keys=keys, linear=True), .25), .25)


if __name__ == "__main__":
    unittest.main()
