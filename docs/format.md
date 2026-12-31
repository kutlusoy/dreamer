# The .dreamer format

A `.dreamer` file is a ZIP archive with a single `project.json`. It describes a page of blocks, so the same file can be written by an AI agent and changed by hand.

## Fields

| Field | Content |
| --- | --- |
| format | `1` |
| seconds | 1 to 600 |
| bpm | 40 to 220 |
| seed | 0 to 4294967295 |
| palette | `neon`, `ice` or `fire` |
| blocks | 1 to 4096 blocks |
| score | Optional soundtrack, same shape as in [AGENTS.md](../AGENTS.md) |

A block has `type`, `x`, `y`, `width` and optionally `params`, `hidden` and `bypass`. `python -m dreamer.document ops` lists every type with its parameters.

## Wiring

A block reads from the blocks in the row directly above that overlap it horizontally, ordered from left to right. Blocks in one row should not overlap. A source takes no input, an effect takes one and the single timeline takes 1 to 64. A hidden block disappears. A bypassed block passes its first input through.

```text
columns   0         4         8         12
row 0     [ orbit   ][ tunnel  ][ aurora  ]
row 1     [scanlines][ mirror  ][ echo    ]
row 2     [           timeline            ]
```

## 3D scenes

Shapes, materials and transforms feed a `render` block, which path traces them on the CPU. Its output is a picture like any other source and can go through effects into the timeline.

```text
columns   0         4         8
row 0     [ plane   ][ sphere  ]
row 1     [material ][material ][camera][sky]
row 2     [            render              ]
row 3     [           timeline             ]
```

A block reads only the row directly above. Carry a shape, camera or sky further down with a `move` block without parameters, or with another block that reads it. A camera or sky can also sit directly in the row above `render`.

Numbers and vectors marked `animatable` accept keys in place of a value. Times are seconds from the start of the scene, values are eased between keys.

```json
"position": {"keys": [[0, [-3, 2, 8]], [6, [3, 2, 7]]]}
```

The [samples](../samples/README.md) are complete examples. Rendering needs g++ outside Docker. Cost grows with pixels, frames and samples, so check single frames with `--quality draft` first. 3D scenes export to video only, not to native players.

## Pages and names

A large demo can be split into pages. A block says which one it is on with `"page": "textures"`, blocks without it are on `main`. The optional top level list `pages` sets their order. Wiring never crosses pages.

Any block can have a unique `"name"`. A `load` block with `"params": {"from": "wood"}` hands on the output of the block with that name, from any page. That is the way to use a texture, shape or camera in several places. A `store` block only passes its input on and is a convenient place for a name. There is still one timeline for the whole file.

## Clips

A block that the timeline reads may say how it is played: `"clip": {"seconds": 6, "fade": 0.5, "speed": 2, "start": 1}`. All four are optional. `seconds` is its length, blocks without one share the rest, and the lengths are scaled to fill the video. `fade` is the fade in and out in seconds, 0 cuts hard. Inside the scene time runs `speed` times as fast and begins at `start`. Demos with clips render to video only.

## Meshes

The mesh blocks `subdivide`, `extrude`, `twist`, `bend`, `taper` and `displace` read shapes (sphere, box, cylinder, torus, plane) and turn them into polygon meshes. They work in the unit space of the shape, so `position`, `rotation` and `size` of the shape and later `move` and `repeat` blocks apply afterwards. Shapes start coarse: a box has six faces. Add `subdivide` with `smooth` 0 before bending, twisting or displacing to get detail without rounding. A plane becomes a finite square of the given size. `displace` also accepts a texture as height map. Limbs have no mesh. Copies made by `repeat` share one mesh, a scene holds at most 500000 different triangles.

## Effects

Effect blocks work on the finished picture and can be chained, at most 12 per scene. Besides `mirror`, `echo`, `invert` and `scanlines` there are `soften`, `glow`, `grade`, `rays`, `shift`, `vignette`, `pixelate`, `grain`, `text` and `layer`. Their `amount` can be animated, and `beat` lets it flash with the tempo. `text` writes its `string` with a built-in stroke font (letters, digits and punctuation of English, `|` starts a new line), `reveal` types it letter by letter. `layer` reads two pictures and puts the right one on the left one with mode `add`, `screen`, `multiply`, `max` or `mix`. Demos with these newer effects render to video only.

## Particles and lights

`particles` is a shape that sprays `count` small balls from a box of the given `size`: `velocity` plus a random `spread`, `gravity`, `life`, `radius` to `radius_end`. They move with the scene time and can be moved, repeated and given a material like any shape. `light` is a glowing ball with `color`, `strength` and `radius` that lights the shapes around it. A material block leaves lights as they are. The eight lights nearest to the camera target are sampled directly and give the cleanest pictures.

## Textures

Texture blocks make bitmaps: `flat`, `gradient`, `perlin`, `cell` and `bricks` create one, `blur`, `color`, `hscb`, `rotozoom`, `twirl`, `distort`, `normals`, `merge` and `mask` change or combine them. They follow the operators of Werkkzeug3 and all of them tile.

A `material` block reads shapes and textures from the row above. The first texture from the left gives the color, a second one raises bumps by its brightness, `bump` sets how strong. `pattern_scale` is the size of one tile in units. The texture moves with its shape.

## Figures

`limb` blocks build characters and creatures. Each is a tapered bone from `start` to `end`. All limbs with the same `body` number melt into one smooth skin, `blend` sets how softly. Every limb keeps its own material, so one skin can carry skin, cloth and shoes. Animate the joints with keys. The runner in [Switchback Neon](../samples/switchback-neon/switchback-neon.dreamer) is built this way.

## Quality levels

`frame` and `render` take `--quality` to override what the render blocks say. `--samples` sets the paths per pixel directly.

| Level | Paths per pixel | Use |
| --- | ---: | --- |
| draft | 8, denoised | Fast videos and previews |
| standard | 32, lightly denoised | Cleaner videos |
| photo | 256 | Stills and final films, many times slower |

More render params: `motion_blur` and `speed_lines` for camera movement, `bloom` for glow, `denoise`. More material params: `wet` for puddles, `steady` to keep a shape sharp under motion blur, pattern `windows` for lit facades. Keys also accept `"curve"` (`ease`, the default, `linear`, `smooth` or `step`), the older `"linear": true`, and `"loop": seconds`.

## Edit by hand

```sh
python -m dreamer.document unpack demos/welcome.dreamer page.json
python -m dreamer.document pack page.json demos/welcome.dreamer --force
```

[Studio](studio.md) edits `.dreamer` files directly on this grid and keeps the layout.

## Check the result

```sh
python -m dreamer.document frame demos/welcome.dreamer still.png --time 2 --width 640 --height 360
```

`pack`, `unpack`, `frame` and `render` do not replace existing files, except `pack` and `unpack` with `--force`.
