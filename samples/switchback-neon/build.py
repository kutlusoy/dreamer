"""Write switchback-neon.dreamer: a two minute night run through a wet neon city.

Run from the repository root with python samples/switchback-neon/build.py
"""
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[1])]

from layout import Page, save
from music import compose

SECONDS, SPEED, CYCLE = 120, 9.6, 1/2.3
CYAN, PINK, AMBER, VIOLET = [.1, .85, 1], [1, .12, .5], [1, .6, .2], [.55, .3, 1]


def ease(x):
    x = min(1, max(0, x))
    return x*x*(3 - 2*x)


# Course: heading and position every 0.1 units from 30 units before the start.
ANGLES, PATH = [0.0], [(0.0, 0.0)]
for i in range(1, 14000):
    s = i*.1 - 30
    turns = (1, -1, -1, 1, 1, -1, 1, -1, -1, 1)
    a = sum(turns[j % 10]*1.48*ease((s - 45 - j*83)/33) for j in range(14))
    ANGLES.append(a)
    PATH.append((PATH[-1][0] + math.sin(a)*.1, PATH[-1][1] + math.cos(a)*.1))


def road(s, x=0, y=0, z=0):
    """World position of a point beside the course, plus the heading there."""
    q = 10*(s + 30)
    i = int(q)
    a, u = ANGLES[i], q - i
    px = PATH[i][0] + (PATH[i+1][0] - PATH[i][0])*u
    pz = PATH[i][1] + (PATH[i+1][1] - PATH[i][1])*u
    return [round(px + math.cos(a)*x + math.sin(a)*z, 3), round(y, 3),
            round(pz - math.sin(a)*x + math.cos(a)*z, 3)], a


HURDLES = [((18 + 22*i)*(SPEED/6.8), i) for i in range(36)]


def jump(s):
    return max([0] + [1.08*(1 - ((s - at)/4.91)**2) for at, i in HURDLES if i % 3 == 1 or i % 7 == 5])


def lane(s):
    x = .31*math.sin(.14*s)
    for at, i in HURDLES:
        if i % 3 != 1 and i % 7 != 5:
            x += (2.16 if i % 4 < 2 else -2.16)*ease((15 - abs(s - at))/10)
    return x


def box(s, x, y, size, turn=0, along=0):
    position, a = road(s, x, y, along)
    return "box", dict(position=position, size=[round(v, 3) for v in size],
                       rotation=[0, round(math.degrees(a) + turn, 2), 0])


def ball(s, x, y, r):
    return "sphere", dict(position=road(s, x, y)[0], size=[r, r, r])


def post(s, x, height, r):
    return "cylinder", dict(position=road(s, x, height/2)[0], size=[r, height/2, r])


def glow(color, strength):
    return dict(color=color, emission=strength)


