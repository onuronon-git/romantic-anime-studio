"""Programs for the graphics driver. HEAD holds what all of them share: the lens matrix, haze and the size of the blur circle."""
VS = '''#version 330
uniform mat4 M; uniform vec3 eye; uniform float mixt; uniform vec3 jr; uniform vec3 ju; uniform float flat_view;
vec3 lift(vec3 p,float rank){ return flat_view>.5 ? p : p+(eye-p)*rank*2.5e-5; }
'''
FS = '''#version 330
layout(location=0) out vec4 o; layout(location=1) out vec4 oc;
uniform vec4 lens; uniform vec4 haze; uniform float flat_view; uniform float add; uniform float clipz; uniform vec3 eye;
uniform sampler2D mask; uniform mat4 maskM; uniform float has_mask;
in vec3 wp;
float extra=0.;
void put(vec4 c){                                   // c: colour already multiplied with its opacity
#ifndef WHOLE
  if(clipz>-1e5 && wp.z<clipz) discard;
#endif
  if(has_mask>.5){ vec3 q=(maskM*vec4(wp,1)).xyz; float m=(q.x<0.||q.y<0.||q.x>1.||q.y>1.)?0.:texture(mask,q.xy).r; if(has_mask>1.5) m=1.-m; c*=m; }
#ifndef WHOLE
  if(c.a<.003 && dot(c.rgb,vec3(1))<.003) discard;
#endif
  float coc=0., near=0.; if(flat_view<.5){ float z=1./gl_FragCoord.w; near=step(z,lens.y); coc=lens.x*abs(z-lens.y)/z+extra*lens.w/z; float k=1.-exp(-haze.a*max(z-lens.z,0.)); c.rgb=mix(c.rgb,haze.rgb*c.a*(1.-add),k); }
  o=vec4(c.rgb,c.a*(1.-add)); float cover=smoothstep(.02,.3,c.a)*(1.-add); oc=vec4(coc*cover,near*cover,0,cover); }
'''
FILL_V = VS + '''in vec3 p0; in vec3 p1; in vec4 col; in vec2 rs; out vec4 c; out vec3 wp; out float so;
void main(){ vec3 p=mix(p0,p1,mixt); p+=(jr+ju)*rs.y; wp=p; gl_Position=M*vec4(lift(p,rs.x),1); c=col; so=rs.y; }'''
FILL_F = FS + 'in vec4 c; in float so; void main(){ extra=so; put(vec4(c.rgb*c.a,c.a)); }'
LINE_V = VS + '''in vec3 p0; in vec3 t0; in vec3 p1; in vec3 t1; in float w; in vec4 col; in vec2 rs; out vec4 c; out vec3 wp; out float so;
void main(){ vec3 p=mix(p0,p1,mixt), t=mix(t0,t1,mixt); vec3 see=flat_view>.5?vec3(0,0,1):eye-p; vec3 n=cross(t,see); float l=length(n); p+=(l>1e-7?n/l:vec3(0))*w+(jr+ju)*rs.y; wp=p; gl_Position=M*vec4(lift(p,rs.x),1); c=col; so=rs.y; }'''
DOT_V = VS + '''uniform vec3 vr; uniform vec3 vu; in vec3 p; in float size; in vec4 col; in vec2 corner; out vec4 c; out vec3 wp; out vec2 q;
void main(){ wp=p+(vr*corner.x+vu*corner.y)*size; gl_Position=M*vec4(wp,1); c=col; q=corner; }'''
DOT_F = FS + 'in vec4 c; in vec2 q; void main(){ float a=1.-smoothstep(.72,1.,length(q)); if(a<=0.) discard; put(vec4(c.rgb*c.a*a,c.a*a)); }'
PIC_V = VS + '''in vec3 p0; in vec3 p1; in vec2 uv; in vec2 rs; out vec2 u; out vec3 wp; void main(){ vec3 p=mix(p0,p1,mixt)+(jr+ju)*rs.y; wp=p; gl_Position=M*vec4(lift(p,rs.x),1); u=uv; }'''
PIC_F = FS + '''uniform sampler2D pic; uniform float op; uniform float gain; uniform float srgb; uniform vec3 shift; in vec2 u; void main(){ vec4 t=texture(pic,u); t.rgb=clamp(t.rgb+shift,0.,1.); t.a*=op; vec3 c=srgb>.5?pow(t.rgb,vec3(2.2)):t.rgb; put(vec4(c*gain*t.a,t.a)); }'''
MESH_V = VS + '''in vec3 p0; in vec3 n0; in vec3 p1; in vec3 n1; in vec2 uv; in vec4 col; out vec3 n; out vec2 u; out vec4 c; out vec3 wp;
void main(){ wp=mix(p0,p1,mixt); n=mix(n0,n1,mixt); u=uv; c=col; gl_Position=M*vec4(wp,1); }'''
MESH_F = FS + '''in vec3 n; in vec2 u; in vec4 c;
uniform vec3 sun; uniform vec3 sun_col; uniform vec3 sky_dir; uniform vec3 sky_top; uniform vec3 sky_low; uniform float ambient;
uniform sampler2DShadow sh_sun; uniform sampler2DShadow sh_sky; uniform mat4 sunM; uniform mat4 skyM; uniform float shadows;
uniform vec4 mat;      // roughness, metal, own light, clear coat
uniform vec4 lines; uniform vec4 line_col;      // number of lines in u and v, width in pixels, world lines
uniform float reveal; uniform float refl; uniform vec4 lampP[4]; uniform vec3 lampC[4]; uniform float lamps;
vec3 studio(vec3 d,float r){                       // a soft box above, a strip behind, calm walls: what shiny things mirror
  vec3 s=mix(sky_low,sky_top,smoothstep(-.35-.4*r,.75,d.z));
  float b=smoothstep(.90-.5*r,.965+.03*r,dot(d,normalize(vec3(-.45,-.35,.85)))); float e=smoothstep(.82-.4*r,.97,dot(d,normalize(vec3(.75,.55,.32))));
  return s*ambient+sun_col*(b*1.5+e*.6)*(1.-.75*r); }
float lit(sampler2DShadow s,mat4 m,vec3 p){ vec4 q=m*vec4(p,1); vec3 v=q.xyz*.5+.5; if(v.x<0.||v.y<0.||v.x>1.||v.y>1.) return 1.; v.z=min(v.z-.0015,.9999); return texture(s,v); }
void main(){
#ifndef WHOLE
  if(u.x>reveal) discard;
#endif
  vec3 N=dot(n,n)>1e-12?normalize(n):vec3(0,0,1), W=normalize(eye-wp); if(dot(N,W)<0.) N=-N; vec3 a=c.rgb; float al=c.a;
  if(lines.z>0.){ vec2 g=lines.w>.5?wp.xy*lines.xy:u*lines.xy; vec2 f=max(fwidth(g),1e-6); vec2 k=abs(fract(g-.5)-.5)/f; float l=1.-smoothstep(lines.z-.5,lines.z+.5,min(k.x,k.y)); l*=1.-smoothstep(.25,.6,max(f.x,f.y)); a=mix(a,line_col.rgb,l*line_col.a); al=max(al,l*line_col.a*step(.001,al)); }
  float s1=1.,s2=1.; if(shadows>.5){ vec3 q=wp+N*.02; s1=lit(sh_sun,sunM,q); s2=lit(sh_sky,skyM,q); }
  float nl=max(dot(N,sun),0.); vec3 H=normalize(sun+W); float r=max(mat.x,.06), r2=r*r*r*r, nh=clamp(dot(N,H),0.,1.), nv=clamp(dot(N,W),1e-3,1.);
  float D=r2/(3.1416*pow(nh*nh*(r2-1.)+1.,2.)); vec3 F0=mix(vec3(.04),a,mat.y); vec3 F=F0+(1.-F0)*pow(1.-clamp(dot(H,W),0.,1.),5.); vec3 spec=min(D*F*.25/max(.3*nl+.3*nv,.05),vec3(12));
  vec3 fill=mix(sky_low,sky_top,.5+.5*N.z)*ambient;
  vec3 d=a*(1.-mat.y)*(sun_col*nl*s1+fill*(.25+.95*s2*2.*max(dot(N,sky_dir),0.)));
  vec3 Fr=F0+(max(vec3(1.-r),F0)-F0)*pow(1.-nv,5.); vec3 R=reflect(-W,N); vec3 g=studio(R,r)*Fr*(.4+.6*s2)+spec*sun_col*nl*s1;
  if(mat.w>0.) g+=studio(R,.05)*(.04+.96*pow(1.-nv,5.))*mat.w*(.4+.6*s2);
  for(int i=0;i<int(lamps);i++){ vec3 q=lampP[i].xyz-wp; float w2=lampP[i].w*lampP[i].w, l=max(length(q),1e-4); float k=w2/(l*l+.35*w2); vec3 L=q/l; float h=max(dot(N,normalize(L+W)),0.); d+=a*(1.-mat.y)*lampC[i]*k*(.75*max(dot(N,L),0.)+.12); g+=lampC[i]*k*F0*pow(h,mix(90.,6.,r))*mix(9.,.6,r); }
  if(refl>0.) al*=1.-refl*(.35+.65*pow(1.-nv,3.));
  put(vec4((d+a*mat.z)*al+g*(refl>0.?al:1.),min(1.,al+(al<.99?dot(g,vec3(.3)):0.)))); }'''
