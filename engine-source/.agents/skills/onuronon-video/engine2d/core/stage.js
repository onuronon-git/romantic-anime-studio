/* Engine2D stage: camera, depth layers, focus and light around characters. */
(function (g) {
  const E = g.Engine2D, { lerp, clamp } = E;
  const NV = 16, LIGHT = `in vec2 vTextureCoord; out vec4 finalColor; uniform sampler2D uTexture; uniform highp vec4 uInputSize; uniform highp vec4 uInputClamp;
    uniform vec3 uAmb; uniform vec3 uKey; uniform vec3 uRim; uniform vec4 uDir; uniform vec4 uCtl; uniform vec4 uBox; uniform highp vec4 uPos; uniform highp vec4 uPos2; uniform highp vec4 uVA[${NV}]; uniform highp vec4 uVB[${NV}];
    float A(vec2 d){ return texture(uTexture, clamp(vTextureCoord + d*uInputSize.zw, uInputClamp.xy, uInputClamp.zw)).a; }
    // which way the body faces here: round volumes (head, nose, neck, chest, arms, legs), the nearest one counts most and they run softly into each other
    highp vec4 form(highp vec2 p){ highp vec3 n=vec3(0.); highp float W=0., Z=0., top=-1e6; highp float zs[${NV}]; vec3 ns[${NV}]; int m=int(uCtl.w);
      for(int i=0;i<${NV};i++){ if(i>=m) break; highp vec2 a=uVA[i].xy, d=uVB[i].xy-a; highp float t=clamp(dot(p-a,d)/max(dot(d,d),1.),0.,1.), r=mix(uVA[i].w,uVB[i].w,t); highp vec2 q=(p-a-d*t)/r; highp float l=length(q), h=sqrt(max(0.,1.-l*l));
        zs[i]=mix(uVA[i].z,uVB[i].z,t)+(l<1. ? r*h : -(l-1.)*r*7.); highp vec2 u=q; if(i>1){ highp vec2 ax=d/max(length(d),1.); u-=ax*dot(u,ax)*.85; } highp float ul=length(u); ns[i]=normalize(vec3(ul>1. ? u/ul : u, max(sqrt(max(0.,1.-ul*ul)),.12)));      /* the open ends of neck, chest and limbs run on into the next part */ top=max(top,zs[i]); }
      for(int i=0;i<${NV};i++){ if(i>=m) break; highp float w=exp((zs[i]-top)/uBox.w); n+=ns[i]*w; Z+=zs[i]*w; W+=w; } return vec4(normalize(n), Z/W); }
    void main(){ vec4 c = texture(uTexture, vTextureCoord); if(c.a<.003){ finalColor=vec4(0.); return; } vec3 rgb=c.rgb/c.a; vec2 px=vTextureCoord*uInputSize.xy; float lum = dot(rgb, vec3(.3,.59,.11));
      if(uCtl.w>.5){ highp vec4 f=form(px); highp vec3 at=vec3(px,f.w); highp vec3 v=uPos.xyz-at; highp float d=length(v);
        // The figure keeps its flat drawn colours and takes one tint from the scene. The side away from the lamp is a calm darker tone, the edge toward it gets a thin bright line.
        float c=dot(f.xyz, normalize(vec3(v.xy/d, max(v.z/d,.25)))), form=mix(uCtl.z, 1.06, smoothstep(-.45,.6,c));
        float fall=uPos.w>0. ? clamp((1.+uPos2.x)/(1.+(d*d)/(uPos.w*uPos.w)), .72, 1.35) : 1.;
        rgb*=uAmb*mix(1.,form,.6)+uKey*form*fall;
        float e=0., s=0.; for(int i=1;i<=3;i++){ e+=1.-A(uDir.xy*uCtl.x*float(i)*.34); s+=max(1.-A(vec2(uCtl.x*1.3*float(i)*.34,-uCtl.x*.5)),1.-A(vec2(-uCtl.x*1.3*float(i)*.34,-uCtl.x*.5))); }
        rgb+=uRim*smoothstep(.2,.8,e*.333)*(.35+lum)+vec3(.8,.9,1.)*uCtl.y*smoothstep(.2,.8,s*.333)*(.3+lum);
      } else {
      float gx = clamp(dot((px-uBox.xy)/uBox.z, uDir.xy)*.5+.5, 0., 1.);
      vec3 l = uAmb + uKey*smoothstep(.1,.95,gx);
      float r = 0., k=0.; for(int i=1;i<=4;i++){ float s=uCtl.x*float(i)*.25; r += 1.-A(uDir.zw*s); k += 1.-A(uDir.xy*s); } r=smoothstep(.15,.9,r*.25); k=smoothstep(.2,.9,k*.25);
      rgb = rgb*l + uRim*r*uCtl.y*(.35+lum) + uKey*k*uCtl.z*(.3+lum); }
      float mx = max(rgb.r, max(rgb.g, rgb.b)); if(mx>.76){ float t2 = .76 + .22*(1.-exp(-(mx-.76)/.22)); rgb *= t2/mx; }   // film-like shoulder: bright skin keeps its colour
      finalColor = vec4(clamp(rgb,0.,1.)*c.a, c.a); }`;
  function lightFilter(P) {
    const f = P.Filter.from({ gl: { vertex: P.defaultFilterVert, fragment: LIGHT, name: 'e2d-light' }, resources: { u: { uAmb: { value: new Float32Array([.6, .6, .7]), type: 'vec3<f32>' }, uKey: { value: new Float32Array([.5, .4, .25]), type: 'vec3<f32>' }, uRim: { value: new Float32Array([.4, .55, .9]), type: 'vec3<f32>' }, uDir: { value: new Float32Array([.8, -.6, -.9, -.4]), type: 'vec4<f32>' }, uCtl: { value: new Float32Array([8, .5, .3, 0]), type: 'vec4<f32>' }, uBox: { value: new Float32Array([960, 540, 500, 0]), type: 'vec4<f32>' }, uPos: { value: new Float32Array(4), type: 'vec4<f32>' }, uPos2: { value: new Float32Array(4), type: 'vec4<f32>' }, uVA: { value: new Float32Array(4 * NV), type: 'vec4<f32>', size: NV }, uVB: { value: new Float32Array(4 * NV), type: 'vec4<f32>', size: NV } } } });
    f.set = o => { const u = f.resources.u.uniforms; for (const [k, v] of Object.entries(o)) u[k].set(v); f.resources.u.update(); }; return f;
  }
  /* Defaults the engine has learned (tools/learn.py writes the file, scenes read it). */
  E.SPEECH = { gain: 1, floor: .5, lead: .02, window: .055 };
  E.LOOK = { ambient: 1, key: 1, rim: 1, background: .82, vignette: .72 };
  E.loadLearned = async dir => { try { const r = await fetch(dir + '/learning/learned_params.json'); if (r.ok) { const j = await r.json(); Object.assign(E.LOOK, j.look || {}); Object.assign(E.SPEECH, j.speech || {}); } } catch (e) { } return E.LOOK; };
  /* Focus: blur in pixels for a layer at `depth` when the lens is focused at `focus` (cm), f-stop N. */
  const blurFor = (depth, focus, N, k) => Math.min(38, Math.abs(depth - focus) / depth * (52 / N) * k / 6);
  /* Natural blinks: seeded, about every 3 to 5 seconds, plus the times you ask for. */
  function blinker(dur, forced = [], seed = 3) { const T = forced.slice(); for (let t = 1.7 + E.hash(seed) * 1.5, i = 0; t < dur; t += 2.7 + 2.2 * E.hash(seed + ++i)) if (!forced.some(q => Math.abs(q - t) < 1.1)) T.push(t);
    const f = t => { let b = 0; for (const s of T) { const d = t - s; if (d > -.09 && d < .23) b = Math.max(b, d < 0 ? E.smooth((d + .09) / .09) : d < .05 ? 1 : 1 - E.smooth((d - .05) / .18)); } return b; }; f.times = T; return f; }
  /* Real falling body with bounces. Returns height above floor at time since release. */
  function fall(h0, t, { gr = 981, e = .32 } = {}) { if (t <= 0) return h0; let T = Math.sqrt(2 * h0 / gr); if (t < T) return h0 - .5 * gr * t * t; let v = gr * T * e; t -= T; for (let i = 0; i < 5; i++) { const d = 2 * v / gr; if (t < d) return v * t - .5 * gr * t * t; t -= d; v *= e; } return 0; }
  /* Natural size: how many picture pixels one cm has at a place on the floor.
     refs: objects of known size that stand on the floor, [{ what, y: where it touches the floor, px: drawn height, cm: real height }, ...].
     Two refs at different depths give the horizon by themselves. With one, give `horizon` (picture y of eye level).
     floorScale(refs)(y) is the pxPerCm for a person or creature whose feet are at y, so farther away is smaller by the right amount. */
  function floorScale(refs, horizon) {
    const q = refs.map(r => ({ y: r.y, s: r.px / r.cm })); let h = horizon;
    if (h == null) { const a = q.reduce((m, r) => r.y < m.y ? r : m), b = q.reduce((m, r) => r.y > m.y ? r : m); if (b.y - a.y < 1 || b.s <= a.s) throw Error('floorScale: give two objects at different depths, or the horizon'); h = (a.s * b.y - b.s * a.y) / (a.s - b.s); }
    const u = q.reduce((m, r) => m + r.s / (r.y - h), 0) / q.length, f = y => Math.max(0, (y - h) * u); f.horizon = h; return f;
  }
  Object.assign(E, { lightFilter, blurFor, blinker, fall, floorScale });
})(window);
