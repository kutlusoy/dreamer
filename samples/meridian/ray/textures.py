import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import map_coordinates
W,H=3072,1536
y,x=np.mgrid[:H,:W].astype('f')
sat=lambda a:np.clip(a,0,1)
def color(a,c):return a[:,:,None]*np.array(c,'f')
def noise(x,y,n=8):
 a=0
 for i in range(n):
  a=a+map_coordinates(rng.standard_normal((512,512)).astype('f'),[y,x],order=1,mode='wrap')*.62**i
  x,y=x*1.73-y*1.13,y*1.73+x*1.13
 return a
rng=np.random.default_rng(744)
u=x/124
v=y/124
f=noise(u,v,9)
g=noise(3*u+f*.42,3*v+f*.4,8)
h=noise(8*u+.64*g,8*v+.72*g,6)
land=sat(7*f+1.6*h)
sea=color(sat(1+f*2),[0,98,97])+[3,33,81]
soil=color(sat(.45+g*.23),[107,72,48])+[26,62,47]
cloud=sat(.74*noise(u*2+g*.3,v*3+h*.21)+h*.27-.12)
surface=sea*(1-land[:,:,None])+soil*land[:,:,None]
surface=surface*(1-cloud[:,:,None]*.87)+color(cloud,[218,235,255])
Image.fromarray(np.uint8(np.clip(surface,0,255))).save('ocean.ppm')
band=sat(1-abs(y-766+118*np.sin(x*.006)+f*65)/350)**2
sky=color(band*sat(.28+g*.47)**2,[41,127,201])+color(band*sat(.24-g*.39)**2,[178,50,123])+[2,4,12]
for i in range(26000):
 a,b=rng.integers(6,W-6),rng.integers(6,H-6)
 j=rng.random()**5
 m=np.arange(-4,5)
 sky[b-4:b+5,a-4:a+5]+=color(j*np.exp(-(m[:,None]**2+m**2)/(.45+j**18*2)),[212,231,255])
Image.fromarray(np.uint8(np.clip(sky,0,255))).save('space.ppm')
