"""Optional local General MIDI SF2 playback via FluidSynth's public C API."""
import ctypes as c
from ctypes.util import find_library
import json
import os
from pathlib import Path

import numpy as np

from dreamer.instruments import PATCHES

RATE = 48000


def preset_map():
    """Optional trusted local mapping. Never load a bank path from project JSON."""
    filename = os.environ.get("DREAMER_SF2_MAP")
    if not filename:
        return {}
    mapping = json.loads(Path(filename).read_text(encoding="utf-8"))
    if not isinstance(mapping, dict):
        raise ValueError("Expected an instrument-to-preset map")
    for key, pair in mapping.items():
        if (key not in PATCHES or not isinstance(pair, list) or len(pair) != 2
                or any(type(n) is not int for n in pair)
                or not 0 <= pair[0] <= 16383 or not 0 <= pair[1] <= 127):
            raise ValueError(f"Invalid SoundFont bank/program for {key}")
    return mapping


def render(project):
    mapping = preset_map()
    path = Path(os.environ.get("DREAMER_SF2", "/usr/share/sounds/sf2/default-GM.sf2"))
    if not path.is_file():
        raise ValueError("Set DREAMER_SF2 to a local General MIDI .sf2 file")
    try:
        lib = c.CDLL(os.environ.get("DREAMER_FLUIDSYNTH") or find_library("fluidsynth")
                     or "libfluidsynth.so.3")
    except OSError as exc:
        raise RuntimeError("Install FluidSynth 2 or choose synth") from exc
    ptr, integer, string = c.c_void_p, c.c_int, c.c_char_p

    def bind(name, result, *args):
        fn = getattr(lib, name)
        fn.argtypes, fn.restype = args, result
        return fn

    settings = bind("new_fluid_settings", ptr)()
    if not settings:
        raise RuntimeError("Cannot create FluidSynth settings")
    synth = None
    try:
        bind("fluid_settings_setnum", integer, ptr, string, c.c_double)(settings, b"synth.sample-rate", RATE)
        bind("fluid_settings_setint", integer, ptr, string, integer)(settings, b"synth.midi-channels", 32)
        synth = bind("new_fluid_synth", ptr, ptr)(settings)
        if not synth:
            raise RuntimeError("Cannot create FluidSynth instance")
        bind("fluid_synth_set_gain", None, ptr, c.c_float)(synth, 1.4)
        bank = bind("fluid_synth_sfload", integer, ptr, string, integer)(synth, os.fsencode(path), 1)
        if bank < 0:
            raise ValueError("Could not load the selected SF2 bank")
        select = bind("fluid_synth_program_select", integer, ptr, integer, integer, integer, integer)
        cc = bind("fluid_synth_cc", integer, ptr, integer, integer, integer)
        on = bind("fluid_synth_noteon", integer, ptr, integer, integer, integer)
        off = bind("fluid_synth_noteoff", integer, ptr, integer, integer)
        write = bind("fluid_synth_write_float", integer, ptr, integer, ptr, integer, integer,
                     ptr, integer, integer)
        queue = []
        unit = RATE*60/project["bpm"]
        for channel, track in enumerate(project["score"]["tracks"]):
            if not track["level"]:
                continue
            patch = PATCHES[track["instrument"]]
            preset = mapping.get(track["instrument"], (128 if patch.drum else 0, patch.program))
            if select(synth, channel, bank, *preset) != 0:
                raise ValueError("Missing SoundFont preset for " + track["instrument"])
            cc(synth, channel, 7, round(127*track["level"]/100))
            cc(synth, channel, 10, round(127*(track["pan"]+100)/200))
            for beat, length, pitch, velocity in track["notes"]:
                key = pitch if track["instrument"] in mapping else patch.drum or pitch
                queue.append((round(unit*beat), velocity, channel, key))
                queue.append((round(unit*(beat+length)), 0, channel, key))
        queue.sort(reverse=True)
        for sec in range(project["seconds"]):
            block = np.zeros((RATE, 2), dtype="f")
            i = 0
            while i < RATE:
                while queue and queue[-1][0] <= sec*RATE+i:
                    _, velocity, channel, key = queue.pop()
                    if velocity:
                        on(synth, channel, key, velocity)
                    else:
                        off(synth, channel, key)
                end = min(RATE, queue[-1][0]-sec*RATE) if queue else RATE
                if write(synth, end-i, block.ctypes.data, 2*i, 2, block.ctypes.data, 2*i+1, 2):
                    raise RuntimeError("SoundFont render failed")
                i = end
            yield block
    finally:
        if synth:
            bind("delete_fluid_synth", None, ptr)(synth)
        bind("delete_fluid_settings", None, ptr)(settings)
