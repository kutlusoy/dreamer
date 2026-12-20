import json, numpy as np
from dreamer import engine
from scipy.io.wavfile import read,write
from scipy.signal import fftconvolve
p=json.load(open('../../examples/orchestra.json'))
p.update(seconds=32,bpm=120,palette='ice',scenes=['orbit','orbit','tunnel','aurora'])
T=[]
p['score']['tracks']=T
for name,l,pan in zip('double_bass cello harp slow_strings strings french_horn trombone trumpet timpani flute crash celesta'.split(),[74,71,81,62,81,100,64,58,79,53,43,69],[17,32,-21,25,-36,-13,23,10,-8,-25,30,17]):
 T.append(dict(instrument=name,level=l,pan=pan,notes=[]))
def a(k,t,d,n,v):
 T[k]['notes'].append([i*4+t,d,n,min(125,v)])
H={'D':(38,45,50,54),'G':(31,38,47,50),'B':(35,42,50,54),'A':(33,40,49,52),'E':(40,47,52,55),'C':(36,43,48,52),'F':(41,48,53,57)}
mel=[[69,74],[78,76,71],[74,71,69],[64,69,73],[74,78,81,76],[79,78,74],[71,74,78,83],[81,76,73,69],[77,81,84,79],[76,79,84,88],[86,83,79,74],[76,81,85,88],[86,81,78,76],[79,83,81],[76,73,69],[74]]
for i,ch in enumerate('DBGA'+'DGBA'+'FCGA'+'DGAD'):
 r,q,h,u=H[ch];v=[54,58,67,73,86,84,90,93,105,103,101,108,116,94,83,85][i]
 d=3.87 if i!=15 else 2.45
 a(0,0,d,r,v)
 for n in [q,h,u]:a(3,0,d,n,v)
 for j,n in enumerate([h,u,q+12,h+12,u+12,q+24,h+24,u+24]):
  a(2,j*(.25 if i==15 else .5),.86,n,v-3-j*3)
  if i<4 and j in [3,6]:a(11,j*.5,1,n,v)
 for j,n in enumerate(mel[i]):
  t,du={1:[(0,d)],2:[(.5,1.4),(2,1.91)],3:[(0,1.88),(2,.9),(3,.89)],4:[(0,1.42),(1.5,.44),(2,.93),(3,.92)]}[len(mel[i])][j]
  a(5,t,du,n-12 if i>=4 else n,v+7)
  if i>=4:a(4,t,du,n,v+6)
  if 8<=i<=12 or i==15:a(7,t,du,n-12 if n>80 else n,v-9)
  if i in (4,5,6,13,14,15):a(9,t,du,n+12,v-15)
 if 4<=i<15:
  for j,n in enumerate([r,q,h,q,u,h,q,h]):a(1,j*.5,.34,n,v+6 if j%3==0 else v-15)
 else:a(1,0,d,h,v)
 if i in [4,8,10,12,15]:
  a(10,0,1,49,v-12);a(8,0,1,38 if ch=='D' else r,v)
 if i>=8:a(6,0,d if i==15 else 1.4,h,v-7)
 if i in (7,11,14):
  for j in range(12):a(8,2.5+j*.125,.11,45,42+j*5)
engine.validate(p)
json.dump(p,open('Meridian.json','w'),indent=2)
engine.soundtrack(p,'score.wav')
sr,x=read('score.wav');x=x/32768.
rng=np.random.default_rng(16)
for k in range(2):
 t=np.arange(sr*2)/sr
 ir=rng.normal(size=len(t))*np.exp(-4*t)*(t>.037)
 x[:,k]+=fftconvolve(x[:,k],ir/np.linalg.norm(ir))[:len(x)]*.34
write('Overture.wav',sr,np.int16(x*30400/abs(x).max()))
for i in [16,24]:
 t=np.arange(3*sr)/sr-1.5
 a=np.exp(-abs(t)*3)
 f=47+144*np.exp(-abs(t)*2)
 z=.13*np.sin(6.283*np.cumsum(f)/sr)*a+.1*rng.normal(size=len(t))*a
 z=np.convolve(z,np.ones(10)/10,'same')
 x[int((i-1.5)*sr):int((i+1.5)*sr)]+=z[:,None]
x[-sr:]*=np.linspace(1,0,sr)[:,None]
write('mix.wav',sr,np.int16(x*30700/abs(x).max()))
