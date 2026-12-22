/* Scène de particules (WebGL2, sans bibliothèque). Huit formes, une par vue :
   0 flux des essais à travers les portes · 1 effet avant et après frais · 2 marchés × années · 3 registre chaîné
   · 4 idées et leurs sources · 5 cent tentatives chez Lucid · 6 activité jour par jour · 7 équipes d'agents.
   Tout le mouvement est calculé sur la carte graphique ; le JS ne fait que piloter des réglages. */
// Qui écrit à qui : départ, arrivée, courbure du faisceau.
const LIENS = [[0, 1, .07], [1, 2, .12], [1, 3, -.12], [1, 4, .62], [1, 5, .05], [2, 5, .1], [3, 5, -.1], [4, 5, .06], [5, 1, .16], [1, 0, .07], [5, 2, .1], [5, 3, -.1]];
const PORTES = [.36, .64, .88], TAU = Math.PI * 2, OR = 2.399963;

// NE essais, NI idées, NR lignes de registre : tailles lues dans les données.
const VERT = (NE, NI, NR) => `#version 300 es
precision highp float;
in vec4 aA; in vec4 aR; in vec3 aC;
uniform vec4 uE[${NE}];
uniform float uT, uMix, uPx, uSel, uSelF, uPulse, uAge, uCache;
uniform int uDe, uA;
uniform vec2 uHalf, uRot, uOff; uniform vec3 uChoc; uniform vec3 uC1, uC2;
uniform vec2 uCell;
uniform float uHov, uFr, uEch, uTaux, uJ[60], uNJ; uniform vec2 uLim; uniform vec4 uN[${NI}]; uniform float uNe[${NI}];
uniform vec4 uG[6]; uniform vec4 uL[12];
out vec4 vC;
const float TAU=6.2831853;
bool haut(){ return uHalf.x < .8; }
float rayon(float s){
  float a=exp(-pow((s-.36)/.12,2.)), b=exp(-pow((s-.64)/.09,2.));
  return mix(.94,.46,smoothstep(0.,.72,s))*(1.-.66*a-.5*b)+.06*(1.-s);
}
vec3 axe(float s,vec2 yz){
  return haut()? vec3(yz.x*uHalf.x*.95, .66-1.15*s, yz.y*.5) : vec3((s*2.-1.)*uHalf.x*.95, yz.x*.8, yz.y*.8);
}
vec3 fil(float th,float s){ float g=th+s*4.6+uT*.09; float r=rayon(s); return axe(s,vec2(cos(g),sin(g))*r); }
vec3 helice(float u,float ph){
  float g=u*12.5+uT*.28+ph; float r=haut()?.5*uHalf.x:.36;
  float l=(u*2.-1.);
  return haut()? vec3(cos(g)*r,.12-l*.55,sin(g)*r) : vec3(l*uHalf.x*.88,cos(g)*r,sin(g)*r);
}
float alea(float n){ return fract(sin(n*12.9898+4.1)*43758.5453); }
float montagne(float x){ float d=x*(uNJ-1.), h=0.; int c=int(floor(d+.5)); for(int k=max(0,c-3);k<=min(int(uNJ)-1,c+3);k++){ float e=(d-float(k))/.52; h+=uJ[k]*exp(-e*e); } return h; }
vec3 boule(float a,float b){ float z=b*2.-1., q=sqrt(max(0.,1.-z*z)); return vec3(cos(a*TAU)*q,sin(a*TAU)*q,z); }
vec3 poussiere(float k){ return vec3((aR.x*2.-1.)*uHalf.x*1.3,(aR.y*2.-1.)*1.15,aR.z*2.2-1.5)+.05*vec3(sin(uT*.2+aR.w*40.),cos(uT*.17+aR.x*30.),0.); }

vec3 equipe(float n){ return n<.5?vec3(1.):n<1.5?vec3(.78,.80,.88):n<2.5?vec3(.18,.86,.95):n<3.5?vec3(1.,.66,.18):n<4.5?vec3(.62,.36,1.):vec3(1.,.24,.58); }
void forme(int f, out vec3 p, out vec4 c){
  int i=int(aA.x+.5); vec4 e=uE[clamp(i,0,${NE - 1})]; bool sel=abs(aA.x-uSel)<.5; float actif=uSelF;
  p=vec3(0.); c=vec4(0.);
  if(aA.z>1.5){ p=poussiere(1.); c=vec4(mix(uC1,vec3(1.),.4),.10+.14*fract(aR.w*7.)); return; }
  if(f==0){
    if(aA.z>.5){
      int g=i-(i/3)*3; float s=g==0?.36:g==1?.64:.88; float an=aR.x*TAU+uT*(g==1?-.05:.05);
      float r=(g==2?.40:rayon(s)+.075)+(aR.y-.5)*.014;
      if(aR.z>.8) r+=.035;
      p=axe(s+(aR.w-.5)*.004,vec2(cos(an),sin(an))*r);
      float tiret=g==2?step(.45,fract(aR.x*28.)):1.;
      c=vec4(g==2?vec3(.62):mix(uC1,vec3(1.),.65),(g==2?.34:.75)*tiret); return;
    }
    float mort=e.x, u=fract(aA.y+uT*(.016+.012*aR.w)), s=u*(mort+.24), d=max(0.,(s-mort)/.24);
    float ss=min(s,mort); bool ruban=aR.x>.42&&!(mort>.5&&s>.39);
    float q=ruban? floor(ss*96.)/96. : ss;
    q=min(q,mort);
    float th=e.w+(ruban?(aR.y-.5)*.34:(aR.y-.5)*.02);
    p=fil(th,q); p+=(aR.yzw-.5)*(ruban?.006:.012);
    vec3 dir=normalize(aR.xyz-.5+1e-4);
    float dd=pow(d,.7);
    p+=dir*dd*.42; p+=axe(.5+d*.10,vec2(0.))-axe(.5,vec2(0.)); p.y-=d*d*.42;
    float col=smoothstep(.0,.36,s);
    vec3 k=mix(uC2,uC1,col); k=mix(k,vec3(1.),.42*exp(-pow((s-.36)/.07,2.)));
    if(mort>.5) k=mix(k,vec3(1.),.35);
    k=mix(k,vec3(1.,.36,.22),smoothstep(0.,.35,d));
    float a=(ruban?.34:.62)*(1.-d)*(1.-d)*smoothstep(0.,.05,s);
    if(mort>.5&&s>.4) a*=1.9;
    if(sel){ float w=exp(-pow((s-uPulse)*26.,2.)); float tr=smoothstep(uPulse-.34,uPulse,s)*step(s,uPulse);
      k=mix(k,vec3(1.),actif*.85); a=mix(a,(ruban?.35:1.)*(1.-d)*(.45+tr*.9+w*3.),actif); }
    else a*=1.-.42*actif;
    if(abs(aA.x-uHov)<.5){ k=vec3(1.); a=max(a,(ruban?.4:1.)*(1.-d)); }
    c=vec4(k,a); return;
  }
  if(f==1){
    float W=uHalf.x*.88, y0=haut()?.26:.2, K=haut()?1.35:1.75;
    if(aA.z>.5){
      float x=(aR.x*2.-1.)*W*1.03; bool seuil=(i-(i/3)*3)>0;
      p=vec3(x,y0+(seuil?.08*K:0.),(aR.y-.5)*.02); float t=seuil?step(.5,fract(aR.x*60.)):1.;
      c=vec4(vec3(1.),(seuil?.5:.7)*t); return;
    }
    float pas=2.*W/${NE}.; float x=(aA.x-${((NE - 1) / 2).toFixed(1)})*pas; bool av=aR.x<.34; float f1=fract(aA.y+uT*(av?.03:.055));
    av=aR.x<.2; float v=av? e.y*aR.y : mix(e.y,e.z,uFr)*pow(f1,.8);
    float an=aR.z*TAU, r=pas*.36*sqrt(aR.w);
    p=vec3(x+cos(an)*r, y0+v*K, sin(an)*r*2.5);
    if(!av){ float fuite=step(.93,aR.y); p.y-=fuite*f1*f1*.16; }
    vec3 bas=mix(uC1,vec3(1.,.36,.24),.45); vec3 k=av? vec3(.75,.8,.9) : mix(vec3(1.),mix(vec3(.82,.87,.96),e.z<0.?bas:uC1,uFr),smoothstep(0.,.35,f1));
    float a=av?.22:.34+.25*(1.-f1);
    if(sel){ k=mix(k,vec3(1.),.8*actif); a=mix(a,1.,actif*.8);} else a*=1.-.4*actif;
    c=vec4(k,a); return;
  }
  if(f==2){
    float W=uHalf.x*(haut()?.76:.8);
    float cx,cz,n=aC.z; float X,Z,h=0.; vec3 k; float a;
    if(aA.z>.5){ bool ligne=aR.w<.5; cx=ligne?aR.x*17.:floor(aR.x*18.); cz=ligne?floor(aR.y*9.):aR.y*8.; k=uC1; a=.22; }
    else {
      cx=aC.x+.08+.84*aR.x; cz=aC.y+.08+.84*aR.y;
      float v=.5+.5*sin(uT*.9+aC.x*.55+aC.y*.9); float t=fract(aR.z+uT*.05*(1.+aR.w));
      if(n<.5){ cx=aC.x+.5+(aR.x-.5)*.42; cz=aC.y+.5+(aR.y-.5)*.42; h=t*(.52+.2*v); k=mix(vec3(1.),uC1,smoothstep(0.,.5,t)); a=.95*(1.-t); }
      else if(n<1.5){ h=t*(.13+.07*v); k=uC1; a=.5*(1.-t*.7); }
      else if(n<3.5){ h=aR.z*.03; k=mix(uC2,vec3(1.),.1); a=.30; }
      else { h=aR.z*.008; k=vec3(1.,.30,.24); a=.20+.05*v; }
      if(abs(aC.x-uCell.x)<.5&&abs(aC.y-uCell.y)<.5){ k=vec3(1.); a=1.; h+=.03; }
    }
    X=(cx/17.*2.-1.)*W; Z=(cz/8.*2.-1.)*(haut()?.52:.70);
    float ti=haut()?.95:.78;
    p=vec3(X,h*sin(1.5708-ti+.55)-Z*sin(ti)-.16,Z*cos(ti)+h*.3); p.y+=haut()?.36:.2;
    c=vec4(k,a); return;
  }
  if(f==4){
    int n=i-(i/${NI})*${NI}; vec4 q=uN[n]; float et=uNe[n]; bool vu=abs(uCell.x-float(n))<.5;
    vec3 c0=vec3(q.xy,q.z)+vec3(sin(uT*.31+float(n)*1.7),cos(uT*.27+float(n)*2.3),0.)*.012;
    float O=haut()?.115:.17; float R0=(et>2.5?.085:et>1.5?.07:.05)*(haut()?.72:.9); vec3 kc=et>2.5?vec3(1.):et>1.5?uC1:et>.5?vec3(1.,.36,.24):vec3(.26,.29,.36);
    if(aA.z>.5){ float an=aR.x*TAU+uT*.1; float r=O+.004*aR.y; p=c0+vec3(cos(an)*r,sin(an)*r*.92,sin(an+float(n))*.05); c=vec4(kc,.32); return; }
    if(aR.x<.56){ p=c0+boule(aR.y+uT*.02,aR.z)*R0*(fract(aR.w*31.)<.75?1.:aR.w); c=vec4(vu?vec3(1.):mix(kc,vec3(1.),.08),vu?1.2:.42); }
    else { float m=floor(aR.y*q.w); float an=m/q.w*TAU+uT*.1+float(n); vec3 s=c0+vec3(cos(an)*O,sin(an)*O*.92,sin(an+float(n))*.05);
      if(aR.x<.82){ p=s+boule(aR.z,aR.w)*.017; c=vec4(mix(kc,vec3(1.),.35),vu?1.1:.5); }
      else { float g=fract(aR.z-uT*.09*(.6+aR.w)); p=mix(c0,s,.35+.65*g); c=vec4(kc,vu?.9:.4); } }
    return;
  }
  if(f==5){
    float W=uHalf.x*.88, K=haut()?.36:.44, y0=haut()?.12:.1;
    if(aA.z>.5){ int g=i-(i/3)*3; float y=g==0?uLim.x:g==1?-uLim.y:0.; float t=g==2?step(.6,fract(aR.x*70.)):1.;
      p=vec3((aR.x*2.-1.)*W*1.04,y0+y*K+(aR.y-.5)*.008,0.); c=vec4(g==0?vec3(1.):g==1?vec3(1.,.36,.24):vec3(.6),(g==2?.35:.95)*t); return; }
    float id=floor(aR.x*100.); bool gagne=id<uTaux*100.-.5; float h1=alea(id),h2=alea(id+31.),h3=alea(id+77.);
    float fin=gagne?.55+.43*h1:.10+.84*h1; float u=fract(aA.y+uT*.022); float t=u; bool eclat=fract(aR.w*53.)<.16; if(eclat) t=1.;
    float env=sin(t*3.14159); float bruit=(sin(t*(9.+h2*9.)+h3*20.)*.5+sin(t*(23.+h1*14.)+h2*30.)*.3+sin(t*61.+h1*50.)*.12)*env;
    float cible=gagne?uLim.x:-uLim.y; float y=cible*pow(t,1.15)+bruit*.42*uLim.y+env*(gagne?0.:.55*h2*uLim.x);
    y=clamp(y,-uLim.y,uLim.x);
    p=vec3((t*fin*2.-1.)*W,y0+y*K,(h3-.5)*.5)+(aR.yzw-.5)*.007;
    vec3 k=gagne?mix(uC1,vec3(1.),.55):mix(uC2,vec3(1.,.36,.24),smoothstep(.5,1.,t)); float a=gagne?1.15:.26;
    if(eclat){ float g=fract(aR.y+uT*.12); p+=normalize(aR.xyz-.5+1e-4)*g*.10; p.y+=(gagne?.16:-.14)*g*g; a=(gagne?1.1:.5)*(1.-g); }
    c=vec4(k,a); return;
  }
  if(f==6){
    float W=uHalf.x*(haut()?.9:.92); if(aA.z>.5){ p=vec3((aR.x*2.-1.)*W,-.34+(haut()?.1:0.),.55); c=vec4(uC1,.3); return; }
    float r=floor(aR.y*34.)/33.; float x=aR.x; float pr=exp(-pow((r-.62)/.26,2.));
    float h=montagne(x)/40.; h=pow(h,.72)*pr; float ride=.5+.5*sin(x*46.+r*17.+uT*.7+sin(r*9.)*3.);
    float y=h*(haut()?.74:.7)+ride*(.018+.05*h);
    float per=.72+.28*r; p=vec3((x*2.-1.)*W*per,y-.12-r*.30+(haut()?.1:0.),(r-.5)*1.3+(aR.z-.5)*.006);
    float av=exp(-pow((x-fract(uT*.055)*1.2+.1)*13.,2.));
    vec3 k=mix(uC2,mix(uC1,vec3(1.),.4),clamp(h*1.7+.12,0.,1.)); float a=.16+.55*h+av*.5; a*=.35+.65*r;
    if(uCell.x>=0.&&abs(x*(uNJ-1.)-uCell.x)<.4){ k=vec3(1.); a=1.; }
    c=vec4(k,a); return;
  }
  if(f==7){
    int n=i-(i/6)*6; vec4 g=uG[n]; vec3 kc=equipe(float(n)); vec3 c0=vec3(g.xy,0.);
    if(aA.z>.5){ float an=aR.x*TAU+uT*(n-(n/2)*2==0?.12:-.12); float cran=step(.5,fract(aR.x*12.)); float r=g.z*(1.45+.5*floor(aR.w*2.)); if(aR.w>.5&&cran<.5) r=g.z*1.45;
      p=c0+vec3(cos(an)*r,sin(an)*r*.96,sin(an*2.+float(n))*.03); c=vec4(mix(kc,vec3(1.),g.w*.6),.42+.6*g.w); return; }
    if(aR.x<.24){ float q=fract(aR.w*17.); float r=g.z*(q<.7?1.:q)*(1.+.12*g.w*sin(uT*5.+aR.y*9.)); p=c0+boule(aR.y+uT*.03,aR.z)*r; if(q>.94) p+=boule(aR.y,aR.z)*g.z*fract(aR.w*91.+uT*.15)*.9;
      c=vec4(mix(kc,vec3(1.),.7*g.w),.34+.8*g.w); return; }
    int e2=int(fract(aA.x*.0263+aR.x*7.31)*12.); vec4 l=uL[e2]; int ia=int(l.x+.5), ib=int(l.y+.5);
    vec3 a0=vec3(uG[ia].xy,0.), b0=vec3(uG[ib].xy,0.); vec2 dv=b0.xy-a0.xy; vec2 pe=normalize(vec2(-dv.y,dv.x));
    float br=floor(aR.y*26.)/25.-.5; float t=fract(aA.y+uT*.045*(.6+aR.w)); float ev=sin(t*3.14159);
    vec3 m0=(a0+b0)*.5+vec3(pe*l.z*2.,0.); p=mix(mix(a0,m0,t),mix(m0,b0,t),t);
    float tw=br*6.2831+t*3.+uT*.22; p+=vec3(pe*cos(tw),sin(tw))*ev*(.055+.05*l.w)*(.4+abs(br)*1.6); p+=(aR.yzw-.5)*(.006+.014*l.w);
    float pq=exp(-pow((t-fract(uT*.55+br*.12))*9.,2.));
    c=vec4(mix(equipe(l.x),vec3(1.),l.w*(.25+.6*pq)),.12+l.w*(.45+1.6*pq)); return;
  }
  if(aA.z>.5){ float u=aR.x; p=mix(helice(floor(u*${NR}.)/${NR - 1}.,0.),helice(floor(u*${NR}.)/${NR - 1}.,3.1416),aR.y); c=vec4(uC1,.16); return; }
  if(aR.x<.46){
    float n=floor(aR.y*${NR}.); float u=n/${NR - 1}.; float zz=aR.z*2.-1., aa=aA.y*TAU, hh=fract(aR.w*37.); vec3 dir=vec3(cos(aa)*sqrt(1.-zz*zz),sin(aa)*sqrt(1.-zz*zz),zz);
    float bat=exp(-pow(fract(uT*.11)*${NR + 2}.-1.-n,2.)*.8);
    p=helice(u,0.)+dir*(.034+.012*bat)*(hh<.16?1.5+hh*6.:1.);
    bool vis=abs(n-uCell.x)<.5; c=vec4(vis?vec3(1.):mix(uC1,vec3(1.),.25+.75*bat),vis?.9:.34+.7*bat);
  } else {
    float u=fract(aA.y+uT*.012); bool deux=aR.x>.76;
    p=helice(u,deux?3.1416:0.)+(aR.yzw-.5)*(deux?.05:.022);
    c=vec4(mix(uC2,uC1,u),deux?.22:.5);
  }
}
void main(){
  vec3 pa,pb; vec4 ca,cb; forme(uA,pb,cb);
  vec3 p=pb; vec4 c=cb;
  if(uMix<1.){
    forme(uDe,pa,ca);
    float m=clamp((uMix-aR.w*.38)/.62,0.,1.); m=m*m*m*(m*(m*6.-15.)+10.); float o=sin(m*3.14159);
    p=mix(pa,pb,m); float g=o*1.5*(aR.y-.3); p.xy=mat2(cos(g),-sin(g),sin(g),cos(g))*p.xy;
    p+=(aR.xyz-.5)*o*.55; c=mix(ca,cb,m); c.a*=1.-.35*o;
  }
  if(uAge<3.){
    vec2 dl=p.xy-uChoc.xy; float d=length(dl); float w=exp(-pow((d-uAge*1.25)*7.,2.))*exp(-uAge*1.9);
    p.xy+=dl/max(d,.02)*w*.13; c.rgb=mix(c.rgb,vec3(1.),w*.6); c.a*=1.+w*2.2;
  }
  float cy=cos(uRot.x),sy=sin(uRot.x),cx=cos(uRot.y),sx=sin(uRot.y);
  p=vec3(cy*p.x+sy*p.z,p.y,-sy*p.x+cy*p.z); p=vec3(p.x,cx*p.y-sx*p.z,sx*p.y+cx*p.z);
  float z=3.4/(3.4-p.z);
  gl_Position=vec4((p.xy*z*uEch+uOff)/uHalf,0.,1.);
  gl_Position.y=p.y*z*uEch+uOff.y;
  float t=(aA.z>1.5?1.5:1.15+aR.w*1.05)*z*uPx;
  gl_PointSize=max(1.,t*1.7); vC=vec4(c.rgb,1.)*clamp(c.a,0.,1.6)*uCache;
}`;
const FRAG = `#version 300 es
precision mediump float; in vec4 vC; out vec4 o;
void main(){ float r=length(gl_PointCoord-.5)*2.; float a=smoothstep(1.,.15,r); o=vec4(vC.rgb*a,1.); }`;