# the same for bodies without gaps: the driver may skip what is hidden before it is painted
MESHQ_V = MESH_V.replace('out vec3 n;', 'uniform float clipz; out float gl_ClipDistance[1]; out vec3 n;').replace('gl_Position=', 'gl_ClipDistance[0]=clipz>-1e5?wp.z-clipz:1.; gl_Position=')
MESHQ_F = MESH_F.replace('#version 330', '#version 330\n#define WHOLE')
PUFF_V = VS + '''uniform vec3 vr; uniform vec3 vu; in vec3 p0; in vec3 p1; in float size; in vec4 col; in vec4 info; in vec2 corner; out vec4 c; out vec3 wp; out vec2 q; out vec4 k; out vec3 mid;
void main(){ mid=mix(p0,p1,mixt); float a=6.2832*info.x; vec2 r=corner; if(info.z>1.5){ vec3 v=p1-p0; vec2 d=vec2(dot(v,vr),dot(v,vu)); float l=length(d); if(l>1e-6){ d/=l; r=d*corner.x*(1.+min(l*.10/size,1.6))+vec2(-d.y,d.x)*corner.y; } }
  else if(info.z>.5){ vec3 v=p1-p0; vec2 d=vec2(dot(v,vr),dot(v,vu)); float l=length(d); if(l>1e-6){ d/=l; r=d*corner.x*1.75+vec2(-d.y,d.x)*corner.y*.92; } } wp=mid+(vr*r.x+vu*r.y)*size; gl_Position=M*vec4(wp,1); c=col; q=corner; k=info; }'''
