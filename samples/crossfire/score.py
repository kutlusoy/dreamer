"""Crossfire: 120 BPM string ostinato and synthesized blade effects."""
import sys, json, subprocess, tempfile
from pathlib import Path
import numpy as np
from scipy.io.wavfile import read, write
from scipy.signal import butter,sosfilt
from dreamer import engine
p=json.loads(Path('../../examples/orchestra.json').read_text())
p.update(seconds=24,bpm=120,palette='ice',scenes=['orbit','tunnel','aurora'])
tracks=[]
p['score']['tracks']=tracks
for name,gain,pan in zip('double_bass cello strings french_horn trombone timpani taiko crash tremolo_strings snare'.split(),
                         [85,90,85,87,68,95,84,66,68,51],[8,26,-32,15,-18,13,-23,33,38,-12]):
    tracks.append(dict(instrument=name,level=gain,pan=pan,notes=[]))
def note(i,t,d,key,v):
    tracks[i]['notes'].append([t,d,key,v])
for bar,root in enumerate([38,38,39,34,33,38,31,34,39,38,33,38]):
    b=4*bar
    third=3 if root in (38,31) else 4
    v=[57,77,91,93,76,94,83,104,89,109,115,119][bar]
    note(0,b,3.8,root,v)
    for n in [root+19,root+24+third]:
        note(8,b,3.75,n,v-8)
    for j,key in enumerate([0,7,12,0,7,12+third,12,7]):
        if bar==11 and j>1:break
        note(1,b+j*.5,.34,root+key,v+(6 if j%3==0 else -8))
        if bar>1:note(2,b+j*.5,.28,root+key+24,v-12)
    if bar:
        note(5,b,1,root,v)
        note(4,b,1.3,root+12,v)
        note(3,b,1.42,root+19,v)
        if bar!=11:
            note(3,b+1.5,.9,root+24+third,v-6)
            note(3,b+3,.83,root+24,v)
            for pos in (0,1.5,2.75,3.5):note(6,b+pos,.22,40,v-4)
    if bar in (1,5,9,11):note(7,b,1,49,v-12)
    if bar in (4,8,10):
        for j in range(12):note(9,b+2.5+j*.125,.09,38,44+j*6)
engine.validate(p)
cinema = '--cinema' in sys.argv
if not cinema:
    Path('Crossfire.json').write_text(json.dumps(p,indent=2))
with tempfile.TemporaryDirectory() as work:
    dry=Path(work)/'music.wav'
    engine.soundtrack(p,dry)
    sr,x=read(dry)
x=x.astype(float)
x*=.115/x.std()
rng=np.random.default_rng(42)
t=np.arange(len(x))/sr
fx=np.zeros_like(x)
def noise(n,f1,f2):
    a=sosfilt(butter(2,[f1,f2],fs=sr,btype='bandpass',output='sos'),rng.normal(size=n))
    return a/a.std()
for i,hz in enumerate((91,67)):
    phase=2*np.pi*hz*t+.44*np.sin(35*t+i)
    fx[:,i]=.044*np.tanh(2*np.sin(phase)+np.sin(2.01*phase))
for i,cue in enumerate(map(float,Path('cues.inc').read_text().split(','))):
    a=round((cue-.4)*sr)
    u=np.arange(sr)/sr-.4
    v=np.maximum(0,u)
    sweep=np.exp(-((u+.108)/.096)**2)
    phase=2*np.pi*np.cumsum(114+260*sweep+42*np.sin(24*u+i))/sr
    whoosh=sweep*(.155*np.sin(phase)+.093*np.sin(phase*1.98)+.055*noise(sr,460,2600))
    arc=(u>=0)*(.31*noise(sr,1500,10300)*np.exp(-v*33)+.22*noise(sr,160,1250)*np.exp(-v*11)
               +.39*np.sin(2*np.pi*(116*v+2*(1-np.exp(-65*v))))*np.exp(-v*17))
    if i in (6,19):arc+=.064*noise(sr,740,4700)*(u>=0)*np.exp(-v*3)
    for k in range(2):
        fx[a:a+sr,k]+=arc+whoosh*(1.15 if k==i%2 else .6)
for ms,gain in [(56,.19),(103,.13),(176,.08),(263,.05)]:
    delay=round(sr*ms/1000)
    fx[delay:]+=fx[:-delay,::-1]*gain
mix=np.tanh(1.43*(x+fx))
mix*=np.clip((24-t)*1.5,0,1)[:,None]*np.minimum(1,t*5)[:,None]
if cinema:
    from soundstage import master
    mix=master(x,fx,sr)
subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(sr),'-ac','2','-i','-','-b:a','224k','Cinema.mp3' if cinema else 'Crossfire.mp3'],input=(mix*29800).astype('<i2').tobytes(),check=True)
