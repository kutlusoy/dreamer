// Project the course tangent to find the point of expansion in the chase view.
void exposure(int index){
 V tangent=road(S).z;
 float inv=485/max(.5f,tangent.dot(F));
 float cx=clamp(W*.5f+inv*tangent.dot(R),70.f,W-70.f);
 float cy=clamp(H*.5f-inv*tangent.dot(U),62.f,H-52.f);
 float burst=.62f+.32f*jump(S)+.2f*sinf(secondsNow*3);
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  int i=y*W+x;
  float radius=abs(x-W/2)/384.f+abs(y-H/2)/390.f;
  float gain=min(.34f,(.048f+depth[i]*.72f)*(.27f+radius*.8f+burst*.32f));
  // Inverse camera depth. Limit the streak length smoothly from 15 m to 5 m.
  float nearWeight=ease((depth[i]-1.f/15)*7.5f);
  float span=max(abs(cx-x),abs(cy-y));
  float limit=34.f-27.f*nearWeight;
  gain=min(gain*(1-.79f*nearWeight),limit/max(1.f,span));
  int dx=(cx-x)*gain*4096,dy=(cy-y)*gain*4096;
  int px=x*65536+32768,py=y*65536+32768;
  unsigned rb=0,g=0;
  for(int m=0;m<16;m++,px+=dx,py+=dy){
   int sample=(py>>16)*W+(px>>16);
   // Keep the side of a car or a pedestrian from smearing into the street.
   float difference=abs(depth[sample]-depth[i]);
   unsigned c=pix[difference>.22f*depth[i]+.007f ? i : sample];
   rb+=c&0xff00ff;g+=c&0xff00;
  }
  blurred[i]=((rb>>4)&0xff00ff)|((g>>4)&0xff00);
 }
 // Tapered lines travel outwards, never crossing the foreground silhouette.
 for(int i=1;i<=185;i++){
  float a=rand1(i*317)*6.28318f;
  float t=fmodf(rand1(i*511)+secondsNow*(1.9f+rand1(i)*2),1.f);
  float r=125+470*t,dx=cosf(a),dy=sinf(a)*.69;
  int len=32+rand1(i*719)*161;
  for(int j=0;j<len;j++){
   int x=cx+dx*(r+j),y=cy+dy*(r+j);
   if(x<0||y<0||x>=W||y>=H)continue;
   float alpha=sat((abs(x-384)+abs(y-216)*1.3-152)/248)*(.14+.24*burst)*sinf(j*3.14159f/len);
   int pos=y*W+x;
   blurred[pos]=blend(blurred[pos],i%4?0xfff9db:0x162448,alpha);
  }
 }
}
