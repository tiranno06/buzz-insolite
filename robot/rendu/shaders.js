// (22/12) SCÈNES SPECTACULAIRES validées par l'auteur : programmes de dessin (GLSL, écrits par le robot, rien d'emprunté).
// Une scène = une fonction du temps SEULEMENT (uniform t) : même image sur chaque machine. Pilotées par spectacle.js.
//   ESP : la nuit vue de l'espace (carte aux vraies frontières) et le duel (deux camps sous l'orage)
//   BAT : la bataille vue du ciel · VIL : la ville qui pousse / le volcan · NAV : seuls sur l'océan · TPS : le tunnel du temps
//   LUN : la Lune qui se déchire · SOL : le Soleil qui s'éteint · FOS : la descente · POST : lueur, couleurs, grain
export const COM=`#version 300 es
precision highp float;precision highp sampler2D;out vec4 O;
uniform vec2 R;uniform float t;uniform vec3 ro,ta;uniform float fo;uniform vec4 a,b;uniform sampler2D N,T1,T2,T3;
#define S(x,y,z) smoothstep(x,y,z)
float h1(float x){return fract(sin(x*127.1)*43758.5453);}float h2(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float n(vec2 p){return textureLod(N,p/256.,0.).r;}
float fb(vec2 p){float s=0.,w=.5;for(int i=0;i<5;i++){s+=w*n(p);p=mat2(1.6,1.2,-1.2,1.6)*p+17.3;w*=.5;}return s;}
float fb3(vec2 p){float s=0.,w=.5;for(int i=0;i<3;i++){s+=w*n(p);p=mat2(1.6,1.2,-1.2,1.6)*p+17.3;w*=.5;}return s/.875;}
vec3 dir(vec2 u){vec3 f=normalize(ta-ro),r=normalize(cross(f,vec3(0,1,0))),v=cross(r,f);return normalize(u.x*r+u.y*v+fo*f);}
float etin(vec2 u,float d,float v){float s=0.;for(int i=0;i<4;i++){float f=float(i),k=7.+f*5.;vec2 p=u*k+vec2(sin(t*.7+f)*.5+f*3.1,-t*(v+f*.6));p.x+=.35*sin(p.y*.8+f*2.);vec2 c=floor(p);float r=h2(c+f*7.);if(r>1.-d){vec2 q=fract(p)-.5-.3*vec2(sin(r*90.),cos(r*70.));q.y*=.55;s+=S(.075,.0,length(q))*(.4+.6*sin(t*9.+r*60.));}}return max(s,0.);}
vec3 etoil(vec2 u){vec2 c=floor(u*70.);float r=h2(c);vec2 q=fract(u*70.)-.5-.35*vec2(sin(r*50.),cos(r*80.));return vec3(1.,.95,.88)*step(.955,r)*S(.13,.0,length(q))*(.5+.5*sin(t*2.+r*99.));}
`;
// La nuit vue de l'espace (M = 0) et le duel (M = 1). La carte est un carré (0-1) découpé dans la vraie carte du monde :
//   TH : relief réel (r) et distance à la côte (g) · TA / TB : territoires avant / après (couleur + distance à la frontière)
//   TC : ordre dans lequel chaque point change de camp (r) et s'il change (g) · a.x : avancée du changement · a.z : finesse
export const ESP=COM+`
uniform int M;uniform sampler2D TH,TA,TB,TC;uniform vec2 ce;uniform vec4 fr;
float terre_(float g){return S(.485,.53,g);}
float H(vec2 p,out vec4 A){A=textureLod(TH,p,0.);float y=A.r*A.r*6.5*fr.y+.0016*S(.48,.54,A.g);vec2 q=p-ce;return y-dot(q,q)*fr.z;}
// points de lumière : des villes tirées au hasard (toujours les mêmes), plus serrées dans les plaines et près des côtes
float vil(vec2 p,float f,float seuil){vec2 c=floor(p*f),q=fract(p*f)-.5;float s=0.;for(int j=-1;j<2;j++)for(int i=-1;i<2;i++){vec2 g=vec2(i,j);float r=h2(c+g+f);if(r<seuil)continue;vec2 o=.34*vec2(sin(r*917.),cos(r*533.));float d=length(g+o-q);float gr=pow((r-seuil)/(1.-seuil),3.);s+=exp(-d*d*mix(150.,26.,gr))*(.35+1.5*gr)+.10*gr*exp(-d*7.);}return s;}
void main(){vec2 u=(gl_FragCoord.xy*2.-R)/R.x;u.y-=fr.w;vec3 rd=dir(u);vec3 L=normalize(vec3(-.65,.38,-.55));
 vec3 ciel=vec3(.002,.004,.012);if(M==1)ciel=vec3(.006,.009,.020)+b.x*vec3(.10,.14,.26);
 float yM=6.6*fr.y+.004,s=ro.y>yM?(yM-ro.y)/min(rd.y,-1e-4):0.,mi=9.;vec3 col=ciel,glow=vec3(0);vec4 A;float hh=0.;bool hit=false;vec3 p=ro;float ech=length(ta-ro);
 if(s>=0.)for(int i=0;i<130;i++){p=ro+rd*s;if(s>ech*5.+1.||(p.y>yM+.001&&rd.y>0.)||p.y<-1.4)break;hh=H(p.xz,A);float d=p.y-hh;mi=min(mi,d/s);if(d<.00055*s){hit=true;break;}s+=max(d*.55,.0011*s);}
 if(hit){vec2 e=vec2(.0010+.0009*s,0);vec4 z;float h0=hh,hx=H(p.xz+e.xy,z)-h0,hz=H(p.xz+e.yx,z)-h0;vec2 q=p.xz-ce;vec3 N0=normalize(vec3(-(hx+2.*q.x*fr.z*e.x)*1.9,e.x,-(hz+2.*q.y*fr.z*e.x)*1.9));
  float te_=terre_(A.g),dif=max(dot(N0,L),0.),g=fb(p.xz*620.*a.z),alt=A.r*A.r*6.5;
  vec4 X=textureLod(TA,p.xz,0.),Y=textureLod(TB,p.xz,0.),C=textureLod(TC,p.xz,0.);float m=S(-.03,.03,a.x-C.r);m=mix(S(0.,1.,a.x),m,step(.5,C.g));
  float iX=S(.495,.515,X.a),iY=S(.495,.515,Y.a),in_=mix(iX,iY,m)*te_;vec3 ca=mix(X.rgb,Y.rgb,m);ca=mix(ca,(X.rgb*iX*(1.-m)+Y.rgb*iY*m)/max(iX*(1.-m)+iY*m,.01),step(.01,iX*(1.-m)+iY*m));
  float dX=(X.a-.5)*2.,dY=(Y.a-.5)*2.,bord=mix(iX*exp(-dX*dX*900./a.z/a.z),iY*exp(-dY*dY*900./a.z/a.z),m)*S(.02,.25,length(ca));float halo=max(mix(S(-.30,0.,dX)*(1.-iX),S(-.30,0.,dY)*(1.-iY),m),0.);
  float fro=C.g*exp(-pow((a.x-C.r)*13.,2.))*step(.001,a.x)*step(a.x,1.05)*te_;
  vec2 w=p.xz*900.*a.z;vec3 Ns=normalize(vec3(n(w+t*3.)-.5,2.6,n(w*1.1-t*2.6+40.)-.5));vec3 rf=reflect(rd,Ns);
  vec3 alb=mix(vec3(.040,.050,.080),vec3(.080,.086,.115),g)*(1.+.9*S(.6,3.5,alt));vec3 te=alb*(dif*vec3(.45,.60,1.)*.74+.10);vec3 me=vec3(.002,.005,.014)+vec3(.0,.010,.024)*S(.30,.5,A.g)+vec3(.3,.45,.8)*pow(max(dot(rf,L),0.),40.)*.10;
  float peu=S(2.6,.5,alt)*(.45+.75*S(.72,.52,A.g))*S(.25,.62,fb(p.xz*9.*a.z+3.)+.18);
  float pul=.75+.5*S(.55,.9,n(p.xz*130.*a.z+vec2(-t*1.7,t*.6)));vec3 em=vec3(0);
  if(M==0){float V=vil(p.xz,96.*a.z,.62)+.55*vil(p.xz+.37,230.*a.z,.55);float rt=pow(1.-abs(fb(p.xz*34.*a.z)*2.-1.),22.)+.6*pow(1.-abs(fb(p.xz*71.*a.z+9.)*2.-1.),20.);
   vec3 orr=mix(vec3(1.,.60,.20),ca,.30);em=in_*peu*(orr*V*2.0*pul+orr*rt*.30)+in_*ca*(.030+.05*g);em+=(1.-in_)*te_*peu*vec3(1.,.72,.42)*V*.10;
   em+=(ca*.8+vec3(.18,.06,.01))*bord*.85*te_+vec3(1.,.50,.16)*fro*(.25+.6*g)+ca*pow(halo,3.)*.035;me+=ca*pow(halo,3.)*.10;}
  else{float v=pow(1.-abs(fb(p.xz*96.*a.z+t*.15)*2.-1.),7.),bt=.82+.30*sin(t*2.4+ca.r*5.);em=in_*ca*(.10+v*.85+1.3*bord)*bt+vec3(1.,.95,.85)*fro*(.4+g)*.7;em+=in_*peu*mix(ca,vec3(1.),.35)*vil(p.xz,110.*a.z,.70)*.8;te=te*mix(1.,.55,in_)*(1.+2.6*b.x);me+=ca*pow(halo,3.)*.15+b.x*vec3(.02,.03,.055);}
  col=mix(me+em*.25*(1.-te_),te+em,te_);
  float nu=S(.50,.80,fb(p.xz*6.*sqrt(a.z)+vec2(t*.02,3.))+.12*fb3(p.xz*38.*sqrt(a.z))-.07);col=mix(col,(M==0?vec3(.085,.11,.17):vec3(.05,.06,.09)*(1.+7.*b.x))*(.6+.6*dif)+em*.14,nu*(M==0?.34:.42));
  vec2 bd=S(vec2(.0),vec2(.09),p.xz)*S(vec2(1.),vec2(.91),p.xz);col=mix(ciel+vec3(.002,.006,.016),col,bd.x*bd.y);
  col+=vec3(.10,.28,.75)*pow(1.-max(dot(-rd,normalize(vec3(q.x*fr.z*2.,1.,q.y*fr.z*2.))),0.),4.)*(M==0?.50:.22);}
 else{col=ciel+etoil(u*1.1)*(M==0?.8:.15);col+=vec3(.16,.42,1.)*exp(-max(mi,0.)*42.)*.50;}
 if(M==1){vec2 r=vec2(u.x*70.+u.y*8.,u.y*6.+t*15.);col+=vec3(.35,.45,.6)*step(.965,h2(vec2(floor(r.x),floor(r.y))))*S(.5,.0,abs(fract(r.x)-.5))*.075*(1.+3.*b.x);}
 O=vec4(col,1);}`;
