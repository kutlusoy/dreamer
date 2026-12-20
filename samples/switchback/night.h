// Street lighting and planar wet-road reflections for the night cut.
bool mirrorPass=false,casting=false;
C reflection[N];
float mask[N],temp[N],soft[N],lightWeight;
V lamp;
C addLight(C c,C glow,float amount){
 auto ch=[&](int bit){return min(255,((c>>bit)&255)+int(((glow>>bit)&255)*amount));};
 return ch(16)*65536+ch(8)*256+ch(0);
}
C neon(C c){
 if(c==0xffdb9f)return 0xffc971;
 if(c==0x78acbf)return 0x265083;
 if(c==0xfff3d9)return 0x94ddff;
 if(c==0xffcd6b)return 0xffab4b;
 if(c==0x536079||c==0x885f61)return 0x1e2143;
 if(c==0xf65245)return 0xff325c;
 if(c==0x393e59)return c;
 return blend(c,0x080c2a,.77);
}
V castPoint(V p){
 V q=lamp+(p-lamp)*(lamp.y/(lamp.y-p.y));
 q.y=.018;
 return project(q);
}
void filterMask(float *from,float *to,int radius,int stride){
 int size=stride==1?W:H;
 for(int k=0;k<N/size;k++){
  int base=stride==1?k*W:k;
  auto get=[&](int n){return from[base+clamp(n,0,size-1)*stride];};
  float sum=0;
  for(int n=-radius;n<=radius;n++)sum+=get(n);
  for(int n=0;n<size;n++){
   to[base+n*stride]=sum/(2*radius+1);
   sum+=get(n+radius+1)-get(n-radius);
  }
 }
}
void shine(){
 for(int i=0;i<N;i++){
  int c=pix[i];mask[i]=max(0, max({c>>16,(c>>8)&255,c&255})-151)/104.f;
 }
 filterMask(mask,temp,6,1);filterMask(temp,soft,6,W);
 filterMask(soft,temp,10,1);filterMask(temp,mask,10,W);
 for(int i=0;i<N;i++)pix[i]=addLight(pix[i],(pix[i]>>16)>(pix[i]&255)?0xff377e:0x419eff,.34*soft[i]+.57*mask[i]);
}
void wet(){
 for(int y=1;y<H;y++)for(int x=0;x<W;x++){
  int i=y*W+x;
  if(depth[i]<=0)continue;
  float ray=F.y+((x-W/2)*R.y-(y-H/2)*U.y)/485;
  float h=cam.y+ray/depth[i];
  if(abs(h)>.025f)continue;
  float noise=rand1(y*1831+x/11);
  int row=clamp(y+int((noise-.5)*17),0,H-1);
  int col=clamp(x+int(5*(rand1(i)-.5)),0,W-1);
  C image=reflection[row*W+col];
  pix[i]=addLight(pix[i],image,.18f+.36f*noise);
  float q=(x-384)*.0026f;
  pix[i]=addLight(pix[i],q<0?0x278eff:0xff358a,.08+.14*q*q);
 }
}
