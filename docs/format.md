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

[still-life.dreamer](../demos/still-life.dreamer) is a complete example. Rendering needs g++ outside Docker. Cost grows with pixels, frames and samples, so check single frames with `--samples 16` first. 3D scenes export to video only, not to native players.

## Edit by hand

```sh
python -m dreamer.document unpack demos/welcome.dreamer page.json
python -m dreamer.document pack page.json demos/welcome.dreamer --force
```

Studio does not open `.dreamer` files yet.

## Check the result

```sh
python -m dreamer.document frame demos/welcome.dreamer still.png --time 2 --width 640 --height 360
```

`pack`, `unpack`, `frame` and `render` do not replace existing files, except `pack` and `unpack` with `--force`.
