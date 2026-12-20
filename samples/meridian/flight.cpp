#include<bits/stdc++.h>
using namespace std;
const int W=1280,H=720,N=W*H;
struct V{
 float x,y,z;
 V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}
 V operator*(float s)const{return{x*s,y*s,z*s};}
 float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
 V unit(){return *this*(1/sqrtf(dot(*this)));}
};
V pic[N],X,Y,Z,O;
float depth[N],S,t,warp;
unsigned char bg[4][1600*900*3],title[N],out[N*3];
float sat(float x){return min(1.f,max(0.f,x));}
float frac(float x){return x-floorf(x);}
float rnd(int k){unsigned x=k*2654435761u;x=(x^(x>>16))*2246822519u;return (x^(x>>13))/4294967296.f;}
V screen(V a){return X*a.x+Y*a.y+Z*a.z;}
V point(V p){return O+screen(p)*S;}
void glow(V p,float r,V c){
 int b=min(250.f,6*r);
 for(int y=max(0,int(p.y)-b);y<min(H,int(p.y)+b);y++)for(int x=max(0,int(p.x)-b);x<min(W,int(p.x)+b);x++){
 float d=((x-p.x)*(x-p.x)+(y-p.y)*(y-p.y))/(r*r);
 int i=y*W+x;if(p.z+2*r>depth[i])pic[i]=pic[i]+c*max(0.f,1/(1+d)-.027f);
 }}
void part(V org,float a,float b,float c,int mat,float lean=0){
 V P=point(org),A=X,B=Y*cosf(lean)+Z*sinf(lean),C=Z*cosf(lean)-Y*sinf(lean);
 int w=S*sqrtf(powf(A.x*a,2)+powf(B.x*b,2)+powf(C.x*c,2))+2,h=S*sqrtf(powf(A.y*a,2)+powf(B.y*b,2)+powf(C.y*c,2))+2;
 V I={A.x/a,B.x/b,C.x/c},J={A.y/a,B.y/b,C.y/c},K={A.z/a,B.z/b,C.z/c};
 float D=K.dot(K);
 for(int y=max(0,int(P.y)-h);y<min(H,int(P.y)+h);y++)for(int x=max(0,int(P.x)-w);x<min(W,int(P.x)+w);x++){
 V q=I*((x-P.x)/S)+J*((y-P.y)/S);
 float f=q.dot(K),d=f*f-D*(q.dot(q)-1);if(d<=0)continue;
 float z=(sqrtf(d)-f)/D;int i=y*W+x;if(P.z+z*S<depth[i])continue;
 depth[i]=P.z+z*S;q=q+K*z;
 V n=(A*(q.x/a)+B*(q.y/b)+C*(q.z/c)).unit();
 float l=sat(n.dot({-.64,-.72,.27})),spec=powf(sat(n.dot({-.401,-.452,.797})),32);
 float u=q.x*a*14,v=(q.z*c+q.y*b*.7)*26;
 if(mat==1){u=atan2f(q.x,q.z)*22;v=hypotf(q.x,q.z)*29;}
 float tile=rnd(floorf(u)+257*floorf(v));
 float m=(mat==2?.29f:mat==3?.56f:1)*(.78+.27*tile);
 if(frac(u)<.038||frac(v)<.055)m*=.59;
 if(mat==1 && (abs(v-25)<.28||abs(v-17)<.4||abs(v-9)<.19))m*=.28;
 V col=(V{18,30,54}+V{206,180,145}*l+V{18,55,96}*sat(n.x+n.y*.33))*m+V{142,174,205}*spec;
 col=col+V{65,135,210}*powf(1-n.z,5);
 if(mat==4)col={60,201,255};
 if(mat==5)col={255,79,23};
 if(mat==6)col={218,249,255};
 if(mat==1&&fabs(q.y)<.29)col=frac(u*2)<.5&&rnd(int(u*3))>.31&&fabs(q.y)<.15?V{255,240,182}:V{25,36,51};
 if(mat==0&&fabs(q.y)<.21&&frac(q.x*a*29)<.45)col={171,226,255};
 pic[i]=col;
 }}
