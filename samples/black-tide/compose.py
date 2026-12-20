import json
from dreamer import engine
p=json.load(open('../../examples/orchestra.json'))
p.update(seconds=59,bpm=120,palette='fire',scenes=['orbit','tunnel','aurora'])
T=[]
p['score']['tracks']=T
for name,l,pan in zip('double_bass cello viola tremolo_strings strings french_horn trombone trumpet timpani concert_bass_drum crash flute'.split(),[81,88,69,55,94,93,76,61,85,78,48,59],[12,32,-21,25,-36,-13,23,10,-8,0,30,-15]):
 T.append(dict(instrument=name,level=l,pan=pan,notes=[]))
def a(k,t,d,n,v):
 T[k]['notes'].append([i*4+t,d,n,min(125,v)])
H={'d':(38,45,50,53),'e':(39,46,51,55),'b':(34,41,46,50),'g':(31,38,43,46),'a':(33,40,45,49),'c':(36,43,48,52),'f':(41,48,53,57)}
M=[[62,69,70,69],[65,62,60,58],[67,70,74,72],[69,67,64,61],[62,65,69,74],[75,74,70,67],[70,72,74,79],[76,73,69,61]]
for i,ch in enumerate('dded'+'dbga'+'dega'+'bg ea'.replace(' ','')+'dbga'+'dega'+'eadd'):
 r,q,h,u=H[ch]
 v=[47,52,61,68,71,73,81,86,86,90,94,98,45,52,69,90,99,97,103,103,102,108,112,115,109,113,120,112][i]
 dur=1.35 if i in (15,25) else 3.93
 if i==26:dur=.68
 a(0,0,dur,r,v+6)
 for n in [h,u]:a(3,0,dur,n+12,v-14)
 if i in (26,27):
  for t,d in ([(0,.68),(1.5,.65),(3,.45)] if i==26 else [(0,3.8)]):
   for k,n in [(1,h),(4,74),(4,77),(5,62),(6,45),(7,69),(8,38),(9,35)]:a(k,t,d,n,v)
  a(10,0,1,49,94)
  continue
 if i not in (12,13):
  for j,n in enumerate([h,q,q,h,q,u,h,q]):
   if j*.5>=dur:break
   a(1,j*.5,.34,n,v+[10,-9,-5,7,-8,-4,9,-7][j])
   if i>=6:
    a(2,j*.5,.22,n+12,v-7)
    if i>=16 and j%3!=0:a(2,j*.5+.25,.19,q+12,v-22)
 if i in (0,2,4,8,11,15,16,19,20,22,23,24,25):a(9,0,.8,35,v+10)
 if i in (8,16,20,24):a(10,0,1,49,v-12)
 if i not in (12,13):
  for t in ([0,1.5,3] if i>=4 else [0]):
   if t<dur:a(8,t,.46,38 if t==0 else 45,v+5 if t==0 else v-9)
  if i in (7,11,19,23):
   for j in range(1,8):a(8,3+j/8,.11,45,53+j*8)
 if i>=4:
  m=M[(i-4)%8 if i<12 else (i-16)%8]
  if 12<=i<=15:m=[[70,69,65,62],[67,65,62,58],[63,67,70,75],[73]][i-12]
  if i>=24:m=[[75,74,70,67],[73]][i-24]
  for n,(t,d) in zip(m,[(0,1.3),(1.5,.45),(2,.92),(3,.88)]):
   if 12<=i<=15:a(11,t,d,n+12,v+7)
   else:a(5,t,d,n,v+6)
   if i>=8:a(4,t,d,n+12,v)
   if i>=16 and (i%2==0 or i>=22):a(7,t,d,n,v-7)
 if i>=8 and i not in (12,13):
  for t in ([0,1.5,3] if i>=16 else [0]):
   if t<dur:a(6,t,.82,r+12,v-5)
engine.validate(p)
json.dump(p,open('Black-Tide.json','w'),indent=2)
engine.soundtrack(p,'raw.wav')
