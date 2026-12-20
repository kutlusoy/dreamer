"""Switchback — generate a 72-bar action score with jumps cued to the course."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from dreamer import engine

project = json.loads(Path('../../examples/orchestra.json').read_text())
project.update(seconds=120, bpm=144, palette='fire', scenes=['orbit','tunnel','aurora'])
tracks = []
project['score']['tracks'] = tracks
for sound, gain, pan in [
    ('kick',100,0), ('snare',91,4), ('closed_hat',61,-13), ('crash',65,27),
    ('synth_bass',90,0), ('strings',73,-29), ('overdrive_guitar',63,29),
    ('bright_piano',65,-34), ('violin',81,11), ('french_horn',81,-6),
    ('open_hat',58,25), ('taiko',81,16), ('vibraphone',67,36)]:
    tracks.append(dict(instrument=sound, level=gain, pan=pan, notes=[]))

def add(track, beat, length, pitch, strength):
    tracks[track]['notes'].append([round(beat,4),length,pitch,strength])

chords = {'d':(38,53,57,62), 'b':(34,53,58,62), 'f':(41,53,57,60),
          'c':(36,52,55,60), 'g':(31,50,55,58), 'a':(33,52,57,61)}
sequence = ['ddbcdbca','dbfcgbca','bfcdgbca','dgdbfcga','bbcfggaa',
            'dbfcgbca','gbdfgbca','bfcdgbca','dbfcgadd']
for bar,ch in enumerate(''.join(sequence)):
    b = bar*4
    section = bar//8
    root,lo,mid,hi = chords[ch]
    hook = section in (2,5,7,8)
    quiet = bar < 3 or 32 <= bar < 36
    if bar == 71:
        for i,k in [(0,36),(3,49),(4,38),(5,65),(5,69),(5,74),(9,62)]:
            add(i,b,.99,k,115)
        break
    if not quiet:
        for beat in ([0,1.5,2,2.75] if bar%2 else [0,.75,2,3.5]):
            add(0,b+beat,.17,36,117)
        for beat in [1,3]:
            add(1,b+beat,.16,38,116)
        for j in range(8):
            add(2,b+j/2,.095,42,66 if j%2==0 else 91)
        if hook:
            add(10,b+1.5,.18,46,87)
    if bar%8==0:
        add(3,b,.75,49,105)
    if bar%8==7:
        for j in range(8):
            add(11,b+2+j*.25,.19,43-j%3*3,80+5*j)
    for j,key in enumerate([root,root+12,root,root,root+7,root+12]):
        if not quiet or j%3==0:
            add(4,b+[0,.75,1,1.5,2.5,3.5][j],.21,key,108-j*3)
    for j,key in enumerate([lo,hi,mid,hi+12,lo+12,mid,hi,mid]):
        add(7,b+j*.5,.34,key+(12 if quiet else 0),94 if j%3==0 else 77)
    for key in (lo,mid,hi):
        add(5,b,3.85,key+(12 if hook else 0),81 if quiet else 93)
    if not quiet:
        for offset in [0,1.5,2.75]:
            add(6,b+offset,.36,root+12,98)
            add(6,b+offset,.36,root+19,89)
    if hook or section in (1,3,6):
        keys = [hi+12,mid+12,lo+12,mid+12,hi+12] if bar%2 else [lo+12,mid+12,hi+12,mid+12,lo+12]
        for j,(start,length) in enumerate([(0,.68),(.75,.22),(1,1.35),(2.5,.44),(3,.83)]):
            add(8 if hook else 9,b+start,length,keys[j]-(0 if hook else 12),101-j*2)
        if hook:
            add(9,b,1.44,hi,103)
            add(9,b+2.5,1.24,mid,101)
for i in range(36):
    if i%3==1 or i%7==5:
        peak=(18+22*i)/6.8*2.4
        for j,key in enumerate([62,69,74,81]):
            add(12,peak-.75+.25*j,.32,key,86+j*6)
print(sum(len(t['notes']) for t in tracks),flush=True)
engine.validate(project)
Path('Switchback.json').write_text(json.dumps(project,indent=2))
with TemporaryDirectory() as work:
    dry=Path(work)/'music.wav'
    engine.soundtrack(project,dry)
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(dry),'-af',
                    'acompressor=threshold=0.135:ratio=2:makeup=1.5,alimiter=limit=0.88,afade=t=out:st=119:d=1',
                    '-b:a','224k','Switchback.mp3'],check=True)
