# Generate a demo

## Agent production from a clone

When the user requests container production or wants a complete demo from this repository, use the following workflow with a terminal-enabled agent. The agent interprets the creative prompt. The render container requires no model or API credentials.

1. From the repository root check Docker Compose v2 with `docker compose version` and check engine availability with `docker info`. On Linux use `export DREAMER_UID=$(id -u) DREAMER_GID=$(id -g)` if your IDs differ from 1000. Use the same environment for subsequent steps.
2. Choose a fresh job name, for example `orbit-v1`. Compose the full project using the specification below and write it as JSON outside the repository, then build the deliverable with `python -m dreamer.document pack scene.json projects/orbit-v1.dreamer`. Use a new version for revisions. Preserve the user's original files. Use the spec route for free-form requests. The direct --prompt option recognizes only keywords.
3. Run `docker compose run --build --rm -T render --spec /projects/orbit-v1.dreamer --name orbit-v1`. Append `--formats mp4 wav` for media only, `--formats windows` for a Windows executable, or `--formats json` to save just the project. Without a filter the job produces MP4, WAV, a Linux player and a Windows x64 player. Set width, height and fps when requested.
4. Check exit status and read `output/orbit-v1/manifest.json`. Confirm the requested files exist, then return their paths with the editable project and measured sizes. If the run failed, identify the error and retry with a new job name. A folder without a manifest may be incomplete. Never claim platform playback from a build check.
5. For follow-up edits start from the delivered project.dreamer or a user-saved Studio project, unpacked with `python -m dreamer.document unpack`. Keep unaffected scene stacks, score events and the seed. Return the revised project as a new version.

Use the local Python commands below when the user requests local execution. Do not copy secrets into project JSON or the Docker build context.

## .dreamer files

For a demo the user wants to keep and edit, deliver `demos/<name>.dreamer`. Read docs/format.md, then run `python -m dreamer.document ops` to get the available blocks. Write the page as JSON outside the repository, build the file with `python -m dreamer.document pack page.json demos/<name>.dreamer`, check it, and look at single pictures from the `frame` command before rendering. To revise a demo, unpack it, keep unaffected blocks and pack it under a new name unless the user asks to replace it. For realistic pictures use the 3D blocks (shapes, material, move, repeat, camera, sky, render). Judge them with `frame --quality draft` and tell the user the expected render time before starting a long video. The samples folder shows complete scenes, unpack one to read it. A short script outside the repository may generate the JSON of large pages, but deliver only the .dreamer file. Effect blocks (soften, glow, grade, rays, shift, vignette, pixelate, grain, text, layer) post process the picture, their amount can be animated or follow the beat. The particles and light blocks add sparks and lamps to 3D scenes. Mesh blocks (subdivide, extrude, twist, bend, taper, displace) reshape shapes for towers, spikes, terrain and organic forms. Split large pages with the block key "page" and reuse a result with a "name" and load blocks. Blocks can only use listed types. Say so when a request needs something else.

## Project format

Translate the user's creative brief into UTF-8 JSON, using an unpacked examples/example.dreamer as a template, and pack it into a .dreamer file. Write only data in this file. Use exactly these fields:

- seconds: integer 1..600
- bpm: integer 40..220, shared by synth and visual pulses
- seed: integer 0..4294967295, controls synth tuning, noise and visual phase
- palette: neon (blue/pink), ice (blue/mint) or fire (red/gold)
- scenes: 1..64 entries in playback order. Each is a source string (tunnel, aurora, orbit) or an object as shown below. Each entry has equal duration and fades in and out. Repeats restart the fade. Prefer whole bars per scene (seconds × bpm / 240 / scene count).
- score: editable soundtrack object (see below). Include it for new projects.

Explain unsupported requests such as natural vocals, external tracks or custom objects. Use the closest available effects and mention substitutions. Use a fresh filename for each output. Validate with python dreamer.py --spec scene.dreamer --plan and render with python dreamer.py --spec scene.dreamer --output result.mp4. Default 1280×720 at 30 fps. Use even dimensions and integer fps. Check both streams using ffprobe -v error -show_streams result.mp4. Return the plan and the video.

## Studio interoperability

Use operator stacks for per-scene changes. For example, a mirrored tunnel with scanlines followed by an unfiltered planet uses this scenes array.

```json
[
  {"source":"tunnel","ops":[{"type":"mirror","amount":100},{"type":"scanlines","amount":32}]},
  "orbit"
]
```

Each stack accepts 0..12 operators in processing order. Choose mirror, echo (horizontal offset blend), invert or scanlines. Amount is an integer percentage from 0 to 100. When editing a saved project, preserve unrelated parameters and the seed. Deliver a new .dreamer file so the user can continue in Studio. For a plan-only request, validate and deliver it without rendering.

