from dreamer import engine
import json
p=json.load(open('../../examples/orchestra.json'))
p.update(seconds=43,bpm=96,palette='ice',scenes=['aurora','orbit','aurora'])
tracks=[]
p['score']['tracks']=tracks
for name,level,pan in [('harp',80,-32),('cello',66,22),('slow_strings',67,8),('oboe',65,-12),('flute',70,17),('strings',82,-30),('french_horn',71,32),('double_bass',63,10),('timpani',75,-8),('viola',53,-18)]:
 tracks.append(dict(instrument=name,level=level,pan=pan,notes=[]))
def add(k,t,d,n,v):
 tracks[k]['notes'].append([i*4+t,d,n,v])
C={'d':[50,57,62,65],'b':[46,53,58,62],'f':[41,48,57,60],'c':[48,55,60,64],'g':[43,50,58,62],'a':[45,52,57,61],'D':[50,57,62,66]}
mel=[[69,74,76,77],[76,74,72,70],[69,72,77,81],[79,76,74,72],[70,74,77,79],[77,76,74,69],[70,74,79,82],[81,76,73,69],[74,77,81,86],[84,82,81,77],[79,82,86,89],[88,84,79,76],[77,81,86,84],[82,79,77,74],[76,79,76,73],[74]]
for i,ch in enumerate('dbfcgbgadbgcdgaD'):
 r,q,h,u=C[ch]
 v=[47,50,53,49,58,62,68,73,82,79,86,90,84,76,68,59][i]
 end=i==15
 add(1,0,3.85,r,v+5)
 for n in (q,h,u):add(2,0,3.93,n,v-8)
 for j,n in enumerate([r,q,h,u,q+12,u,h,q] if not end else [r,q,h,u,q+12,h+12,u+12,q+24]):
  add(0,j*(.25 if end else .5),.88,n,v+[14,1,6,0,11,0,5,-3][j])
 for j,(t,d) in enumerate([(0,3.92)] if end else ([(0,1.42),(1.5,.45),(2,.92),(3,.83)] if i%2 else [(0,.94),(1,.46),(1.5,.46),(2,1.86)])):
  n=mel[i][j]
  add(3 if i<4 or end else 4 if i<8 else 5,t,d,n,v+11-j*2)
  if 8<=i<15:add(4,t,d,n,v-10)
 if i>=4:
  add(7,0,3.8,r-12,v)
  add(6,0,3.8 if end else 1.88,h,v)
  if not end:add(6,2,1.88,u,v+3)
 if 4<=i<15:
  for j,n in enumerate([q,h,u,h,q,h,u,h]):add(9,j*.5,.34,n,v-4+j%3*4)
 if i in (7,8,10,11,12,14,15):add(8,0,1.8,38 if i in (8,12,15) else 45 if i in (7,14) else r-12,v+6)
 if i in (7,14):
  for j in range(8):add(8,2+j*.25,.21,45,36+j*7)
 if end:add(5,0,3.9,81,53)
engine.validate(p)
json.dump(p,open('First-Light.json','w'),indent=2)
engine.soundtrack(p,'raw.wav')
