# Generate a demo

Translate the user's creative brief into a UTF-8 JSON file using example.json as a template. Write only data in this file. Use exactly these fields:

- seconds: integer 1..600
- bpm: integer 40..220, shared by synth and visual pulses
- seed: integer 0..4294967295, controls synth tuning, noise and visual phase
- palette: neon (blue/pink), ice (blue/mint) or fire (red/gold)
- scenes: 1..64 strings chosen from tunnel, aurora, orbit in playback order. Each entry has equal duration and fades in and out. Repeats restart the fade. Prefer whole bars per scene (seconds × bpm / 240 / scene count).

Explain unsupported requests such as vocals, external tracks or custom objects. Use the closest available effects and mention substitutions. Use a fresh filename for each output. Validate with python dreamer.py --spec scene.json --plan and render with python dreamer.py --spec scene.json --output result.mp4. Default 1280×720 at 30 fps. Use even dimensions and integer fps. Check both streams using ffprobe -v error -show_streams result.mp4. Return the plan and the video.
