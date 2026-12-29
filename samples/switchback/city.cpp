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
constexpr int W=768,H=432,N=W*H;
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
float secondsNow,S,roll;V cam,R,U,F;
C pix[N],blurred[N];float depth[N],back[N];unsigned char rgb[3*N];
bool hero=false;
V project(V p){
 V a=p-cam;float z=a.dot(F);float f=485/max(.055f,z);
 return {W*.5f+a.dot(R)*f,H*.5f-a.dot(U)*f,z<.05f?-1.f:1/z};
}
#include "night.h"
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
  if(casting){
   for(int j=y*W+i;j<y*W+end;j++,z+=step)
    if(z>depth[j])mask[j]=1;
   continue;
  }
  for(int j=y*W+i;j<y*W+end;j++,z+=step)if(z>depth[j]){depth[j]=z;pix[j]=col;}
 }
}
void quad(V a,V b,V c,V d,C color){
 if(casting){
  a=castPoint(a);b=castPoint(b);c=castPoint(c);d=castPoint(d);
  tri(a,b,c,0);tri(a,c,d,0);return;
 }
 if(!hero){
  if(mirrorPass){
   if(max({a.y,b.y,c.y,d.y})<.19)return;
   a.y=-a.y;b.y=-b.y;c.y=-c.y;d.y=-d.y;
  }
  color=blend(color>0xffffff?color&0xffffff:neon(color),0x483470,.92f*sat(((a-cam).dot(F)-14)/79));
 }else{
  V normal=cross(b-a,d-a).unit();
  if(normal.dot(cam-a)<0)normal=normal*(-1);
  float side=normal.dot(R);
  color=blend(color,0x141034,.22);
  color=addLight(color,side>0?0xff1677:0x00ceff,.46f*side*side+.05);
 }
 a=project(a);b=project(b);c=project(c);d=project(d);
 tri(a,b,c,color);tri(a,c,d,color);
}
V path[14000];float angles[14000];
void route(){
 for(int i=1;i<14000;i++){
  float s=i*.1f-30,a=0;
  int dir[]={1,-1,-1,1,1,-1,1,-1,-1,1};
  for(int j=0;j<14;j++)a+=dir[j%10]*1.48f*ease((s-45-j*83)/33);
  angles[i]=a;path[i]=path[i-1]+V{sinf(a),0,cosf(a)}*.1f;
 }
}
struct Frame{
 V o,x,z;
 V operator()(float a,float b,float c=0)const{return o+x*a+Y*b+z*c;}
};
Frame road(float s){
 float q=10*(s+30);int i=int(q);float a=angles[i];
 return {path[i]+(path[i+1]-path[i])*(q-i),{cosf(a),0,-sinf(a)},{sinf(a),0,cosf(a)}};
}
void box(Frame f,float x,float y,float z,float w,float h,float d,C c){
 V a=f(x-w/2,y,z-d/2),b=a+f.x*w,l=f.z*d,t=Y*h;
 quad(a,b,b+t,a+t,shade(c,.19));quad(a+t,b+t,b+t+l,a+t+l,blend(c,0xfff3cd,.2));
 quad(a,a+l,a+l+t,a+t,x<0?c:shade(c,.32));quad(b,b+l,b+l+t,b+t,x<0?c:shade(c,.32));
 quad(a+l,b+l,b+t+l,a+t+l,c);
}
void tube(V a,V b,float r,float s,C c,int n=6,float flat=1){
 V axis=(b-a).unit(),u=cross(axis,fabsf(axis.z)<.94f?V{0,0,1}:Y).unit(),v=cross(axis,u);
 V last=u;
 for(int k=1;k<=n;k++){
  float t=k*6.283185f/n;V m=u*cosf(t)+v*(sinf(t)*flat);
  float light=(m+last).dot({-.39f,.27f,-.21f});
  C col=light<-.14?shade(c,.36):light>.58?blend(c,0xffeed6,.22):c;
  quad(a+last*r,b+last*s,b+m*s,a+m*r,col);last=m;
 }
}
void ball(V p,float w,float h,C c,int n=6){
 tube(p-Y*h,p-Y*(h*.52f),.001,w*.88,c,n);
 tube(p-Y*(h*.52f),p+Y*(h*.48f),w*.88,w,c,n);
 tube(p+Y*(h*.48f),p+Y*h,w,.001,c,n);
}
void floorStrip(float s,float d,float x,float w,float h,C c){
 Frame a=road(s),b=road(s+d);
 quad(a(x-w/2,h),a(x+w/2,h),b(x+w/2,h),b(x-w/2,h),c);
}
const C coral=0xf65245,cream=0xfff3d9,navy=0x202447,mint=0x28dfcf;
C palette[]={0xf46d58,0x318e99,0xf2bc48,0xb25567,0x415587,0x62baa3};
void person(Frame f,float x,float z,int k){
 float gait=.29f*sinf(secondsNow*5+k),h=.14f;
 auto P=[&](float a,float b,float c){return f(x+a,b+h,z+c);};
 for(int s:{-1,1}){
 V knee=P(s*.105,.46,s*gait*.5+.074);
 tube(P(s*.09,.86,0),knee,.099,.075,navy,7);
 tube(knee,P(s*.12,.07,s*gait),.078,.048,navy,7);
 ball(P(s*.12,.064,s*gait),.079,.066,k%2?navy:cream,6);
 V elbow=P(s*.2,1.02,-s*gait*.34);
 tube(P(s*.164,1.3,0),elbow,.072,.054,palette[k%6],7);
 tube(elbow,P(s*.226,.8,-s*gait*.72),.054,.037,0xe6a681,7);
 ball(P(s*.226,.8,-s*gait*.72),.045,.056,0xe6a681);
 }
 tube(P(0,.78,0),P(0,1.32,0),.166,.2,palette[k%6],9);
 tube(P(0,1.32,0),P(0,1.4,0),.2,.09,palette[k%6],9);
 ball(P(0,1.535,0),.131,.18,0xf2bb98,8);
 ball(P(0,1.63,.022),.15,.128,k%3?navy:0x9b5039,9);
 if(k%2)ball(P(0,1.5,.081),.139,.218,navy,7);
 for(int s:{-1,1})ball(P(.047*s,1.534,-.114),.017,.02,navy,5);
 if(k%3==0)box(f,x+.23,.62,z-gait*.72,.19,.29,.26,0xfaac47);
 if(k%4==0){tube(P(.27,1,0),P(.27,1.98,0),.016,.016,navy,3);tube(P(.27,1.92,0),P(.27,2.2,0),.65,.02,coral,8);}
}
void street(){
 int first=int(S)-9;
 for(int j=first;j<first+96;j++){
  float s=j;
  floorStrip(s,1,0,8.08,0,(j/96)%3==1?0x885f61:0x536079);
  if(j%4==0)floorStrip(s,1,0,.088,.009,0xffcd6b);
  for(int sign:{-1,1}){
   float k=sign;
   floorStrip(s,1,k*3.59,.092,.012,cream);
   floorStrip(s,1,k*5.87,3.8,.12,0xcac0b9);
   floorStrip(s,1,k*4.08,.22,.127,cream);
   Frame f=road(s+.5);
   box(f,k*4.08,0,0,.2,.12,1.14,0xb8a9a0);
   if(j%72==0)for(int m=0;m<6;m++)floorStrip(s,2.8,k*(.35+.63*m),.32,.014,cream);
   if(j%8==0 && j>=0){
    int id=j/8+100+sign*37;
    float h=6+int(rand1(id)*6)*2.8;
    C c=blend(0xffedcd,palette[id%6],.15+.42*rand1(id*3));
    f=road(s+4);
    if((j/96)%4!=2||k>0){
     box(f,k*10.4,0,0,5.6,h,10,c);
     for(int row=0;row<min(5,int((h-2)/2.5));row++){
      float y=1+2.55*row;
      box(f,k*7.51,y,0,.22,1.5,7.8,0x405579);
      for(int m=-3;m<=3;m+=2){
       box(f,k*7.35,y+.14,m,.15,1.25,1.59,rand1(id+m+row)>.74?0xffdb9f:0x78acbf);
      }
      box(f,k*7.38,y-.13,0,.57,.17,8,0x56619c);
     }
     C light=0x1000000|(k<0?(id%3?0x21eaff:0x9164ff):(id%3?0xff2375:0xff863c));
     quad(f(k*5.7,2.44,-4),f(k*5.7,2.44,4),f(k*5.7,2.59,4),f(k*5.7,2.59,-4),light);
     quad(f(k*5.68,3.8,-2.23),f(k*6.02,3.8,-2.23),f(k*6.02,6.32,-2.23),f(k*5.68,6.32,-2.23),light);
     quad(f(k*7.02,6,-4),f(k*7.02,6,4),f(k*7.02,6.19,4),f(k*7.02,6.19,-4),light);
     box(f,k*5.77,2.52,0,.12,.128,7.99,light);
     box(f,k*6.92,3.55,0,.18,.079,7.99,light);
     box(f,k*6.19,3.83,-2.16,.11,2.51,.1,light);
     box(f,k*6.92,6.11,0,.08,.19,7.92,light);
     box(f,k*7.18,2.82,0,.81,.82,7.96,palette[id%6]);
     for(int m=-5;m<=5;m++)box(f,k*6.49,2.59,m*.68,1.42,.24,.68,m%2?cream:palette[id%6]);
     box(f,k*6.45,3.85,-2,1.4,2.41,.2,palette[(id+3)%6]);
     for(int m=0;m<4;m++)box(f,k*6.45,4.14+.52*m,-2.12,.8-.13*(m%2),.2,.03,cream);
    }
    if(j%24==0){
     box(f,k*4.45,.12,0,.088,5,.088,navy);
     box(f,k*3.93,5,0,1.21,.12,.19,navy);
     box(f,k*3.5,4.88,0,.48,.12,.25,cream);
    }else{
     tube(f(k*4.53,0),f(k*4.53,3.25),.15,.095,0x704b47);
     for(int m=-1;m<=1;m++)ball(f(k*4.54+.34*m,3.72-.65*abs(m),m*.76),1.21,1.52,(j/144)%2?(m?0xcf6582:0xffb3bc):(m?0x438975:0x8abc65));
     floorStrip(s+2,3,k*3.03,1.76,.006,0x444e68);
    }
    if(id%3==0){
     box(f,k*5.23,.14,1.7,.67,.95,1.78,0xc67c4e);
     for(int m=0;m<5;m++)ball(f(k*5.23,1.17,1.1+.28*m),.16,.145,m%2?coral:0xfca531,4);
    }
    if(id%5==1){
     tube(f(k*5.7,.1),f(k*5.7,2.4),.034,.032,navy);
     tube(f(k*5.7,2),f(k*5.7,2.5),1.25,.04,0xff9831,12);
     box(f,k*5.7,.77,0,.83,.09,1.14,cream);
     box(f,k*5.7,0,0,.13,.8,.13,navy);
    }
    if(s<S+42)for(int n=0;n<2;n++)person(f,k*(5.17+.77*n),n*2-1+1.6*sinf(.6*secondsNow+id+n),id+n);
   }
  }
 }
}
float jump(float s){
 float height=0;
 for(int i=0;i<36;i++)if(i%3==1||i%7==5){
  float t=(s-(18+22*i)*(9.6f/6.8f))/4.91f;
  height=max(height,1.08f*(1-t*t));
 }
 return height;
}
float lane(float s){
 float x=.31f*sinf(.14*s);
 for(int i=0;i<36;i++)if(i%3!=1&&i%7!=5){
  float d=abs(s-(18+22*i)*(9.6f/6.8f));x+=(i%4<2?2.16f:-2.16f)*ease((15-d)/10);
 }
 return x;
}
void obstacles(){
 if(S>1088){
  Frame g=road(1144);
  for(int k:{-1,1})box(g,3.54*k,0,0,.4,4.35,.55,coral);
  box(g,0,3.62,0,7.44,.78,.62,navy);
  for(int i=0;i<20;i++)for(int j=0;j<2;j++)
   if((i+j)%2)box(g,-3.515+i*.37,3.63+.37*j,-.34,.37,.37,.05,cream);
 }
 for(int i=0;i<36;i++){
  float s=(18+22*i)*(9.6f/6.8f);if(s<S-7||s>S+64)continue;
  Frame f=road(s);
  if(i%3==1||i%7==5){
   for(int k:{-1,1})box(f,k*2,0,0,.14,.76,.32,coral);
   box(f,0,.33,0,4.14,.31,.16,cream);
   for(int m=-4;m<=4;m++)box(f,m*.46,.34,-.1,.24,.3,.06,coral);
  }else if(i%2){
   for(int m=-1;m<=1;m++){
    box(f,m*.75,0,0,.7,.78,.85,0xb46a41);
    for(int j=0;j<4;j++)box(f,m*.75,.04+.18*j,-.44,.68,.13,.06,0xffb564);
   }
   box(f,0,.78,0,.76,.63,.74,0xdb8a53);
  }else{
   box(f,0,.21,0,1.94,.76,3.8,palette[i%6]);box(f,0,.86,.06,1.7,.76,2.4,0x243451);
   box(f,0,1.56,0,1.8,.14,2.45,cream);box(f,0,.36,-1.92,.48,.21,.03,cream);
   for(int k:{-1,1}){
    box(f,.71*k,.63,-1.93,.39,.2,.04,coral);
    for(int a:{-1,1})box(f,k*.89,0,a*1.14,.29,.49,.59,0x1e1e35);
   }
  }
 }
}
#include "sprint.h"
#include "velocity.h"
void frame(int index){
 secondsNow=index/24.f;S=secondsNow*9.6f;
 float arc=2.23f*sinf(secondsNow*.85f)*(1-ease(abs(lane(S))/1.4));
 Frame f=road(S-3.07+.24*abs(arc));
 cam=f(lane(S-.55)*.99+arc,1.31+.35*sinf(secondsNow*1.05)+.75*jump(S-.15));
 F=(road(S+.12)(lane(S+.12),1.01+.91*jump(S),0)-cam).unit();
 R=cross(Y,F).unit();U=cross(F,R);
 float lean=.25*(road(S+3).z-road(S-2).z).dot(R);
 R=R*cosf(lean)+U*sinf(lean);U=cross(F,R);
 hero=false;mirrorPass=true;
 fill(pix,pix+N,0x080c24);fill(depth,depth+N,0);
 street();obstacles();
 copy(pix,pix+N,reflection);mirrorPass=false;
 fill(depth,depth+N,0);
 for(int y=0;y<H;y++)fill(pix+y*W,pix+(y+1)*W,blend(0x06082c,0x573571,y/212.f));
 hero=false;street();obstacles();
 wet();shine();
 exposure(index);
 copy(blurred,blurred+N,pix);
 copy(depth,depth+N,back);
 hero=true;casting=true;
 float t=(S-4)/8,phase=t-floorf(t);
 int width=7+int(8*jump(S));
 for(int k=0;k<2;k++){
  int id=int(floorf(t))+k;
  lamp=road(4+8*id)(id%2?3.6:-3.6,5.6);
  fill(mask,mask+N,0);
  sprint();
  filterMask(mask,temp,width,1);filterMask(temp,soft,width,W);
  filterMask(soft,temp,width,1);filterMask(temp,mask,width,W);
  float opacity=(k?ease(phase):1-ease(phase))*(.69-.25*jump(S));
  for(int i=0;i<N;i++)if(mask[i]>.001)
   pix[i]=blend(pix[i],0x03051b,opacity*(.78*mask[i]+.22*soft[i]));
 }
 casting=false;sprint();
 float sunset=0,fade=ease(secondsNow*2)*ease((120-secondsNow)*1.25);
 for(int y=1;y<H-1;y++)for(int x=1;x<W-1;x++){
  int i=y*W+x;
  if(depth[i]>back[i] && depth[i]-min({depth[i-1],depth[i+1],depth[i-W],depth[i+W]})>.026)
    pix[i]=blend(pix[i],0x211530,.82);
  int c=pix[i];float rad=((x-384)*(x-384)+(y-216)*(y-216))/200000.f;
  float f=fade*(1-.18*rad);
  int r=min(255.f,((c>>16)*(1+.11f*sunset)+27*sunset)*f);
  int g=((c>>8)&255)*(1-.18*sunset)*f;
  int b=((c&255)*(1-.18*sunset)+sunset*9)*f;
  pix[i]=(r<<16)|(g<<8)|b;
 }
 for(int i=0;i<N;i++){rgb[3*i]=pix[i]>>16;rgb[3*i+1]=pix[i]>>8;rgb[3*i+2]=pix[i];}
 fwrite(rgb,1,sizeof rgb,stdout);
}
int main(int argc,char** argv){
#ifdef _WIN32
 _setmode(1,_O_BINARY);
#endif
 route();if(argc>1)for(int j=1;j<argc;j++)frame(atoi(argv[j]));
 else for(int i=0;i<2880;i++)frame(i);
}