export const LUN=COM+`
float V(vec2 p,out vec2 id){vec2 c=floor(p),f=fract(p);float d1=9.,d2=9.;for(int j=-1;j<2;j++)for(int i=-1;i<2;i++){vec2 g=vec2(i,j),o=vec2(h2(c+g),h2(c+g+31.7));float d=length(g+o-f);if(d<d1){d2=d1;d1=d;id=c+g;}else if(d<d2)d2=d;}return d2-d1;}
float cra(vec2 p){float s=0.;for(int k=0;k<4;k++){vec2 c=floor(p),f=fract(p);for(int j=-1;j<2;j++)for(int i=-1;i<2;i++){vec2 g=vec2(i,j);float r=h2(c+g+float(k)*13.);vec2 o=.5+.4*vec2(sin(r*40.),cos(r*70.));float R0=.10+.26*r,d=length(g+o-f)/R0;if(d<1.5&&r>.35)s+=(d<1.?(d*d-1.)*.8:0.)*.5+.32*exp(-pow((d-1.)*6.,2.));}p=p*2.13+5.7;s*=.72;}return s;}
vec3 lune(vec2 q,float br,out float al){float r=length(q);al=0.;vec2 id;vec3 c=vec3(0);float ex=1.+br*.55;vec2 p=q/ex;float bo=V(p*3.1+7.,id);float rr=length(p);if(rr<1.){float z=sqrt(1.-rr*rr);vec2 m=p/(1.+z*.65)*4.6+vec2(t*.012,0);float e=.02,c0=cra(m);vec3 No=normalize(vec3(p.x-(cra(m+vec2(e,0))-c0)*2.1,p.y-(cra(m+vec2(0,e))-c0)*2.1,z));float di=max(dot(No,normalize(vec3(-.62,.42,.62))),0.);float ma=S(.42,.62,fb(p*2.2+4.));c=mix(vec3(.80,.76,.70),vec3(.34,.33,.34),ma)*(.35+.75*fb(m*3.))*(di*.80+.012);al=S(1.,.985,rr);
  if(br>0.){float w=br*.62;float g=1.-S(w*.6,w*.6+.05,bo);vec3 lave=vec3(1.,.20,.025)*(1.5-br*.6)*(.4+n(p*60.+t*6.));c=mix(c,lave,(1.-S(w,w+.10,bo))*.9);c=mix(c,vec3(1.,.30,.06)*exp(-rr*2.2)*.9,g*S(.05,.3,br));al*=1.-g*S(.18,.6,br)*.92;c+=vec3(1.,.2,.03)*S(.86,1.,rr)*br*.5;}}
 return c;}
float sea(vec2 p){float s=0.,A=.34,f=.42;vec2 d=vec2(.8,.6);for(int i=0;i<5;i++){float w=n(p*f*2.2+t*1.3*d+float(i)*19.);float x=dot(p,d)*f+w*2.8-t*(1.3+float(i)*.35);s+=A*pow(1.-abs(sin(x)),1.7);d=mat2(.36,.93,-.93,.36)*d;A*=.50;f*=1.95;}return s*a.y;}
vec3 ciel(vec3 rd,bool reflet){vec3 c=mix(vec3(.10,.075,.11),vec3(.010,.016,.045),S(-.02,.6,rd.y));c+=vec3(.42,.13,.05)*exp(-max(rd.y,0.)*10.)*(.4+a.w*.7);if(!reflet)c+=etoil(rd.xy/rd.z*1.1)*S(.05,.4,rd.y);vec3 m=normalize(vec3(b.xy,1.));vec3 X=normalize(cross(vec3(0,1,0),m)),Y=cross(m,X);float k=dot(rd,m);vec2 q=vec2(dot(rd,X),dot(rd,Y))/max(k,.01)/a.x;q.y/=1.+a.z*.25;float al;vec3 l=vec3(0);if(k>0.&&length(q)<2.2){l=lune(q,a.z,al);c=mix(c,l,al*(1.-b.w));}float r=length(q);c+=(vec3(.42,.46,.60)*(1.-a.z)+vec3(1.,.34,.09)*a.z*1.5)*exp(-max(r-1.,0.)*3.2)*.13*step(0.,k)*(1.-b.w);
 if(a.z>0.){float an=atan(q.y,q.x);float rg=q.y+q.x*.42;for(int i=0;i<3;i++){float f=float(i);vec2 g=vec2(q.x*(9.+f*6.)/(1.+a.z)+t*(.4+f*.2),rg*(9.+f*6.));vec2 cc=floor(g);float h=h2(cc+f*3.);float lim=exp(-pow(rg/(.10+.40*a.z),2.))*S(4.6*a.z+.6,.9,abs(q.x));if(h<.30*a.z*lim+.0){float d=length(fract(g)-.5-.25*vec2(sin(h*90.),cos(h*60.)))/(.10+.30*h2(cc+8.));c=mix(c,mix(vec3(.55,.45,.38),vec3(1.,.38,.08)*1.9,h2(cc+2.)),S(1.,.6,d));}}}
 float nu=fb(vec2(atan(rd.x,rd.z)*7.+t*.05,rd.y*20.));c=mix(c,vec3(.035,.03,.045)+vec3(.35,.14,.07)*exp(-rd.y*14.),S(.50,.80,nu)*S(.26,.02,rd.y)*.85);return c;}
float phare(vec3 p){p-=vec3(-2.1,0,11.);float ro_=length((p-vec3(0,-1.6,0))*vec3(.62,1.,.62))-2.35+.55*(n(p.xz*7.+p.y*5.)-.5);float r=length(p.xz);float to=max(r-(.34-.035*p.y),abs(p.y-2.4)-2.0);to=min(to,max(r-.40,abs(p.y-4.42)-.05));float la=max(r-.20,abs(p.y-4.75)-.32);float t0=max(r-.30+(p.y-5.05)*.7,abs(p.y-5.2)-.2);return min(min(ro_,to),min(la,t0));}
void main(){vec2 u=(gl_FragCoord.xy*2.-R)/R.x;vec3 rd=dir(u);vec3 c=ciel(rd,false);float s=.4;bool ht=false,ph=false;vec3 p;
 for(int i=0;i<95;i++){p=ro+rd*s;float d=(p.y-b.z)-sea(p.xz);float q=phare(p);if(q<.012){ph=true;break;}if(d<.004*s){ht=true;break;}s+=min(max(d*.55,.012),q*.8);if(s>70.||(rd.y>.35&&p.y>7.))break;}
 vec3 mL=normalize(vec3(b.xy,1.));vec3 lu=mix(vec3(.42,.47,.62),vec3(.95,.32,.09),a.z)*(1.-.93*b.w);
 if(ht){float e=.03+s*.006;float h0=sea(p.xz);vec3 No=normalize(vec3(h0-sea(p.xz+vec2(e,0)),e*1.3,h0-sea(p.xz+vec2(0,e))));vec3 r=reflect(rd,No);r.y=abs(r.y);float f=.02+.98*pow(1.-max(dot(-rd,No),0.),5.);vec3 q=vec3(.006,.022,.032)+vec3(.02,.09,.10)*pow(h0/max(a.y*.8,.01),2.)*.5;q+=ciel(r,true)*f+lu*pow(max(dot(r,mL),0.),26.)*.55;float ec=S(.62,.95,h0/(a.y*.72)+.35*(n(p.xz*22.+t)-.5));q+=vec3(.5,.55,.6)*ec*.38*(.4+a.w);c=mix(q,c,S(25.,70.,s));}
 if(ph){vec3 g;float e=.01;g=normalize(vec3(phare(p+vec3(e,0,0))-phare(p-vec3(e,0,0)),phare(p+vec3(0,e,0))-phare(p-vec3(0,e,0)),phare(p+vec3(0,0,e))-phare(p-vec3(0,0,e))));bool roc=p.y<.55;vec3 al=roc?vec3(.05,.045,.045):mix(vec3(.75,.72,.68),vec3(.5,.05,.04),step(.5,fract(p.y*.62)));c=al*(.05+max(dot(g,mL),0.)*lu*.8+.35*pow(max(1.+dot(g,rd),0.),3.)*lu);if(p.y>4.48&&p.y<5.04)c=vec3(1.,.8,.45)*2.6;}
 {vec3 q=vec3(-2.1,4.75,11.)-ro;float d=length(cross(rd,normalize(q)));c+=vec3(1.,.72,.35)*(.0016/(d*d+.0012))*.35;float an=t*1.5;vec3 bd=vec3(cos(an),-.02,sin(an)*.5);for(int i=1;i<16;i++){vec3 w=q+bd*float(i)*.8;float k=length(cross(rd,normalize(w)));c+=vec3(1.,.75,.4)*.0035*exp(-k*k*2600./(1.+float(i)*.5))/(.3+float(i)*.06)*6.;}}
 c+=vec3(1.,.42,.12)*etin(u,.09*a.z,-1.7)*1.5;c+=vec3(.5,.55,.62)*step(.985,h2(floor(vec2(u.x*60.+u.y*22.,u.y*5.+t*16.))))*.05*a.w;O=vec4(c,1);}`;
