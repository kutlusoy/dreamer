# Werkkzeug3 modernization • first port

Upstream is [Farbrausch fr_public at 8c8f82c](https://github.com/farbrausch/fr_public/tree/8c8f82c2ae01133370e649bbc05916e7aceecadd). The editor identifies itself as 3.1 build 426. This branch ports one part of the editor into a C++20 command-line tool. The current Dreamer renderer, audio engine, desktop and small native player still run the resulting scenes.

## Try a page

From the repository root, with the normal Python requirements and a C++20 compiler installed:

```sh
c++ -std=c++20 -O2 modernization/wz3/connect.cpp -o wz3-connect
python -m dreamer.wz3grid examples/grid.json compiled.json
python dreamer.py --spec compiled.json --output grid.mp4
python -m unittest tests.test_wz3grid
```

On Windows use wz3-connect.exe. With Docker Compose, no host compiler or Python is needed:

```sh
docker compose run --build --rm -T render --spec grid.json --name grid-v1
```

Open output/grid-v1/project.json in Studio. Keep grid.json to revise the original layout. Editing the flattened project does not move blocks in the grid.

```text
columns   0       2       4               8
row 0     [    tunnel     ][    orbit     ]
row 1     [mirror ][ echo ][invert, bypass]
row 2     [           timeline            ]
```

The example shares one source between two branches. The third branch passes the orbit through unchanged. The timeline collects its three inputs from left to right. This timeline is a Dreamer extension.

[connect.cpp](wz3/connect.cpp) adapts the geometric input phase of [WerkPage::Connect1](https://github.com/farbrausch/fr_public/blob/8c8f82c2ae01133370e649bbc05916e7aceecadd/werkkzeug3/werkkzeug.cpp#L5099-L5186). It indexes rows instead of bubble-sorting the page. Horizontal overlap must have positive width and the source must be exactly one row above. Hidden blocks disappear. Bypass follows the first resolved input. The limit of 256 inputs comes from kdoc.hpp. Equal X coordinates after bypass use the original exchange order. Avoid overlapping blocks on the same row. The original error propagation, store/load resolution in Connect2, operator classes, animation links and editor caches are outside this subset.

The page accepts 1–4096 blocks. Use integer x and y from 0 to 65535, positive width up to 65535, and x + width at most 65536. Hidden and bypass are optional booleans. Sources take zero inputs, image effects take one and exactly one timeline takes 1–64. Use the same effect names, strengths, project settings and optional score as Studio. There is no binary Werkkzeug project reader or graphical page editor yet.

## Source and build inventory

[File inventory](inventory.csv) covers every tracked file in the three selected trees. [Project inventory](projects.csv) lists explicit Visual Studio project references, custom tools and libraries. Counts are static, including comments and disabled code. The marker columns flag possible Windows API use and inline assembly or .asm files. They cannot resolve macros, transitive includes, custom build command dependencies or imported property sheets. The separate werkkzeug3_kkrieger branch is outside this audit.

| Tree | Files | Source files | Source lines | Windows markers | Assembly markers |
| --- | ---: | ---: | ---: | ---: | ---: |
| werkkzeug3 | 466 | 259 | 199201 | 11 | 32 |
| altona_wz4 | 764 | 542 | 330360 | 21 | 7 |
| v2 | 150 | 87 | 34739 | 40 | 11 |

Reproduce from a fresh upstream checkout with the pinned commit available:

```sh
git clone https://github.com/farbrausch/fr_public.git ../fr_public
git -C ../fr_public checkout --detach 8c8f82c2ae01133370e649bbc05916e7aceecadd
python modernization/audit.py ../fr_public
python modernization/probe_v2.py ../fr_public
python modernization/compare.py ../fr_public
```

The audit reads the checkout. After building wz3-connect, compare.py compiles the original geometric pass with minimal list and block adapters, then compares 250 deterministic pages including hidden and bypassed blocks. This comparison excludes class validation and the rest of the original editor. The optional Linux V2 probe compiles just the pinned synth_core.cpp and two headers in a temporary directory, substitutes portable calling conventions and integer widths, resolves a C++20 lerp collision and redirects debug output. It checks state size and initializes at 48 kHz. GCC on Linux x64 reported 2623056 bytes and 139 samples per synthesis frame. It does not load patches, play MIDI or enable RONAN. No upstream executables are run.

## Dependency boundaries and migration order

1. **Document and operator evaluation.** werkkzeug.cpp contains WerkDoc::Read/Write, Connect and ConnectAnim. Its first connection pass collects stores, the second follows links. kdoc.cpp handles runtime operators. Next add explicit typed pins and named references with cycle diagnostics. Keep a versioned grid document alongside the compiled project. Require reference fixtures before claiming old-file compatibility.
2. **Editor.** winpage, winpara, winview, wintimeline and winspline share document state. Port selection, drag, snapping and undo to Qt using the same connector as the agent. Compare altona_wz4/altona/main/wz4lib/doc.cpp wDocument::Connect and its separate gui.cpp and build.cpp. WZ4 also supports a tree page representation. Its own project generation and graphics stack make it a separate dependency decision.
3. **Images and geometry.** genbitmap.cpp includes MMX/SSE headers and couples some paths to the engine. Isolate portable scalar texture operators with pixel fixtures before SIMD. Treat genminmesh, materials, transforms and scene evaluation as a second stage with topology and winding tests. The current tunnel, orbit and aurora are Dreamer effects.
4. **Platform and build.** wz3projects.sln uses Win32 Visual Studio projects. The editor references base, fried, materials, pngloader and three players. Materials depends on shadercompile and base, with shadercompile depending on base_console. Custom shader steps generate headers. _start.cpp includes Direct3D 9, DirectInput and DirectSound. player_demo uses NASM. A GCC C++20 syntax probe with the source and materials include paths fails at MS-specific __cdecl and __int64 in _types.hpp. Audit pointer sizes and assembly separately before a 64-bit build. Keep the legacy player and executable packer out of the editor process.
5. **Audio.** The embedded _viruz2.cpp and standalone v2/synth_core.cpp are distinct. Target the latter through synth.h with a bounded patch map, sample-buffer tests and MIDI fixtures before replacing any Dreamer audio. v2/ronan.cpp contains x86 inline assembly. Preserve the current vocal fallback until a portable implementation is tested.

## Redistribution

The adapted connection code carries the [original BSD-2-Clause notice and disclaimer](wz3/LICENSE.txt). Include that file with redistributed connector binaries and source. The Docker image includes it at /app/modernization/wz3/LICENSE.txt. Compiled JSON and the existing player do not link the connector. No original demo assets or historical binaries are included.

Check each upstream component separately. werkkzeug3/data and data/debris specify CC BY 3.0, data/theta specifies CC BY-SA 3.0. Altona/WZ4 has a separate BSD notice including 49Games. V2's public domain statement names specific directories. Its v2m test modules have separate attribution terms. Do not assume one license covers all subtrees.
