// Contoured mesh sections in the moving reference frame of each bone.
struct Section {float t,width,thickness,offset; C dye;};
void loft(V origin,V axis,V across,initializer_list<Section> sections){
 V normal=axis.unit(),z=cross(normal,across).unit(),x=cross(z,normal);
 constexpr int n=24;
 V ring[n],old[n];
 bool first=true;
 for(auto row:sections){
  for(int m=0;m<n;m++){
   float phi=m*6.283185f/n;
   ring[m]=origin+axis*row.t+x*(row.width*cosf(phi))+z*(row.offset+row.thickness*sinf(phi));
  }
  if(!first)for(int m=0;m<n;m++){
   int k=(m+1)%n;
   V mid=(ring[m]+ring[k]+old[m]+old[k])*.25;
   V g=cross(ring[k]-ring[m],ring[m]-old[m]).unit();
   float l=g.dot({-.61,.72,-.31});
   float edge=1-abs(g.dot((cam-mid).unit()));
   float shadow=.17-.15*l+(l<-.08?.23:0);
   C c=shade(row.dye,shadow);
   if(l>.54)c=blend(c,0xffedcd,.25*(l-.45));
   if(edge>.68&&g.y>-.36)c=blend(c,0xffdbac,(edge-.68)*1.45);
   quad(old[m],ring[m],ring[k],old[k],c);
  }
  copy(ring,ring+n,old);first=false;
 }
}