export const SOL=COM+`
uniform int M;
float mt(vec2 p){float r=fb(p*1.15+3.)*1.0;float v=pow(1.-abs(fb3(p*2.1+20.)*2.-1.),2.);float d=length(p-vec2(0.,2.4));return (r*1.5+v*.95-1.18)*S(1.35,3.7,length((p-vec2(0.,1.6))*vec2(1.25,.55)))*1.5-.06;}
void main(){vec2 u=(gl_FragCoord.xy*2.-R)/R.x;vec3 c=vec3(0);
 if(M==0){vec2 q=u-vec2(0.,.12);q/=a.y;float r=length(q),L=a.x;c=etoil(u*.8+4.)*S(.3,-.1,L)+etoil(u*.8+4.)*.25;float an=atan(q.y,q.x);if(r<1.){float z=sqrt(1.-r*r);vec2 m=q/(1.+z*.55)*3.+vec2(t*.035,0);float f=fb(m*2.6+fb3(m*3.+t*.10)*1.7),g=pow(1.-abs(fb(m*5.+f*2.+t*.08)*2.-1.),5.);float mort=S(.0,.55,1.-L+(f-.5)*.9+(r-.6)*.5-.12);vec3 feu=mix(vec3(1.,.20,.015),vec3(1.,.76,.26),f*1.35-.15)*(.75+1.5*g)*(.5+.75*z)*1.5;vec3 cr=vec3(.012,.010,.011)*(z+.2)+vec3(1.,.13,.015)*g*1.3*S(-.15,.5,L+.10);c=mix(feu,cr,mort);}
  float ry=fb3(vec2(an*5.,r*1.3-t*.28))*.7+fb3(vec2(an*13.,r*2.-t*.5))*.45;c+=vec3(1.,.42,.10)*exp(-max(r-1.,0.)*(3.+4.*(1.-L)))*step(1.,r)*(.35+1.2*ry)*L*1.15;c+=vec3(1.,.35,.08)*exp(-abs(r-1.)*20.)*(.08+.7*L);
 }else{vec3 rd=dir(u);float L=a.x;vec3 su=normalize(vec3(.16,.42,1.));vec3 cj=mix(vec3(.40,.50,.60),vec3(.07,.21,.48),pow(max(rd.y,0.),.55))*L;vec3 cn=vec3(.006,.009,.02)+vec3(.012,.02,.045)*exp(-max(rd.y,0.)*5.);vec3 sk=cj+cn+etoil(rd.xy/max(rd.z,.1)*1.2)*S(.35,.0,L)*1.4;float bv=fb(vec2(rd.x/max(rd.z,.1)*2.+rd.y*3.,rd.y*7.)+vec2(t*.05,2.));sk+=vec3(.20,.17,.34)*pow(bv,3.)*1.5*S(.3,0.,L)*exp(-pow(rd.x*1.3-rd.y+.45,2.)*9.);float nb=S(.5,.78,fb(vec2(rd.x/(rd.y+.14)*1.3+t*.03,1.4/(rd.y+.14))));sk=mix(sk,vec3(1.,.97,.93)*L+cn,nb*S(.0,.2,rd.y)*.72*S(.02,.25,L));float sd=max(dot(rd,su),0.);sk+=vec3(1.,.82,.55)*(pow(sd,900.)*6.+pow(sd,30.)*.16)*L;
  float s=.02;bool h=false;vec3 p;for(int i=0;i<110;i++){p=ro+rd*s;float d=p.y-max(mt(p.xz),0.);if(d<.0018*s){h=true;break;}s+=max(d*.42,.004);if(s>13.||p.y>2.6)break;}
  c=sk;if(h){float m=mt(p.xz);vec2 e=vec2(.007+.004*s,0);if(m>0.){vec3 No=normalize(vec3(m-mt(p.xz+e.xy),e.x,m-mt(p.xz+e.yx)));float di=max(dot(No,su),0.),g=fb(p.xz*14.);float ge=a.y;vec3 al=mix(vec3(.07,.12,.035),vec3(.24,.21,.18),S(.16,.42,m+(1.-No.y)*.5));al=mix(al,vec3(.92,.95,1.),S(.50,.62,m+No.y*.2+g*.12-ge*.9));c=al*(.7+.5*g)*(di*vec3(1.7,1.45,1.15)*L+(.30*vec3(.55,.7,1.)*L+vec3(.010,.014,.028))*(.5+.5*No.y));}
   else{vec2 w=p.xz*vec2(38.,26.);vec3 No=normalize(vec3(n(w+t*.9)-.5,(6.+40.*a.y),n(w*1.2-t*.8+30.)-.5));vec3 r=reflect(rd,No);r.y=abs(r.y);float f=.05+.95*pow(1.-max(dot(-rd,No),0.),4.);float rs=.1;bool rh=false;vec3 q;for(int i=0;i<28;i++){q=p+r*rs;if(q.y<mt(q.xz)){rh=true;break;}rs+=.07+rs*.07;}vec3 rc=rh?mix(vec3(.10,.12,.09),vec3(.6,.65,.7),S(.35,.7,q.y))*(L+.012):mix(vec3(.62,.74,.86),vec3(.15,.36,.7),r.y)*L+cn*1.4;rc+=vec3(1.,.8,.5)*pow(max(dot(r,su),0.),160.)*4.*L;c=vec3(.01,.045,.055)*(L+.03)+rc*f*1.05;float fi=pow(1.-abs(fb(p.xz*9.)*2.-1.),16.);c=mix(c,(vec3(.40,.52,.62)*(.3+.5*fb(p.xz*20.))+fi*.5)*(L*.9+.045),a.y);}
   c=mix(c,mix(vec3(.38,.48,.60)*L,cn,.15),1.-exp(-s*s*.012));}
  // village au bord du lac
  for(int i=0;i<34;i++){float f=float(i);vec3 v=vec3(-.95+1.7*h1(f+2.),.03+.07*h1(f+9.),2.7+.55*h1(f+5.))-ro;float k=length(cross(rd,normalize(v)));float al=S(.42,.15,L)*step(h1(f+31.),1.-a.z);c+=vec3(1.,.62,.24)*al*(2.2e-5/(k*k+9e-6))*.55;vec3 w=v;w.y=-v.y-2.*ro.y;vec3 z=cross(rd,normalize(w));c+=vec3(1.,.55,.2)*al*exp(-z.y*z.y*9e4)*exp(-abs(rd.y-normalize(w).y)*42.)*.10*(1.-a.y*.6);}
  c+=vec3(.8,.85,.95)*etin(u,.16*a.y,-.55)*.35;}
 O=vec4(c,1);}`;
export const FOS=COM+`
float mur(vec3 p){float d=a.x;vec2 q=vec2(p.z*1.1,p.y+d);float w=2.75+1.4*(fb3(q*.42+vec2(p.x>0.?40.:0.,0))-.5)*2.+.55*(n(q*2.6)-.5)+.22*(n(q*7.)-.5);w+=.35*S(.55,.75,fract(q.y*.17+n(q*.5)));return w-abs(p.x);}
float eng(vec3 p){p.x-=.05*sin(t*.8);p.xy=mat2(cos(.09*sin(t*.7)),-sin(.09*sin(t*.7)),sin(.09*sin(t*.7)),cos(.09*sin(t*.7)))*p.xy;float d=length(p)-.30;d=min(d,max(length(p.xz)-.17,abs(p.y-.33)-.09));vec3 q=vec3(abs(p.x)-.33,p.y+.02,p.z);d=min(d,length(vec3(q.x,q.y,max(abs(q.z)-.22,0.)))-.085);d=min(d,max(length(vec2(length(p.xz)-.27,p.y+.36))-.022,-1.));return d;}
void main(){vec2 u=(gl_FragCoord.xy*2.-R)/R.x;vec3 rd=dir(u);float pr=a.y;vec3 eau=mix(vec3(.012,.24,.36),vec3(.0,.0025,.007),pr);vec3 fon=eau*mix(1.,exp(rd.y*2.6)*.8+.12,1.);fon+=vec3(.35,.72,.75)*pow(max(rd.y*.5+.5,0.),6.)*pow(1.-pr,3.)*1.6;
 vec3 Ld=normalize(vec3(sin(t*.45)*.42,-.95,.34+.25*cos(t*.37)));vec3 vol=vec3(0);float s=.05;int h=0;vec3 p;float allu=a.z;
 for(int i=0;i<100;i++){p=ro+rd*s;float d=mur(p)*.55,e=eng(p);float m=min(d,e);if(m<.004*(1.+s)){h=e<d?1:2;break;}float st=clamp(m,.02,.26);vec3 q=p-vec3(0,-.2,.05);float l=length(q),k=dot(q/l,Ld);float co=S(.86,.96,k)*step(.1,l);vol+=vec3(.55,.85,1.)*co*st*.20/(1.+l*l*.75)*(.55+.8*n(p.xy*5.+vec2(t,a.x*5.)))*allu;s+=st;if(s>13.)break;}
 vec3 c=fon;if(h>0){float e=.012;vec3 g;if(h==1)g=normalize(vec3(eng(p+vec3(e,0,0))-eng(p-vec3(e,0,0)),eng(p+vec3(0,e,0))-eng(p-vec3(0,e,0)),eng(p+vec3(0,0,e))-eng(p-vec3(0,0,e))));else g=normalize(vec3(mur(p+vec3(e,0,0))-mur(p-vec3(e,0,0)),mur(p+vec3(0,e,0))-mur(p-vec3(0,e,0)),mur(p+vec3(0,0,e))-mur(p-vec3(0,0,e))));vec3 q=p-vec3(0,-.2,.05);float l=length(q);float co=S(.80,.96,dot(q/l,Ld));vec3 am=eau*(.5+.5*g.y)*1.6+vec3(.30,.55,.6)*pow(1.-pr,3.)*max(g.y,0.);
  if(h==2){float r=fb(vec2(p.z*3.,(p.y+a.x)*3.));vec3 al=mix(vec3(.10,.095,.085),vec3(.34,.30,.25),r);c=al*(am+co*vec3(.8,.95,1.)*max(dot(g,-q/l),0.)*5./(1.+l*l*.35)*allu+vec3(.12,.3,.4)*.05);}
  else{bool ve=length(p.xy-vec2(0,.02))<.17&&p.z<-.1;vec3 al=ve?vec3(.02):vec3(.82,.42,.05);vec3 rf=reflect(rd,g);c=al*(am*1.1+.16*allu*vec3(.5,.7,.9)*max(-g.y+.3,0.)+.05)+pow(max(rf.y,0.),7.)*vec3(.6,.9,1.)*(1.-pr)*.6+pow(max(1.+dot(rd,g),0.),3.)*vec3(.16,.35,.45)*(.25+(1.-pr));if(ve)c+=vec3(1.,.62,.25)*.75*(.6+.4*S(.17,.0,length(p.xy)));}
  c=mix(c,fon,1.-exp(-s*mix(.10,.19,pr)));}
 c+=vol;float ra=pow(max(fb3(vec2(atan(u.x,2.6-u.y)*16.+t*.10,t*.07)),0.),2.5);c+=vec3(.35,.75,.8)*ra*S(-1.6,1.7,u.y)*pow(1.-pr,2.5)*1.1;
 // neige marine : elle monte, donc on tombe
 for(int i=0;i<5;i++){float f=float(i),k=5.+f*4.5;vec2 q=u*k;q.y+=-a.x*(5.2-f*.7)*.55+f*9.;q.x+=.3*sin(q.y*.5+f);vec2 cc=floor(q);float r=h2(cc+f*5.);if(r>.80){vec2 w=fract(q)-.5-.3*vec2(sin(r*90.),cos(r*50.));w.y*=mix(1.,.35,b.x);float br=.05+.22*allu*exp(-dot(u-vec2(.05,-.25),u-vec2(.05,-.25))*1.1)+.18*pow(1.-pr,2.);c+=vec3(.6,.85,.95)*S(.09,.0,length(w))*br;}}
 // méduses lumineuses
 for(int i=0;i<7;i++){float f=float(i);vec2 q=u-vec2(-.85+1.7*h1(f+3.),mod(h1(f+8.)*5.+a.x*.42,5.)-2.5);q.x+=.05*sin(t+f);float s0=.05+.05*h1(f+1.);q/=s0*(1.+.10*sin(t*2.6+f*2.));float do_=S(1.,.8,length(q*vec2(1.,1.25)))*step(-.15,q.y),bo=exp(-abs(length(q*vec2(1.,1.25))-.92)*9.)*step(-.15,q.y);float ten=step(q.y,-.12)*exp(-abs(fract(q.x*3.+.12*sin(q.y*3.+t*2.))-.5)*11.)*S(.95,.5,abs(q.x))*exp(q.y*.55);c+=mix(vec3(.10,.65,1.),vec3(.75,.25,1.),h1(f))*(do_*.10+bo*.85+ten*.35+.10*exp(-dot(q,q)*.35))*a.w*.85;}
 O=vec4(c,1);}`;
