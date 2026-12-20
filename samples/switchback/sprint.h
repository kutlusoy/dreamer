#include "skin.h"
// Athletic proportions, metres. Each foot describes a complete stride.
// During stance its longitudinal offset cancels the 9.6 m/s camera course speed.
struct Step {float reach,lift;};
Step foot(float q){
 const Step keys[]={{.32,.1},{-.028,.1},{-.376,.1},{-.648,.235},
  {-.73,.35},{-.71,.58},{-.47,.74},{-.13,.71},{.19,.56},
  {.48,.39},{.61,.26},{.53,.168},{.32,.1}};
 float u=q*12; int i=min(11,int(u));u-=i;
 return {keys[i].reach*(1-u)+keys[i+1].reach*u,keys[i].lift*(1-u)+keys[i+1].lift*u};
}
void sprint(){
 Frame f=road(S);
 float x=lane(S),j=jump(S),air=ease(j*1.35),p=secondsNow*14.45133f;
 float tilt=clamp(.17f*(lane(S+2)-lane(S-2))+.66f*(road(S+2).z-road(S-2).z).dot(f.x),-.38f,.38f);
 float h=.895f+j-.063f*cosf(2*p-1.11f)*(1-air);
 float twist=.18f*sinf(p-2.45f);
 V D=f.z, X=f.x;
 V hip=f(x,h),up=(Y+X*tilt+D*(.75+.21*air)).unit();
 V shoulder=hip+up*.558;
 V side=(X+D*twist-Y*tilt).unit(),rear=cross(up,side).unit();
 const C hair=0x251d3c,skin=0xffbc92,red=0xe62541,dark=0x1b1935,teal=0x136e83;
 for(int i=0;i<24;i++){
  float a=i*.2617994,b=a+.2617994;
  quad(f(x,.016),f(x+.37*cosf(a),.016,.53*sinf(a)),f(x+.37*cosf(b),.016,.53*sinf(b)),f(x,.016),0x393e59);
 }
 for(int k:{-1,1}){
  float q=fmodf(secondsNow*2.3f+(k>0?.5f:0),1.f);
  Step g=foot(q);
  float z=g.reach*(1-air)+(k>0?.45:-.64)*air;
  float y=g.lift*(1-air)+(k>0?.56:.4)*air;
  V a=hip+X*(k*.096);
  V ankle=f(x+k*(.109+.05*air),j+y,z);
  // Solve the knee on the forward side of the hip–ankle line.
  V line=ankle-a;
  float length=sqrtf(line.dot(line));
  V axis=line.unit(),bend=(D-axis*axis.dot(D)).unit();
  V knee=a+line*.5+bend*sqrtf(max(0.f,.46f*.46f-length*length*.25f));
  V thigh=knee-a,shin=ankle-knee;
  loft(a,thigh,X,{
    {-.13,.065,.09,0,dark},{.07,.116,.135,0,dark},
    {.21,.119,.133,.008,0x353853},{.38,.111,.113,.013,0x222141},
    {.41,.112,.114,.013,teal},{.43,.111,.113,.013,mint},
    {.46,.109,.111,.013,dark},{.64,.089,.092,.014,0x353455},
    {.84,.074,.073,.009,0x393859},{1,.064,.067,0,0x333354}});
  ball(knee,.065,.069,0x272846,12);
  loft(knee,shin,X,{
    {0,.065,.066,0,dark},{.14,.066,.074,-.005,0x292a4d},
    {.31,.073,.083,-.012,0x363855},{.46,.064,.072,-.011,0x393b56},
    {.58,.054,.057,-.009,0x303155},{.61,.056,.06,-.008,cream},
    {.66,.054,.057,-.007,red},{.71,.05,.054,-.005,cream},
    {.74,.049,.051,-.004,red},{.91,.039,.043,0,cream},{1,.044,.047,0,cream}});
  float pitch=clamp((y-.1f)*3.2f,0.f,1.32f);
  V toeDir=D*cosf(pitch)-Y*sinf(pitch),sole=Y*cosf(pitch)+D*sinf(pitch);
  V heel=ankle-toeDir*.069, toe=ankle+toeDir*.184;
  tube(heel,toe,.069,.061,red,16);
  tube(heel-sole*.042,toe-sole*.044,.069,.071,cream,14,.68);
  tube(heel-sole*.071,toe-sole*.068,.058,.061,dark,12,.51);
  ball(heel,.068,.071,red,12);ball(toe-sole*.025,.058,.049,cream,10);
  for(int m=0;m<4;m++)tube(heel+toeDir*(m*.049)-sole*.085-X*.048,heel+toeDir*(m*.049)-sole*.085+X*.048,.008,.008,0xff7965,5);
  tube(heel-D*.04+Y*.04,heel-D*.04-Y*.03,.027,.02,cream,6);
 }
 // Layered windbreaker with contrasting yoke, waistband and reflective seams.
 loft(hip,up,side,{
  {-.105,.171,.124,0,dark},{-.02,.199,.144,.012,navy},
  {.055,.194,.143,.011,navy},{.058,.201,.15,.011,red},
  {.083,.196,.149,.01,0xbe173b},{.11,.184,.146,.008,red},
  {.124,.185,.147,.008,cream},{.19,.166,.134,.004,0xe83248},
  {.213,.172,.14,.006,0xb92741},{.239,.158,.131,.008,coral},
  {.302,.157,.137,.004,0xec2444},{.4,.187,.153,0,coral},
  {.47,.204,.156,0,red},{.508,.223,.142,0,cream},
  {.54,.221,.127,0,teal},{.58,.192,.104,0,cream},
  {.61,.11,.081,0,cream},{.632,.083,.073,0,red}});
 for(int k:{-1,1}){
  V a=shoulder+side*(k*.19f);
  float phase=k*cosf(p+1.23f);
  float swing=phase*(1-air)+(k>0?-1:1)*air;
  // Forward knee and opposite hand lead together. Rear elbow drives back.
  float upper=-.49f+swing*1.12f;
  float fore=upper+1.48f+air*.1f;
  V b=a+D*(.305*sinf(upper))-Y*(.305*cosf(upper))+X*(k*(.083+.135*air));
  V wrist=b+D*(.276*sinf(fore))-Y*(.276*cosf(fore))+X*(k*(.024-.093*swing));
  V elbow=b-a;
  loft(a,elbow,X,{
   {-.19,.021,.022,0,cream},{-.115,.076,.073,0,cream},
   {.035,.092,.095,0,cream},{.25,.085,.088,0,red},
   {.34,.078,.078,0,cream},{.405,.074,.077,0,teal},
   {.46,.072,.076,0,red},{.6,.067,.071,.003,skin},
   {.84,.054,.057,.003,skin},{1,.052,.054,0,skin}});
  ball(b,.054,.053,skin,10);
  loft(b,wrist-b,X,{{0,.052,.052,0,skin},{.22,.058,.059,0,skin},
    {.49,.046,.048,0,skin},{.9,.031,.033,0,skin},{1,.035,.034,0,skin}});
  tube(b+(wrist-b)*.69,wrist,.047,.039,dark,12);
  tube(b+(wrist-b)*.75,b+(wrist-b)*.83,.046,.045,mint,10);
  V hand=wrist+(wrist-b)*.18;
  ball(hand,.052,.059,navy,10);
  for(int digit=0;digit<4;digit++)ball(hand+X*(k*.023)+Y*(.017*digit-.028)+D*.032,.017,.017,skin,6);

 }
 auto patch=[&](float x,float y,float w,float h,float z,C color){
  V a=hip+up*y+side*x+rear*z;
  quad(a,a+side*w,a+side*w+up*h,a+up*h,color);
 };
 patch(-.116,.201,.232,.235,.174,cream);
 patch(-.081,.24,.033,.154,.18,navy);
 patch(-.027,.36,.107,.034,.18,navy);
 patch(.049,.24,.031,.144,.18,navy);
 V head=shoulder+Y*.197+D*.134;
 tube(shoulder,head,.074,.071,skin,14);
 ball(head+D*.04,.129,.17,skin,18);
 loft(head,Y,X,{{-.122,.102,.113,.038,hair},{-.052,.142,.156,.025,hair},
   {.04,.151,.166,.018,0x2d2141},{.101,.142,.15,.014,0x402c53},
   {.128,.129,.135,.011,0x59416e},{.162,.103,.106,.005,0x39274a},
   {.19,.057,.058,0,0x322341},{.199,.001,.001,0,hair}});
 for(int k:{-1,1}){
  V ear=head+X*(k*.143);
  ball(ear,.047,.059,cream,12);ball(ear+X*(k*.023),.036,.047,mint,12);
  for(int m=0;m<3;m++)tube(ear+Y*.085+D*(.05*m),ear-Y*(.18-.029*m)-D*(.12-.06*m),.041,.001,0x372446,10);
 }
 V tie=head+Y*.144-D*.114;
 ball(tie,.067,.069,coral,12);
 // Overlapping tapered locks with delayed waves and two trailing ribbons.
 for(int m=-8;m<=8;m++){
  V last=tie;float w=m*.125f;
  for(int n=1;n<=10;n++){
   float b=n*.1f;
   V end=tie+X*(b*(w*.125+.157*sinf(.5*p-3*b)-tilt*.46))
    +Y*(.14*sinf(b*3.13)-.28*b+.081*b*sinf(p*2-5*b)+w*.09*b+.03*sinf(w*9)*b)-D*(b*(.81-.14*w*w+.05*sinf(9*w)));
   tube(last,end,.083*(1-b)+.009,.083*(1-b)+.003,m%4==0?0x573352:m%3?hair:0x39224d,8);last=end;
  }
 }
 for(int k:{-1,1}){
  V last=tie;
  for(int n=1;n<=16;n++){
   float b=n/16.f;
   V end=tie-D*(b*(.88+.12*k))+X*(b*(k*.25+.139*sinf(p-5*b)-.47*tilt))+Y*(b*(.12*sinf(p*2-6*b)-.07));
   tube(last,end,.019,.016,k>0?coral:0xffbd4d,5);last=end;
  }
 }
}
