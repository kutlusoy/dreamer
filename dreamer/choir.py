"""Choral registers, ensemble voicings and editable accompaniment presets."""
from typing import NamedTuple


class Register(NamedTuple):
    model: str
    low: int
    high: int
    offset: int
    formant: float
    rate: float


# Practical MIDI windows for arranging synthetic parts, not limits on singers.
REGISTERS = {
    "bass": Register("male", 36, 60, -12, .80, 4.5),
    "baritone": Register("male", 43, 64, -9, .92, 4.8),
    "tenor": Register("male", 48, 69, -5, 1.04, 5.2),
    "countertenor": Register("male", 55, 76, 0, 1.19, 5.7),
    "contralto": Register("female", 52, 72, -5, .82, 4.7),
    "alto": Register("female", 53, 74, 0, .92, 5.0),
    "mezzo": Register("female", 57, 79, 3, 1.02, 5.4),
    "soprano": Register("female", 60, 84, 7, 1.12, 5.8),
}
GROUPS = {
    "satb": ("bass", "tenor", "alto", "soprano"),
    "ssaa": ("contralto", "alto", "mezzo", "soprano"),
    "ttbb": ("bass", "baritone", "tenor", "countertenor"),
    "full choir": tuple(REGISTERS),
}
# Intervals are relative to a reference pitch, ordered low to high.
VOICINGS = {
    "satb": (-12, -5, 0, 3),
    "ssaa": (-5, 0, 3, 7),
    "ttbb": (-12, -9, -5, 0),
    "full choir": (-12, -9, -5, 3, 0, 3, 7, 12),
}


class Style(NamedTuple):
    bpm: int
    levels: tuple
    chords: tuple
    melody: tuple
    attack_ms: int
    vibrato: float
    gate: float


STYLES = {
    "original": Style(120, (100, 100, 100), (0,-4,-2,-5), (0,7,12,15,19,12,7,10), 5, .04, 1),
    "baroque": Style(108, (0, 62, 56), (0,-5,-2,-7), (0,7,12,15,12,7,3,7), 12, .018, .87),
    "classical": Style(88, (0, 45, 37), (0,-4,-5,0), (0,7,3,7,0,7,3,7), 55, .065, .98),
    "rock": Style(136, (96, 95, 55), (0,-2,-4,-5), (0,0,7,0,12,7,0,7), 6, .085, .91),
    "ambient": Style(72, (8, 32, 18), (0,-4,3,-2), (0,12,19,24,19,12,7,12), 110, .032, 1),
}
# Gain, end/start gain ratio, note gate multiplier and vibrato multiplier.
NUANCES = {
    "natural": (1, 1, 1, 1),
    "piano": (.55, 1, 1, .6),
    "forte": (1.25, 1, 1, 1.25),
    "crescendo": (.42, 2.8, 1, 1),
    "diminuendo": (1.15, .35, 1, 1),
    "staccato": (1, 1, .55, .45),
    "legato": (1, 1, 1.2, 1),
    "straight": (1, 1, 1, 0),
}


def arrange(music, style):
    preset = STYLES[style]
    music["style"] = style
    music["levels"].update(zip(("drums", "bass", "lead"), preset.levels))
    music.update(chords=list(preset.chords), melody=list(preset.melody))


def fit(note, name):
    register = REGISTERS[name]
    return min(range(register.low, register.high+1),
               key=lambda n: ((n-note) % 12 != 0, abs(n-note)))


def voices(event, group):
    if isinstance(group, str):
        names = GROUPS.get(group, (group,))
        offsets = VOICINGS.get(group, (0,))
    else:
        names = tuple(group)
        if not names:
            raise ValueError("Select at least one section")
        offsets = tuple(REGISTERS[n].offset for n in names)
    level = round(event.get("level", 100) / len(names)**.5)
    return [dict(event, voice=name, note=fit(event["note"]+offset, name), level=level)
            for name, offset in zip(names, offsets)]