export const POST=COM+`uniform sampler2D I;uniform vec4 fx;
vec3 bl(vec2 q,float l){vec2 p=exp2(l)/R*.75;return (textureLod(I,q+p*vec2(1,.4),l)+textureLod(I,q+p*vec2(-.4,1),l)+textureLod(I,q-p*vec2(1,.4),l)+textureLod(I,q-p*vec2(-.4,1),l)).rgb*.25;}
void main(){vec2 q=gl_FragCoord.xy/R,d=q-.5;float ca=.0016+fx.y*.006;vec3 c=vec3(textureLod(I,q+d*ca,0.).r,textureLod(I,q,0.).g,textureLod(I,q-d*ca,0.).b);vec3 g=bl(q,2.)*.30+bl(q,3.)*.28+bl(q,4.)*.24+bl(q,5.)*.20+bl(q,6.)*.16;c=c*.86+g*.62*(1.+fx.y);c*=fx.x;c+=fx.z;c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14);c=pow(clamp(c,0.,1.),vec3(1./2.05));c=mix(c,c*c*(3.-2.*c),.35);c*=1.-dot(d,d)*.85;c+=(h2(gl_FragCoord.xy+fract(t)*91.)-.5)*.035;O=vec4(c,1);}`;
export const BAT=COM+`
uniform vec3 ca,cb;
// a : (recul du centre 0..1, avance des Romains 0..1, ailes 0..1, cavalerie 0..1)
const float Q=.0135;
float cen(float x){float u=clamp(x/.62,-1.,1.);return mix(.17,-.27,a.x)*(1.-u*u);}
vec2 off(int k,float x){float zr=cen(x)+.05+mix(.215,.13,b.z)+mix(.42,.012,a.y);
 if(k==0)return vec2(0.,zr);if(k==1)return vec2(0.,cen(x)-.08*b.z);float s=(k==2||k==4)?-1.:1.;
 if(k<4)return vec2(s*mix(.76,.635,a.z),mix(-.22,.10,a.z));
 float u=a.w;return vec2(s*mix(.98,.25,S(.45,1.,u)),mix(-.02,.62,S(0.,.6,u))-.13*S(.75,1.,u)*0.);}
// b.z = 1 : deux armées de même taille, sans ailes ni cavalerie (quand la phrase ne dit pas qui est le plus nombreux)
vec2 dem(int k){if(k>1&&b.z>.5)return vec2(-9.);return k==0?vec2(.56,mix(.215,.13,b.z)):k==1?vec2(mix(.60,.56,b.z),mix(.05,.13,b.z)):k<4?vec2(.07,.21):vec2(mix(.12,.25,S(.45,1.,a.w)),mix(.16,.05,S(.45,1.,a.w)));}
bool la(int k,vec2 p,out vec2 c,out float h){float ox=off(k,0.).x;float ix=floor((p.x-ox)/Q);float lx=(ix+.5)*Q;vec2 o=off(k,lx+ox);float iz=floor((p.y-o.y)/Q);vec2 l=vec2(lx,(iz+.5)*Q);h=h2(vec2(ix,iz)+float(k)*17.);vec2 D=dem(k);D-=Q*step(.5,h2(vec2(iz,ix)))*1.2;c=l+o+(vec2(h1(h*91.),h1(h*37.))-.5)*Q*.55;bool m=true;if(k==0)m=mod(ix+400.,11.)>.9;return abs(l.x)<D.x&&abs(l.y)<D.y&&h>.03&&m;}
void main(){vec2 u=(gl_FragCoord.xy*2.-R)/R.x;vec3 rd=dir(u);vec3 L=normalize(vec3(-.72,.30,-.35));vec3 col;vec3 sk=mix(vec3(.42,.15,.05),vec3(.030,.040,.095),S(-.02,.42,rd.y));sk+=vec3(1.,.55,.2)*pow(max(dot(rd,normalize(vec3(-.55,.08,-1.))),0.),18.)*1.2;sk=mix(sk,vec3(.30,.18,.15),S(.45,.8,fb(vec2(rd.x*3./(abs(rd.y)+.2)+t*.02,3./(abs(rd.y)+.2))))*.5);
 if(rd.y>-.004){O=vec4(sk,1);return;}
 float s=-ro.y/rd.y;vec2 p=(ro+rd*s).xz;float g=fb(p*46.),g2=fb3(p*7.);col=mix(vec3(.20,.17,.075),vec3(.33,.235,.13),g2)*(.45+.95*g);vec2 e=vec2(.004,0);float dn=(fb3((p+e.xy)*20.)-fb3((p-e.xy)*20.))*5.;col*=clamp(1.05+dn,.35,1.7);col*=vec3(.40,.31,.23);
 float hh=.0245;vec2 S2=normalize(vec2(.72,.35));vec2 c;float h;
 vec2 f2=normalize((ta-ro).xz),r2=vec2(-f2.y,f2.x);float cot=length(rd.xz)/abs(rd.y);float om=0.;
 for(int k=0;k<6;k++){vec2 ox=off(k,p.x);vec2 D=dem(k)+.09;if(abs(p.x-ox.x)>D.x||abs(p.y-ox.y)>D.y)continue;for(int i=0;i<3;i++){vec2 q=p-S2*(.006+float(i)*.013);if(la(k,q,c,h)){vec2 w=p-c;float al=dot(w,S2),la_=abs(dot(w,vec2(-S2.y,S2.x)));om=max(om,S(.0052,.0035,la_)*S(.050,.03,al)*step(0.,al));}}}
 col*=1.-.72*om;float best=1e9;
 for(int k=0;k<6;k++){vec2 ox=off(k,p.x);vec2 D=dem(k)+.05+hh*min(cot,5.);if(abs(p.x-ox.x)>D.x||abs(p.y-ox.y)>D.y)continue;bool cav=k>3,rom=k==0;float H=cav?hh*1.25:hh;float pas=min(H*cot,.12)/5.;
  for(int i=0;i<6;i++){vec2 b0=p-f2*pas*float(i);for(int j=-1;j<2;j++){if(!la(k,b0+r2*float(j)*Q,c,h))continue;float den=dot(rd.xz,f2);float sc=dot(c-ro.xz,f2)/den;if(sc>best||sc<0.)continue;vec3 w=ro+rd*sc;float y=(w.y-.0012*abs(sin(t*7.+h*40.)))/H,x=dot(w.xz-c,r2)/.0062;if(y<0.||y>1.35||abs(x)>1.4)continue;
    vec3 k0=vec3(0);float al=0.;vec3 bou=rom?ca:cb;vec3 tu=mix(bou*.8,vec3(.20,.13,.07),.15+.35*h);float ph=t*7.+h*40.,pas_=sin(ph)*.10*(rom?a.y<.99?1.:.25:.35);
    float av=dot(f2,rom?vec2(0.,-1.):vec2(0.,1.));float dos=S(-.2,.2,av);                                    // vu de dos ou de face
    if(cav){// cheval (corps, encolure, tête, jambes) et son cavalier
      vec3 ro_=mix(vec3(.16,.09,.05),vec3(.34,.24,.16),h);float co=S(1.,.82,length(vec2(x*.80,(y-.42)*3.4)));float en=S(1.,.8,length(vec2((x-.72)*3.0+(y-.62)*1.2,(y-.62)*3.6)));float te=S(1.,.75,length(vec2((x-1.02)*3.2,(y-.78)*6.5)));float ja=0.;for(int q=0;q<4;q++){float f=float(q);float xj=-.72+f*.46+(.5-y*1.2)*.42*sin(ph*1.6+f*1.9);ja=max(ja,S(.085,.05,abs(x-xj))*step(y,.36));}
      k0=ro_;al=max(max(co,en),max(te,ja));float cv_=S(1.,.8,max(abs(x+.05)*3.1,abs(y-.78)*4.4));k0=mix(k0,tu,cv_);al=max(al,cv_);float tc=S(1.,.7,length(vec2((x+.05)*4.6,(y-1.08)*9.)));k0=mix(k0,vec3(.66,.52,.30),tc);al=max(al,tc);float ec_=S(1.,.85,length(vec2((x+.10)*3.2,(y-.72)*5.2)));k0=mix(k0,bou,ec_*.9);float la2=S(.05,.015,abs(x-.30-(y-.8)*.25))*step(.45,y);k0=mix(k0,vec3(.50,.40,.28),la2*(1.-al));al=max(al,la2*.8);}
    else{float j1=S(.13,.08,abs(x+.19-pas_*(1.-y*3.)))*step(y,.30),j2=S(.13,.08,abs(x-.19+pas_*(1.-y*3.)))*step(y,.30);al=max(j1,j2);k0=mix(vec3(.36,.24,.16),vec3(.20,.13,.09),step(y,.06));
      float co=S(1.,.8,max(abs(x)*(2.25+.9*(y-.5)),abs(y-.50)*3.7));k0=mix(k0,tu*(.8+.3*S(.0,.06,abs(fract(x*5.)-.5)-.2)),co);al=max(al,co);float ce_=S(.035,.015,abs(y-.42))*co;k0=mix(k0,vec3(.22,.14,.08),ce_);
      float cp=dos*S(1.,.85,max(abs(x)*(2.6-1.0*(.8-y)),abs(y-.50)*3.4));k0=mix(k0,bou*(.72+.25*sin(x*18.+h*9.)),cp*.95);al=max(al,cp);
      float bl;if(rom&&b.y>.5)bl=S(1.,.88,max(abs(x+.16*dos)*2.05,abs(y-.42)*3.3));else bl=S(1.,.88,length(vec2((x+.20*dos)*2.05,(y-.46)*4.1)));bl*=1.-dos*.62*step(-.22,x);k0=mix(k0,bou*1.12,bl);al=max(al,bl);float um=S(.17,.11,length(vec2((x+.18*dos),(y-.45)*2.1)))*bl;k0=mix(k0,vec3(.55,.38,.15),um);float bo_=bl*S(.72,.86,rom&&b.y>.5?max(abs(x+.16*dos)*2.05,abs(y-.42)*3.3):length(vec2((x+.20*dos)*2.05,(y-.46)*4.1)));k0=mix(k0,vec3(.42,.28,.12),bo_*.7);
      float vi=S(1.,.7,length(vec2(x*4.2,(y-.80)*11.)));k0=mix(k0,vec3(.62,.43,.31),vi*(1.-dos));al=max(al,vi);float ca_=S(1.,.72,length(vec2(x*3.7,(y-.88)*9.5)))*step(.80,y);k0=mix(k0,vec3(.40,.31,.19),ca_);al=max(al,ca_);float cr_=S(.16,.08,abs(x))*S(.05,.02,abs(y-1.00))*step(.55,h);k0=mix(k0,bou*1.5,cr_);al=max(al,cr_);
      float la_=S(.045,.018,abs(x-.46-(y-.6)*(.10+.12*sin(h*30.))))*step(.12,y)*step(y,1.30);k0=mix(k0,mix(vec3(.42,.30,.19),vec3(.50,.52,.55),step(1.20,y)),la_*(1.-al*.4));al=max(al,la_*.85);}
    if(al>.35){float ec=.42+.85*S(1.,-1.,x)+.25*y;vec3 l_=vec3(.95,.74,.58)*ec;k0*=l_*(.8+.5*h);k0+=vec3(1.,.8,.5)*S(.86,.95,y)*step(.80,h)*pow(max(sin(t*3.+h*60.),0.),8.)*1.5;col=k0;best=sc;}}}}
 // poussière des combats
 float fr=1e9;{float dz=p.y-(cen(p.x)+.055);fr=mix(1.,abs(dz)*9.+S(.55,.75,abs(p.x))*3.,a.y);float w=mix(9.,min(abs(abs(p.x)-.56)*9.+S(.3,.5,abs(p.y-.12))*4.,9.),a.z);float cv=mix(9.,abs(p.y-.50)*9.+S(.5,.7,abs(p.x))*3.,S(.7,1.,a.w));fr=min(fr,min(w,cv));}
 float du=fb(p*13.+vec2(t*.10,-t*.05))*1.25;float ds=S(1.2,.0,fr)*S(.35,.85,du)*.62*a.y;for(int k=4;k<6;k++){vec2 o=off(k,p.x);ds=max(ds,S(.30,.0,length((p-o)*vec2(1.,1.)))*S(.35,.9,du)*.55*S(.02,.2,a.w)*S(1.,.9,a.w));}
 col=mix(col,vec3(.34,.23,.14)*(.6+.6*du),ds);col=mix(col,sk*.55,1.-exp(-s*s*.055));
 // vol de flèches
 for(int i=0;i<3;i++){float f=float(i);vec2 q=vec2(u.x*26.+f*3.,(u.y+u.x*.12)*5.-t*(5.+f)+f*7.);vec2 i2=floor(q);float r=h2(i2+f*9.);if(r>.86)col=mix(col,vec3(.05,.035,.03),S(.10,.03,abs(fract(q.x)-.5))*S(.0,.1,fract(q.y))*S(.55,.45,fract(q.y))*.8*b.x);}
 O=vec4(col,1);}`;
