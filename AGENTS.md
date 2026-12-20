# Generate a demo

Translate the user's creative brief into a UTF-8 JSON file using example.json as a template. Write only data in this file. Use exactly these fields:

- seconds: integer 1..600
- bpm: integer 40..220, shared by synth and visual pulses
- seed: integer 0..4294967295, controls synth tuning, noise and visual phase
- palette: neon (blue/pink), ice (blue/mint) or fire (red/gold)
- scenes: 1..64 entries in playback order. Each is a source string (tunnel, aurora, orbit) or an object as shown below. Each entry has equal duration and fades in and out. Repeats restart the fade. Prefer whole bars per scene (seconds × bpm / 240 / scene count).
- score: editable soundtrack object (see below). Include it for new projects.

Explain unsupported requests such as natural vocals, external tracks or custom objects. Use the closest available effects and mention substitutions. Use a fresh filename for each output. Validate with python dreamer.py --spec scene.json --plan and render with python dreamer.py --spec scene.json --output result.mp4. Default 1280×720 at 30 fps. Use even dimensions and integer fps. Check both streams using ffprobe -v error -show_streams result.mp4. Return the plan and the video.

## Studio interoperability

Use operator stacks for per-scene changes. For example, a mirrored tunnel with scanlines followed by an unfiltered planet uses this scenes array.

```json
[
  {"source":"tunnel","ops":[{"type":"mirror","amount":100},{"type":"scanlines","amount":32}]},
  "orbit"
]
```

Each stack accepts 0..12 operators in processing order. Choose mirror, echo (horizontal offset blend), invert or scanlines. Amount is an integer percentage from 0 to 100. When editing a saved project, preserve unrelated parameters and the seed. Return a new JSON file so the user can continue with Open JSON in Studio. For a plan-only request, validate and return the JSON without rendering.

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

Use at most 256 events. Beat is zero-based (0–2200), beats is duration (0.125–16), both can be fractional. Keep beat + beats within seconds × bpm / 60. Note is integer MIDI 36–84, ignored for say. Text must be printable English ASCII, 1–120 characters. Say clips at the event end. Sing stretches speech to the note with a robotic vocoder. Events may overlap for harmonies. Always keep the editable JSON alongside the render.

## Native delivery

For a requested executable keep the editable JSON and run python native.py scene.json demo.exe --target windows for Windows x64 or python native.py scene.json demo for the local Unix host. Report measured file size and playback dependencies. If the user sets a size budget, check the actual binary. Vocals add about 4250 bytes per occupied second. Do not silently drop requested parts to meet a budget.
