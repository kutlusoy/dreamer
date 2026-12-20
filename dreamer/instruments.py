"""Instrument catalogue, beat sequencer and compact additive synthesizer."""
import math
import re
from typing import NamedTuple

import numpy as np


class Patch(NamedTuple):
    family: str
    program: int
    drum: int = 0


# General MIDI Level 1, zero-based program numbers, eight per family.
FAMILIES = {
    "Pianos": "grand_piano bright_piano electric_grand honky_tonk electric_piano electric_piano_2 harpsichord clavinet",
    "Tuned percussion": "celesta glockenspiel music_box vibraphone marimba xylophone tubular_bells dulcimer",
    "Organs": "drawbar_organ percussive_organ rock_organ church_organ reed_organ accordion harmonica bandoneon",
    "Guitars": "nylon_guitar steel_guitar jazz_guitar clean_guitar muted_guitar overdrive_guitar distortion_guitar guitar_harmonics",
    "Basses": "acoustic_bass electric_bass pick_bass fretless_bass slap_bass slap_bass_2 synth_bass synth_bass_2",
    "Strings": "violin viola cello double_bass tremolo_strings pizzicato_strings harp timpani",
    "Ensembles": "strings slow_strings synth_strings synth_strings_2 choir_aahs voice_oohs synth_voice orchestra_hit",
    "Brass": "trumpet trombone tuba muted_trumpet french_horn brass_section synth_brass synth_brass_2",
    "Reeds": "soprano_sax alto_sax tenor_sax baritone_sax oboe english_horn bassoon clarinet",
    "Pipes": "piccolo flute recorder pan_flute bottle shakuhachi whistle ocarina",
    "Synth leads": "square_lead saw_lead calliope_lead chiff_lead charang_lead voice_lead fifths_lead bass_lead",
    "Synth pads": "new_age_pad warm_pad polysynth_pad choir_pad bowed_pad metallic_pad halo_pad sweep_pad",
    "Synth effects": "rain soundtrack crystal atmosphere brightness goblins echoes sci_fi",
    "Traditional": "sitar banjo shamisen koto kalimba bagpipes fiddle shanai",
    "Percussive": "tinkle_bell agogo steel_drums woodblock taiko melodic_tom synth_drum reverse_cymbal",
    "Sound effects": "guitar_noise breath_noise seashore bird telephone helicopter applause gunshot",
}
DRUMS = """acoustic_kick kick side_stick snare clap electric_snare low_floor_tom closed_hat
high_floor_tom pedal_hat low_tom open_hat low_mid_tom high_mid_tom crash high_tom ride
china_cymbal ride_bell tambourine splash cowbell crash_2 vibraslap ride_2 high_bongo
low_bongo mute_high_conga open_high_conga low_conga high_timbale low_timbale high_agogo
low_agogo cabasa maracas short_whistle long_whistle short_guiro long_guiro claves
high_woodblock low_woodblock mute_cuica open_cuica mute_triangle triangle""".split()
PATCHES = {}
for family, names in FAMILIES.items():
    for name in names.split():
        PATCHES[name] = Patch(family, len(PATCHES))
for key, name in enumerate(DRUMS, 35):
    PATCHES[name] = Patch("Drum kit", 0, key)

