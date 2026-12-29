"""Write glass-harbor.dreamer: lanterns rising between glass towers on still water.

Run from the repository root with python samples/glass-harbor/build.py
"""
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1])]

from layout import Page, save

SECONDS = 16


def main():
    rng = random.Random(8)
    page = Page()
    page.add(dict(color=[.008, .03, .045], roughness=.03), [("plane", dict(position=[0, 0, 0]))])
    towers, piles, deck = [], [], []
    for n in range(14):
        side = -1 if n % 2 else 1
        height = rng.uniform(1.2, 4.5)
        towers.append(("box", dict(position=[side*rng.uniform(3.2, 7), height, -n*1.7 + 2],
                                   size=[rng.uniform(.3, .7), height, rng.uniform(.3, .7)],
                                   rotation=[0, rng.uniform(0, 90), 0])))
    for n in range(12):
        deck.append(("box", dict(position=[0, .18, 6.5 - n*.55], size=[.7, .03, .24])))
        piles += [("cylinder", dict(position=[k*.72, .1, 6.5 - n*.55], size=[.06, .3, .06])) for k in (-1, 1)]
    page.add(dict(color=[.82, .95, 1], glass=.92, roughness=.02, ior=1.45), towers)
    page.add(dict(color=[.2, .1, .05], color2=[.32, .18, .09], pattern="noise", pattern_scale=.12,
                  roughness=.6), deck + piles)
    colors = ([1, .48, .12], [1, .25, .1], [1, .72, .3])
    lanterns = [[], [], []]
    for n in range(36):
        x, z = rng.uniform(-3, 3), rng.uniform(-22, 2)
        y = rng.uniform(.5, 4)
        rise = dict(keys=[[0, [x, y, z]], [SECONDS, [x + rng.uniform(-1, 1), y + rng.uniform(1.5, 3), z]]],
                    linear=True)
        size = rng.uniform(.1, .17)
        lanterns[n % 3].append(("sphere", dict(position=rise, size=[size, size*1.25, size])))
    for color, shapes in zip(colors, lanterns):
        page.add(dict(color=color, emission=11), shapes)
    page.add(dict(color=[.85, .9, 1], emission=4), [("sphere", dict(position=[-9, 13, -40], size=[1.6]*3))])
    camera = dict(position=dict(keys=[[0, [.4, 1.6, 9]], [SECONDS, [-.5, 2.3, 5]]]),
                  target=dict(keys=[[0, [0, 1.5, -5]], [SECONDS, [0, 2.6, -8]]]), fov=48, aperture=.03)
    sky = dict(sun_elevation=28, sun_azimuth=195, sun_color=[.6, .72, 1], sun_strength=.5, sun_size=3,
               zenith=[.006, .012, .045], horizon=[.07, .13, .24])
    save(HERE/"glass-harbor.dreamer", page.blocks([("camera", camera), ("sky", sky)], samples=48, bounces=6,
                                                  bloom=.8, denoise=.5),
         seconds=SECONDS, bpm=72, seed=10, palette="ice",
         score=dict(style="ambient", levels=dict(drums=0, bass=45, lead=50, voice=0),
                    chords=[0, -5, -3, -7], melody=[12, 7, 3, 7, 10, 7, 3, 0], events=[]))


if __name__ == "__main__":
    main()