export const VIL=COM+`
uniform int M;uniform vec4 v;
// v : volcan (jour 0..1, pluie de pierres 0..1, vu de la mer 0/1, fouilles 0..1) ; ville (séisme : murs tombés 0..1, poussière 0..1)
// a : (croissance 0..1, angle du soleil, nuit 0..1, abandon 0..1) ; volcan : (éruption 0..1, éclat, cendre, 0)
vec2 cor(vec2 p){return p+vec2(.055*sin(p.y*3.1+1.)+.02*sin(p.x*7.),.055*sin(p.x*2.7)+.02*sin(p.y*6.+2.));}
float sol(vec2 p){if(M==1){if(v.z>.5&&p.y>-2.1)return -.01;float d=length((p-vec2(.15,-4.6))*vec2(.80,1.));float co=1.95*exp(-d*.92)-.0;co-=S(.20,.0,d)*.24;return .015*fb3(p*3.)+max(co-.075,0.)*(.93+.16*fb(p*3.5));}
 return .16*fb3(p*1.1+4.)+.02*fb3(p*6.)-.10*S(.16,.0,abs(p.x+.62+.22*sin(p.y*1.7)))-.04;}
float mats(vec2 p,out float ty,out float r,out vec2 lo){if(M==0)p=cor(p);vec2 c=floor(p/.085),f=(fract(p/.085)-.5);r=h2(c+3.);ty=0.;lo=f;vec2 q=(c+.5)*.085;float gr;
 if(M==1){if(q.y<-1.7||q.y>2.||b.y>.5||v.z>.5)return 0.;gr=step(.13,r);if(v.w>0.){vec2 k=vec2(.40)-abs(f);float m=min(k.x,k.y);if(m<0.||gr<.5)return 0.;ty=1.;bool mu=m<.085||(abs(f.x-.12+.2*r)<.04&&f.y>-.1);return mu?(.012+.050*h1(r*31.)*S(.15,.75,n(lo*30.+c*9.)+.25)):.002;}}else{float d=length(q-vec2(.05,.0));float ray=mix(.13,1.9,a.x);if(abs(q.x+.62+.22*sin(q.y*1.7))<.15)return 0.;vec2 e=(q-vec2(.34,.08))/vec2(.26,.20);if(length(e)<1.05*step(.90,a.x)*b.y)return 0.;gr=S(ray,ray-.25,d+r*.22)*step(.10+.10*step(a.x,.3),r);gr*=1.-S(r*.7+.15,r*.7+.35,a.w);}
 if(gr<=0.)return 0.;vec2 rue=vec2(.36,.36+.05*h1(r*7.));vec2 w=rue-abs(f);if(min(w.x,w.y)<0.)return 0.;float he=M==1?.030+.028*h1(r*31.):mix(.022,.035+.085*h1(r*31.)*S(1.5,.2,length(q)),S(.05,.5,a.x));bool te=r>.93&&(M==1||a.x>.35);float pe=(h1(r*3.)>.5?w.x:w.y);if(te){he*=1.35;pe=w.x;}if(M==0&&v.x>0.){float k=h1(r*77.);he*=1.-.78*S(k,k+.10,v.x)*step(h1(r*51.),.60);}float t0=M==0&&a.x<.22?min(w.x,w.y):pe;ty=te?2.:1.;return (he+t0*.085*(te?.38:.55))*gr;}
float coli(vec2 p){if(M==1||b.y<.5)return 0.;vec2 q=(p-vec2(.34,.08))/vec2(.215,.165);float d=length(q);float g=S(.945,.965,a.x);float ru=1.-.45*a.w*step(0.,q.x+q.y);return d<1.&&d>.52?g*ru*(d>.93?.150:.03+.10*(d-.52)/.41):0.;}
float cen(vec2 p){float q=p.x*.75+p.y*.45+.55*(fb3(p*2.6)-.5)+.12*(n(p*28.)-.5);return S(.0,.16,q-mix(-1.25,1.5,v.w))*(.070+.012*n(p*20.));}
float H(vec2 p){float ty,r;vec2 lo;float s=sol(p),h=s+max(mats(p,ty,r,lo),coli(p));if(M==1&&v.w>0.&&p.y>-1.7)h=max(h,s+cen(p));return h;}
// hauteur maximale possible, sans calcul de détail : le rayon avance vite tant qu'il est au-dessus (le volcan coûtait 3 fois une carte)
float haut(vec2 p){return M==1?2.13*exp(-length((p-vec2(.15,-4.6))*vec2(.80,1.))*.92)+.11:.46;}
void main(){vec2 u=(gl_FragCoord.xy*2.-R)/R.x;vec3 rd=dir(u);vec3 L,lu,am,ciel;float nu=0.;float ex=0.;
 if(M==0){float an=a.y;L=normalize(vec3(cos(an),sin(an),-.42));float j=S(-.12,.25,L.y);nu=1.-j;vec3 ho=mix(vec3(1.,.42,.13),vec3(1.,.90,.74),S(.0,.55,L.y));lu=ho*j*.92;am=mix(vec3(.030,.040,.085),vec3(.13,.18,.28),j)*.85;ciel=mix(mix(vec3(.035,.045,.10),vec3(.007,.011,.030),S(0.,.5,rd.y)),mix(mix(vec3(.72,.32,.13),vec3(.30,.38,.46),S(.05,.5,L.y)),vec3(.06,.15,.33),S(0.,.45,rd.y)),j);ciel+=etoil(rd.xy/max(abs(rd.z),.1)*1.1)*nu;ciel=mix(ciel,mix(vec3(.05,.05,.08),vec3(.55,.48,.42),j),S(.48,.78,fb(rd.xz/(abs(rd.y)+.13)*.8+an*.35))*.6);if(L.y<0.)L=normalize(vec3(-L.x,.55,.5)),lu=vec3(.09,.12,.22);}
 else{ex=a.x;L=normalize(vec3(-.55,.55,.55));lu=mix(vec3(.95,.76,.55),vec3(.24,.075,.03),ex);am=mix(vec3(.13,.18,.27),vec3(.040,.034,.046),ex);vec3 cb_=mix(vec3(.36,.46,.54),vec3(.05,.17,.38),S(0.,.6,rd.y));ciel=mix(cb_,mix(vec3(.12,.030,.014),vec3(.010,.009,.013),S(0.,.55,rd.y)),ex);float j=v.x*ex;ciel=mix(ciel,mix(cb_,vec3(.30,.30,.31),.35+.45*v.y),j);lu=mix(lu,vec3(.90,.80,.66)*(1.-.62*v.y),j);am=mix(am,vec3(.17,.19,.23)*(1.-.45*v.y),j);}
 vec3 col=ciel;float fe=ex*(1.-v.x);float s=.02,s0=0.;bool hit=false;vec3 p;float far=M==1?(v.z>.5?13.:8.):5.;float toit=M==1?2.05:.50;
 for(int i=0;i<190;i++){p=ro+rd*s;if(s>far||(p.y>toit&&rd.y>=0.))break;float ub=p.y-haut(p.xz);if(ub>.03){s0=s;s+=max(ub*.46,.012);continue;}float h=H(p.xz),d=p.y-h;if(d<.0004*(1.+s)){hit=true;float lo=s0,hi=s;for(int k=0;k<6;k++){float m=.5*(lo+hi);p=ro+rd*m;if(p.y<H(p.xz))hi=m;else lo=m;}s=hi;p=ro+rd*s;break;}s0=s;s+=clamp(d*.42,.0022+s*.0022,.35);}
 if(M==1){// colonne éruptive dans le plan du volcan
  float sp=(-4.6-ro.z)/rd.z;if(rd.z<0.&&(!hit||s>sp-.4)){vec2 P=(ro+rd*sp).xy-vec2(.15,1.45);float T=a.y;float ht=.2+T*5.4;float wy=v.z>.5?.15+.09*P.y+S(ht*.50,ht*.74,P.y)*2.6:.16+.24*P.y+S(ht*.38,ht*.85,P.y)*3.3*S(.15,.7,T);vec2 q=P*1.35+vec2(0.,-t*1.15);float w1=fb3(q*1.3+5.),n1=fb(q*1.9+w1*1.7+vec2(P.x*sign(P.x)*.0,0.)),n2=fb(q*1.9+w1*1.7+vec2(.09,-.07));float bo=wy*(1.+.75*(n1-.45))-abs(P.x);float he=ht*(.92+.25*n1)-P.y;float al=S(.0,.13,bo)*S(.0,.22,he)*step(-.15,P.y)*step(.001,ex);float ec=clamp((n1-n2)*5.5+.5,0.,1.);float vo=S(0.,wy*.8,bo);vec3 ce=mix(vec3(.014,.011,.013),vec3(.15,.115,.10),ec*(.35+.65*vo));ce=mix(ce,mix(vec3(.085,.080,.078),vec3(.66,.62,.57),ec*(.30+.70*vo))*(1.-.5*v.y),v.x);ce+=vec3(1.,.24,.04)*exp(-max(P.y,0.)*mix(1.5,5.,v.x))*(.25+n1*1.3)*S(.3,.8,n1)*1.6*(1.-.75*v.x);float fl=pow(h1(floor(t*9.)),14.)*step(.3,ex);ce+=vec3(.55,.55,1.)*fl*S(.35,.9,n2)*.30*(1.-.8*v.x);col=mix(col,ce,al);
   // foudre dans le nuage
   float gr=floor(t*6.);if(h1(gr+3.)>.55+.33*v.x&&ex>.5){float x0=(h1(gr)-.5)*1.3,yb=ht*.45*h1(gr+8.)+.3;float x=x0+(n(vec2(P.y*22.+gr*7.,gr))-.5)*.62;float dx=abs(P.x-x);col+=vec3(.75,.70,1.)*(.016/(dx+.012))*S(yb,yb+.1,P.y)*S(yb+1.6,yb+1.3,P.y)*(1.-fract(t*6.))*S(.2,.0,dx);}
   // bombes de lave
   for(int i=0;i<14;i++){float f=float(i),k=fract(t*.42+h1(f+2.)),vx=(h1(f+7.)-.5)*2.6;vec2 c=vec2(vx*k,3.1*k*(.6+.6*h1(f))-3.4*k*k);col+=vec3(1.,.36,.07)*exp(-dot(P-c,P-c)*900.)*3.*fe*(1.-k*.6);col+=vec3(1.,.2,.03)*exp(-length(P-c)*22.)*.35*fe;}
   col+=vec3(1.,.27,.05)*exp(-length(P*vec2(1.,.7))*2.3)*fe*.75+vec3(1.,.85,.6)*b.x*exp(-length(P)*.9)*2.2;}}
 if(hit){vec2 e=vec2(.0016+.0012*s,0);float h0=H(p.xz);vec3 No=normalize(vec3(h0-H(p.xz+e.xy),e.x,h0-H(p.xz+e.yx)));float ty,r;vec2 lo;float m=mats(p.xz,ty,r,lo),cl=coli(p.xz),so=sol(p.xz);bool ba=max(m,cl)>.002;float mur=S(.5,.2,No.y);float g=fb(p.xz*30.);vec3 al;vec3 em=vec3(0);
  if(!ba){bool cha=M==1&&p.z<-1.7;al=mix(vec3(.10,.13,.045),vec3(.24,.20,.11),g);if(cha)al=mix(mix(vec3(.05,.10,.03),vec3(.13,.15,.06),g),vec3(.17,.14,.12),S(.5,1.2,p.y));else al=mix(al,vec3(.36,.31,.24),M==1?.8:S(.05,.4,a.x)*(1.-a.w*.8));}
  if(M==1&&v.w>0.&&p.z>-1.7){float k=S(.004,.014,p.y-so-m)*S(.0,.02,cen(p.xz));if(ba){al=mix(vec3(.50,.41,.31),vec3(.62,.30,.20),step(.72,h1(r*9.)))*(.65+.6*g);em=vec3(0);}else al=vec3(.40,.35,.28)*(.7+.5*g);al=mix(al,vec3(.27,.26,.25)*(.6+.8*g),max(k,step(so+m+.003,p.y)));}
  else if(cl>m){al=vec3(.68,.58,.44)*(.7+.5*g);if(mur>.4){float an=atan(p.z-.08,(p.x-.34)*.77);vec2 k=vec2(fract(an*9.)-.5,fract((p.y-so)/.047)-.35);float ar=S(.30,.24,abs(k.x))*S(.34,.28,k.y+ (k.x*k.x)*1.2)*step(p.y-so,.141);al*=1.-.82*ar;em+=vec3(1.,.55,.18)*ar*nu*.8*(1.-a.w);}}
  else{vec3 cm=ty>1.5?vec3(.80,.76,.68):mix(vec3(.66,.52,.36),vec3(.74,.40,.26),h1(r*17.));vec3 ct=ty>1.5?vec3(.62,.42,.30):mix(vec3(.50,.17,.08),vec3(.62,.27,.13),h1(r*5.));if(M==0&&a.x<.22){cm=vec3(.34,.25,.15);ct=vec3(.42,.32,.16);}ct*=.75+.35*sin((lo.x+lo.y)*160.)*S(1.6,.4,s)*.5+.2*g;al=mix(ct,cm,mur);if(mur>.5){vec2 k=vec2(fract((abs(No.x)>abs(No.z)?lo.y:lo.x)*5.)-.5,fract((p.y-so)/.021)-.5);float fe=S(.24,.16,abs(k.x))*S(.30,.22,abs(k.y));al*=1.-.65*fe;em+=vec3(1.,.55,.18)*fe*step(.35+.6*a.w,h1(floor(p.y/.021)*7.+r*50.))*nu*1.9;}em+=vec3(1.,.5,.15)*.05*nu*(1.-a.w);al=mix(al,vec3(.10,.13,.05),a.w*.6*S(.35,.7,g));}
  float om=1.;float sh=.012;for(int i=0;i<16;i++){vec3 q=p+L*sh;if(q.y<haut(q.xz)&&q.y<H(q.xz)-.001){om=.0;break;}sh*=1.42;if(sh>1.2)break;}
  float oc=S(-.02,.05,p.y-(so-.01))*.0+mix(1.,.55,S(.05,.0,p.y-so)*float(!ba));col=al*(max(dot(No,L),0.)*om*lu+am*(.55+.45*No.y)*oc)+em;
  if(M==0){float eau=S(-.055,-.075,so-.0)*float(!ba);if(so<-.052&&!ba){vec3 Ns=normalize(vec3(n(p.xz*160.+t)-.5,5.,n(p.xz*170.-t)-.5));vec3 rf=reflect(rd,Ns);col=mix(vec3(.03,.06,.06)*(1.-nu*.8),ciel*.9+lu*pow(max(dot(rf,L),0.),60.),.55);}}
  else if(v.z>.5&&p.z>-2.1){vec3 Ns=normalize(vec3(fb3(p.xz*vec2(9.,22.)+vec2(t*.5,t*.8))-.5,2.2,fb3(p.xz*vec2(11.,26.)-t*.7+9.)-.5));vec3 rf=reflect(rd,Ns);float fr_=.04+.96*pow(1.-max(dot(-rd,Ns),0.),4.);col=mix(vec3(.012,.045,.060),mix(vec3(.36,.42,.46),vec3(.30,.27,.25),ex)*.8,fr_)+vec3(1.,.85,.6)*pow(max(dot(rf,L),0.),50.)*.35;}
  else{float P0=length(p.xz-vec2(.15,-4.6));col+=vec3(1.,.22,.04)*fe*(exp(-P0*1.1)*.25)*(.4+max(-No.z*0.+No.y,0.));if(p.z<-1.7){float k=pow(1.-abs(n(vec2(atan(p.x-.15,p.z+4.6)*7.,P0*1.3))*2.-1.),9.);col+=vec3(1.,.24,.03)*k*S(1.5,.2,P0)*fe*2.;}col+=al*vec3(1.,.8,.55)*b.x*1.3;}
  col=mix(col,ciel*(M==1?mix(.85,.7,ex):.9),1.-exp(-s*s*(M==1?mix(.018,mix(.040,.010+.05*v.y,v.x),ex)*(v.z>.5?.25:1.):.055)));}
 if(M==1){float ce=0.;for(int i=0;i<4;i++){float f=float(i),k=7.+f*6.;vec2 q=u*k+vec2(sin(t*.5+f)*.8+t*.5,t*(1.7+f*.5));vec2 c=floor(q);float r=h2(c+f*11.);if(r>.82){vec2 w=fract(q)-.5-.3*vec2(sin(r*90.),cos(r*70.));ce+=S(.10,.02,length(w))*.55;}}col=mix(col,vec3(.42,.38,.36),clamp(ce,0.,1.)*a.z);col+=vec3(1.,.4,.1)*etin(u,.10*a.z,-1.1)*1.3*(1.-v.x);
  if(v.y>0.){col=mix(col,vec3(.17,.165,.16),v.y*(.18+.34*fb(u*1.6+vec2(t*.10,t*.5))));for(int i=0;i<4;i++){float f=float(i),k=5.+f*5.;vec2 q=vec2(u.x*k+f*3.7+u.y*.5,u.y*k*.42+t*(6.5-f*.7));vec2 c=floor(q);float r=h2(c+f*13.);if(r>.74){vec2 w=fract(q)-.5-vec2(.32,.2)*vec2(sin(r*90.),cos(r*70.));float g=.35+.5*h1(r*7.);col=mix(col,vec3(.62,.59,.55)*g,S(.13,.07,length(w*vec2(1.,.62+.35*r)))*v.y*.92);col=mix(col,vec3(.5),S(.05,.0,abs(w.x))*S(.0,.5,w.y)*.10*v.y);}}}}
 else if(v.y>0.){float k=fb(u*vec2(1.5,2.2)+vec2(t*.22,-t*.12));col=mix(col,vec3(.36,.29,.215)*(.45+.75*k),v.y*S(.22,.72,k+.25*S(.9,-.8,u.y))*.86);}
 else if(a.w>0.)col=mix(col,vec3(.10,.12,.17),a.w*.30*S(.2,.8,fb(u*1.4+vec2(t*.06,0.))));
 O=vec4(col,1);}`;