PUFF_F = FS + '''in vec4 c; in vec2 q; in vec4 k; in vec3 mid; uniform sampler2D noise; uniform vec3 vr; uniform vec3 vu; uniform vec3 sun; uniform vec3 sun_col; uniform vec3 sky_top; uniform vec3 sky_low; uniform float ambient; uniform vec4 lampP[4]; uniform vec3 lampC[4]; uniform float lamps;
void main(){ float r2=dot(q,q); if(r2>1.) discard; float h=sqrt(1.-r2); vec3 W=cross(vr,vu); vec3 n0=vr*q.x+vu*q.y+W*h;
  if(k.z>1.5){ vec3 N=normalize(n0); vec3 e=reflect(-W,N); float s=pow(max(dot(e,sun),0.),24.); float f=.10+.9*pow(1.-h,3.); vec3 b=(mix(sky_low,sky_top,.5+.5*e.z)*ambient*f*2.2+sun_col*(s*2.2+.10)); float al=c.a*clamp(.25+.75*f+s,0.,1.)*smoothstep(0.,.35,h); put(vec4(c.rgb*b*al,al*.8)); return; }     // a drop: rim and highlight
  float a=6.2832*k.x*7.; mat2 R=mat2(cos(a),sin(a),-sin(a),cos(a)); vec2 u=R*q*.23+vec2(fract(k.x*13.7),fract(k.x*7.3)); vec4 t=texture(noise,u); float n=t.r;
  float ground=smoothstep(0.,.5,(wp.z-k.w)/.25);
  if(k.z>.5){ float d=smoothstep(0.,.75,h*1.25-.10+(n-.5)*1.25)*c.a; put(vec4(c.rgb*d*.85,d*.42)); return; }                                          // burning gas shines by itself
  float d=smoothstep(.0,.62,h*h*1.05+(n-.55)*1.15)*c.a*ground; vec3 N=normalize(n0+(vr*(t.g-.5)+vu*(t.b-.5))*1.5);
  float l=clamp(dot(N,sun)*.55+.45,0.,1.); vec3 e=mix(sky_low,sky_top,.5+.5*N.z)*ambient*1.25+sun_col*l*k.y*.78;
  for(int i=0;i<int(lamps);i++){ vec3 q3=lampP[i].xyz-wp; float w2=lampP[i].w*lampP[i].w; e+=lampC[i]*w2/(dot(q3,q3)+.5*w2)*.35; }
  put(vec4(c.rgb*e*d,d)); }'''
