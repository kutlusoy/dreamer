import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import map_coordinates
W,H=1600,900
y,x=np.mgrid[:H,:W].astype('f')
sat=lambda a:np.clip(a,0,1)
def color(a,c):return a[:,:,None]*np.array(c,'f')
def noise(x,y,n=8):
 a=0
 for i in range(n):
  a=a+map_coordinates(rng.standard_normal((512,512)).astype('f'),[y,x],order=1,mode='wrap')*.62**i
  x,y=x*1.73-y*1.13,y*1.73+x*1.13
 return a
def planet(cx,cy,R,gas=False,ring=False):
 global im
 X=(x-cx)/R;Y=(y-cy)/R
 r=np.hypot(X,Y);z=np.sqrt(sat(1-r*r))
 U=X*.93-Y*.37;V=X*.37+Y*.93
 l=sat(-.83*X-.51*Y+.19*z)
 tint=[255,106,42] if gas else [35,158,255]
 im+=color(np.exp(-abs(r-1)*25)*(.14+l),tint)
 if ring:
  d=np.hypot(U,V*4.6)
  a=np.interp(d,[0,1.21,1.24,1.46,1.49,1.66,1.68,1.75,1.78,2.1,2.15,3],[0,0,.32,.6,.22,.85,0,0,.58,.35,0,0])
  a*=sat(.84+.16*noise(d*85,d*10,5))*(1-.83*((U>0)&(abs(V)<.19)))
  rings=color(a,[254,207,166])
  im=im*(1-a[:,:,None])+rings
 A=np.arctan2(U,z+.001);B=np.arcsin(np.clip(V,-1,1))
 f=noise(A*4,B*4)
 g=noise(A*12+f,B*12+f)
 if gas:
  bands=noise(A*.65,B*26+f*.23,7)
  p=color(sat(.56+.29*bands+.06*g),[203,151,110])+color(sat(.65-.38*bands),[98,31,42])+[38,18,24]
 else:
  p=color(sat(f*4+.55),[45,115,85])+color(sat(1-abs(f)*7),[21,120,125])+[4,33,86]
  clouds=sat((noise(A*9+.8*g,B*10+f)+.05)*.83)
  p=p*(1-clouds[:,:,None]*.83)+color(clouds,[245,244,246])
  p+=color((sat(1-((X+.47)**2+(Y+.31)**2)))**38,[85,117,129])
 p=p*color(l**.64,[1,1,1])+[4,5,16]+color((1-z)**3*(.16+l*1.8),tint)
 im=np.where((r<1)[:,:,None],p,im)
 if ring:im=np.where(((r<1)&(V>0))[:,:,None],im*(1-a[:,:,None])+rings,im)
for k in range(4):
 rng=np.random.default_rng(433+k)
 f=noise(x/320,y/320)
 g=noise(x/185+f*.46,y/185+f*.62,9)
 dust=sat(1-abs(y-530+(x-810)*(.38 if k%2 else -.32)+f*96)/400)**2
 a,b=[([24,65,161],[215,47,131]),([120,35,147],[251,77,32]),([16,92,206],[115,23,212]),([0,154,182],[184,52,153])][k]
 im=color(dust*sat(.55+g*.42)**2,a)+color(dust*sat(.41-g*.44)**2,b)+[2,4,13]
 im+=color(sat(dust*g-.7)**2,[110,90,100])
 for i in range(6800):
  u,v=rng.integers(10,W-10),rng.integers(10,H-10)
  c=rng.random()**6*220+15
  im[v,u]+=c*np.array([rng.uniform(.68,1.2),.9,1.13])
  if c>209:
   m=np.arange(-8,9)
   im[v-8:v+9,u-8:u+9]+=color(1/(1+m[:,None]**2+m**2),[68,99,160])
 if k==0:planet(1230,895,693)
 if k==1:planet(1110,424,307,True,True)
 if k==3:planet(1260,306,105,True);planet(280,1070,747)
 if k!=2:
  u,v=[(600,265),(355,485),(0,0),(831,536)][k]
  d=np.hypot(x-u,y-v)
  im+=color(1/(.045+(d/37)**1.55)+np.exp(-abs(y-v)/2-abs(x-u)/263),[248,156,87])
 Image.fromarray(np.uint8(np.clip(im,0,255))).save(f'{k}.ppm')
title=Image.new('L',(1280,720));draw=ImageDraw.Draw(title)
for word,sz,gap,Y in [('M E R I D I A N',71,11,220),('A   D R E A M E R   O D Y S S E Y',17,4,301)]:
 font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',sz)
 X=(1280-sum(font.getlength(c)+gap for c in word)+gap)/2
 for c in word:
  draw.text((X,Y),c,255,font=font,anchor='lm')
  X+=font.getlength(c)+gap
title.save('title.pgm')