export const NAV=COM+`
uniform vec4 fr;
// a : (houle, éclair, navires restants, aube) ; b : (x éclair)
float mer(vec2 p){float s=0.,A=.52,f=.23;vec2 d=vec2(.86,.5);for(int i=0;i<6;i++){float w=n(p*f*2.+t*.9*d+float(i)*19.);float x=dot(p,d)*f+w*2.5-t*(1.05+float(i)*.32);s+=A*pow(1.-abs(sin(x)),1.6);d=mat2(.36,.93,-.93,.36)*d;A*=.47;f*=1.92;}return s*a.x;}
// galère antique (fr.y = 1) : coque longue et basse, éperon, une voile carrée, deux rangs de rames qui battent ensemble
float gal(vec3 p,out float m){m=1.;float z=p.z/2.15,z4=z*z*z*z;float w=.27*sqrt(max(1.-z4,0.))*(.70+.30*S(-.30,.10,p.y));float yt=.17+.16*z4+.55*S(-.80,-1.02,z);float d=max(max(max(abs(p.x)-w,p.y-yt),-(p.y+.34)),abs(p.z)-2.15);d=max(d,-max(max(abs(p.x)-w+.035,-(p.y-yt+.10)),abs(p.z)-2.0));
 float ep=max(length(vec2(p.x,p.y+.05))-.055*(1.-S(2.1,2.75,p.z)),abs(p.z-2.35)-.38);d=min(d,ep);
 float dm=max(length(p.xz-vec2(0.,.15))-.026,abs(p.y-.85)-.85);if(dm<d){d=dm;m=2.;}
 float yy=(p.y-1.16)/.44,xx=p.x/.74;float bo=.20*(1.-xx*xx)*(1.-yy*yy*.8);float dv=max(max(abs(p.z-.20-bo)-.012,abs(p.x)-.74),abs(p.y-1.16)-.44)*.7;if(dv<d){d=dv;m=3.;}float ve=max(length(vec2(p.y-1.60,p.z-.15))-.018,abs(p.x)-.80);if(ve<d){d=ve;m=2.;}
 if(abs(p.x)>.15&&abs(p.z)<1.75&&p.y<.5){float c=.20,zi=clamp(floor(p.z/c+.5),-7.,7.);float an=t*2.5+zi*.05;vec3 q=vec3(abs(p.x),p.y,p.z-zi*c);vec3 A=vec3(.20,.13,0.),B=vec3(1.02,-.13+.15*max(sin(an),-.5),.15*cos(an));vec3 k=B-A;float h=clamp(dot(q-A,k)/dot(k,k),0.,1.);float dr=(length(q-A-k*h)-mix(.013,.030,S(.78,.86,h)))*.75;if(dr<d){d=dr;m=2.;}}
 return d;}
float bat(vec3 p,out float m){if(fr.y>.5)return gal(p,m);m=1.;float z=p.z/1.35;float w=.36*sqrt(max(1.-z*z*z*z,0.))*(.60+.40*S(-.35,.25,p.y));float yt=.22+.20*z*z+.24*S(-.55,-.62,z)+.13*S(.62,.70,z);float d=max(max(abs(p.x)-w,p.y-yt),-(p.y+.45));d=max(d,abs(p.z)-1.35);float in_=max(max(abs(p.x)-w+.04,-(p.y-yt+.13)),abs(p.z)-1.28);d=max(d,-in_);
 for(int i=0;i<3;i++){float f=float(i);float zm=.72-f*.72,hm=i==1?2.55:i==0?2.05:1.65;float dm=max(length(p.xz-vec2(0.,zm))-.030,abs(p.y-hm*.5)-hm*.5);if(dm<d){d=dm;m=2.;}for(int j=0;j<2;j++){float g=float(j);float y0=hm*(g<.5?.42:.80),hv=hm*(g<.5?.21:.125),lv=(g<.5?.62:.44)*(i==2?.75:1.);float yy=(p.y-y0)/hv,xx=p.x/lv;float bo=.20*(1.-xx*xx)*(1.-yy*yy*.8);float dv=max(max(abs(p.z-zm-.05-bo)-.012,abs(p.x)-lv*(1.-.10*yy)),abs(p.y-y0)-hv)*.7;if(dv<d){d=dv;m=3.;}float ve=max(length(vec2(p.y-y0-hv,p.z-zm))-.018,abs(p.x)-lv*1.08);if(ve<d){d=ve;m=2.;}}}
 float be=max(length(vec2(p.x,p.y-.42-(p.z-1.25)*.42))-.024,abs(p.z-1.65)-.45);if(be<d){d=be;m=2.;}float dr=max(max(abs(p.x-.0)-.008,abs(p.y-2.62)-.07),abs(p.z-.20)-.20);if(dr<d){d=dr;m=4.;}return d;}
vec3 pos(int i){float f=float(i);return i==0?vec3(0.,0.,0.):vec3(i==1?-3.4:i==2?3.3:i==3?-1.6:4.9,0.,i==1?-5.:i==2?-6.5:i==3?-10.:-11.);}
mat3 rot;vec3 loc(vec3 p,int i){vec3 c=pos(i);p-=c;p.y-=mer(c.xz)*.72+.10;if(i>0&&float(i)>=a.z)p.y+=(float(i)-a.z<1.?S(0.,1.,fr.x*.45)*2.6:9.);return rot*p;}
vec3 ciel(vec3 r){float e=a.y;vec3 c=mix(vec3(.10,.125,.15),vec3(.018,.024,.036),S(-.05,.5,r.y));float q=fb(vec2(atan(r.x,-r.z)*3.4+t*.05,r.y*5.-t*.02)),q2=fb(vec2(atan(r.x,-r.z)*6.-t*.07,r.y*9.));c=mix(c,vec3(.028,.032,.042),S(.35,.75,q));c+=vec3(.13,.16,.20)*S(.45,.85,q2)*.5;c+=vec3(.62,.70,1.)*e*(.10+S(.30,.8,q)*.75)*exp(-abs(atan(r.x,-r.z)-b.x)*1.3);c+=vec3(1.,.40,.12)*a.w*exp(-abs(r.y-.03)*7.)*(.55+q*.6)*.55;return c;}
void main(){vec2 u=(gl_FragCoord.xy*2.-R)/R.x;vec3 rd=dir(u);{float r=.11*sin(t*1.05+.6)*a.x,q=.13*sin(t*.85)*a.x;mat3 A=mat3(cos(r),sin(r),0,-sin(r),cos(r),0,0,0,1),B=mat3(1,0,0,0,cos(q),sin(q),0,-sin(q),cos(q));float y=.62;mat3 C=mat3(cos(y),0,sin(y),0,1,0,-sin(y),0,cos(y));rot=A*B*C;}
 vec3 c=ciel(rd);float s=.1;int h=0;float m=0.,m1;vec3 p;int nb=0;
 for(int i=0;i<120;i++){p=ro+rd*s;float d=(p.y-mer(p.xz))*.52;float db=1e9;for(int j=0;j<5;j++){vec3 q=p-pos(j);q.y-=1.;float l=length(q);if(l<3.6){float x=bat(loc(p,j),m1);if(x<db){db=x;m=m1;nb=j;}}else db=min(db,l-3.1);}if(db<.0015+.0012*s){h=2;break;}if(d<.003*s){h=1;break;}s+=min(max(d,.014),db*.8);if(s>45.||(rd.y>.2&&p.y>6.))break;}
 vec3 L=normalize(vec3(sin(b.x),.35,-cos(b.x)));vec3 lu=vec3(.75,.82,1.1)*(a.y*1.9)+vec3(1.,.50,.20)*a.w*.9+vec3(.12,.15,.19);
 if(h==1){float e=.02+s*.006,h0=mer(p.xz);vec3 N0=normalize(vec3(h0-mer(p.xz+vec2(e,0)),e,h0-mer(p.xz+vec2(0,e))));vec3 r=reflect(rd,N0);r.y=abs(r.y);float f=.02+.98*pow(1.-max(dot(-rd,N0),0.),5.);float k=h0/max(a.x,.1);vec3 q=mix(vec3(.006,.020,.026),vec3(.030,.110,.115),S(.35,1.1,k))*(1.+a.y*1.8+a.w);q+=ciel(r)*f+lu*pow(max(dot(r,L),0.),40.)*.5;float ec=S(.74,1.05,k+.42*(fb(p.xz*3.4+t*.25)-.45));ec=max(ec,S(.62,.85,fb(p.xz*vec2(2.2,6.)+vec2(t*.4,0.)))*.35);for(int j=0;j<1;j++){vec3 l=loc(p,0);ec=max(ec,S(.62,.0,length(l.xz*vec2(1.,.30))-.28)*S(.25,.7,fb(p.xz*5.+t))*.9);}q=mix(q,vec3(.46,.52,.56)*(.5+a.y*1.4+a.w*.6),ec*.72);c=mix(q,c,S(14.,44.,s));}
 if(h==2){float e=.006;vec3 N0;{vec2 k=vec2(1,-1);float z;vec3 g=k.xyy*bat(loc(p+k.xyy*e,nb),z)+k.yyx*bat(loc(p+k.yyx*e,nb),z)+k.yxy*bat(loc(p+k.yxy*e,nb),z)+k.xxx*bat(loc(p+k.xxx*e,nb),z);N0=normalize(g);}vec3 l=loc(p,nb);vec3 al=m<1.5?vec3(.17,.095,.05)*(.6+.5*S(.15,.25,fract(l.y*11.))):m<2.5?vec3(.13,.08,.05):m<3.5?vec3(.66,.58,.45)*(.75+.35*fb(l.xy*5.)):vec3(.55,.04,.03);float di=max(dot(N0,L),0.),tr=m>2.5&&m<3.5?max(dot(-N0,L),0.)*.6:0.;c=al*(lu*(di+tr)*1.15+ciel(N0)*.75+.035)+pow(max(1.+dot(rd,N0),0.),3.)*lu*.12;c+=al*vec3(1.,.50,.16)*exp(-length(l-vec3(0.,.80,-1.30))*1.9)*3.4;c=mix(c,ciel(rd),1.-exp(-s*s*.0035));}
 for(int j=0;j<5;j++){if(fr.y>.5||(j>0&&float(j)>=a.z))continue;vec3 k=pos(j);k.y+=mer(k.xz)*.72+.10;vec3 w=k+transpose(rot)*vec3(0.,.80,-1.38)-ro;float l=length(w);if(l<s+.6){float d=length(cross(rd,normalize(w)));c+=vec3(1.,.58,.20)*(.00042/(d*d+.00022)*min(1.,9./(l*l))+.045*exp(-d*22.));}}
 if(a.y>.02){float an=atan(rd.x,-rd.z);float gr=floor(t*15.);float x=b.x+(n(vec2(rd.y*17.+gr*7.,gr*3.))-.5)*.34+(n(vec2(rd.y*70.,gr*5.))-.5)*.06;float dx=abs(an-x);if(h==0||s>26.)c+=vec3(.85,.88,1.)*a.y*(.020/(dx+.004))*S(.25,.0,dx)*step(.0,rd.y);}
 for(int i=0;i<3;i++){float f=float(i);vec2 r=vec2(u.x*(34.+f*22.)+u.y*(9.+f*4.),u.y*(2.2+f)+t*(8.+f*2.));c+=vec3(.55,.62,.72)*step(.955,h2(vec2(floor(r.x),floor(r.y))+f*7.))*S(.5,.0,abs(fract(r.x)-.5))*.085*(1.+3.*a.y)*(1.-a.w*.7)*(1.-b.y);}
 c+=vec3(.6,.66,.7)*S(.55,.9,fb(vec2(u.x*2.-t*1.4,u.y*2.+t*.5)))*S(.1,-1.2,u.y)*.10;O=vec4(c,1);}`;