# Approximate colours for instruments beyond the standard GM bank.
EXTRA = {
    "Orchestral extensions": {
        "bass_clarinet": "clarinet", "contrabassoon": "bassoon", "alto_flute": "flute",
        "bass_flute": "flute", "cor_anglais": "english_horn", "bass_trombone": "trombone",
        "cornet": "trumpet", "flugelhorn": "french_horn", "euphonium": "tuba",
        "wagner_tuba": "french_horn", "violin_section": "strings", "gong": "china_cymbal",
        "tam_tam": "china_cymbal", "concert_bass_drum": "acoustic_kick", "crotales": "glockenspiel",
    },
    "Regional strings": {
        "oud": "nylon_guitar", "saz": "shamisen", "bouzouki": "steel_guitar",
        "mandolin": "steel_guitar", "charango": "nylon_guitar", "ukulele": "nylon_guitar",
        "erhu": "fiddle", "sarangi": "fiddle", "sarod": "sitar", "veena": "sitar",
        "pipa": "shamisen", "guzheng": "koto", "qanun": "dulcimer", "santur": "dulcimer",
        "kora": "harp", "balalaika": "banjo", "morin_khuur": "cello",
    },
    "Regional winds": {
        "duduk": "english_horn", "ney": "flute", "bansuri": "flute", "dizi": "piccolo",
        "quena": "pan_flute", "zurna": "shanai", "didgeridoo": "tuba", "sheng": "reed_organ",
    },
    "Regional percussion": {
        "tabla": "high_bongo", "djembe": "low_conga", "darbuka": "open_high_conga",
        "cajon": "snare", "bodhran": "low_floor_tom", "daf": "tambourine",
        "gamelan": "vibraphone", "balafon": "marimba", "handpan": "steel_drums",
    },
    "Modern": {
        "sub_bass": "synth_bass", "acid_bass": "synth_bass_2", "supersaw": "saw_lead",
        "fm_keys": "electric_piano_2", "drum_machine": "electric_snare", "trap_hat": "closed_hat",
        "kick_808": "kick", "synth_pluck": "muted_guitar", "theremin": "whistle",
    },
}
for family, mapping in EXTRA.items():
    for name, substitute in mapping.items():
        PATCHES[name] = PATCHES[substitute]._replace(family=family)

ALIASES = {"piano":"grand_piano", "klavier":"grand_piano", "geige":"violin", "violine":"violin",
           "bratsche":"viola", "kontrabass":"double_bass", "flöte":"flute", "querflöte":"flute",
           "harfe":"harp", "klarinette":"clarinet", "fagott":"bassoon", "trompete":"trumpet",
           "posaune":"trombone", "waldhorn":"french_horn", "pauken":"timpani", "streicher":"strings",
           "gitarre":"nylon_guitar", "electric_guitar":"clean_guitar", "e_gitarre":"clean_guitar",
           "saxophone":"tenor_sax", "saxophon":"tenor_sax", "organ":"church_organ", "orgel":"church_organ"}
NAMES = re.compile(r"(?<!\w)(" + "|".join(sorted([*PATCHES, *ALIASES], key=len, reverse=True))
                   .replace("_", r"[ _-]") + r")(?!\w)")


