"""Generate an editable D major fanfare and a synthetic stereo concert hall."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from scipy.io.wavfile import read, write
from scipy.signal import fftconvolve, butter, sosfilt
from dreamer import engine

project = json.loads(Path('../Meridian.json').read_text())
project.update(seconds=12, bpm=132)
parts = []
project['score']['tracks'] = parts
for name, level, pan in [
    ('double_bass', 85, 23), ('cello', 85, 34), ('strings', 94, -43),
    ('slow_strings', 76, 19), ('french_horn', 100, -29), ('trumpet', 80, 31),
    ('trombone', 77, 12), ('tuba', 61, 5), ('timpani', 89, -17),
    ('crash', 59, 39), ('flute', 56, -15), ('harp', 72, -55),
    ('viola', 68, 11), ('snare', 41, 30)]:
    parts.append(dict(instrument=name, level=level, pan=pan, notes=[]))

def note(part, start, duration, key, velocity):
    parts[part]['notes'].append([4 * bar + start, duration, key, velocity])

# A rising fifth, a dotted answer and a high sustained resolution.
theme = [
    [(62, .7), (69, .25), (74, 1.5), (73, .5), (69, 1)],
    [(71, 1.5), (74, .5), (79, 1), (78, .5), (76, .5)],
    [(74, .75), (78, .25), (81, 1.5), (78, .5), (74, 1)],
    [(76, 1), (79, .75), (81, .25), (83, 1.5), (79, .5)],
    [(81, 1.5), (76, .5), (73, .75), (76, .25), (81, 1)],
    [(86, 2.8)]]
for bar, (root, fifth, third, top) in enumerate([
    (38,45,54,62), (31,38,47,55), (35,42,50,59),
    (40,47,55,64), (33,40,49,57), (38,45,54,62)]):
    end = bar == 5
    length = 2.85 if end else 3.92
    v = [98, 92, 102, 96, 106, 115][bar]
    for part, pitch in [(0,root),(3,third+12),(3,fifth+12),(7,root)]:
        note(part,0,length,pitch,v-8)
    pos = 0
    for j,(n,d) in enumerate(theme[bar]):
        power = v + (6 if d>=1 else -5)
        note(4,pos,d*.94,n-12,power)
        note(2,pos,d*.98,n,power-4)
        if bar != 1 or j>=2:
            note(5,pos,d*.9,n if bar<2 else n-12,power)
        if d>=1:
            note(10,pos,d*.96,n if n>78 else n+12,power-15)
        pos += d
    for beat in ([0] if end else [0,2.5,3]):
        note(6,beat,length if end else (.99 if beat==0 else .39),root+12,v)
    for j,n in enumerate([root,fifth,third,fifth,root,fifth,third,fifth]):
        if end and j>0:
            break
        note(1,j*.5,length if end else .34,n,v-j%4*4)
        note(12,j*.5,length if end else .38,n+12,v-15)
    for j,n in enumerate([fifth,third,fifth+12,top,third+12,top+12,third+24,top+24]):
        note(11,j*.25,.67,n,v-9)
    if bar in (0,2,5):
        note(9,0,1.3,49,v-12)
    note(8,0,1,root,v+5)
    if not end:
        for j in range(4):
            note(13,3+j*.25,.14,38,54+j*10)
    if bar==4:
        for j in range(16):
            note(8,2+j*.125,.105,45,55+j*4)
engine.validate(project)
Path('Ascend.json').write_text(json.dumps(project,indent=2))
with TemporaryDirectory() as folder:
    path = Path(folder)/'dry.wav'
    engine.soundtrack(project,path)
    sr, samples = read(path)
dry = samples.astype(float)/32768
rng = np.random.default_rng(945)
t = np.arange(3*sr)/sr
mix = dry.copy()
for side in range(2):
    # Lateral reflections arrive before the diffuse field.
    other = dry[:,1-side]
    signal = .66*dry[:,side]+.34*other
    for ms, gain in [(21,.22),(34,.17),(49,.14),(67,.1)]:
        shift = round(sr*(ms+rng.uniform(-4,4))/1000)
        mix[shift:,side] += gain*other[:-shift]
    ir = rng.normal(size=t.size)
    low = sosfilt(butter(2,3400,fs=sr,output='sos'),ir)
    tail = (low*np.exp(-6.91*t/2.42)+.23*(ir-low)*np.exp(-6.91*t/1.26))
    tail *= np.clip((t-.036)/.038,0,1)
    mix[:,side] += .56*fftconvolve(signal,tail/np.linalg.norm(tail))[:len(dry)]
mix[-sr//2:] *= np.linspace(1,0,sr//2)[:,None]
write('Ascend.wav',sr,np.int16(mix*29100/abs(mix).max()))