export const TPS=COM+`
// a : (z caméra, vitesse, rang de l'objet proche, éclat)
vec3 ctr(int i){return i==0?vec3(-1.75,.35,-14.):i==1?vec3(1.75,-2.6,-28.):i==2?vec3(-1.6,-1.25,-42.):vec3(.0,-1.7,-60.);}
float cr(vec2 p){float s=0.;for(int k=0;k<3;k++){vec2 c=floor(p),f=fract(p);for(int j=-1;j<2;j++)for(int i=-1;i<2;i++){vec2 g=vec2(i,j);float r=h2(c+g+float(k)*13.);vec2 o=.5+.4*vec2(sin(r*40.),cos(r*70.));float R0=.12+.26*r,d=length(g+o-f)/R0;if(d<1.5&&r>.35)s+=(d<1.?(d*d-1.)*.4:0.)+.3*exp(-pow((d-1.)*6.,2.));}p=p*2.1+5.7;s*=.72;}return s;}
float obj(int i,vec3 p){vec3 c=ctr(i);p-=c;
 if(i==0)return length(p)-1.55;
 if(i==1){float an=t*.12+.5;p.xz=mat2(cos(an),-sin(an),sin(an),cos(an))*p.xz;float y=p.y;float w=1.12*exp(-y*.78)+.035;vec2 q=abs(p.xz);float ep=.30*exp(-y*.72)+.02;float jam=y<1.75?max(max(q.x,q.y)-w,-(min(q.x,q.y)-w+ep*1.15)):max(q.x,q.y)-w;float d=max(jam*.62,max(y-4.6,-y));float arc=length(vec2(min(q.x,q.y)*0.+(q.x<q.y?q.x:q.y),y-.05))-.72;d=max(d,-max(arc,-(max(q.x,q.y)-w+ep*3.)));d=min(d,max(max(q.x,q.y)-w-.07,abs(y-.92)-.055));d=min(d,max(max(q.x,q.y)-w-.05,abs(y-1.78)-.045));d=min(d,max(length(p.xz)-.018,abs(y-4.85)-.3));return d;}
 if(i==2){float r=length(p.xz*vec2(1.,1.18));float an=atan(p.z,p.x);float ht=1.15-.42*S(.2,.5,sin(an*1.-.6));float mu=max(abs(r-1.62)-.12,abs(p.y-ht*.5)-ht*.5);float k=(fract(an*40./6.2832)-.5)*.254;float ni=mod(p.y,.36)-.13;float ar=p.y<1.08?max(length(vec2(k,max(ni,0.)))-.082,-ni-.12):1.;mu=max(mu,-max(ar,abs(r-1.62)-.30));float gr=max(abs(r-1.18)-.34,p.y-.12-(r-.84)*1.05);gr=max(gr,-p.y);return min(mu,gr)*.8;}
 float d=1e9;for(int k=0;k<3;k++){float f=float(k);vec3 q=p-(k==0?vec3(-.9,0.,.6):k==1?vec3(1.35,0.,-2.2):vec3(-2.9,0.,-4.));float hp=k==0?2.0:k==1?2.1:1.4;vec2 a2=abs(q.xz);float e=max(a2.x,a2.y)-(hp-q.y)*.80;d=min(d,max(e*.76,-q.y));}return min(d,max(max(p.y+.05*sin(p.x*1.2+p.z),-p.y-.35),length(p.xz)-6.5+.6*sin(atan(p.z,p.x)*5.)));}
void main(){vec2 u=(gl_FragCoord.xy*2.-R)/R.x;vec3 rd=dir(u);int i0=int(a.z);
 // tunnel
 vec2 q=u+vec2(.18*sin(t*.7),.14*cos(t*.6));float r=length(q)+1e-3,an=atan(q.y,q.x);float z=.55/r;float zz=z+a.x*-.20;float tw=an/6.2832+zz*.035+t*.02;float f1=fb(vec2(cos(tw*6.2832),sin(tw*6.2832))*2.2+vec2(zz*1.3,zz*.7)),st=pow(n(vec2(fract(tw)*256.*.5,zz*3.2)),mix(5.,3.,a.y));float st2=pow(n(vec2(fract(tw+.3)*256.*.9,zz*6.)),6.);
 vec3 c1=mix(vec3(.05,.10,.32),vec3(.36,.10,.42),S(.3,.7,f1)),c2=mix(vec3(.55,.70,1.),vec3(1.,.55,.20),S(.35,.7,fb3(vec2(zz*.4,tw*3.))));vec3 c=c1*(.04+f1*f1*.75)*S(.0,.55,r)*.8+c2*(st*.32+st2*.8)*S(.05,.6,r)*(.30+a.y);float an2=abs(fract(zz*.5)-.5);c+=c2*S(.06,.0,an2)*S(.04,.5,r)*.38;c+=vec3(1.,.82,.58)*(exp(-r*9.)*.9+exp(-r*3.2)*.10)*(.7+a.y*.8);
 float s=.05;bool h=false;vec3 p;int id=0;for(int i=0;i<110;i++){p=ro+rd*s;float d=float(i0)>b.y?1e3:obj(i0,p);id=i0;if(i0<3&&float(i0)+1.<=b.y){float e=obj(i0+1,p);if(e<d){d=e;id=i0+1;}}if(d<.0015+.0008*s){h=true;break;}s+=d*.85;if(s>26.)break;}
 if(h){vec2 k=vec2(1,-1);float e=.0015+.0008*s;vec3 N0=normalize(k.xyy*obj(id,p+k.xyy*e)+k.yyx*obj(id,p+k.yyx*e)+k.yxy*obj(id,p+k.yxy*e)+k.xxx*obj(id,p+k.xxx*e));vec3 l=p-ctr(id);vec3 al;if(id==0){vec3 m=normalize(l);vec2 w=m.xy/(1.+abs(m.z)*.6)*4.+3.;float e2=.02,c0=cr(w);N0=normalize(N0+vec3(-(cr(w+vec2(e2,0))-c0),-(cr(w+vec2(0,e2))-c0),0.)*16.*.12);al=.42*mix(vec3(.62,.60,.57),vec3(.24,.24,.26),S(.42,.62,fb(m.xy*2.2+4.)));}
  else if(id==1){float y=l.y;vec2 w=vec2(l.x+l.z,y)*mix(9.,20.,S(0.,3.5,y));float la=min(abs(fract(w.x+w.y)-.5),abs(fract(w.x-w.y)-.5));al=mix(vec3(.42,.24,.13),vec3(.10,.055,.035),S(.10,.22,la));}
  else if(id==2){al=vec3(.36,.25,.14)*(.5+.8*fb(l.xy*4.+l.z*3.));float r2=length(l.xz*vec2(1.,1.18));al*=mix(.12,1.,S(1.60,1.71,r2)+S(1.52,1.46,r2)+S(1.09,1.12,l.y));}else al=l.y<.10?vec3(.34,.20,.09)*(.4+.8*fb(l.xz*2.)):vec3(.70,.51,.28)*(.55+.35*S(.1,.35,fract(l.y*13.))+.35*fb(l.xz*3.+l.y*5.));
  vec3 L=normalize(vec3(.25,.35,-.35)),L2=normalize(vec3(id==0||id==2?.8:-.8,.45,.75));float om=1.;if(id>0){float x=.05;for(int i=0;i<18;i++){float d=obj(id,p+L2*x);if(d<.003){om=.15;break;}x+=max(d,.04);if(x>4.)break;}}
  vec3 co=al*(max(dot(N0,L2),0.)*vec3(1.4,1.02,.68)*.85*om+max(dot(N0,L),0.)*vec3(.30,.40,.95)*.35+vec3(.035,.04,.08));co+=pow(max(1.+dot(rd,N0),0.),3.)*vec3(.5,.6,1.)*.35;c=mix(co,c,1.-exp(-s*s*.006));}
 for(int i=0;i<3;i++){float f=float(i);float zi=fract(-a.x*.09+f/3.);vec2 w=u*(1.2+9.*(1.-zi));vec2 cc=floor(w*2.);float h_=h2(cc+f*9.);if(h_>.80){vec2 g=fract(w*2.)-.5-.3*vec2(sin(h_*90.),cos(h_*50.));vec2 di=normalize(u+1e-3);float lo=abs(dot(g,di)),la=abs(dot(g,vec2(-di.y,di.x)));c+=mix(vec3(.7,.8,1.),vec3(1.,.7,.4),h1(h_))*S(.035,.0,la)*S(.06+a.y*.35,.0,lo)*S(0.,.3,zi)*S(1.,.7,zi)*.8;}}
 c+=vec3(1.,.93,.85)*a.w;O=vec4(c,1);}`;

