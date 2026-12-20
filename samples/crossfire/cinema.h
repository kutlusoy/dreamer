float clockTime,focusDist,aperture,ignition[2];
float story(float s){
 // Three seconds of anticipation and a half-speed lock after the last blow.
 return s<3 ? .39f*ease(s/3) : s<5.5f ? s-3+.39f*(1-ease((s-3)/2.5f)) : s<25.25f ? s-3 : min(23.95f,22.25f+(s-25.25f)*.5f);
}
void camera(V f,V h,V center){
 float s=clockTime;
 float a=0,b=4,y=1.2,aim=1.1,pan=0,roll=0;
 aperture=12;lens=742;
 if(s<3){
  float u=ease(s/3);
  a=-3.3+2.7*u;b=8.1-2*u;y=6.9-5*u;aim=.58; lens=629;
  aperture=3;
 }else if(s<4.2){
  a=.06;b=1.15;y=1.34;pan=-1.42;aim=1.42;lens=872;aperture=14;
 }else if(s<5){
  a=-.1;b=1.4;y=1.29;pan=1.39;aim=1.39;lens=942;aperture=14;
 }else if(s<6.18){
  b=4.11-.48*(s-5);y=.49;aim=1.18;
 }else if(s<7.9){
  a=-2.56;b=1.39+.22*(s-6.18);y=1.44;aim=1.21;pan=.23;
 }else if(s<9.78){
  a=2.55;b=1.48;y=1.62;aim=1.22;pan=-.16;
 }else if(s<11.06){
  a=-.71;b=4.27;y=.26;aim=1.13;
 }else if(s<12.15){
  a=.47;b=1.86;y=1.34;aim=1.42;lens=804;
 }else if(s<13.95){
  y=5.61;b=1.61;a=2.3-2.2*(s-12.15);aim=.79;aperture=5;
 }else if(s<15.68){
  a=-2.41;b=1.21;y=1.66;aim=1.17;pan=.33;
 }else if(s<17.04){
  a=.46;b=3.88;y=.81;aim=1.11;
 }else if(s<18.7){
  a=2.67;b=1.48;y=1.48;aim=1.31;pan=-.34;
 }else if(s<20.1){
  a=-1.09;b=3.2;y=.74;aim=1.15;roll=.07;
 }else if(s<22.65){
  float u=ease((s-20.1)/2.55);
  a=-2.37+4.74*u;b=3.35+.64*sinf(3.14*u);y=1.8-1.34*u;aim=1.22;
 }else if(s<23.78){
  a=-2.52;b=1.28;y=1.25;aim=1.22;
 }else if(s<24.63){
  a=2.44;b=1.48;y=1.4;aim=1.26;
 }else{
  float u=ease((s-24.63)/2.28);
  b=3.44-1.93*u;a=.52-.76*u;y=1.32-.28*u;aim=1.21+.068*u;lens=752+120*u;
 }
 cam=center+f*a+h*b+Y*y;
 V target=center+f*pan+Y*aim;
 if(s>=3&&s<5){
  int k=s<4.2?0:1;
  target=pose[k].chest+Y*.165+pose[k].dir*.116;
  cam=target+pose[k].dir*(1.17-.09*(s-3))+h*.92-Y*.09;
  target=target+h*(k?.14:-.14);
 }
 if(dt>=0)target=target+Y*(.022*expf(-dt*13)*sinf(dt*93));
 F=(target-cam).unit();R=cross(F,Y).unit();U=cross(R,F);
 R=R*cosf(roll)+U*sinf(roll);U=cross(R,F);
 focusDist=(target-cam).dot(F);
 if(s<3)focusDist+=0;
 if(s>=3&&s<5)focusDist-=.12;
 if(abs(a)>2.35&&y<2)focusDist+=.48;
}
constexpr int stride=W+1;
V integral[(W+1)*(H+1)];
V area(int x,int y,int w,int h){
 int x0=max(0,x-w),x1=min(W,x+w+1),y0=max(0,y-h),y1=min(H,y+h+1);
 return (integral[y1*stride+x1]-integral[y1*stride+x0]-integral[y0*stride+x1]+integral[y0*stride+x0])*(1.f/((x1-x0)*(y1-y0)));
}
void develop(int n,bool fast){
 for(int y=0;y<H;y++){
  V row={};
  for(int x=0;x<W;x++){
   int i=y*W+x;
   C c=fast?blend(blurred[i],pix[i],.44):pix[i];
   V q={float(c>>16),float((c>>8)&255),float(c&255)};
   row=row+q;integral[(y+1)*stride+x+1]=integral[y*stride+x+1]+row;
  }
 }
 float fade=ease(n/21.f)*ease((664-n)/17.f);
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  int i=y*W+x;
  float coc=min(9.f,aperture*abs(depth[i]-1/focusDist));
  if((pix[i]&255)>215||(pix[i]>>16)>224)coc*=.24;
  int r=int(coc);
  V base=area(x,y,r,r)*(1-(coc-r))+area(x,y,r+1,r+1)*(coc-r);
  V bloom=area(x,y,17,13);
  V streak=area(x,y,103,2);
  float v=1-.28*sq((x-W*.5)/(W*.5))-.19*sq((y-H*.5)/(H*.5));
  float grain=3*(rand1(i+n*N)-.5);
  auto channel=[&](float a,float b,float c,float scale){
   float q=(a+max(0.f,b-68)*.31+max(0.f,c-85)*.31-12)*scale*v;
   return fade*clamp(q+grain+3,0.f,255.f);
  };
  rgb[i*3]=channel(base.x,bloom.x,streak.x,1.21);
  rgb[i*3+1]=channel(base.y,bloom.y,streak.y,1.14);
  rgb[i*3+2]=channel(base.z,bloom.z,streak.z,1.06);
 }
}