export class Scene {
  constructor(canvas, essais, contamination, idees, jours, lignes) {
    this.lignes = lignes; this.pic = Math.max(...jours.map(j => j[1]));
    this.c = canvas; this.essais = essais; this.mobile = innerWidth < 760;
    const gl = this.gl = canvas.getContext("webgl2", { antialias: false, alpha: false, powerPreference: "high-performance" });
    if (!gl) throw new Error("WebGL2 indisponible");
    this.e = essais.map((x, i) => [x.porte === 2 ? PORTES[1] : PORTES[0], x.brut, x.net, (i * OR) % TAU]);
    const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
    const p = this.p = gl.createProgram();
    gl.attachShader(p, sh(gl.VERTEX_SHADER, VERT(essais.length, idees.length, lignes))); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, FRAG)); gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    gl.useProgram(p);
    const cellules = Object.values(contamination).flatMap((l, z) => l.map((n, x) => [x, z, n]));
    const N = this.total = this.mobile ? 34000 : 84000, D = new Float32Array(N * 11);
    let graine = 7; const al = () => (graine = (graine * 16807) % 2147483647) / 2147483647;
    for (let k = 0; k < N; k++) {
      const q = al(), genre = q < .9 ? 0 : q < .975 ? 1 : 2, o = k * 11;
      const cel = cellules[Math.floor(al() * cellules.length)];
      D.set([Math.floor(al() * essais.length), al(), genre, al(), al(), al(), al(), al(), cel[0], cel[1], cel[2]], o);
    }
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, D, gl.STATIC_DRAW);
    [["aA", 4, 0], ["aR", 4, 16], ["aC", 3, 32]].forEach(([n, t, d]) => { const l = gl.getAttribLocation(p, n); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, t, gl.FLOAT, false, 44, d); });
    this.u = new Proxy({}, { get: (o, n) => o[n] ??= gl.getUniformLocation(p, n) });
    gl.uniform4fv(this.u.uE, new Float32Array(this.e.flat()));
    this.idees = idees; this.jours = jours; gl.uniform1fv(this.u["uJ[0]"], new Float32Array(jours.map(j => j[1] / this.pic * 40))); gl.uniform1f(this.u.uNJ, jours.length);
    gl.uniform1fv(this.u["uNe[0]"], new Float32Array(idees.map(i => ({ candidate: 3, testee: 2, rejetee_avant_experience: 1 })[i.statut] ?? 0)));
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.clearColor(.027, .031, .039, 1);
    Object.assign(this, { t: 0, de: 0, a: 0, mix: 1, sel: -1, selF: 0, hov: -1, taux: .12, vTaux: .12, lim: [1, .8], vLim: [1, .8], pulse: -1, flux: new Array(12).fill(0), vFlux: new Array(12).fill(0), feu: new Array(6).fill(0), vFeu: new Array(6).fill(0), vOff: [0, 0], ech: 1, vEch: 1, fr: 1, vFr: 1, age: 9, choc: [0, 0, 0], cell: [-1, -1], rot: [0, 0], vise: [0, 0], off: [0, 0], c1: [1, .64, .18], c2: [.36, .46, .72], v1: [1, .64, .18], v2: [.36, .46, .72], part: 1, lent: 0, cache: 0 });
    this.taille();
  }
  taille() {
    const r = this.c.getBoundingClientRect(); this.w = r.width; this.h = r.height;
    this.dpr = Math.min(devicePixelRatio || 1, this.lent > 1 ? 1.25 : 2);
    this.c.width = Math.round(this.w * this.dpr); this.c.height = Math.round(this.h * this.dpr);
    this.gl.viewport(0, 0, this.c.width, this.c.height);
    this.demi = [this.w / this.h, 1]; this.haut = this.demi[0] < .8;
    this.gl.uniform4fv(this.u["uN[0]"], new Float32Array(this.idees.flatMap((x, i) => [...this.noeud(i), new Set([...x.sources, ...x.contraires]).size])));
  }
  agent(n) { const h = this.haut, P = h ? [[0, .74], [0, .4], [-.66, .1], [.66, .1], [0, -.62], [0, -.2]] : [[0, .74], [0, .32], [-.72, .02], [.72, .02], [0, -.76], [0, -.28]]; return [P[n][0] * this.demi[0], P[n][1], 0]; }
  vers(f, c1, c2) { this.v1 = c1; this.v2 = c2; if (f !== this.a) { this.de = this.a; this.a = f; this.mix = 0; } }
  onde(p) { this.choc = p; this.age = 0; }
  // Mêmes formules que le shader, pour accrocher les étiquettes HTML aux particules.
  rayon(s) { const a = Math.exp(-(((s - .36) / .12) ** 2)), b = Math.exp(-(((s - .64) / .09) ** 2)), m = Math.min(1, s / .72); return (.94 + (.46 - .94) * m * m * (3 - 2 * m)) * (1 - .66 * a - .5 * b) + .06 * (1 - s); }
  axe(s, y, z) { return this.haut ? [y * this.demi[0] * .95, .66 - 1.15 * s, z * .5] : [(s * 2 - 1) * this.demi[0] * .95, y * .8, z * .8]; }
  fil(i, s) { const g = this.e[i][3] + s * 4.6 + this.t * .09, r = this.rayon(s); return this.axe(s, Math.cos(g) * r, Math.sin(g) * r); }
  colonne(i, v) { return [(i - (this.e.length - 1) / 2) * 2 * this.demi[0] * .88 / this.e.length, (this.haut ? .26 : .2) + v * (this.haut ? 1.35 : 1.75), 0]; }
  cellule(x, z, h = 0) {
    const W = this.demi[0] * (this.haut ? .76 : .8), ti = this.haut ? .95 : .78, Z = ((z + .5) / 4 - 1) * (this.haut ? .52 : .7);
    return [((x + .5) / 17 * 2 - 1) * W, h * Math.sin(1.5708 - ti + .55) - Z * Math.sin(ti) + (this.haut ? .2 : .04), Z * Math.cos(ti) + h * .3];
  }
  perle(n) { const u = n / (this.lignes - 1), g = u * 12.5 + this.t * .28, r = this.haut ? .5 * this.demi[0] : .36, l = u * 2 - 1; return this.haut ? [Math.cos(g) * r, .12 - l * .55, Math.sin(g) * r] : [l * this.demi[0] * .88, Math.cos(g) * r, Math.sin(g) * r]; }
  noeud(i) {
    const c = this.haut ? 3 : 5, l = Math.floor(i / c), N = this.idees.length, d = Math.floor((N - 1) / c), n = l === d ? N - l * c : c, e = Math.min(1, (this.haut ? 4 : 2) / Math.max(1, d)), x = n === 1 ? 0 : (i % c - (n - 1) / 2) / ((c - 1) / 2);
    return this.haut ? [x * this.demi[0] * .66, .52 - l * .23 * e + (i % 2) * .04, Math.sin(i * 1.7) * .12] : [x * this.demi[0] * .74 + (l % 2) * .06, .37 - l * .37 * e + (i % 2 ? -.045 : .045), Math.sin(i * 1.7) * .22];
  }
  crete(k) {
    const r = .62, h = (this.jours[k][1] / this.pic) ** .72, W = this.demi[0] * (this.haut ? .9 : .92);
    return [(k / (this.jours.length - 1) * 2 - 1) * W * (.72 + .28 * r), h * (this.haut ? .74 : .7) + .02 - .12 - r * .3 + (this.haut ? .1 : 0), (r - .5) * 1.3];
  }
  ligne(x, v) { return [x * this.demi[0] * .88, (this.haut ? .12 : .1) + v * (this.haut ? .36 : .44), 0]; }
  projette(p) {
    const [a, b] = this.rot, x = Math.cos(a) * p[0] + Math.sin(a) * p[2], z0 = -Math.sin(a) * p[0] + Math.cos(a) * p[2];
    const y = Math.cos(b) * p[1] - Math.sin(b) * z0, z = Math.sin(b) * p[1] + Math.cos(b) * z0, k = 3.4 / (3.4 - z);
    return [((x * k * this.ech + this.off[0]) / this.demi[0] * .5 + .5) * this.w, (.5 - (y * k * this.ech + this.off[1]) * .5) * this.h];
  }
  image(dt) {
    const gl = this.gl, u = this.u, li = (a, b, v) => a + (b - a) * (1 - Math.exp(-dt * v));
    this.t += dt; this.mix = Math.min(1, this.mix + dt / 1.9); this.age += dt; this.cache = li(this.cache, 1, 1.6);
    const bal = this.a === 0 ? .13 : .07;
    this.rot[0] = li(this.rot[0], this.vise[0] * .22 + Math.sin(this.t * .13) * bal - (this.a === 0 && !this.haut ? .36 : 0), 3);
    this.rot[1] = li(this.rot[1], this.vise[1] * .14 + Math.cos(this.t * .11) * bal * .4, 3);
    this.selF = li(this.selF, this.sel >= 0 ? 1 : 0, 6);
    for (let k = 0; k < 3; k++) { this.c1[k] = li(this.c1[k], this.v1[k], 3); this.c2[k] = li(this.c2[k], this.v2[k], 3); }
    this.taux = li(this.taux, this.vTaux, 2.5); for (const k of [0, 1]) this.lim[k] = li(this.lim[k], this.vLim[k], 3);
    for (let k = 0; k < 12; k++) this.flux[k] = li(this.flux[k], this.vFlux[k], 3.5); for (let k = 0; k < 6; k++) this.feu[k] = li(this.feu[k], this.vFeu[k], 4); for (const k of [0, 1]) this.off[k] = li(this.off[k], this.vOff[k], 2.5);
    if (this.a === 7 || (this.de === 7 && this.mix < 1)) {
      const t = this.haut ? .06 : .085; gl.uniform4fv(u["uG[0]"], [0, 1, 2, 3, 4, 5].flatMap(n => { const p = this.agent(n); return [p[0], p[1], t * [.75, .95, 1.15, 1.15, .85, 1.35][n], this.feu[n]]; }));
      gl.uniform4fv(u["uL[0]"], LIENS.flatMap(([a, b, c], k) => [a, b, c * (this.haut ? .6 : 1), this.flux[k]]));
    }
    this.ech = li(this.ech, this.vEch, 2.5); this.fr = li(this.fr, this.vFr, 3.2);
    gl.clear(gl.COLOR_BUFFER_BIT); gl.uniform1f(u.uEch, this.ech); gl.uniform1f(u.uFr, this.fr); gl.uniform1f(u.uHov, this.hov); gl.uniform1f(u.uTaux, Math.round(this.taux * 100) / 100); gl.uniform2fv(u.uLim, this.lim);
    gl.uniform1f(u.uT, this.t); gl.uniform1f(u.uMix, this.mix); gl.uniform1i(u.uDe, this.de); gl.uniform1i(u.uA, this.a);
    gl.uniform1f(u.uPx, this.dpr * Math.min(1.25, Math.max(.8, this.h / 850))); gl.uniform1f(u.uSel, this.sel); gl.uniform1f(u.uSelF, this.selF); gl.uniform1f(u.uPulse, this.pulse);
    gl.uniform1f(u.uAge, this.age); gl.uniform1f(u.uCache, this.cache); gl.uniform2fv(u.uHalf, this.demi); gl.uniform2fv(u.uRot, this.rot); gl.uniform2fv(u.uOff, this.off);
    gl.uniform3fv(u.uChoc, this.choc); gl.uniform3fv(u.uC1, this.c1); gl.uniform3fv(u.uC2, this.c2); gl.uniform2fv(u.uCell, this.cell);
    gl.drawArrays(gl.POINTS, 0, Math.floor(this.total * this.part));
  }
  ralentit() { this.lent++; this.part = Math.max(.35, this.part * .72); this.taille(); }
}