# glass and water: what lies behind is looked up where the bent light really comes from (law of Snell at both surfaces)
HIND_F = '''#version 330
layout(location=0) out vec4 o; layout(location=1) out vec4 oc; in vec3 n; in vec3 wp; in vec4 c; in vec2 u; uniform vec3 eye; uniform float side; uniform float reveal; void main(){ vec3 N=normalize(n)*side; if(u.x>reveal||dot(N,eye-wp)>0.) discard; o=vec4(N,length(wp-eye)); oc=vec4(0); }'''
CLEAR_F = FS + '''in vec3 n; in vec2 u; in vec4 c;
uniform sampler2D back; uniform sampler2D deep; uniform sampler2D hind; uniform sampler2D noise; uniform mat4 M; uniform vec2 clip; uniform vec3 fwd; uniform float side; uniform float reveal;
uniform vec4 opt;        // index, spread of the colours, kind (0 body, 1 clear water, 2 sea), time
uniform vec3 tint; uniform vec3 top; uniform vec3 mid; uniform vec3 low; uniform vec3 sun; uniform vec3 sun_col; uniform vec3 sky_top; uniform vec3 sky_low; uniform float ambient; uniform float floorz; uniform vec3 floorc;
float far(vec2 v){ float d=texture(deep,v).r; return 2.*clip.x*clip.y/(clip.y+clip.x-(d*2.-1.)*(clip.y-clip.x)); }
vec3 sky(vec3 d){ return d.z>0.?mix(mid,top,1.-exp(-d.z*3.2)):mix(mid,low,1.-exp(d.z*3.2)); }
vec3 studio(vec3 d){ vec3 s=mix(sky_low,sky_top,smoothstep(-.35,.75,d.z)); float b=smoothstep(.93,.985,dot(d,normalize(vec3(-.45,-.35,.85)))); float e=smoothstep(.86,.985,dot(d,normalize(vec3(.75,.55,.32)))); return s*ambient*.8+sun_col*(b*1.4+e*.45); }
uniform float jit; uniform float milk; uniform vec4 floorl; uniform float floorg;
vec3 ground(vec3 p,float l){ vec3 a=floorc; if(floorg>0.){ vec2 g=abs(fract(p.xy*floorg-.5)-.5)/floorg; float w=.0016*l+.004; float k=1.-smoothstep(w*.5,w*1.3,min(g.x,g.y)); a=mix(a,floorl.rgb,k*floorl.a*exp(-l*.03)); } return a*(sun_col*max(sun.z,0.)+sky_top*ambient*1.15)+.04*(mix(sky_low,sky_top,.75)*ambient*1.4+sun_col*.42); }
vec3 world(vec3 p,vec3 d,int steps,out float len){                         // which picture point does a ray meet that leaves here?
  float hit=1e9; if(d.z<-1e-3 && floorz>-1e8) hit=max((floorz-p.z)/d.z,0.); float T=min(hit,150.); vec4 q0=M*vec4(p,1), dq=M*vec4(d,0); vec4 q; vec2 v; len=T;
  if(dq.w<-1e-5) T=min(T,(q0.w-.15)/-dq.w);                               // stop where the ray leaves the picture
  for(int k=0;k<2;k++) for(int s=-1;s<2;s+=2){ float A=q0[k]-float(s)*q0.w, B=dq[k]-float(s)*dq.w; if(float(s)*B>1e-6 && float(s)*A<0.) T=min(T,-A/B); }
  if(q0.w>.1 && T>0.){ float w1=q0.w+dq.w*T, last=0.;
    for(int i=0;i<steps;i++){ float s=(float(i)+jit)/float(steps); s=s*s*.35+s*.65; float t=T*s*q0.w/(w1+(q0.w-w1)*s); q=q0+dq*t; v=q.xy/q.w*.5+.5; float z=far(v);
      if(q.w>z+.004*q.w && z<clip.y*.9){ float a=last,b=t; for(int j=0;j<5;j++){ float m=.5*(a+b); q=q0+dq*m; v=q.xy/q.w*.5+.5; if(q.w>far(v)+.004*q.w) b=m; else a=m; } q=q0+dq*b; v=q.xy/q.w*.5+.5; if(abs(q.w-far(v))<.05*q.w+.03+.6*(b-a)*abs(dq.w)){ len=b; return texture(back,v).rgb; } }
      last=t; } }
  if(hit<1e8){ q=q0+dq*hit; v=clamp(q.xy/max(q.w,1e-3)*.5+.5,0.,1.); vec2 e=smoothstep(vec2(0),vec2(.06),v)*smoothstep(vec2(0),vec2(.06),1.-v); float in_=q.w>.1&&abs(far(v)-q.w)<.06*q.w+.05?e.x*e.y:0.; vec3 g=mix(ground(p+d*hit,length(p+d*hit-eye)),mid,1.-exp(-haze.a*max(hit-lens.z,0.))); return mix(g,texture(back,v).rgb,in_); }
  q=q0+dq*150.; v=q.xy/max(q.w,1e-3)*.5+.5; vec2 e=smoothstep(vec2(0),vec2(.05),v)*smoothstep(vec2(0),vec2(.05),1.-v); vec3 s=sky(d); if(q.w>.1 && far(clamp(v,0.,1.))>clip.y*.8) s=mix(s,texture(back,clamp(v,0.,1.)).rgb,e.x*e.y); return s; }
float fres(float c,float n){ float s=1.-(1.-c*c)/(n*n); if(s<=0.) return 1.; float t=sqrt(s); float a=(c-n*t)/(c+n*t), b=(t-n*c)/(t+n*c); return .5*(a*a+b*b); }
vec3 through(vec3 V,vec3 N,float n,out float way,int steps){
  vec3 T=refract(V,N,1./n); vec2 v0=gl_FragCoord.xy/vec2(textureSize(back,0)); vec4 h=texture(hind,v0); float d=h.w>0.?max(h.w-length(wp-eye),1e-3):1e-3; vec3 Q=wp, B=-N;
  for(int i=0;i<5;i++){ Q=wp+T*d; vec4 q=M*vec4(Q,1); vec2 v=q.xy/q.w*.5+.5; h=texture(hind,v); if(h.w<=0.) break; vec3 S=eye+normalize(Q-eye)*h.w; B=normalize(h.xyz); float k=dot(T,B); d=clamp(k>.08?d+dot(S-Q,B)/k*.85:d*.8,1e-3,1e3); }
  Q=wp+T*d; way=d; float l; vec3 O=refract(T,-B,n); if(dot(O,O)<.5){ O=reflect(T,-B); return world(Q+O*.02,O,steps,l)*.92+studio(O)*.08; }        // the light stays inside once and leaves through the next side
  return world(Q+O*.01,O,steps,l)*(1.-fres(clamp(dot(O,B),0.,1.),n)); }
void main(){
  if(u.x>reveal) discard; vec3 W=normalize(eye-wp), V=-W, N=normalize(n)*side; bool body=opt.z<.5; float nn=opt.x;
  if(body){ if(dot(n*side,W)<=0.) discard; } else { if(N.z<0.) N=-N; float l=length(eye-wp); float f=exp(-l*.045)*(opt.z>1.5?1.:.22); vec2 g=vec2(0); vec2 x=wp.xy; for(int i=0;i<3;i++){ float s=.21*pow(2.1,float(i)); vec4 t=texture(noise,x*s+opt.w*vec2(.035,.021)*(1.+.5*float(i))*vec2(i==1?-1.:1.,1.)); g+=(t.gb-.5)*(i==0?.5:i==1?.42:.30); } N=normalize(N+vec3(g*(opt.z>1.5?.62:.30)*f,0)); if(dot(N,W)<.02) N=normalize(N+W*(.03-dot(N,W))); }
  float c0=clamp(dot(N,W),0.,1.), R=fres(c0,nn), way=0.; vec3 see;
  if(body){ if(opt.y>0.){ float w; vec3 a=through(V,N,nn-opt.y*.5,way,30), b=through(V,N,nn,w,30), d=through(V,N,nn+opt.y*.6,w,30); see=vec3(a.r,b.g,d.b); } else see=through(V,N,nn,way,40); see*=exp(-tint*way); see=mix(see,c.rgb*(sky_top*ambient+sun_col*.42),milk); }
  else { vec3 T=refract(V,N,1./nn); float d=0.; vec3 under=world(wp+T*.004,T,opt.z>1.5?8:34,d);
    vec3 e=exp(-tint*1.0*d); vec3 bodyc=c.rgb*(sky_top*ambient*.7+sun_col*(.16+.30*pow(clamp(dot(-V.xy,sun.xy)*.5+.5,0.,1.),2.)*clamp(.6-N.z*.4+.25,0.,1.))); see=mix(bodyc,under*e+bodyc*(1.-e),opt.z>1.5?exp(-d*.55):1.); if(opt.z>1.5){ float fo=u.y; vec4 a=texture(noise,wp.xy*.9), b=texture(noise,wp.xy*.23+opt.w*.01); see=mix(see,vec3(.80)*(sky_top*ambient+sun_col*.42),smoothstep(.15,.75,fo*1.5+(a.r*.6+b.r*.4-.62))*min(fo*4.,1.)); } }
  vec3 r=reflect(V,N); if(!body) r.z=abs(r.z); vec3 m;
  if(body) m=studio(r); else { m=mix(mid,top,1.-exp(-r.z*3.2))*1.15+.10*sky_top*ambient; float l; vec3 w=world(wp+N*.03,r,20,l); vec4 q=M*vec4(wp+r*150.,1); m=max(m*.9,w); }
  vec3 h=normalize(sun+W); m+=sun_col*pow(max(dot(N,h),0.),body?900.:420.)*(body?7.:5.);
  vec3 all=see*(1.-R)+m*R; vec2 v0=gl_FragCoord.xy/vec2(textureSize(back,0)); all=mix(texture(back,v0).rgb,all,c.a); 
  o=vec4(all,1.); float z=1./gl_FragCoord.w; if(!body) o.rgb=mix(o.rgb,haze.rgb,1.-exp(-haze.a*max(z-lens.z,0.))); float near=step(z,lens.y); oc=vec4(lens.x*abs(z-lens.y)/z,near,0,1.); }'''
