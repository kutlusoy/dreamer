# Samples

Each sample is a single `.dreamer` file that holds the whole scene. The stills are rendered at high quality. The film uses a fast setting with 6 paths per pixel. Raise the level for cleaner pictures, at the cost of render time.

```sh
python -m dreamer.document frame samples/orrery/orrery.dreamer still.png --time 4 --quality photo
python -m dreamer.document render samples/switchback-neon/switchback-neon.dreamer film.mp4 --width 960 --height 540 --fps 24 --quality standard
```

Rendering needs g++ outside Docker. Switchback Neon also needs the [SoundFont setup](../docs/instruments.md).

## Switchback Neon

Two minute night run through a wet city, 144 BPM. [Watch the film](switchback-neon/switchback-neon.mp4) · [Scene file](switchback-neon/switchback-neon.dreamer)

![Runner from behind on a wet neon street](switchback-neon/start.jpg)

![Runner in a bend between lit towers](switchback-neon/bend.jpg)

## Orrery

Sixteen seconds of brass rings, glass and metal around a glowing core. [Scene file](orrery/orrery.dreamer)

![Planets on brass rings around a glowing core](orrery/orrery.jpg)

## Glass Harbor

Lanterns rise between glass towers on still water. [Scene file](glass-harbor/glass-harbor.dreamer)

![Lanterns over water between glass towers](glass-harbor/glass-harbor.jpg)

## Night Garden

Twenty four seconds in four clips that use the whole toolbox: textured materials, extruded and twisted meshes, particles, lights, text, picture effects, animated cameras, music, speech and singing. The textures and models sit on their own pages and are loaded by name. [Scene file](night-garden/night-garden.dreamer)

![A golden bloom inside a glowing ring between twisted towers](night-garden/night-garden.jpg)