def sketch(prompt, project):
    names = []
    for hit in NAMES.finditer(prompt.lower()):
        name = re.sub("[ -]", "_", hit[0])
        name = ALIASES.get(name, name)
        if name not in names:
            names.append(name)
    if len(names) > 32:
        raise ValueError("Choose up to 32 instruments")
    tracks = []
    beats = min(128, int(project["seconds"]*project["bpm"]/60))
    for i, name in enumerate(names):
        patch = PATCHES[name]
        root = 57 + project["seed"]%5
        if patch.program in (32,33,34,35,36,37,38,39,42,43,47,58,70) or name.startswith("bass_"):
            root -= 12
        if patch.program in (72,73,74,75,77,78):
            root += 12
        step = 2 if patch.program in range(40,56) else 1
        start = 1 if patch.drum in (38,39,40) else 0
        notes = []
        for j in range(start, max(1, beats), 2 if patch.drum else step):
            pitch = root + (0,3,7,10,7,5,3,0)[(j//step+i*2)%8]
            notes.append([j, .4 if patch.drum else step*.93, patch.drum or pitch, 90])
        if notes:
            tracks.append(dict(instrument=name, level=round(80/math.sqrt(len(names))),
                               pan=0 if len(names)==1 else (-35 if i%2 else 35), notes=notes))
    return tracks


def validate(music):
    tracks = music.get("tracks", [])
    if not isinstance(tracks, list) or len(tracks)>32 or music.get("bank","synth") not in ("synth","soundfont"):
        raise ValueError("Choose synth or soundfont and up to 32 tracks")
    total = 0
    for track in tracks:
        if (not isinstance(track, dict) or set(track) != {"instrument","level","pan","notes"}
                or not isinstance(track["instrument"], str) or track["instrument"] not in PATCHES
                or type(track["level"]) is not int or not 0 <= track["level"] <= 100
                or type(track["pan"]) is not int or not -100 <= track["pan"] <= 100
                or not isinstance(track["notes"], list)):
            raise ValueError("Invalid instrument, level (0–100), pan (-100–100) or notes")
        total += len(track["notes"])
        if total>4096:
            raise ValueError("Use up to 4096 instrument notes")
        for note in track["notes"]:
            if (not isinstance(note, list) or len(note)!=4
                    or any(type(n) not in (float,int) for n in note)
                    or not 0<=note[0]<=2200 or not .03125<=note[1]<=64
                    or type(note[2]) is not int or not 0<=note[2]<=127
                    or type(note[3]) is not int or not 1<=note[3]<=127):
                raise ValueError("Notes need [beat, duration, MIDI 0–127, velocity 1–127]")


def events(project):
    for track in project["score"]["tracks"]:
        patch = PATCHES[track["instrument"]]
        for beat, length, note, velocity in track["notes"]:
            if track["level"] and beat*60 < project["seconds"]*project["bpm"]:
                yield (beat*60/project["bpm"], length*60/project["bpm"], patch.program,
                       patch.drum, note, velocity, track["level"], track["pan"])


def shape(program):
    family = program//8
    attack = (.004,.002,.025,.004,.005,.065,.09,.04,.025,.035,.01,.14,.08,.003,.002,.03)[family]
    decay = (2,3,0,3,1,0,0,.2,0,.12,.1,.2,.6,3,5,1)[family]
    if program in (45,46):
        attack, decay = .003, 3
    brightness = (.42,.20,.6,.54,.32,.78,.62,.83,.50,.15,.86,.46,.38,.69,.25,.5)[family]
    return attack, decay, brightness


def synth_block(notes, sec, rate=48000):
    block = np.zeros((rate, 2), dtype="f")
    for start, duration, program, drum, note, velocity, level, pan in notes:
        lo, hi = max(0, round((start-sec)*rate)), min(rate, round((start+duration-sec)*rate))
        if hi <= lo:
            continue
        t = np.maximum(0, sec-start+np.arange(lo, hi)/rate)
        family = program//8
        phase = 2*np.pi*440*2**((note-69)/12)*t
        if drum or program == 47:
            key = drum or 44
            tone = 52 if key in (35,36) else 85+(key-35)*8
            noise = np.sin(12.9898*np.floor(t*rate))*43758.5453
            noise = (noise-np.floor(noise))*2-1
            weight = .04 if key<=36 or program==47 else .88 if key in (38,39,40,42,44,46,49,51,57) else .34
            if program == 47:
                tone = 440*2**((note-69)/12)
            wave = ((1-weight)*np.sin(2*np.pi*(tone*t+2*(1-np.exp(-55*t))))+weight*noise)
            wave *= np.exp(-(6 if program==47 else 10+key%7)*t)
        else:
            attack, decay, brightness = shape(program)
            phase += .12*np.sin(2*np.pi*5*t) if family in (5,6,7,8,9) else 0
            wave = np.sin(phase)
            for k in range(2,7):
                ratio = k if family not in (1,14) else k+.033*k*k
                if program in (71,80) and k%2==0:
                    continue
                wave += brightness**(k-1)*np.sin(phase*ratio)*(.6+.4*np.cos(program*k))
            wave *= (1-np.exp(-t/attack))*np.exp(-decay*t)
        wave *= .32*velocity/127*level/100*np.clip((duration-t)*45,0,1)
        block[lo:hi] += wave[:,None]*np.sqrt([1-pan/100,1+pan/100])
    return block


def blocks(project):
    if project["score"].get("bank") == "soundfont":
        from dreamer.soundfont import render
        yield from render(project)
    else:
        notes = list(events(project))
        for sec in range(project["seconds"]):
            yield synth_block(notes, sec)