SHADOW_V = '#version 330\nuniform mat4 M; in vec3 p1; void main(){ gl_Position=M*vec4(p1,1); }'
SHADOW_F = '#version 330\nvoid main(){}'
FULL_V = '#version 330\nin vec2 q; out vec2 u; void main(){ u=q*.5+.5; gl_Position=vec4(q,0,1); }'
SKY_F = '''#version 330
layout(location=0) out vec4 o; layout(location=1) out vec4 oc; in vec2 u; uniform vec3 F; uniform vec3 R; uniform vec3 U; uniform vec3 top; uniform vec3 mid; uniform vec3 low; uniform float sky_coc;
void main(){ vec3 d=normalize(F+R*(u.x*2.-1.)+U*(u.y*2.-1.)); vec3 c=d.z>0.?mix(mid,top,1.-exp(-d.z*3.2)):mix(mid,low,1.-exp(d.z*3.2)); o=vec4(c,1); oc=vec4(sky_coc,0,0,1); }'''
# every sample is kept twice: the whole colour, and the part of it that lies out of focus, with the size of its blur
COPY_F = '''#version 330
layout(location=0) out vec4 o; layout(location=1) out vec4 ob; layout(location=2) out vec4 oc; uniform sampler2D a; uniform sampler2D b; uniform float k; in vec2 u;
void main(){ vec3 c=min(texture(a,u).rgb,vec3(24.)); vec2 zn=texture(b,u).rg; float z=zn.r*100., w=smoothstep(1.5,5.,z); o=vec4(c*k,1); ob=vec4(c*w,w)*k; oc=vec4(z*w*k,zn.g*w*k,0,1); }'''
# the lens points of a strongly blurred place lie apart: spread its out-of-focus part over the gap to the next point; sharp things stay untouched
SPREAD_F = '''#version 330
out vec4 o; uniform sampler2D a; uniform sampler2D b; uniform sampler2D z; uniform float gap; in vec2 u;
void main(){ vec2 s=1./vec2(textureSize(a,0)); vec3 all=texture(a,u).rgb; vec4 b0=texture(b,u); float r=min(textureLod(z,u,2.).r/max(textureLod(b,u,2.).a,1e-4)*gap,.045*float(textureSize(a,0).y)); if(r<.7||textureLod(b,u,2.).a<.01){ o=vec4(all,1); return; }
 float q=max(log2(r*.42),0.); vec4 t=textureLod(b,u,q*.8); for(int i=1;i<30;i++){ float f=float(i)+.5; vec2 d=sqrt(f/30.)*r*vec2(cos(f*2.39996),sin(f*2.39996)); t+=textureLod(b,u+d*s,q); }
 vec3 back=max(all-b0.rgb,0.)+b0.a*t.rgb/max(t.a,1e-4);
 // blurred thing in front of a sharp one: it lies over it like a veil, with its own even cover
 float A=min(t.a/30.,1.), open=1.-b0.a; vec3 far=max(textureLod(a,u,2.5).rgb-textureLod(b,u,2.5).rgb,0.)/max(1.-textureLod(b,u,2.5).a,.05); far=mix(far,max(all-b0.rgb,0.)/max(open,.02),smoothstep(.1,.5,open));
 float n=clamp(textureLod(z,u,2.).g/max(textureLod(b,u,2.).a,1e-4),0.,1.); vec3 veil=far*(1.-A)+t.rgb/30.; o=vec4(mix(back,veil,n*step(.02,1.-textureLod(b,u,2.5).a)),1); }'''
