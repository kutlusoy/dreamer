#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <initializer_list>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif
using namespace std;
#ifdef CINEMA
constexpr int W=1152,H=480,N=W*H;
#else
constexpr int W=800,H=450,N=W*H;
#endif
using C=int;
struct V{
 float x,y,z;
 V operator+(V a)const{return{x+a.x,y+a.y,z+a.z};}
 V operator-(V a)const{return{x-a.x,y-a.y,z-a.z};}
 V operator*(float f)const{return{x*f,y*f,z*f};}
 float dot(V a)const{return x*a.x+y*a.y+z*a.z;}
 V unit()const{return *this*(1/sqrtf(dot(*this)+1e-14f));}
};
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
V Y{0,1,0};
float sat(float f){return clamp(f,0.f,1.f);}
float ease(float x){x=sat(x);return x*x*(3-2*x);}
float rand1(unsigned i){i*=2654435761u;i^=i>>15;i*=2246822519u;return (i>>8)/16777216.f;}
C blend(C a,C b,float u){
 unsigned f=int(sat(u)*256);
 return ((((a&0xff00ff)*(256-f)+(b&0xff00ff)*f)&0xff00ff00)|(((a&65280)*(256-f)+(b&65280)*f)&0xff0000))>>8;
}
C shade(C c,float s){return blend(c,0x141638,s);}
C pix[N],blurred[N];float depth[N],back[N];unsigned char rgb[3*N];
V cam,R,U,F;float lens;V project(V p){
 V a=p-cam;float z=a.dot(F);float f=lens/max(.055f,z);
 return {W*.5f+a.dot(R)*f,H*.5f-a.dot(U)*f,z<.05f?-1.f:1/z};
}
void tri(V a,V b,V c,C col){
 if(min({a.z,b.z,c.z})<0)return;
 if(a.y>b.y)swap(a,b);if(b.y>c.y)swap(b,c);if(a.y>b.y)swap(a,b);
 int y0=max(0,(int)ceilf(a.y)),y1=min(H,(int)ceilf(c.y));if(y0>=y1)return;
 float dx=(c.x-a.x)/(c.y-a.y),dz=(c.z-a.z)/(c.y-a.y);
 for(int y=y0;y<y1;y++){
  V p=y<b.y?a:b,q=y<b.y?b:c;
  float t=(y-p.y)/(q.y-p.y);
  float l=a.x+(y-a.y)*dx,r=p.x+t*(q.x-p.x),zl=a.z+(y-a.y)*dz,zr=p.z+t*(q.z-p.z);
  if(l>r){swap(l,r);swap(zl,zr);}
  int i=max(0,(int)ceilf(l)),end=min(W,(int)ceilf(r));if(i>=end)continue;
  float step=(zr-zl)/(r-l),z=zl+step*(i-l);
  for(int j=y*W+i;j<y*W+end;j++,z+=step)if(z>depth[j]){depth[j]=z;pix[j]=col;}
 }
}
#include "scene.h"
#ifdef CINEMA
#include "cinema.h"
#endif
void fighter(int k){
 auto [base,f,h,hip,chest,hand,edge,lunge]=pose[k];
 C fabric=k?0x392239:0xa27b58,plate=k?0x515065:0xd9d3be,black=0x232138;
 auto layer=[&](V p,float a,float b,float c,C color){oval(p,Y,h,a,b,c,color);};
 for(int s:{-1,1}){
  int foot=2*k+(s+1)/2;
  float step=1+t/.30f+.25f*foot;
  int i=int(step);
  float phase=ease((step-i-.21f)/.58f);
  V ankle=mix(footPos[foot][i],footPos[foot][i+1],phase)+Y*(.082f*sinf(phase*3.14159f));
  V offset=ankle-base;
  if(offset.dot(offset)>.53f)ankle=base+offset.unit()*.72f;
  feet[2*k+(s+1)/2]=ankle;
  V a=hip+h*(s*.109),line=ankle-a;
  V bend=(f-line.unit()*line.unit().dot(f)+h*(s*.17)).unit();
  V knee=mix(a,ankle,.5)+bend*sqrtf(max(.004f,.234f-line.dot(line)*.25f));
  limb(a,knee,.136,black);limb(knee,ankle,.092,0x292941);
  layer(knee+f*.045,.107,.099,.085,plate);
  limb(mix(knee,ankle,.18)+f*.035,ankle,.075,plate);
  oval(ankle+f*.06,f,h,.178,.085,.094,black);
  oval(ankle+f*.071-Y*.055,f,h,.178,.086,.041,0x151828);
 }
 layer(hip,.215,.222,.187,black);
 layer(mix(hip,chest,.49),.349,.229,.173,fabric);
 layer(chest-Y*.079,.197,.274,.197,plate);
 layer(hip+Y*.099,.066,.235,.198,0x302339);
 layer(hip+Y*.105+f*.173,.055,.092,.047,0xce934b);
 // Pleated coat with a wind-driven hem.
 for(int i=-10;i<10;i++){
  auto cloth=[&](int m,float v){
   float a=m*.198;
   return mix(chest,hip,v*.8)-Y*(v*v*(k?.77:.58))+h*(sinf(a)*(.25+.16*v)+.19*v*v*sinf(t*5+v*3))
    -f*(.21*cosf(a)+v*v*(.36+.24*lunge+.077*sinf(a*4+t*6)));
  };
  for(int m=0;m<5;m++){
   float b=m*.2;
   quad(cloth(i,b),cloth(i+1,b),cloth(i+1,b+.2),cloth(i,b+.2),i==-10||i==9?(k?0x9a193a:0xc49150):shade(fabric,.15+.46*abs(sinf(i*2.7))));
  }
 }
#ifdef CINEMA
 for(int side:{-1,1}){
  V a=chest+h*(side*.176);
  limb(a+f*.092,a-Y*.24+f*.14-h*(side*.066),.024,k?0xa02634:0xb7894e);
  for(int j=0;j<4;j++)layer(a+f*.121-Y*(.032*j)+h*(side*.062),.022,.071,.044,plate);
 }
#endif
 V head=chest+Y*.254+f*.056;
 layer(chest+Y*.095,.122,.16,.15,black);
 layer(head,.193,.151,.156,plate);
 layer(head+f*.078-Y*.023,.146,.148,.113,black);
 for(int s:{-1,1}){
  V e=head+f*.194+Y*.008;
  beam(e,e+h*(s*.107)-f*.049+Y*.027,.014,k?0xff3443:0x79faff);
  layer(head+h*(s*.139),.092,.031,.081,fabric);
  limb(head+f*.102+h*(s*.107),head-Y*.141+f*.118+h*(s*.044),.037,plate);
 }
#ifdef CINEMA
 for(int s:{-1,1}){
  V e=head+f*.195+Y*.006;
  beam(e,e+h*(s*.113)-f*.049+Y*.024,.009,k?0xff4924:0x68faff);
  for(int j=0;j<4;j++)beam(head+f*.188-Y*(.041+j*.013),head+f*.16-Y*(.041+j*.013)+h*(s*.054),.004,0x806344);
  layer(head+h*(s*.158),.065,.017,.068,black);
  layer(head+h*(s*.171),.033,.011,.036,k?0xd82a39:0xe9a456);
 }
#endif
 if(!k)for(int j=-3;j<=3;j++)limb(head+Y*.094-f*.09,head-f*.39+Y*(.021*j+.06*sinf(t*7+j)),.031,0x362439);
 else layer(head+Y*.082-f*.035,.156,.174,.168,fabric);
 for(int s:{-1,1}){
  V a=chest+h*(s*.222)-Y*.04;
  V wrist=hand+edge*(s*.079);
  V d=wrist-a,bias=h*(s*.8)-Y*.96;
  V elbow=mix(a,wrist,.51)+(bias-d.unit()*d.unit().dot(bias)).unit()*sqrtf(max(.002f,.123f-d.dot(d)*.25f));
  limb(a,elbow,.093,fabric);layer(a,.119,.113,.121,plate);
  limb(elbow,wrist,.077,black);limb(mix(elbow,wrist,.18),mix(elbow,wrist,.82),.081,plate);
  layer(wrist,.084,.071,.074,black);
 }
 limb(hand-edge*.22,hand+edge*.2,.041,0xc0ad8e);
 limb(hand+edge*.125,hand+edge*.184,.054,plate);
}
float closest(V a,V d,V p,V e){
 float m=d.dot(e),u=clamp((d.dot(a-p)*m-e.dot(a-p))/(e.dot(e)-m*m+1e-6f),0.f,1.f);
 V v=a-p+e*u;return max(0.f,v.dot(v)-sq(v.dot(d)));
}
void floorRays(){
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  int i=y*W+x;
  V d=F*lens+R*(x-W*.5)+U*(H*.5-y);
  if(d.y>=0)continue;
  float r=-cam.y/d.y;
  if(depth[i]*r*lens>=1)continue;
  V p=cam+d*r;
  if(p.dot(p)>820)continue;
  depth[i]=1/(r*lens);
  d.y=-d.y;d=d.unit();
  float radius=sqrtf(p.dot(p)),a=abs(remainderf(p.x,2)),b=abs(remainderf(p.z,2));
  C c=(a<.013||b<.013)?0x090d1c:0x202c44;
  if(abs(radius-4.6)<.038||abs(radius-4.85)<.018)c=0xc99a50;
  if(abs(radius-6)<.035)c=0x86cfff;
  if(abs(a-.08)<.01&&b<.35)c=0x526178;
  // Trace the reflected ray against luminous tubes and overhead light lanes.
  V ceiling=p+d*(11/d.y);
  if(abs(ceiling.z)<15&&abs(ceiling.x)<19)c=add(c,0x7dc7ff,.27/(1+sq(8*remainderf(ceiling.x,4.4))));
  for(int k=0;k<2;k++){
 #ifdef CINEMA
   if(ignition[k]<.01)continue;
#endif
   float m=closest(blade[k],d,p,tip[k]-blade[k]);
   c=add(c,glow[k],.53/(1+95*m)+.24/(1+1.6*(p-blade[k]).dot(p-blade[k])));
   for(int j=0;j<2;j++){
    V delta=p-feet[k*2+j];
    c=shade(c,.77/(1+11*delta.dot(delta)));
   }
  }
  for(auto a:pose){
   V v=p-a.base;
   c=blend(c,0x020415,.58f/(1+v.dot(v)*2.8f));
  }
  pix[i]=c;
 }
}
void streak(V a,V b,C color,float w,float strength){
 a=project(a);b=project(b);if(min(a.z,b.z)<0)return;
 int steps=max(1,int(max(abs(b.x-a.x),abs(b.y-a.y))));
 for(int j=0;j<=steps;j++){
  V p=mix(a,b,float(j)/steps);int radius=w*5+1;
  for(int y=max(0,int(p.y)-radius);y<min(H,int(p.y)+radius+1);y++)
  for(int x=max(0,int(p.x)-radius);x<min(W,int(p.x)+radius+1);x++){
   int i=y*W+x;if(p.z<depth[i]-.012)continue;
   float l=(sq(x-p.x)+sq(y-p.y))/(w*w);
   if(l<back[i])back[i]=l;
  }
 }
}
void swords(){
 for(int k=0;k<2;k++){
#ifdef CINEMA
  if(ignition[k]<.01)continue;
#endif
  fill(back,back+N,100);
  streak(blade[k],tip[k],glow[k],max(3.2f,project(blade[k]).z*lens*.028f),1);
  for(int i=0;i<N;i++)if(back[i]<28){
   float a=back[i];pix[i]=add(pix[i],glow[k],2.42/(1+.53*a));
   pix[i]=blend(pix[i],0xffffff,sat(1.46-3.9*a));
  }
 }
 V p=project(strike);
 if(flash>.001)for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  float r=sq(x-p.x)+sq(y-p.y);
  pix[y*W+x]=add(pix[y*W+x],0xffda92,flash*(4/(1+r*.0015)+1/(1+sq((y-p.y)*.28)+r*.00004)));
 }
 if(dt>=0&&dt<.42)for(int j=0;j<49;j++){
  V velocity=V{rand1(j+55)-.5f,rand1(j+11)-.35f,rand1(j+39)-.5f}*6;
  V a=strike+velocity*dt-Y*(5*dt*dt),b=project(a),e=project(a-velocity*.022);
  for(int n=0;n<28;n++){
   V q=mix(b,e,n/28.f);int x=q.x,y=q.y;
   if(x>0&&x<W-1&&y>0&&y<H-1)pix[y*W+x]=add(pix[y*W+x],0xffb64c,(1-dt/.42)*(1-n/29.f));
  }
 }
}
void render(float now){
#ifdef CINEMA
 clockTime=now;t=story(now);choreograph();
 for(int k=0;k<2;k++){
  ignition[k]=ease((now-3.54f-.9f*k)/.27f);
  tip[k]=mix(blade[k],tip[k],max(.001f,ignition[k]));
 }
#else
 t=now;choreograph();
#endif
 V f=pose[0].dir,h=pose[0].side,center=pose[0].base+f*((pose[1].base-pose[0].base).dot(f)*.5);
#ifdef CINEMA
 camera(f,h,center);
#else
 float a=0,b=4.2,y=1.15,target=1.09;
 lens=528;
 if(t<3){b=7.6-3.6*ease(t/3);y=5.1-4.15*ease(t/3);a=-2+t*.63;}
 else if(t<5.2){a=-2.64;b=1.21;y=1.62;target=1.34;}
 else if(t<7.8){a=2.57;b=1.36;y=1.46;target=1.25;}
 else if(t<10){b=2.97+.39*(t-8);y=.49;target=1.25;}
 else if(t<13){y=4.87;b=1.67;a=1.24*sin(t*2);target=.72;}
 else if(t<15.65){a=-2.48;b=1.24;y=1.25;target=1.26;}
 else if(t<17.2){a=2.61;b=1.27;y=1.68;target=1.4;}
 else if(t<20.6){a=1.7*cos(t*1.54);b=3.5;y=.74+.25*sin(t*2);}
 else {b=4.13-2.06*ease((t-21)/2);target=1.08+.31*ease((t-21)/2);y=1.31;}
 cam=center+f*a+h*b+Y*y;F=(center+Y*target-cam).unit();R=cross(F,Y).unit();U=cross(R,F);
#endif
 fill(depth,depth+N,0);
 for(int j=0;j<H;j++)fill(pix+j*W,pix+(j+1)*W,blend(0x020918,0x345984,j/320.f));
 for(int j=1;j<800;j++){
  V p=project({rand1(j)*76-38,rand1(j+800)*29,-57});
  if(p.z>0&&p.x>=0&&p.x<W&&p.y>=0&&p.y<H)pix[int(p.y)*W+int(p.x)]=0xe2edff;
 }
 actors=false;hall();jets();actors=true;fighter(0);fighter(1);floorRays();swords();
}
void frame(int n){
 render(n/24.f);
 bool fast=abs(dt)<.29&&n!=72&&n!=240;
 if(fast){copy(pix,pix+N,blurred);render(n/24.f+.014f);}
#ifdef CINEMA
 develop(n,fast);
#else
 float fade=ease(n/14.f)*ease((575-n)/19.f);
 for(int i=0;i<N;i++){
  C c=fast?blend(blurred[i],pix[i],.44):pix[i];
  rgb[3*i]=(c>>16)*fade;rgb[3*i+1]=((c>>8)&255)*fade;rgb[3*i+2]=(c&255)*fade;
 }
#endif
 fwrite(rgb,1,sizeof rgb,stdout);
}
int main(int argc,char**argv){
#ifdef _WIN32
 _setmode(1,_O_BINARY);
#endif
 planSteps();
 if(argc>1)for(int j=1;j<argc;j++)frame(atoi(argv[j]));
#ifdef CINEMA
 else for(int j=0;j<720;j++)frame(j);
#else
 else for(int j=0;j<576;j++)frame(j);
#endif
 return 0;
}
