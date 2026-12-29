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