// (25/12) LE MOULAGE (Fiorelli, 1860) : coupe dans la cendre durcie ; le vide laissé par un corps se remplit de plâtre, puis la
// cendre s'efface. Volontairement sobre : une forme blanche, sans visage. a : (plâtre versé 0..1, cendre retirée 0..1)
export const MOU=COM+`
float sm(float a_,float b_,float k){float h=clamp(.5+.5*(b_-a_)/k,0.,1.);return mix(b_,a_,h)-k*h*(1.-h);}
float seg(vec2 p,vec2 A,vec2 B,float r0,float r1){vec2 k=B-A;float h=clamp(dot(p-A,k)/dot(k,k),0.,1.);return length(p-A-k*h)-mix(r0,r1,h);}
float corps(vec2 p){p.y-=.06;float d=length((p-vec2(-.56,.055))*vec2(.92,1.))-.105;d=sm(d,seg(p,vec2(-.46,.03),vec2(-.33,.01),.06,.11),.05);d=sm(d,seg(p,vec2(-.30,.01),vec2(.05,-.02),.145,.125),.07);d=sm(d,seg(p,vec2(.06,-.02),vec2(.36,.15),.125,.080),.05);d=sm(d,seg(p,vec2(.36,.15),vec2(.60,-.07),.070,.045),.03);d=sm(d,seg(p,vec2(.60,-.07),vec2(.71,-.05),.040,.026),.03);d=sm(d,seg(p,vec2(.05,-.07),vec2(.40,-.06),.095,.065),.05);d=sm(d,seg(p,vec2(.40,-.06),vec2(.74,-.11),.060,.036),.04);
 d=sm(d,seg(p,vec2(-.28,.08),vec2(-.40,.22),.060,.046),.03);d=sm(d,seg(p,vec2(-.40,.22),vec2(-.60,.19),.044,.030),.03);return d;}
float ht(vec2 p){float d=-corps(p);return sqrt(clamp(d*2.6-d*d*4.,0.,1.))*.24+.006*fb(p*26.);}
void main(){vec2 u=(gl_FragCoord.xy*2.-R)/R.x;vec2 q=(u-ta.xy)/ro.z;float d=corps(q)+.010*(n(q*60.)-.5);
 // les couches : pierres ponces claires en bas, cendre fine au-dessus
 float ond=.05*fb3(vec2(q.x*2.,3.))+.02*sin(q.x*3.);float co=q.y+ond;float g=fb(q*14.),gg=fb(q*60.);vec3 fin_=mix(vec3(.155,.140,.128),vec3(.25,.225,.20),g)*(.7+.6*gg);fin_*=.86+.14*sin(co*46.+g*5.);
 vec2 k=q*30.;vec2 c=floor(k);float po=0.,to=0.;for(int j=-1;j<2;j++)for(int i=-1;i<2;i++){vec2 o=vec2(i,j);float r=h2(c+o);vec2 w=fract(k)-o-.5-.34*vec2(sin(r*91.),cos(r*57.));float l=length(w*vec2(1.,1.2));float m=S(.50,.38,l);if(m>po){po=m;to=(.45+.6*r)*(1.05-.9*dot(w,vec2(.5,-.6)));}}
 vec3 gros=mix(vec3(.05,.045,.04),vec3(.50,.45,.385)*to,po);vec3 sol_=mix(gros,fin_,S(-.27,-.23,co));sol_*=.40+.85*exp(-dot(u-vec2(-.1,.15),u-vec2(-.1,.15))*.8);
 float bord=S(.05,.0,d);sol_*=1.-.45*bord*step(0.,d);
 vec2 e=vec2(.006,0);vec3 N0=normalize(vec3(ht(q-e.xy)-ht(q+e.xy),ht(q-e.yx)-ht(q+e.yx),2.*e.x*1.3));vec3 L=normalize(vec3(-.55,.75,.55));float di=max(dot(N0,L),0.);vec3 pl=vec3(.80,.77,.72)*(di*1.05+.16+.10*N0.y)*(.86+.22*fb(q*34.));
 float niv=mix(-.24,.34,a.x)+.006*sin(q.x*26.+t*5.)*(1.-a.x);float dans=S(.003,-.003,d);
 vec3 vide=vec3(.018,.015,.014)+vec3(.10,.08,.06)*S(-.05,.0,d)*S(-.1,.3,q.y);vec3 int_=mix(vide,pl,S(niv+.004,niv-.004,q.y));int_+=vec3(.5,.47,.42)*S(.012,.0,abs(q.y-niv))*(1.-S(.9,1.,a.x));
 vec3 fond_=vec3(.020,.022,.028)+vec3(.16,.13,.10)*exp(-dot(q-vec2(-.1,.1),q-vec2(-.1,.1))*2.2);fond_*=1.-.75*S(.10,.0,abs(q.y+.13))*S(.95,.3,abs(q.x));
 float ef=S(-.06,.06,a.y*1.35-(.55*fb(q*5.)+.45*n(q*40.))-.05*0.);vec3 col=mix(mix(sol_,fond_,ef),int_,dans);
 float jet=S(.013,.006,abs(q.x+.05+.004*sin(q.y*30.-t*14.)))*step(niv,q.y)*step(max(-d,0.)>0.?-1.:.0,q.y)*S(.0,.03,a.x)*S(1.,.94,a.x);col=mix(col,vec3(.88,.85,.79),jet*(1.-ef));
 col+=vec3(.9,.8,.65)*S(.06,.0,length(fract(u*9.+vec2(t*.05,-t*.12))-.5-.3*vec2(sin(h2(floor(u*9.+vec2(t*.05,-t*.12)))*90.),0.)))*step(.86,h2(floor(u*9.+vec2(t*.05,-t*.12))))*.10;
 O=vec4(col,1);}`;
