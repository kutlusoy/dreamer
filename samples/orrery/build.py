"""Write orrery.dreamer: a golden clockwork of planets circling a glowing core.

Run from the repository root with python samples/orrery/build.py
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1])]

from layout import Page, save

SECONDS = 16
# radius, size, period in seconds, start angle, surface
PLANETS = [(1.5, .16, 8, 20, dict(color=[.8, .82, .86], metallic=1, roughness=.08)),
           (2.3, .27, 16, 150, dict(color=[.12, .35, .75], color2=[.75, .85, .9], pattern="noise",
                                    pattern_scale=.18, roughness=.3)),
           (3.2, .34, 16, 255, dict(color=[.95, 1, .97], glass=1, roughness=0, ior=1.5)),
           (4.2, .45, 32, 325, dict(color=[.75, .22, .08], color2=[.95, .7, .4], pattern="stripes",
                                    pattern_scale=.09, roughness=.45))]
BRASS = dict(color=[1, .7, .3], metallic=1, roughness=.18)


def orbit(radius, height, period, start):
    keys = []
    for n in range(65):
        a = math.radians(start) + 2*math.pi*n/64
        keys.append([round(period*n/64, 4), [round(radius*math.sin(a), 4), height, round(radius*math.cos(a), 4)]])
    return dict(keys=keys, loop=period, linear=True)


def main():
    page = Page()
    page.add(dict(color=[.05, .045, .05], color2=[.16, .12, .1], pattern="checker", pattern_scale=1.2,
                  roughness=.1), [("plane", dict(position=[0, 0, 0]))])
    page.add(dict(color=[1, .66, .3], emission=14), [("sphere", dict(position=[0, 1.3, 0], size=[.5, .5, .5]))])
    rings = [("torus", dict(position=[0, 1.3, 0], size=[r, r, r], tube=round(.03/r, 4))) for r, *_ in PLANETS]
    rings += [("cylinder", dict(position=[0, .4, 0], size=[.07, .4, .07])),
              ("cylinder", dict(position=[0, .06, 0], size=[.9, .06, .9]))]
    page.add(BRASS, rings)
    for radius, size, period, start, surface in PLANETS:
        page.add(surface, [("sphere", dict(position=orbit(radius, 1.3, period, start), size=[size]*3))])
    camera = dict(position=dict(keys=[[0, [-4.5, 4.2, 7.5]], [SECONDS, [4.5, 2.6, 6.8]]]),
                  target=[0, 1, 0], fov=42, aperture=.05)
    sky = dict(sun_elevation=42, sun_azimuth=-50, sun_strength=1.4, sun_size=8,
               zenith=[.015, .02, .05], horizon=[.12, .08, .12])
    save(HERE/"orrery.dreamer", page.blocks([("camera", camera), ("sky", sky)], samples=48, bounces=5, bloom=.5,
                                            denoise=.5),
         seconds=SECONDS, bpm=90, seed=25, palette="fire",
         score=dict(style="ambient", levels=dict(drums=0, bass=55, lead=45, voice=0),
                    chords=[0, -4, -7, -5], melody=[0, 7, 12, 19, 16, 12, 7, 4], events=[]))


if __name__ == "__main__":
    main()
