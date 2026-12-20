float cues[]={
#include "cues.inc"
};
V X{1,0,0},Z{0,0,1},blade[2],tip[2],strike,feet[4];
float t,dt,force,flash;int beat;
C glow[]={0x08bfff,0xff1239};
C add(C a,C b,float k){
 auto f=[&](int n){return min(255,((a>>n)&255)+int(((b>>n)&255)*max(0.f,k)));};
 return f(16)*65536+f(8)*256+f(0);
}
V mix(V a,V b,float u){return a+(b-a)*u;}
float sq(float a){return a*a;}
void quad(V a,V b,V c,V d,C color){
 a=project(a);b=project(b);c=project(c);d=project(d);
 tri(a,b,c,color);tri(a,c,d,color);
}
void beam(V a,V b,float r,C c){
 V d=(b-a).unit(),u=cross(d,abs(d.y)>.92?Z:Y).unit()*r,v=cross(d,u);
 quad(a+u,b+u,b+v,a+v,c);quad(a+v,b+v,b-u,a-u,c);
 quad(a-u,b-u,b-v,a-v,c);quad(a-v,b-v,b+u,a+u,c);
}
void hall(){
 for(int side:{-1,1}){
  V f=Z*side,h=X*side;
  for(int axis=0;axis<2;axis++,swap(f,h)){
   for(int j=-7;j<7;j++){
    V p=f*20+h*(j*3);
    if(!axis&&side<0&&abs(j+.5)<3)continue;
    quad(p,p+h*3,p+h*3+Y*15,p+Y*15,j%2?0x182338:0x101b2c);
    for(int level=0;level<4;level++){
     V a=p-f*.1+Y*(1.3+level*3.1);
     beam(a,a+h*2.85,.085,0x354263);
     for(int m=0;m<5;m++){
      V w=a+Y*.29+h*(.12+m*.52);
      beam(w,w+h*.33,.064,rand1(j*68+m+level*31)>.72?0xffbe76:0x5ca7dc);
     }
    }
    beam(p-f*.24,p-f*.24+Y*15,.21,0x273652);
    beam(p-f*.5+Y*2,p-f*.5+Y*7,.065,0x61baff);
   }
  }
  for(int j=-4;j<=4;j++){
   V a=X*(j*4.4)+Z*(side*12);
   beam(a,a+Y*8,.37,0x223555);beam(a+Y*8,a+Y*12-Z*(side*5),.44,0x324764);
   beam(a+Y*12-Z*(side*5),a+Y*12-Z*(side*12),.32,0x192842);
   beam(a+Y*7-Z*(side*.5),a+Y*10-Z*(side*4.4),.09,0xb6efff);
   beam(a+Y*2-Z*(side*.48),a+Y*6-Z*(side*.48),.073,0xc3eeff);
  }
 }
}
bool actors=false;
// Transform each candidate camera ray to unit sphere coordinates.
void oval(V p,V axis,V across,float length,float width,float height,C c,bool emit=false){
 V u=axis.unit(),w=cross(u,across).unit(),v=cross(w,u);
 V q=project(p);float radius=max({length,width,height});
 if(q.z<=0)return;
 float screen=lens*radius*q.z*(1+max(abs(q.x-W*.5f),abs(q.y-H*.5f))/lens)/max(.05f,1-radius*q.z);
 if(q.x+screen<0||q.y+screen<0||q.x-screen>=W||q.y-screen>=H)return;
 auto local=[&](V a){return V{a.dot(u)/length,a.dot(v)/width,a.dot(w)/height};};
 V o=local(cam-p),dx=local(R),dy=local(U),front=local(F)*lens;
 float C0=o.dot(o)-1;
 for(int y=max(0,int(q.y-screen));y<=min(H-1,int(q.y+screen));y++){
  V row=front+dy*(H*.5-y);
  for(int x=max(0,int(q.x-screen));x<=min(W-1,int(q.x+screen));x++){
   V d=row+dx*(x-W*.5);float b=o.dot(d),a=d.dot(d),D=b*b-a*C0;
   if(D<=0||b>=0)continue;
   float s=C0/(-b+sqrtf(D));int i=y*W+x;
   if(s<=0||s*lens*depth[i]>=1)continue;
   depth[i]=1/(s*lens);
   if(emit){pix[i]=c;continue;}
   V h=o+d*s;
   V n=(u*(h.x/length)+v*(h.y/width)+w*(h.z/height)).unit();
   float L=sat(n.dot({-.42,.78,.46})),rim=powf(sat(1-abs(n.dot((cam-p).unit()))),3);
   C col=add(blend(0x060b1e,c,.16+.83*L),0x6da8ea,.48*rim+.17*sat(-n.z));
   col=add(col,0xffefdb,.45*powf(L,35));
   if(actors){
    V world=p+u*(h.x*length)+v*(h.y*width)+w*(h.z*height);
    for(int k=0;k<2;k++){
     V line=tip[k]-blade[k],a=blade[k]-world;
     V l=a+line*sat(-a.dot(line)/line.dot(line));
     col=add(col,glow[k],(.38*sat(line.dot(line)*2))*sat(n.dot(l.unit()))/(.34+l.dot(l)));
    }
    col=add(col,0xffcf76,.35*flash);
   }
   pix[i]=col;
  }
 }
}
void limb(V a,V b,float r,C c){
 V d=b-a;oval((a+b)*.5,d,abs(d.unit().y)>.95?Z:Y,.5*sqrtf(d.dot(d))+r*.46,r,r,c);
}
void jets(){
 for(int j=0;j<12;j++){
  float a=j*.523599f+.18f;
  V f={-sinf(a),0,-cosf(a)},h=cross(Y,f),p=f*(-10.6f)+Y*1.03;
  C metal=j%2?0x8192ab:0xadb5bc;
  oval(p,f,h,2.52,.46,.39,metal);
  oval(p+Y*.31+f*.42,f,h,.95,.37,.31,0x226290);
  oval(p+Y*.41+f*.41,f,h,.79,.34,.23,0x123955);
  for(int k:{-1,1}){
   V e=h*k,u=p+e*1.01-f*.54;
   quad(p+f*1.7,p-f*1.49,p-f*1.55+e*2.36,p-f*.9+e*2.49,metal);
   oval(u,f,h,1.58,.29,.34,0x465573);
   oval(u+f*1.45,f,h,.18,.24,.25,0x12192b);
   oval(u+f*1.59,f,h,.04,.16,.17,0x86dfff,true);
   beam(p+e*2.36-f*1.55,p+e*2.36+f*.86,.047,0x789bbb);
   beam(u+e*.26,u+e*.26-f*1.21,.04,0xff6633);
   quad(u-f*1.48,u-f*.36,u-f*1.23+e*.47+Y*1.17,u-f*1.67+e*.47+Y*1.17,0x627591);
   beam(u,u-Y,.071,0x506273);
  }
  beam(p+f*1.63,p+f*1.63-Y,.067,0x99aaca);
 }
}
struct Pose{V base,dir,side,hip,chest,hand,edge;float crouch;};
Pose pose[2];
void choreograph(){
 beat=0;for(int a=1;a<20;a++)if(abs(t-cues[a])<abs(t-cues[beat]))beat=a;
 dt=t-cues[beat];float lock=beat==19?.85:beat==6?.36:.063;
 force=ease((dt+.25)/.25)*ease((lock+.26-dt)/.26);
 flash=dt<0?0:expf(-dt*22);
 float angle=.42*sinf(t*.74)+t*.13;
 V axis={cosf(angle),0,sinf(angle)},side=cross(axis,Y);
 V center={.74f*sinf(t*1.2f),0,.62f*cosf(.83f*t)};
 float heights[]={1.72,.87,1.48,1.22,1.89,.77,1.62,1.33};
 strike=center+Y*heights[beat%8]+side*(.21*sinf(beat*2.3));
 for(int k=0;k<2;k++){
  int s=k?-1:1;
  V f=axis*s,h=side*s;
  bool attack=(beat%2==k);
  float near=ease((dt+.35)/.31)*ease((lock+.34-dt)/.34);
  float lunge=near*(attack?1:.54);
  float gap=1.48+.65*(1-ease(t/2.1))+.16*cosf(t*3)-.31*lunge;
  V base=center-f*gap;
  float low=.13*lunge+.035*sinf(5*t+k)+.14*near*(heights[beat%8]<1);
  V hip=base+Y*(.88-low)+f*(.105*lunge);
  V chest=hip+Y*.49+f*(.07+.119*lunge)+h*(.068*sinf(5*t));
  float prep=ease((dt+.345)/.16)*ease(-dt/.18)*(attack?1.f:.22f);
  V hand=chest+f*(.434+.081*force)-Y*(.23+.085*cosf(t*3))+h*.125;
  hand=hand+Y*(prep*(attack?.48:.12))+h*(prep*(attack?.37:-.17));
  hand=mix(hand,chest+f*.48+Y*(heights[beat%8]<1?.12:-.28)+h*(k?.19:-.04),force);
  V guard=(f*(.26+.2*sinf(t*4))+Y*(.83+.18*cosf(t*2))+h*(.32*sinf(t*3+k))).unit();
  V wind=(f*(-.43)+Y*(beat%3?.78:-.39)+h*.88).unit();
  float parry=attack?force:ease((dt+.153)/.153)*ease((lock+.226-dt)/.226);
  if(!attack)guard=(guard+h*.27-Y*(heights[beat%8]<1?.61:.13)).unit();
  V edge=mix(mix(guard,wind,prep), (strike-hand).unit(),parry).unit();
  pose[k]={base,f,h,hip,chest,hand,edge,lunge};
  blade[k]=hand+edge*.18;tip[k]=hand+edge*1.43;
 }
}
V footPos[4][88];
void planSteps(){
 for(int m=0;m<88;m++)for(int k=0;k<2;k++)for(int s:{-1,1}){
  int i=2*k+(s+1)/2;
  t=(m-1-.25f*i)*.30f;choreograph();
  auto a=pose[k];
  footPos[i][m]=a.base+a.dir*(s*(.33+.12*a.crouch))+a.side*(s*.19)+Y*.099;
 }
}
