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
const int W=960,H=540,N=W*H;
struct V{
 float x,y,z;
 V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}
 V operator*(float s)const{return{x*s,y*s,z*s};}
 float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
 V unit(){return *this*(1/sqrtf(dot(*this)));}
};
float sat(float x){return min(1.f,max(0.f,x));}
float frac(float x){return x-floorf(x);}
float rnd(int k){unsigned x=k*2654435761u;x=(x^(x>>16))*2246822519u;return (x^(x>>13))/4294967296.f;}
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
struct Texture{
 unsigned char rgb[1536][3072][3];
 void read(string file){
  ifstream f(file,ios::binary);string s;
  for(int j=0;j<3;j++)getline(f,s);
  if(!f.read((char*)rgb,sizeof rgb))throw runtime_error(file);
 }
 V fetch(int x,int y){
  auto p=rgb[y][x];return V{float(p[0]),float(p[1]),float(p[2])}*(1.f/255);
 }
 V sample(V n){
  float x=1535+atan2f(n.x,-n.z)*488,y=767+asinf(clamp(n.y,-1.f,1.f))*487;
  int i=x,j=y;float a=x-i,b=y-j;
  return (fetch(i,j)*(1-a)+fetch(i+1,j)*a)*(1-b)+(fetch(i,j+1)*(1-a)+fetch(i+1,j+1)*a)*b;
 }
} ocean,space;
struct Body{
 V p,inv;int mat;float cs,sn;
 V local(V a) const{return {a.x*inv.x,(a.y*cs+a.z*sn)*inv.y,(a.z*cs-a.y*sn)*inv.z};}
 V normal(V a) const{return V{a.x*inv.x,a.y*cs*inv.y-a.z*sn*inv.z,a.y*sn*inv.y+a.z*cs*inv.z}.unit();}
};
vector<Body> bodies;
void part(V p,float a,float b,float c,int m,float lean=0){
 bodies.push_back({p,{1/a,1/b,1/c},m,cosf(lean),sinf(lean)});
}
#ifdef ASCEND
#include "ascend.h"
#else
void ship(){
 part({-.35,.05,0},1.82,.31,.43,0);
 part({-.39,.24,0},1.32,.19,.33,2);
 part({.86,-.16,0},1.57,.196,1.14,1);
 part({.91,-.22,0},1.27,.18,.89,1);
 part({.72,-.34,0},.68,.145,.43,3);
 part({.8,-.39,0},.5,.113,.34,1);
 part({.85,-.48,0},.19,.062,.17,0);
 for(int s:{-1,1}){
 part({-.97,-.21,s*.81f},.47,.081,1.03,3,s*.36);
 part({-.97,-.263,s*.81f},.28,.05,1.01,0,s*.36);
 part({-.17,.04,s*.39f},1.15,.09,.11,2);
 part({-.16,.052,s*.475f},.8,.019,.027,4);
 V p={-1.42,-.49,s*1.52f};
 part(p,1.57,.204,.212,2);
 part(p+V{.09,-.068,0},1.36,.18,.218,0);
 part(p+V{-.17,.057,0},1.29,.135,.221,4);
 part(p+V{-.12,.121,0},1.24,.104,.217,3);
 part(p+V{1.37,0,0},.195,.132,.142,5);
 part(p+V{-1.43,0,0},.186,.15,.166,4);
 part(p+V{-1.54,0,0},.103,.115,.122,6);
 for(int j=0;j<7;j++)part(p+V{-.91f+j*.14f,-.235,0},.035,.035,.075,2);
 }
}
#endif
V sun=V{.73,-.51,-.44}.unit(),planet;
float fog=.016,bloom=.38;
int hit(V o,V d,float &dist,bool shadow=false){
 int id=-1;
 for(int i=0;i<int(bodies.size());i++){
  const auto &s=bodies[i];
  V a=s.local(o-s.p),b=s.local(d);
  float B=a.dot(b);if(B>=0)continue;
  float A=b.dot(b),D=B*B-A*(a.dot(a)-1);
  if(D<=0)continue;
  float t=(-B-sqrtf(D))/A;
  if(t>.0002&&t<dist){dist=t;id=i;if(shadow)return id;}
 }
 return id;
}
V world(V o,V d){
 V a=planet-o;
 float t=d.dot(a),h=a.dot(a)-t*t-784,mu=sat(d.dot(sun));
 V blue={.09,.45,1.3};
 if(t>0&&h<0){
  V n=(d*(t-sqrtf(-h))-a)*(1.f/28);
  V base=ocean.sample(n*-1);
  float light=sat(.10+n.dot(sun)),edge=1-sat(-n.dot(d));
  return base*(.055+1.25*light)+blue*(powf(edge,3)*(.24+1.75*light));
 }
 V c=space.sample(d);
#ifdef NIGHT_SKY
 // Convert display intensities to scene light before adding the atmospheric rim.
 c=V{c.x*c.x,c.y*c.y,c.z*c.z}+V{.0076,.0076,.0076};
#endif
 if(t>0)c=c+blue*(expf(-h*.064)*(.18+sat((d*t-a).dot(sun)/28)));
#ifdef NIGHT_SKY
 return c+V{1,.81,.62}*(.00032f/(1.00004f-mu)+.00013f/(1.015f-mu));
#else
 return c*.78f+V{1,.66,.31}*(.00032f/(1.00004f-mu)+.007f/(1.015f-mu));
#endif
}
V trace(V o,V d,float &dist,int bounce=0){
 int id=-1;
 // Reject rays outside the ship's bounding box.
 V inv={1/d.x,1/d.y,1/d.z},center={-o.x*inv.x,(-.2f-o.y)*inv.y,-o.z*inv.z};
 V half={3.3f*fabsf(inv.x),1.25f*fabsf(inv.y),1.81f*fabsf(inv.z)};
 V lo=center-half,hi=center+half;
 if(max({lo.x,lo.y,lo.z,0.f})<min({hi.x,hi.y,hi.z}))id=hit(o,d,dist);
 V p,q,n;int m;
#ifdef ASCEND
 if(lo.x<hi.x && max({lo.x,lo.y,lo.z,0.f})<min({hi.x,hi.y,hi.z}) && vanes(o,d,dist,n,m)){
  p=o+d*dist;q=p;
 }else
#endif
 {
 if(id<0)return world(o,d);
 auto &s=bodies[id];p=o+d*dist;q=s.local(p-s.p);n=s.normal(q);
 m=s.mat;
 }
 if(m==4)return {.08,1.85,4};
 if(m==5)return {5,.46,.05};
 if(m==6)return {2,5,9};
 float u=p.x*18,v=(p.y+p.z)*27;
 if(m==1){
  u=atan2f(q.x,q.z)*25;v=hypotf(q.x,q.z)*34;
  if(fabsf(q.y)<.22){
   if(frac(2*u)<.59&&rnd(floorf(2*u))>.32&&fabsf(q.y)<.12)return {2.7,2.1,1.4};
   m=2;
  }
 }
 if(!m&&fabsf(q.y)<.16&&frac(31*p.x)<.47)return {1.15,1.66,2.1};
 float albedo=(m==2?.16:m==3?.48:.93)*(.67+.33*rnd(floorf(u)+199*floorf(v)));
 if(frac(v)<.055||frac(u)<.04)albedo*=.56;
 if(m==1&&(fabsf(v-29)<.32||fabsf(v-18)<.21))albedo*=.33;
 V origin=p+n*.001f;
 float far=1000,L=sat(n.dot(sun));
 if(L>0&&hit(origin,sun,far,true)>=0)L=0;
#ifdef ASCEND
 V tmpNormal;int tmpMat;
 if(L>0&&vanes(origin,sun,far,tmpNormal,tmpMat))L=0;
 if(m==7)albedo*=1.24;
#endif
 V c=(V{.044,.076,.135}+V{1.22,1.03,.82}*L+V{.06,.16,.29}*sat(n.y))*albedo;
 V r=d-n*(2*n.dot(d));
 if(L>0)c=c+V{1,.89,.73}*(1.9*powf(sat(r.dot(sun)),76));
 if(!bounce){
  float t=1e5;
  c=c+trace(origin,r,t,1)*(.13+.44*powf(1-sat(-n.dot(d)),4));
 }
 return c;
}
V hdr[N],blur[N],tmp[N];unsigned char rgb[3*N];
void soften(V *src,V *dst,int step,int radius){
 int length=step==1?W:H;
 #pragma omp parallel for
 for(int j=0;j<N/length;j++){
  int base=step==1?j*W:j;
  V sum={};
  auto at=[&](int i){return src[base+step*clamp(i,0,length-1)];};
  for(int i=-radius;i<=radius;i++)sum=sum+at(i);
  for(int i=0;i<length;i++){
   dst[base+i*step]=sum*(1.f/(2*radius+1));
   sum=sum+at(i+radius+1)-at(i-radius);
  }
 }
}
void frame(int f){
 float u=f/287.f;
 // Ship-relative coordinates. The ship advances 12 units while the camera retreats one.
 planet={5-12*u,29,-36};
 V eye={5-13*u,-2.8f+1.6f*u,6.8f-2.7f*sinf(3.14159f*u)};
#ifdef ASCEND
 eye={5.5f-12*u,-2.62f+.87f*u,6.85f-1.21f*sinf(3.14159f*u)};
#endif
 V forward=(V{-.24,-.15,0}-eye).unit();
 V right=cross(forward,{0,1,0}).unit(),down=cross(right,forward);
 #pragma omp parallel for schedule(dynamic,8)
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  V sum={};
  for(float shift:{-.23f,.23f}){
  V d=(forward*688+right*(x+.5+shift-W*.5)+down*(y+.5-shift-H*.5)).unit();
  float t=1e5;
  V c=trace(eye,d,t);
  // Integrate a spherical Gaussian density along the visible ray.
  V a=V{4-12*u,-1,-3}-eye;
  float b=d.dot(a),tau=fog*expf((b*b-a.dot(a))*.035)*(erff((t-b)*.187)+erff(b*.187));
  c=c+(V{.28,.45,.82}-c)*(1-expf(-tau));
  sum=sum+c;
  }
  V c=sum*.5f;
  int i=y*W+x;hdr[i]=c;
  blur[i]=c*sat(max({c.x,c.y,c.z})-.79);
 }
 for(int radius:{4,8,13}){
  soften(blur,tmp,1,radius);soften(tmp,blur,W,radius);
 }
 for(int i=0;i<N;i++){
  V c=hdr[i]+blur[i]*bloom;
  auto encode=[](float v){return 255*sqrtf(sat((v-.008f)/(1+.54f*v)));};
  rgb[3*i]=encode(c.x);rgb[3*i+1]=encode(c.y);rgb[3*i+2]=encode(c.z);
 }
 fwrite(rgb,1,sizeof rgb,stdout);
}
int main(int argc,char**argv){
#ifdef _WIN32
 _setmode(1,_O_BINARY);
#endif
 ship();ocean.read("ocean.ppm");
#ifdef NIGHT_SKY
 space.read("night.ppm");
#else
 space.read("space.ppm");
#endif
 if(argc>2)fog=stof(argv[2]);
 if(argc>3)bloom=stof(argv[3]);
 if(argc>1&&stoi(argv[1])>=0)frame(stoi(argv[1]));
 else for(int i=0;i<288;i++)frame(i);
}