BLOOM_F = '''#version 330
out vec4 o; uniform sampler2D a; uniform float cut; in vec2 u; void main(){ vec3 c=texture(a,u).rgb; float m=max(c.r,max(c.g,c.b)); o=vec4(c*smoothstep(cut,cut+1.2,m),1); }'''
GRADE_F = '''#version 330
out vec4 o; uniform sampler2D a; uniform sampler2D b; uniform vec4 g; uniform vec4 g2; uniform vec3 tint; uniform vec2 bias; uniform float seed; in vec2 u;
// g: exposure, contrast, saturation, glow   g2: vignette, grain, colour fringe, fade to black
vec3 pick(vec2 v){ vec3 c=texture(a,v).rgb; vec3 h=vec3(0); float w[6]=float[6](.10,.16,.20,.22,.18,.14); for(int i=0;i<6;i++){ float q=bias.x+float(i); vec2 e=exp2(q)*.75/vec2(textureSize(b,0)); h+=(textureLod(b,v,q).rgb*2.+textureLod(b,v+vec2(e.x,0),q).rgb+textureLod(b,v-vec2(e.x,0),q).rgb+textureLod(b,v+vec2(0,e.y),q).rgb+textureLod(b,v-vec2(0,e.y),q).rgb+.5*(textureLod(b,v+e,q).rgb+textureLod(b,v-e,q).rgb+textureLod(b,v+vec2(e.x,-e.y),q).rgb+textureLod(b,v+vec2(-e.x,e.y),q).rgb))*w[i]/8.; } return c+h*g.w; }
void main(){ vec2 d=u-.5; vec3 c=pick(u); if(g2.z>0.){ c.r=pick(u+d*g2.z*.004).r; c.b=pick(u-d*g2.z*.004).b; }
 c*=g.x*tint; c*=1.-g2.x*smoothstep(.12,.62,dot(d,d)*1.3); float m=max(c.r,max(c.g,c.b)); if(m>1.) c=mix(c,vec3(dot(c,vec3(.3,.5,.2))),(1.-exp(-(m-1.)*.22))*.75);
 vec3 k=max(c-.72,0.); c=min(c,.72)+.28*(1.-exp(-k/.28)); c=pow(max(c,0.),vec3(1./2.2)); float l=dot(c,vec3(.3,.59,.11)); c=mix(vec3(l),c,g.z); c=(c-.42)*g.y+.42;
 float r=fract(sin(dot(gl_FragCoord.xy+seed*37.,vec2(12.9898,78.233)))*43758.5453)-.5; c+=r*(g2.y*.05+.004); o=vec4(clamp(c,0.,1.)*g2.w,1); }'''
MASK_V = '#version 330\nuniform mat4 M; in vec3 p1; void main(){ gl_Position=M*vec4(p1,1); }'
MASK_F = '#version 330\nout vec4 o; void main(){ o=vec4(1); }'
FEATHER_F = '''#version 330
out vec4 o; uniform sampler2D a; uniform float r; in vec2 u; void main(){ float t=0.,w=0.; for(int i=0;i<48;i++){ float f=float(i)+.5; float q=sqrt(f/48.); vec2 d=q*r*vec2(cos(f*2.39996),sin(f*2.39996)); float k=1.-.7*q; t+=texture(a,u+d).r*k; w+=k; } o=vec4(t/w); }'''