def city(page):
    rng = random.Random(17)
    facades = {tone: [] for tone in range(4)}
    signs = {color: [] for color in (tuple(CYAN), tuple(PINK), tuple(AMBER), tuple(VIOLET))}
    walks, kerbs, dashes, posts, lamps, trunks, crowns, shops, roofs = ([] for _ in range(9))
    for s in range(-8, 1176, 8):
        dashes += [box(s, 0, .006, (.05, .006, 1.1)), box(s + 4, 0, .006, (.05, .006, 1.1))]
        for side in (-1, 1):
            walks.append(box(s, side*5.9, .06, (1.85, .06, 4.02)))
            kerbs.append(box(s, side*4.05, .075, (.09, .075, 4.02)))
            height = 6 + rng.randrange(7)*2.6
            tone = rng.randrange(4)
            facades[tone].append(box(s, side*10.8, height/2, (2.8, height/2, 3.7)))
            roofs.append(box(s + rng.uniform(-2, 2), side*10.8, height + .5, (1, .5, 1.2)))
            color = tuple(CYAN if side < 0 else PINK)
            if rng.random() < .3:
                color = tuple(rng.choice((AMBER, VIOLET)))
            signs[color].append(box(s, side*7.9, rng.uniform(2.7, 3.1), (.05, .07, rng.uniform(2, 3.5))))
            if rng.random() < .55:
                tall = rng.uniform(.8, 2.1)
                signs[color].append(box(s + rng.uniform(-3, 3), side*7.55, 3.4 + tall, (.35, tall, .06)))
            if rng.random() < .7:
                shops.append(box(s + rng.uniform(-1, 1), side*7.97, 1.35, (.03, .9, rng.uniform(1.2, 2.6))))
    for s in range(4, 1170, 16):
        side = 1 if (s//16) % 2 else -1
        posts += [post(s, side*4.45, 5.2, .07), box(s, side*3.9, 5.2, (.6, .05, .06))]
        lamps.append(ball(s, side*3.35, 5.1, .17))
    for s in range(12, 1170, 24):
        side = -1 if (s//24) % 2 else 1
        trunks.append(post(s, side*4.8, 2.6, .12))
        crowns += [ball(s, side*4.8, 3.2, .85), ball(s + .5, side*4.6, 3.8, .65)]

    page.add(dict(color=[.035, .038, .055], roughness=.55, wet=.85),
             [("plane", dict(position=[0, 0, 0]))])
    tones = ([.05, .06, .12], [.12, .06, .09], [.04, .09, .11], [.09, .08, .08])
    lit = ([1, .75, .42], [.45, .75, 1], [1, .5, .65], [.9, .9, .85])
    for tone in range(4):
        page.add(dict(color=tones[tone], color2=lit[tone], pattern="windows", emission=2.4,
                      roughness=.75), facades[tone])
    for color, shapes in signs.items():
        page.add(glow(list(color), 7), shapes)
    page.add(glow([1, .62, .3], 1.1), shops)
    page.add(glow([1, .72, .4], 40), lamps)
    page.add(dict(color=[.12, .12, .15], roughness=.55, wet=.7), walks)
    page.add(dict(color=[.4, .4, .45], roughness=.5), kerbs)
    page.add(dict(color=[.85, .6, .2], roughness=.4), dashes)
    page.add(dict(color=[.06, .06, .08], metallic=.8, roughness=.4), posts)
    page.add(dict(color=[.03, .03, .05], roughness=.8), roofs)
    page.add(dict(color=[.12, .07, .05], roughness=.9), trunks)
    page.add(dict(color=[.05, .17, .14], roughness=.8), crowns)


def obstacles(page):
    bars, frames, crates, cars, cabins, wheels, tails = ([] for _ in range(7))
    for s, i in HURDLES:
        if i % 3 == 1 or i % 7 == 5:
            frames += [box(s, k*2, .4, (.07, .4, .16)) for k in (-1, 1)]
            bars.append(box(s, 0, .5, (2.05, .14, .07)))
        elif i % 2:
            crates += [box(s, m*.75, .4, (.34, .4, .42)) for m in (-1, 0, 1)]
            crates.append(box(s, 0, 1.1, (.36, .3, .36)))
        else:
            cars.append(box(s, 0, .65, (.95, .36, 1.9)))
            cabins.append(box(s, 0, 1.2, (.82, .27, 1.05)))
            wheels += [box(s, k*.9, .28, (.14, .28, .3), along=z*1.15) for k in (-1, 1) for z in (-1, 1)]
            tails += [box(s, k*.66, .72, (.2, .07, .03), along=-1.91) for k in (-1, 1)]
    page.add(dict(color=[1, .9, .8], emission=2.2), bars)
    page.add(dict(color=[.8, .15, .1], roughness=.35), frames)
    page.add(dict(color=[.42, .2, .08], roughness=.7), crates)
    page.add(dict(color=[.12, .2, .42], metallic=.7, roughness=.18), cars)
    page.add(dict(color=[.02, .03, .05], metallic=1, roughness=.06), cabins)
    page.add(dict(color=[.015, .015, .02], roughness=.6), wheels)
    page.add(glow([1, .05, .08], 9), tails)


# Runner: ankle reach and lift over one stride.
STRIDE = ((.32, .1), (-.028, .1), (-.376, .1), (-.648, .235), (-.73, .35), (-.71, .58),
          (-.47, .74), (-.13, .71), (.19, .56), (.48, .39), (.61, .26), (.53, .168), (.32, .1))
STEPS = len(STRIDE) - 1


def aim(a, b):
    """Center, rotation and half length of a limb between two joints."""
    d = [q - p for p, q in zip(a, b)]
    length = math.dist(a, b)
    x, y, z = (v/length for v in d)
    pitch = math.asin(max(-1, min(1, z)))
    roll = math.atan2(-x, y)
    return [(p + q)/2 for p, q in zip(a, b)], [math.degrees(pitch), 0, math.degrees(roll)], length/2


def pose(k):
    """Joint positions at stride key k. Forward is +z, the feet move on y = 0."""
    bob = .895 - .055*math.cos(4*math.pi*k/STEPS - 1.11)
    hip = (0, bob, 0)
    chest = (0, bob + .46, .2)
    joints = dict(hip=hip, chest=chest, head=(0, bob + .72, .31), tail=(0, bob + .72, .17))
    for side, name in ((-1, "l"), (1, "r")):
        phase = (k + (STEPS//2 if side > 0 else 0)) % STEPS
        reach, lift = STRIDE[phase]
        top = (side*.11, bob, 0)
        ankle = (side*.12, lift, reach)
        dy, dz = ankle[1] - top[1], ankle[2] - top[2]
        length = min(.919, math.hypot(dy, dz))
        out = math.sqrt(max(0, .46**2 - length**2/4))
        ny, nz = dy/math.hypot(dy, dz), dz/math.hypot(dy, dz)
        # The knee bends towards the direction of travel.
        knee = (side*.115, top[1] + dy/2 + nz*out, top[2] + dz/2 - ny*out)
        swing = side*math.cos(2*math.pi*k/STEPS + 1.23)
        shoulder = (side*.21, bob + .45, .19)
        upper = -.45 + swing
        fore = upper + 1.5
        elbow = (side*.29, shoulder[1] - .3*math.cos(upper), shoulder[2] + .3*math.sin(upper))
        wrist = (side*.25, elbow[1] - .27*math.cos(fore), elbow[2] + .27*math.sin(fore))
        joints.update({name+"top": top, name+"knee": knee, name+"ankle": ankle,
                       name+"toe": (ankle[0], ankle[1] - .055, ankle[2] + .12),
                       name+"shoulder": shoulder, name+"elbow": elbow, name+"wrist": wrist})
    return joints


POSES = [pose(k) for k in range(STEPS + 1)]


def keyed(values):
    keys = [[round(k*CYCLE/STEPS, 5), [round(v, 3) for v in value]] for k, value in enumerate(values)]
    return dict(keys=keys, loop=CYCLE, linear=True)


def joint(name, size):
    return "sphere", dict(position=keyed([p[name] for p in POSES]), size=size)


def limb(a, b, radius):
    parts = [aim(p[a], p[b]) for p in POSES]
    half = sum(p[2] for p in parts)/len(parts)
    return "cylinder", dict(position=keyed([p[0] for p in parts]), rotation=keyed([p[1] for p in parts]),
                            size=[radius, round(half, 3), radius])


def runner():
    """Body parts grouped by material, in the runner's own space."""
    skin, top, pants, shoes, hair, stripe = ([] for _ in range(6))
    top += [limb("hip", "chest", .14), joint("chest", [.19, .14, .12]), joint("hip", [.155, .1, .11])]
    skin += [limb("chest", "head", .048), joint("head", [.1, .125, .112])]
    hair += [joint("tail", [.085, .09, .12]),
             ("sphere", dict(position=keyed([(0, p["head"][1] + .045, p["head"][2] - .015) for p in POSES]),
                             size=[.112, .11, .12]))]
    for n, (back, size) in enumerate(((.26, .065), (.37, .052), (.47, .038))):
        hair.append(("sphere", dict(position=keyed(
            [(.03*math.sin(2*math.pi*k/STEPS - n), p["head"][1] - .02 - .05*n
              + .025*math.sin(4*math.pi*k/STEPS - n), p["head"][2] - back)
             for k, p in enumerate(POSES)]), size=[size, size, size*1.5])))
    for n in "lr":
        pants += [limb(n+"top", n+"knee", .08), joint(n+"knee", [.066, .066, .066]),
                  limb(n+"knee", n+"ankle", .053), joint(n+"top", [.09, .1, .1])]
        shoes += [limb(n+"ankle", n+"toe", .06), joint(n+"toe", [.062, .05, .085]),
                  joint(n+"ankle", [.055, .055, .065])]
        top += [joint(n+"shoulder", [.075, .075, .075]), limb(n+"shoulder", n+"elbow", .052)]
        skin += [joint(n+"elbow", [.042, .042, .042]), limb(n+"elbow", n+"wrist", .036),
                 joint(n+"wrist", [.042, .05, .045])]
        stripe.append(limb(n+"knee", n+"ankle", .0545))
    bib = [("box", dict(position=keyed([(0, p["hip"][1] + .29, p["hip"][2] - .045) for p in POSES]),
                        rotation=[23, 0, 0], size=[.11, .1, .008]))]

    def digit(x, y, w, h):
        return "box", dict(position=keyed([(-x, p["hip"][1] + y, p["hip"][2] - .058 + (y - .29)*.43) for p in POSES]),
                           rotation=[23, 0, 0], size=[w, h, .004])

    number = [digit(-.045, .29, .011, .062), digit(-.06, .338, .014, .011),
              digit(.04, .34, .042, .011), digit(.065, .31, .011, .035), digit(.045, .27, .011, .04),
              digit(.03, .24, .011, .016)]
    stripe[:] = [("cylinder", dict(s[1], size=[s[1]["size"][0], .05, s[1]["size"][2]])) for s in stripe]
    return [(dict(color=[.75, .36, .24], roughness=.55), skin),
            (dict(color=[.85, .04, .08], roughness=.45, emission=0), top),
            (dict(color=[.02, .025, .06], roughness=.4), pants),
            (dict(color=[.95, .9, .82], roughness=.3), shoes),
            (dict(color=[.05, .025, .09], roughness=.35), hair),
            (glow([.2, 1, .85], 2.5), stripe),
            (dict(color=[.92, .92, .9], roughness=.6), bib),
            (dict(color=[.02, .02, .05], roughness=.6), number)]


def follow():
    """Keys that carry the runner and the camera along the course."""
    offset, turn, eye, target = [], [], [], []
    for n in range(SECONDS*12 + 1):
        t = n/12
        s = t*SPEED
        position, a = road(s, lane(s), jump(s))
        offset.append([round(t, 4), position])
        turn.append([round(t, 4), [0, round(math.degrees(a), 2), 0]])
        arc = 2.1*math.sin(t*.85)*(1 - ease(abs(lane(s))/1.4))
        eye.append([round(t, 4), road(s - 3.7 + .24*abs(arc), lane(s - .55)*.99 + arc,
                                      1.55 + .3*math.sin(t*1.05) + .75*jump(s - .15))[0]])
        target.append([round(t, 4), road(s + .6, lane(s + .6), 1.08 + .9*jump(s))[0]])
    return [dict(keys=k, linear=True) for k in (offset, turn, eye, target)]


def main():
    page = Page()
    city(page)
    obstacles(page)
    offset, turn, eye, target = follow()
    for material, shapes in runner():
        page.add(dict(material, steady=1), shapes, move=dict(offset=offset, rotation=turn))
    # A lamp behind the camera travels along to light the runner.
    page.add(glow([.85, .8, 1], 45), [("sphere", dict(position=[1.6, 2.9, -5], size=[.22, .22, .22]))],
             move=dict(offset=offset, rotation=turn))
    camera = dict(position=eye, target=target, fov=50)
    sky = dict(sun_elevation=34, sun_azimuth=-25, sun_color=[.45, .6, 1], sun_strength=.35, sun_size=4,
               zenith=[.012, .016, .06], horizon=[.16, .07, .2], brightness=1)
    blocks = page.blocks([("camera", camera), ("sky", sky)], samples=6, bounces=3, denoise=1, bloom=.7, exposure=1.3, motion_blur=1.5, speed_lines=.55)
    save(HERE/"switchback-neon.dreamer", blocks, seconds=SECONDS, bpm=144, seed=40, palette="neon",
         score=compose())


if __name__ == "__main__":
    main()
