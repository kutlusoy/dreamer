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


def point(spec):
    """A joint name, a blend of two joints or an offset from one, keyed over the stride."""
    name, offset, other, share = spec if len(spec) == 4 else (*spec, None, 0)
    values = []
    for k, p in enumerate(POSES):
        a = p[name]
        if other:
            a = [u + (v - u)*share for u, v in zip(a, p[other])]
        values.append([u + v for u, v in zip(a, offset(k) if callable(offset) else offset)])
    return keyed(values)


def at(name, x=0, y=0, z=0):
    return name, (x, y, z)


def mid(a, b, share, x=0, y=0, z=0):
    return a, (x, y, z), b, share


def bone(start, end, radius, radius_end=None, blend=.03):
    return "limb", dict(start=point(start), end=point(end), radius=radius,
                        radius_end=radius if radius_end is None else radius_end, blend=blend, body=1)


def sway(n):
    """Ponytail links trail behind the head and swing with a delay."""
    def offset(k):
        phase = 2*math.pi*k/STEPS - .8*n
        return (.028*math.sin(phase)*n/3, -.012 - .028*n + .016*n/3*math.sin(2*phase), -.1 - .062*n)
    return "head", offset


def runner():
    """One continuous skin of limbs grouped by material, in the runner's own space."""
    skin, shirt, trim, pants, socks, shoes, soles, hair, tie, dark = ([] for _ in range(10))

    # Torso and neck.
    shirt += [bone(at("hip", y=.07), mid("hip", "chest", .5), .118, .128, .07),
              bone(mid("hip", "chest", .5), at("chest", y=-.05), .128, .155, .07),
              bone(at("lshoulder", x=.03, y=-.02), at("rshoulder", x=-.03, y=-.02), .07, .07, .08)]
    shirt += [bone(at("chest", x=s*.075, y=-.07, z=.035), at("chest", x=s*.09, y=-.02, z=.02), .088, .08, .07)
              for s in (-1, 1)]
    trim += [bone(at("chest", y=.075, z=.035), at("chest", y=.095, z=.048), .064, .06, .008)]
    pants += [bone(at("hip", y=-.015), at("hip", y=.055), .128, .12, .06)]
    skin += [bone(at("chest", y=.06, z=.035), at("head", y=-.07, z=-.02), .052, .046, .03)]

    # Head with face, ears, hair and ponytail.
    skin += [bone(at("head", y=-.01), at("head", y=.025, z=-.005), .093, .1, .03),
             bone(at("head", y=-.055, z=.03), at("head", y=-.068, z=.055), .05, .03, .045),
             bone(at("head", y=-.005, z=.095), at("head", y=-.022, z=.114), .012, .017, .012)]
    skin += [bone(at("head", x=s*.098, y=.008, z=-.01), at("head", x=s*.102, y=-.022, z=-.004), .022, .017, .008)
             for s in (-1, 1)]
    dark += [bone(at("head", x=s*.034, y=.014, z=.094), at("head", x=s*.05, y=.014, z=.09), .011, .009, .002)
             for s in (-1, 1)]
    dark += [bone(at("head", x=-.022, y=-.048, z=.094), at("head", x=.022, y=-.048, z=.094), .007, .007, .002)]
    hair += [bone(at("head", y=.052, z=-.012), at("head", y=.028, z=-.038), .106, .1, .02),
             bone(at("head", y=.075, z=.035), at("head", x=.055, y=.066, z=.055), .042, .03, .02)]
    hair += [bone(at("head", x=s*.075, y=.035, z=-.025), at("head", x=s*.062, y=-.04, z=-.06), .04, .032, .025)
             for s in (-1, 1)]
    tie += [bone(at("head", y=.02, z=-.105), at("head", y=.01, z=-.122), .037, .037, .006)]
    for n in range(6):
        hair.append(bone(sway(n), sway(n + 1), .05 - .007*n, .043 - .0075*n, .03))

    for n, side in (("l", -1), ("r", 1)):
        hip, knee, ankle, toe = n + "top", n + "knee", n + "ankle", n + "toe"
        # Leg with shorts, calf and sock.
        pants += [bone(at(hip), mid(hip, knee, .55), .092, .074, .045)]
        skin += [bone(mid(hip, knee, .45), at(knee), .068, .05, .03),
                 bone(at(knee), mid(knee, ankle, .32, z=-.022), .048, .058, .035),
                 bone(mid(knee, ankle, .32, z=-.022), at(ankle), .058, .033, .045),
                 bone(at(knee), at(ankle), .044, .031, .025)]
        socks += [bone(mid(knee, ankle, .8), at(ankle), .044, .04, .012)]
        trim += [bone(mid(knee, ankle, .79), mid(knee, ankle, .815), .048, .048, .004)]
        # Running shoe with heel, toe cap, sole and laces.
        shoes += [bone(at(ankle, y=-.022, z=-.022), at(ankle, y=-.04, z=.05), .052, .05, .03),
                  bone(at(ankle, y=-.04, z=.05), at(toe, y=.004, z=.04), .05, .037, .03)]
        soles += [bone(at(ankle, y=-.068, z=-.035), at(toe, y=-.022, z=.045), .033, .03, .008)]
        dark += [bone(at(ankle, y=.012, z=.03 + .024*m), at(toe, x=side*.028, y=.052 - .006*m, z=-.035 + .024*m),
                      .006, .006, .002) for m in range(3)]

        shoulder, elbow, wrist = n + "shoulder", n + "elbow", n + "wrist"
        # Arm with sleeve, forearm and a hand with fingers.
        shirt += [bone(at(shoulder, x=-side*.01), mid(shoulder, elbow, .55), .068, .048, .045)]
        trim += [bone(mid(shoulder, elbow, .5), mid(shoulder, elbow, .57), .051, .049, .004)]
        skin += [bone(mid(shoulder, elbow, .45), at(elbow), .044, .035, .02),
                 bone(at(elbow), mid(elbow, wrist, .35), .035, .042, .025),
                 bone(mid(elbow, wrist, .35), at(wrist), .042, .024, .03),
                 bone(at(wrist), at(wrist, y=.014, z=.05), .024, .031, .02)]
        tie += [bone(mid(elbow, wrist, .86), mid(elbow, wrist, .92), .031, .031, .003)]
        for m in range(4):
            x = side*(-.026 + .017*m)
            skin += [bone(at(wrist, x=x, y=.016, z=.055), at(wrist, x=x, y=.006, z=.088), .0105, .0095, .006),
                     bone(at(wrist, x=x, y=.006, z=.088), at(wrist, x=x, y=-.014, z=.096), .0095, .008, .004)]
        skin += [bone(at(wrist, x=-side*.02, y=.005, z=.02), at(wrist, x=-side*.042, y=.012, z=.062), .016, .01, .014)]

    # Number plate on the back with the digits 17.
    def plate(x, y, w, h, depth, z):
        return "box", dict(position=keyed([(p["hip"][0] - x, p["hip"][1] + y, p["hip"][2] + z + (y - .29)*.45)
                                           for p in POSES]), rotation=[24, 0, 0], size=[w, h, depth])

    bib = [plate(0, .29, .1, .088, .006, -.04)]
    number = [plate(-.045, .29, .01, .056, .004, -.048), plate(-.059, .332, .013, .01, .004, -.048),
              plate(.038, .336, .038, .01, .004, -.048), plate(.06, .309, .01, .032, .004, -.048),
              plate(.042, .27, .01, .036, .004, -.048), plate(.028, .242, .01, .016, .004, -.048)]

    return [(dict(color=[.72, .37, .25], roughness=.5), skin),
            (dict(color=[.8, .035, .075], roughness=.55), shirt),
            (dict(color=[.9, .88, .84], roughness=.5), trim),
            (dict(color=[.025, .03, .075], roughness=.45), pants),
            (dict(color=[.85, .85, .88], roughness=.7), socks),
            (dict(color=[.85, .08, .06], roughness=.25), shoes),
            (dict(color=[.93, .9, .82], roughness=.4), soles),
            (dict(color=[.07, .025, .1], roughness=.3, metallic=.25), hair),
            (glow([.2, 1, .85], 2), tie),
            (dict(color=[.012, .01, .016], roughness=.35), dark),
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