## Compose a complete soundtrack

Use the same tempo for picture and sound. Write original English lyrics when vocals are requested without words. Put each sung word or syllable on its own note. Use a single event per spoken phrase. For instrumental music leave events empty. Use this score shape inside the project.

```json
{
  "levels": {"drums": 70, "bass": 80, "lead": 35, "voice": 95},
  "chords": [0, -4, -2, -5],
  "melody": [0, 7, 12, 15, 19, 12, 7, 10],
  "events": [
    {"mode":"say","text":"Welcome home","beat":0,"beats":4,"note":60},
    {"mode":"sing","text":"Dream","beat":4,"beats":2,"note":64}
  ]
}
```

All levels are integers 0–100. Chords are repeating bass root offsets every four beats. Melody offsets repeat every half beat relative to the current bass plus two octaves. Both lists accept 1–64 integer semitone offsets from -24 to 24. The bass starts at MIDI 33 + seed modulo 5. For a predictable A root use a seed divisible by five.

Use at most 256 events. Beat is zero-based (0–2200), beats is duration (0.125–16), both can be fractional. Keep beat + beats within seconds × bpm / 60. Note is integer MIDI 36–84, ignored for say. Text must be printable English ASCII, 1–120 characters. Say clips at the event end. Sing stretches speech to the note with a robotic vocoder. Events may overlap for harmonies. Always deliver the .dreamer file alongside the render.

### Casting and harmony

For both say and sing, set optional voice to "male" (RMS), "female" (SLT, default) or a register below and level to an integer 0–100 (default 100). A duet or choir is a set of independent events sharing beats. Never use "choir" or "duet" as a voice ID. For a duet start near level 70 each, for four parts near 50. Write individual chord tones and voice leading appropriate to the music. For call and response stagger the beats. Two models supply the timbres. Use examples/ensemble.dreamer as a worked example. Preserve each part for later edits.

Use one row per part. Choose soprano (60–84), mezzo (57–79), alto (53–74), contralto (52–72), countertenor (55–76), tenor (48–69), baritone (43–64) or bass (36–60). SATB uses soprano, alto, tenor, bass. Respect a requested subset. For a full choir use all eight profiles. Set optional event nuance to natural, piano, forte, crescendo, diminuendo, staccato, legato or straight. Use level changes for longer dynamics. These are digital timbres derived from two sources.

Set optional score.style to original, baroque, classical, rock or ambient. Write the actual levels, chords, melody and notes to match the request. Style controls phrasing, explicit patterns control accompaniment. Prefer detached arpeggios for baroque, soft broken chords for classical, accented drums and fifths for rock and slow spacious patterns for ambient. See docs/choir.md and examples/choir.dreamer.

### Instrument tracks

Read docs/instruments.md for the full catalogue and substitute list. For individual instruments add score.bank ("synth" default or "soundfont") and score.tracks. Each track has exactly instrument (catalogue ID), level (integer 0–100), pan (integer -100 to 100), notes (list of [beat, beats, midi, velocity]). Beat 0–2200, duration 0.03125–64 beats, MIDI integer 0–127, velocity integer 1–127. Limit 32 tracks and 4096 notes total. Overlap different pitches for chords. Set levels.drums, bass and lead to zero if replacing the original backing. Use examples/orchestra-synth.dreamer as a reference. Keep all vocals and tracks editable.

Available IDs include violin, viola, cello, double_bass, harp, strings, grand_piano, flute, oboe, clarinet, bassoon, trumpet, trombone, french_horn, tuba, timpani, snare, kick, closed_hat, electric_bass, synth_bass, clean_guitar, distortion_guitar, warm_pad, sitar, koto, shakuhachi and kalimba. Report approximations for instruments outside GM. Choose synth for minimal binaries. SoundFont playback needs a local bank at render time and adds compressed samples to executables.

## Native delivery

For a requested executable deliver the .dreamer file and run python -m dreamer.native scene.dreamer demo.exe --target windows for Windows x64 or python -m dreamer.native scene.dreamer demo for the local Unix host. Report measured file size and playback dependencies. If the user sets a size budget, check the actual binary. Vocals add about 4250 bytes per occupied second. Do not silently drop requested parts to meet a budget.

For local Python renders, score.vocal_engine "kokoro" gives natural speech and clearer singing once `python -m dreamer.voices fetch` has run (docs/choir.md). Prefer it when the files are present. Requests for Piper can set score.vocal_engine to "piper-world" after configuring the optional dependencies and voice files in docs/choir.md. Otherwise omit this field.
