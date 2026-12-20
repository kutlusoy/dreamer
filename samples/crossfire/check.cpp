#define main movie
#include "duel.cpp"
#undef main
int main(){
 int errors=0;
 for(float cue:cues){
  t=cue;choreograph();
  for(int k=0;k<2;k++){
   V d=tip[k]-blade[k],a=strike-blade[k];
   V e=a-d*sat(a.dot(d)/d.dot(d));
   if(e.dot(e)>.00001){cerr<<cue<<" "<<k<<" "<<sqrtf(e.dot(e))<<endl;errors++;}
  }
 }
 return errors!=0;
}
