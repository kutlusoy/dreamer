// A pair of canted, hollow drive vanes around a swept central spine.
void ship(){
 part({.08,0,0},2.4,.29,.45,0);
 part({1.02,-.04,0},1.68,.22,.93,1);
 part({1.23,-.09,0},1.31,.24,.77,1);
 part({1.29,-.21,0},1.04,.16,.53,2);
 part({1.31,-.27,0},.96,.14,.49,1);
 part({1.14,-.38,0},.46,.092,.27,2);
 part({1.14,-.415,0},.42,.073,.25,0);
 part({-.57,-.19,0},1.63,.18,.21,3);
 part({-1.08,-.28,0},1.11,.092,.135,4);
 for(int sign:{-1,1}){
  float s=sign;
  part({.12,.018,s*.52f},1.02,.12,.43,0);
  part({.32,-.04,s*.66f},.84,.086,.32,3);
  part({.44,-.086,s*.76f},.66,.044,.18,4);
  part({-.1,.01,s*.76f},.69,.175,.24,0);
  part({-.06,.012,s*.804f},.69,.09,.246,2);
 }
}
// Intersect a circular tube in scaled coordinates. Bound each march by a sphere.
bool vanes(V o,V d,float &dist,V &normal,int &mat){
 bool found=false;
 for(float s:{-1.f,1.f}){
  auto local=[s](V p){return V{p.x/1.49f,(.82f*p.y-.572f*s*p.z)/.79f,(.572f*s*p.y+.82f*p.z)/.78f};};
  V a=local(o-V{-1.36,-.09,s*.88f}),b=local(d);
  float speed=sqrtf(b.dot(b));b=b*(1/speed);
  float mid=-a.dot(b),disc=mid*mid-a.dot(a)+1.4f;
  if(disc<=0)continue;
  float end=min(mid+sqrtf(disc),dist*speed);
  for(float t=max(.003f,mid-sqrtf(disc)),j=0;t<end&&j<60;j++){
   V p=a+b*t;
   float r=hypotf(p.x,p.y),dr=r-1;
   float step=hypotf(dr,p.z)-.145f;
   if(step<.00035f){
    float u=dr/r;
    V g={p.x*u/1.49f,p.y*u/.79f,p.z/.78f};
    normal=V{g.x,.82f*g.y+.572f*s*g.z,-.572f*s*g.y+.82f*g.z}.unit();
    mat=dr<-.075?4:(fabsf(dr)<.043?2:7);
    dist=t/speed;found=true;break;
   }
   t+=step;
  }
 }
 return found;
}
