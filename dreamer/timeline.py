"""When each scene of the timeline plays. A scene may carry a clip with its own length and timing."""

# name: lowest, highest
CLIP = dict(seconds=(.05, 600), fade=(0, 30), speed=(0, 16), start=(0, 600))


def validate(clip):
    if not isinstance(clip, dict) or set(clip) - set(CLIP):
        raise ValueError(f"A clip takes {sorted(CLIP)}")
    for name, value in clip.items():
        low, high = CLIP[name]
        if type(value) not in (int, float) or not low <= value <= high:
            raise ValueError(f"Clip {name} needs a number in {low}..{high}")


def durations(scenes, total):
    """Scenes without a length share what the others leave. All are then fitted to the total."""
    wanted = [s.get("clip", {}).get("seconds") if isinstance(s, dict) else None for s in scenes]
    fixed = sum(w for w in wanted if w)
    free = wanted.count(None)
    share = max(total - fixed, .05*free)/free if free else 0
    lengths = [w or share for w in wanted]
    if free == len(lengths):
        return lengths
    scale = total/sum(lengths)
    return [n*scale for n in lengths]


def locate(scenes, total, t):
    """Index, start and length of the scene playing at t."""
    start = 0.0
    lengths = durations(scenes, total)
    for i, length in enumerate(lengths):
        if t < start + length - 1e-9 or i == len(lengths) - 1:
            return i, start, length
        start += length


def clip_of(scene):
    return scene.get("clip", {}) if isinstance(scene, dict) else {}


def local_time(scene, seconds_in):
    clip = clip_of(scene)
    return clip.get("start", 0) + seconds_in*clip.get("speed", 1)


def gain(seconds_in, length, fade, default):
    """Brightness at the edges. Without a fade the scene keeps its usual ramp."""
    ramp = default if fade is None else fade
    if ramp <= 0:
        return 1.0
    return max(0.0, min(1.0, seconds_in/ramp, (length - seconds_in)/ramp))
