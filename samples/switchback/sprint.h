// Athletic proportions, metres. Each foot describes a complete stride.
// During stance its longitudinal offset cancels the 6.8 m/s camera course speed.
struct Step {float reach,lift;};
Step foot(float q){
 const Step keys[]={{.31,.1},{.027,.1},{-.257,.1},{-.54,.167},
  {-.73,.35},{-.71,.58},{-.47,.74},{-.13,.71},{.19,.56},
  {.48,.39},{.61,.26},{.53,.168},{.31,.1}};
 float u=q*12; int i=min(11,int(u));u-=i;
 return {keys[i].reach*(1-u)+keys[i+1].reach*u,keys[i].lift*(1-u)+keys[i+1].lift*u};
}
void sprint(){
 Frame f=road(S);
 float x=lane(S),j=jump(S),air=ease(j*1.35),p=secondsNow*12.56637f;
 float tilt=clamp(.17f*(lane(S+2)-lane(S-2))+.66f*(road(S+2).z-road(S-2).z).dot(f.x),-.38f,.38f);
 float h=.918f+j-.066f*cosf(2*p-1.11f)*(1-air);
 float twist=.18f*sinf(p-2.45f);
 V D=f.z, X=f.x;
 V hip=f(x,h),up=(Y+X*tilt+D*(.66+.23*air)).unit();
 V shoulder=hip+up*.558;
 V side=(X+D*twist-Y*tilt).unit(),rear=cross(up,side).unit();
 const C hair=0x251d3c,skin=0xffbc92,red=0xe62541,dark=0x1b1935,teal=0x136e83;
 for(int i=0;i<24;i++){
  float a=i*.2617994,b=a+.2617994;
  quad(f(x,.016),f(x+.37*cosf(a),.016,.53*sinf(a)),f(x+.37*cosf(b),.016,.53*sinf(b)),f(x,.016),0x393e59);
 }
 for(int k:{-1,1}){
  float q=fmodf(secondsNow*2+(k>0?.5f:0),1.f);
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
  tube(a,knee,.108,.066,0x292d51,16);
  tube(a,a+thigh*.46,.127,.106,dark,16);
  tube(a+thigh*.39,a+thigh*.435,.113,.109,teal,14);
  tube(a+X*(k*.122),a+thigh*.44+X*(k*.105),.014,.01,mint,7);
  ball(knee,.067,.07,dark,12);
  tube(knee,knee+shin*.31,.064,.076,0x333258,14);
  tube(knee+shin*.31,ankle,.076,.036,0x333258,14);
  tube(knee+shin*.55,ankle,.065,.044,cream,12);
  for(float t:{.59f,.69f})tube(knee+shin*t,knee+shin*(t+.05),.068-.026*(t-.55),.064,red,12);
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
 tube(hip-Y*.074,hip+up*.16,.203,.147,dark,18,.74);
 tube(hip+up*.02,hip+up*.21,.19,.153,red,20,.84);
 tube(hip+up*.20,shoulder,.155,.224,coral,20,.76);
 tube(hip+up*.02,hip+up*.07,.193,.192,teal,18,.85);
 tube(shoulder-up*.071,shoulder+up*.07,.23,.139,cream,20,.73);
 tube(shoulder,shoulder+up*.11,.128,.088,red,16);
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
  ball(a,.095,.102,cream,12);
  tube(a,b,.092,.057,red,14);
  tube(a+elbow*.13,a+elbow*.36,.093,.083,cream,14);
  tube(a+elbow*.36,a+elbow*.42,.084,.08,teal,14);
  ball(b,.06,.062,skin,10);tube(b,wrist,.058,.034,skin,14);
  tube(b+(wrist-b)*.69,wrist,.047,.039,dark,12);
  tube(b+(wrist-b)*.75,b+(wrist-b)*.83,.046,.045,mint,10);
  V hand=wrist+(wrist-b)*.18;
  ball(hand,.052,.059,navy,10);
  for(int digit=0;digit<4;digit++)ball(hand+X*(k*.023)+Y*(.017*digit-.028)+D*.032,.017,.017,skin,6);
  tube(hip+up*.09+side*(k*.178),shoulder-up*.08+side*(k*.212),.012,.013,cream,6);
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
 ball(head+Y*.031-D*.025,.155,.185,hair,24);
 for(int k:{-1,1}){
  V ear=head+X*(k*.143);
  ball(ear,.047,.059,cream,12);ball(ear+X*(k*.023),.036,.047,mint,12);
  for(int m=0;m<3;m++)tube(ear+Y*.085+D*(.05*m),ear-Y*(.18-.029*m)-D*(.12-.06*m),.041,.001,0x372446,10);
 }
 V tie=head+Y*.144-D*.114;
 ball(tie,.067,.069,coral,12);
 // Overlapping tapered locks with delayed waves and two trailing ribbons.
 for(int m=-5;m<=5;m++){
  V last=tie;float w=m*.2f;
  for(int n=1;n<=10;n++){
   float b=n*.1f;
   V end=tie+X*(b*(w*.125+.157*sinf(.5*p-3*b)-tilt*.46))
    +Y*(.14*sinf(b*3.13)-.28*b+.081*b*sinf(p*2-5*b)+w*.07*b)-D*(b*(.81-.14*w*w+.05*sinf(9*w)));
   tube(last,end,.083*(1-b)+.009,.083*(1-b)+.003,m%3==0?0x4e3059:hair,8);last=end;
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