void ship(float yaw,float pitch,float roll){
 auto rot=[&](V p){
 float x=p.x*cosf(yaw)-p.z*sinf(yaw),z=p.x*sinf(yaw)+p.z*cosf(yaw);
 float y=p.y*cosf(pitch)-z*sinf(pitch);
 return V{x*cosf(roll)-y*sinf(roll),x*sinf(roll)+y*cosf(roll),z*cosf(pitch)+p.y*sinf(pitch)};};
 X=rot({1,0,0});Y=rot({0,1,0});Z=rot({0,0,1});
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
 for(int s:{-1,1}){
 V p=point({-3.05,-.49,s*1.52f});
 glow(p,S*(.102+.13*warp),V{26,144,255}*(1+warp));
 glow(point({.11,-.49,s*1.52f}),S*.099,{245,58,14});
 glow(point({.86,-.16,s*1.14f}),S*.018+1,s>0?V{255,32,12}:V{10,255,140});
 }
}
void frame(int F){
 t=F/24.f;int k=t<8?0:t<16?1:t<24?2:3;
 float u=(t-8*k)/8;
 warp=sat((t-14.9)*.91)*sat(24-t);
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
 int i=y*W+x;
 float a=x+40+240*u,b=y+40+90*u;
 int j=(int(b)*1600+int(a))*3;auto p=bg[k]+j;
 auto sample=[&](int c){return p[c]+(p[c+3]-p[c])*frac(a)+(p[c+4800]-p[c])*frac(b);};
 pic[i]=V{sample(0),sample(1),sample(2)}*(1-.63*warp);depth[i]=-1e6;
 }
 if(warp>0)for(int j=1;j<2200;j++){
 float th=rnd(j)*6.283+t*.065,dx=cosf(th),dy=sinf(th),v=frac(rnd(j+7911)+t*(.45+.53*rnd(j+6))),r=34+v*v*848;
 float len=(.02+.26*rnd(j+19))*r*warp;
 V col=(j%3?V{42,142,255}:V{225,96,255})*(warp*(.2+.8*v));
 for(float d=0;d<len;d+=.82){
 int x=640+dx*(r+d),y=345+dy*(r+d);
 if(x<1||x>=W-1||y<1||y>=H-1)break;
 int i=y*W+x;V c=col*(d/len);pic[i]=pic[i]+c;pic[i+W]=pic[i+W]+c*.27;pic[i-1]=pic[i-1]+c*.25;
 }}
 if(k==0){O={-160+1040*u,475-165*u,0};S=64+112*u;ship(.41+.32*u,-.36-.17*u,-.095);}
 if(k==1){O={550+205*u,390-57*u,0};S=(265-142*u)*(1-.96*warp*warp);ship(.76-2.33*u,.48-.31*u,.15-.41*u);}
 if(k==2){O={640+110*sinf(6.28*u),350+60*cosf(6.28*u),0};S=34+126*sinf(u*3.14);ship(-1.57+.56*sinf(6.28*u),-.26-.2*sinf(3.14*u),-.49*cosf(u*6.28));}
 if(k==3){O={-135+1290*u,495-67*u,0};S=192*expf(-2.15*u);ship(-.2-1.05*u,-.48,-.09-.3*u);}
 float flash=expf(-fabs(t-16)*9)+expf(-fabs(t-24)*9),fade=sat(t)*sat(32-t),alpha=sat(t-26)*sat(31.7-t);
 for(int i=0;i<N;i++){
 V c=(pic[i]+V{192,228,255}*flash)*(1-alpha*title[i-i%W+(i%W+65)%W]/255)+V{.91,.96,1}*(alpha*title[i-i%W+(i%W+65)%W]);
 out[i*3]=min(255.f,c.x*fade);out[i*3+1]=min(255.f,c.y*fade);out[i*3+2]=min(255.f,c.z*fade);
 }
 fwrite(out,1,N*3,stdout);
}
int main(int argc,char**argv){
 for(int i=0;i<5;i++){
 ifstream f(i==4?"title.pgm":to_string(i)+".ppm",ios::binary);string l;for(int j=0;j<3;j++)getline(f,l);
 if(!f.read((char*)(i==4?title:bg[i]),i==4?N:1600*900*3))return 1;}
 if(argc>1)for(int i=1;i<argc;i++)frame(atoi(argv[i]));
 else for(int i=0;i<768;i++)frame(i);
}
