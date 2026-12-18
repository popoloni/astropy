/* Local sky atlas. The planner provides the authoritative imaging intervals.
 * Directions in degrees, true north through east. Time arguments in UTC seconds.
 * Coordinates and stick figures come from the project's constellations.json. */
(function () {
'use strict';
const rad = Math.PI / 180, deg = 1 / rad, turn = 2 * Math.PI;
const {sin, cos, tan, atan2, asin, atan, hypot, abs, min, max} = Math;
const wrap = a => (a % 360 + 360) % 360;
const diff = a => wrap(a + 180) - 180;
const clip = (x, a, b) => min(max(x, a), b);
const asin1 = v => asin(clip(v, -1, 1));
const rot = (x, y, a) => [x * cos(a) - y * sin(a), x * sin(a) + y * cos(a)];

// Same daily precession, aberration and nutation as astronomy/celestial.py.
// Reuse the daily constants while dragging the time control.
let epochDay, day;
function epoch(unix) {
  const d = Math.floor(unix / 86400) - 10957; // days since J2000, at UTC noon
  if (epochDay !== d) {
    epochDay = d;
    const t = d / 36525, a = rad / 3600;
    const node = (125.04452 - 1934.136261*t)*rad;
    const s = 2*(280.4665 + 36000.7698*t)*rad, m = 2*(218.3165 + 481267.8813*t)*rad;
    const g = (357.529 + .98560028*d)*rad;
    day = {
      zeta: (2306.2181 + (.30188 + .017998*t)*t)*t*a,
      z: (2306.2181 + (1.09468 + .018203*t)*t)*t*a,
      theta: (2004.3109 - (.42665 + .041833*t)*t)*t*a,
      eps: (23.43929111 - .013004167*t)*rad,
      psi: (-17.20*sin(node) - 1.32*sin(s) - .23*sin(m) + .21*sin(2*node))*a,
      deps: (9.20*cos(node) + .57*cos(s) + .10*cos(m) - .09*cos(2*node))*a,
      sun: (280.459 + .98564736*d + 1.915*sin(g) + .020*sin(2*g))*rad
    };
  }
  return day;
}
function equatorial(ra, dec, e) {
  const r = ra*rad + e.zeta, d = dec*rad, k = 20.49552*rad/3600;
  let [x,z] = rot(cos(d)*cos(r), sin(d), e.theta);
  let y = cos(d)*sin(r);
  [x,y] = rot(x,y,e.z);
  x += k*sin(e.sun);
  y -= k*cos(e.sun)*cos(e.eps);
  z -= k*cos(e.sun)*sin(e.eps);
  [y,z] = rot(y,z,-e.eps);
  [x,y] = rot(x,y,e.psi);
  [y,z] = rot(y,z,e.eps + e.deps);
  return [atan2(y,x) - e.psi*cos(e.eps + e.deps), atan2(z,hypot(x,y))];
}
function observer(unix, lat, lon, elevation=0) {
  const d = unix/86400 - 10957.5, t = d/36525;
  const st = rad*wrap(280.46061837 + 360.98564736629*d + .000387933*t*t - t*t*t/38710000 + lon);
  const c = cos(lat*rad), s = sin(lat*rad), ref = 1.02*Math.exp(-elevation/8400)*283/288.15/60;
  const e = epoch(unix);
  return (ra, dec) => {
    const [r,b] = equatorial(ra,dec,e), ha = st-r, q = cos(b)*cos(ha);
    let h = deg*asin1(sin(b)*s + q*c);
    if (h >= -1 && h < 90) h += max(0, ref/tan((h + 10.3/(h+5.11))*rad));
    return [h,wrap(deg*atan2(-cos(b)*sin(ha), sin(b)*c - q*s))];
  };
}
function position(ra, dec, unix, lat, lon, elevation=0) {
  return observer(unix,lat,lon,elevation)(ra,dec);
}

// Skyline before applying the inward margin and the sensor footprint.
function bounds(p, az) {
  if (!p) return [0,90];
  if (p.mode === 'physical') {
    const a = diff(az - p.heading)*rad, c = cos(a);
    if (c <= 0 || tan(a) < -p.left/(p.leftDepth || p.depth) ||
        tan(a) > p.right/(p.rightDepth || p.depth)) return null;
    const lower = max(0, deg*atan2(p.bottom*c,p.bottomDepth || p.depth));
    const upper = deg*atan2(p.top*c,p.topDepth || p.depth);
    return lower <= upper ? [lower,upper] : null;
  }
  if (p.mode === 'mask') {
    const pts = p.mask;
    if (!pts || pts.length < 2) return null;
    // Clockwise order allows a logarithmic lookup even for photo outlines.
    const arc=i=>i?(wrap(pts[i][0]-pts[0][0]) || 360):0;
    const d=wrap(az-pts[0][0]);
    let i=0, j=pts.length-1;
    if(d>arc(j))return null;
    while(j-i>1){
      const k=(i+j)>>1;
      if(d<arc(k))j=k;else i=k;
    }
    const f=(d-arc(i))/(arc(j)-arc(i));
    return [pts[i][1]*(1-f)+pts[j][1]*f,pts[i][2]*(1-f)+pts[j][2]*f];
  }
  const [low,high,a,b] = p.limits || [0,90,0,360];
  return wrap(az-a) <= (wrap(b-a) || 360) ? [low,high] : null;
}
function compileBlock(poly) {
  let x=0, y=poly[0][1], minX=0,maxX=0,minY=y,maxY=y;
  const edges=[];
  for(let j=1; j<=poly.length; j++) {
    const next=poly[j%poly.length];
    const nx=x+diff(next[0]-poly[j-1][0]), ny=next[1];
    minX=min(minX,nx);maxX=max(maxX,nx);
    minY=min(minY,ny);maxY=max(maxY,ny);
    edges.push([x,y,nx,ny]);
    x=nx; y=ny;
  }
  return (alt,az)=>{
    if(alt<minY || alt>maxY)return false;
    const test=wrap(az-poly[0][0]-minX)+minX;
    if(test>maxX)return false;
    let hit=false;
    for(const [x,y,nx,ny] of edges){
      if(alt<min(y,ny) || alt>max(y,ny))continue;
      if(y===ny){
        if(test>=min(x,nx)&&test<=max(x,nx))return true;
        continue;
      }
      const crossing=x+(nx-x)*(alt-y)/(ny-y);
      if(abs(test-crossing)<1e-9)return true;
      if((y>alt)!==(ny>alt)&&test<crossing)hit=!hit;
    }
    return hit;
  };
}
function inside(profile, alt, az) {
  const sky=bounds(profile,az);
  if(!sky||alt<sky[0]||alt>sky[1])return false;
  if(!profile || !profile.blocks || !profile.blocks.length)return true;
  const blocks=profile.tests || profile.blocks.filter(p=>p.length>2).map(compileBlock);
  for(const test of blocks)if(test(alt,az))return false;
  return true;
}
function skyAngle(plan, alt, az) {
  const p=plan.latitude*rad, a=az*rad, h=alt*rad;
  return deg*atan2(cos(p)*sin(a),cos(h)*sin(p)-sin(h)*cos(p)*cos(a));
}
function angle(plan, alt, az) {
  const roll=(plan.profile && plan.profile.roll) || 0;
  return roll + (plan.mount==='eq' ? skyAngle(plan,alt,az) : 0);
}

// Common names keyed by Hipparcos identifier. Unknowns retain their HIP number.
const names = {
  32349:'Sirius',30438:'Canopus',91262:'Vega',24608:'Capella',71683:'Alpha Centauri',
  69673:'Arcturus',24436:'Rigel',37279:'Procyon',7588:'Achernar',27989:'Betelgeuse',
  68702:'Hadar',97649:'Altair',21421:'Aldebaran',65474:'Spica',80763:'Antares',
  37826:'Pollux',113368:'Fomalhaut',60718:'Acrux',62434:'Mimosa',102098:'Deneb',
  49669:'Regulus',33579:'Adhara',61084:'Gacrux',25336:'Bellatrix',85927:'Shaula',
  45238:'Miaplacidus',25428:'Elnath',26311:'Alnilam',109268:'Alnair',62956:'Alioth',
  15863:'Mirfak',90185:'Kaus Australis',34444:'Wezen',67301:'Alkaid',26727:'Alnitak',
  28360:'Menkalinan',31681:'Alhena',36850:'Castor',30324:'Mirzam',46390:'Alphard',
  11767:'Polaris',9884:'Hamal',54061:'Dubhe',677:'Alpheratz',5447:'Mirach',86032:'Rasalhague',
  27366:'Saiph',14576:'Algol',72607:'Kochab',57632:'Denebola',9640:'Almach',4427:'Gamma Cas',
  3179:'Schedar',76267:'Alphecca',100453:'Sadr',87833:'Eltanin',65378:'Mizar',
  746:'Caph',53910:'Merak',107315:'Enif',58001:'Phecda',25930:'Mintaka'
};
let catalogPromise;
function constellations() {
  if (!catalogPromise) {
    catalogPromise=fetch('constellations').then(res=>{
      if(!res.ok) throw new Error('Star catalog unavailable');
      return res.json();
    }).then(data=>{
      const all=new Map();
      for (const c of data) for(const s of c.stars) {
        const id=String(s.id);
        all.set(id,{id,name:names[id] || 'HIP '+id, ra:wrap(s.ra),dec:s.de,mag:s.visualMagnitude});
      }
      return {data,stars:Array.from(all.values()).sort((a,b)=>a.mag-b.mag)};
    }).catch(err=>{ catalogPromise=null; throw err; });
  }
  return catalogPromise;
}
async function stars() { return (await constellations()).stars; }

// The reference layer is loaded only at closer scales. It does not create
// additional scheduling candidates or modify the field/magnitude filters.
let faintPromise;
function references(){
  if(!faintPromise){
    faintPromise=fetch('simbad').then(r=>{
      if(!r.ok)throw new Error('Reference fields unavailable');
      return r.json();
    }).then(data=>data.filter(o=>Number.isFinite(o.ra)&&Number.isFinite(o.de)).map(o=>{
      const id=o.idMessier?'M'+o.idMessier:o.idNgc?'NGC'+o.idNgc:o.idIc?'IC'+o.idIc:o.commonName;
      return {id,ra:o.ra,dec:o.de,mag:o.magnitude || 14,ellipse:o.ellipse,star:String(o.category).startsWith('star')};
    })).catch(e=>{faintPromise=null;throw e});
  }
  return faintPromise;
}

// Local east, north, up. Stereographic projection preserves the circular
// outline of a small field, including near the zenith and across north.
function ray(h,a) {
  a*=rad; h*=rad;
  return [cos(h)*sin(a),cos(h)*cos(a),sin(h)];
}
function axes(h,a) {
  return [ray(h,a),ray(0,a+90),ray(h+90,a)];
}
function dot(u,v) {return u[0]*v[0]+u[1]*v[1]+u[2]*v[2]}
function project(camera,w,h) {
  const [f,r,u]=axes(camera.alt,camera.az);
  const scale=min(w,h)/2/tan(camera.span*rad/4);
  return v=>{
    const d=1+dot(f,v);
    if(d<1e-6)return null;
    const m=scale/d;
    return [w/2+m*dot(r,v),h/2-m*dot(u,v)];
  };
}
function offset([f,r,u],x,y) {
  const n=hypot(1,x,y);
  return [(f[0]+x*r[0]+y*u[0])/n,(f[1]+x*r[1]+y*u[1])/n,(f[2]+x*r[2]+y*u[2])/n];
}
function atMinute(samples,t) {
  if (!samples || !samples.length || t<samples[0][0] || t>samples[samples.length-1][0])return null;
  for(let i=1;i<samples.length;i++){
    const [start,h,a]=samples[i-1],[end,k,b]=samples[i];
    if(t>end)continue;
    const f=(t-start)/(end-start),p=ray(h,a),q=ray(k,b);
    const v=p.map((x,j)=>x+(q[j]-x)*f);
    return [deg*atan2(v[2],hypot(v[0],v[1])),wrap(deg*atan2(v[0],v[1]))];
  }
  return samples[0].slice(1,3);
}

// Axis-aligned masks can be concave and can contain holes. Inverting the
// projection avoids artificial seams at north or a polygon behind the camera.
function shade(camera,w,h,profile,fast) {
  const size=fast?180:510, scale=min(1,size/max(w,h));
  const map=document.createElement('canvas'), mw=map.width=Math.round(w*scale), mh=map.height=Math.round(h*scale);
  const c=map.getContext('2d'), pixels=c.createImageData(mw,mh), mask=new Uint8Array(mw*mh);
  const [f,r,u]=axes(camera.alt,camera.az), step=2*tan(camera.span*rad/4)/min(mw,mh);
  for(let j=0;j<mh;j++){
    const y=(mh/2-j-.5)*step;
    for(let i=0;i<mw;i++){
      const x=(i+.5-mw/2)*step, z=(1-x*x-y*y)/2;
      const east=f[0]*z+x*r[0]+y*u[0], north=f[1]*z+x*r[1]+y*u[1], up=f[2]*z+x*r[2]+y*u[2];
      const alt=asin1(up/(1-z))*deg;
      mask[j*mw+i]=alt<0 ? 2 : inside(profile,alt,wrap(deg*atan2(east,north))) ? 0 : 1;
    }
  }
  for(let k=0;k<mask.length;k++){
    const n=mask[k], p=k*4;
    if(n){
      pixels.data[p]=n===2?3:6;
      pixels.data[p+1]=n===2?11:12;
      pixels.data[p+2]=n===2?21:30;
      pixels.data[p+3]=n===2?225:149;
    }
  }
  c.putImageData(pixels,0,0);
  return map;
}

// Keep outlines vector-sharp, even while the lower-resolution fill moves.
function outline(profile) {
  const p=profile, lim=p.limits || [0,90,0,360];
  let a=lim[2],span=wrap(lim[3]-a)||360;
  if(p.mode==='physical'){
    const left=deg*atan(p.left/(p.leftDepth||p.depth));
    a=p.heading-left;
    span=left+deg*atan(p.right/(p.rightDepth||p.depth));
  } else if(p.mode==='mask') {
    a=p.mask[0][0];span=wrap(p.mask[p.mask.length-1][0]-a)||360;
  }
  const lines=[];
  function trace(poly){
    const points=[];
    for(let i=0; i<poly.length; i++){
      const [az,h]=poly[i], [b,k]=poly[(i+1)%poly.length];
      const size=max(1,Math.ceil(hypot(diff(b-az),k-h)*2));
      for(let j=0;j<size;j++)points.push(ray(h+(k-h)*j/size,az+diff(b-az)*j/size));
    }
    points.push(points[0]);
    lines.push(points);
  }
  const low=[],high=[];
  const samples=[];
  if(p.mode==='mask'){
    for(let i=1;i<p.mask.length;i++){
      const [x,l,u]=p.mask[i-1],[y,m,v]=p.mask[i];
      const length=wrap(y-x)||360,n=Math.ceil(length/90);
      for(let j=0;j<n;j++){
        const f=j/n;
        samples.push([x+length*f,[l+(m-l)*f,u+(v-u)*f]]);
      }
    }
    const last=p.mask[p.mask.length-1];
    samples.push([last[0],last.slice(1)]);
  }
  if(!samples.length){
    const n=max(1,Math.ceil(span));
    for(let j=0;j<=n;j++){
      const az=a+span*j/n;
      const b=bounds(p,j===0?az+1e-9:j===n?az-1e-9:az);
      if(b)samples.push([az,b]);
    }
  }
  for(const [az,[lo,hi]] of samples){low.push([az,lo]);high.push([az,hi])}
  if(span<360&&low.length)trace(low.concat(high.reverse()));
  if(span===360){
    // Full-circle masks have a seam but no vertical boundary there.
    if(!low.every(pt=>pt[1]===0))trace(low);
    if(!high.every(pt=>pt[1]===90))trace(high);
  }
  for(const block of p.blocks||[])trace(block);
  return lines;
}
const template = `
<style>
.sk-map {color:#eef6ff;font-size:14px;min-width:0}
.sk-map .sk-top,.sk-map .sk-tools,.sk-map .sk-labels,.sk-map .sk-info,.sk-map .sk-readout {display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
.sk-map .sk-top {margin:0 0 8px;flex-wrap:nowrap}
.sk-map .sk-top select {flex:1;min-width:0;max-width:100%;text-overflow:ellipsis}
.sk-map [data-sk=full] {min-width:74px;font-size:13px;padding:6px 10px}
.sk-map .sk-views {display:flex;align-items:center;gap:6px;margin:0 0 8px}
.sk-map .sk-views [data-sk=hint] {flex:2;font-size:13px;color:var(--dim,#a4bbd2)}
.sk-map .sk-views button {flex:1;min-width:0;padding:5px 1px;font-size:13px;white-space:nowrap}
.sk-map .sk-panel {position:relative;overflow:hidden;border:1px solid var(--line,#263c51);border-radius:16px;background:#051122;isolation:isolate}
.sk-map canvas {height:clamp(270px,49vh,530px);width:100%;touch-action:none;display:block;cursor:grab}
.sk-map canvas:active{cursor:grabbing}
.sk-map .sk-tools {position:absolute;top:10px;right:9px;display:grid;gap:6px}
.sk-map .sk-tools button,.sk-map .sk-angle{background:rgba(7,22,39,.88);color:#e5f1fc;border:1px solid #335170;border-radius:12px}
.sk-map .sk-tools button {min-width:44px;min-height:44px;padding:4px 8px;font-size:20px;line-height:1}
.sk-map .sk-tools button.sk-small {font-size:12px}
.sk-map .sk-angle {font-size:12px;font-variant-numeric:tabular-nums;position:absolute;bottom:9px;left:9px;padding:5px 10px;pointer-events:none}
.sk-map .sk-panel .sk-caption {position:absolute;top:14px;left:13px;font-size:12px;line-height:1.55;color:#b9d1ed;text-shadow:0 1px 5px #000;pointer-events:none;max-width:calc(100% - 88px)}
.sk-map .sk-caption strong {color:#fff;font-size:15px;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sk-map .sk-info {gap:5px 8px;padding:6px 0 0;font-size:13px;min-height:44px}
.sk-map .sk-readout {flex:1;gap:0 8px;min-width:0}
.sk-map [data-sk=wiki] {white-space:nowrap}
.sk-map .sk-info strong {font-size:14px}
.sk-map .sk-info span {color:var(--dim,#a4bbd2)}
.sk-map .sk-labels {font-size:12px;color:var(--dim,#a4bbd2)}
.sk-map .sk-range{display:block;width:100%;padding:0;margin:0;min-height:33px;border:none;accent-color:var(--accent,#63e1c5)}
.sk-map .sk-controls {display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:7px;margin:12px 0}
.sk-map .sk-controls button {font-size:13px;white-space:nowrap;padding:6px 3px}
@media (max-width:640px){.sk-map .sk-controls {grid-template-columns:repeat(3,minmax(0,1fr))}}
.sk-map button[aria-pressed=true]{color:var(--accent,#63e1c5);border-color:#33877f;background:#103938}
.sk-map .sk-fine {line-height:1.55;font-size:13px;color:var(--dim,#a4bbd2)}
.sk-map .sk-fine b{font-weight:600;color:#d9e8ff}
/* Fit the WebView itself. Native fullscreen APIs are unreliable on embedded
   iOS browsers. Keep the same canvas, clock, camera and gestures on both views. */
body.sk-expanded {max-width:none}
body.sk-expanded #scrollPane {overflow:hidden}
.sk-map.sk-full {
  --north:max(9px,env(safe-area-inset-top)); --south:max(9px,env(safe-area-inset-bottom));
  --west:max(9px,env(safe-area-inset-left)); --east:max(9px,env(safe-area-inset-right));
  position:fixed;inset:0;z-index:15;display:grid;grid-template-columns:minmax(0,1fr);
  grid-template-rows:auto minmax(0,1fr) auto auto auto;gap:0 12px;
  padding:var(--north) var(--east) var(--south) var(--west);background:#051122;
}
.sk-full .sk-panel {position:absolute;inset:0;border:0;border-radius:0}
.sk-full canvas {height:100%}
.sk-full .sk-panel .sk-caption {top:calc(var(--north) + 56px);left:calc(var(--west) + 4px);max-width:calc(100% - var(--west) - var(--east) - 72px)}
.sk-full .sk-tools {top:calc(var(--north) + 52px);right:var(--east)}
.sk-full .sk-angle {left:var(--west);bottom:calc(var(--south) + 111px)}
.sk-full .sk-top,.sk-full .sk-views,.sk-full .sk-labels,.sk-full .sk-range {position:relative;z-index:1;margin:0}
.sk-full .sk-top {grid-row:1}
.sk-full .sk-range {grid-row:3}
.sk-full .sk-labels {grid-row:4;color:#e5f1fc;text-shadow:0 1px 3px #000;margin-bottom:6px}
.sk-full .sk-views {grid-row:5}
.sk-full .sk-info,.sk-full .sk-fine,.sk-full .sk-controls {display:none}
.sk-full .sk-views [data-sk=hint] {color:#e5f1fc;text-shadow:0 1px 3px #000}
@media (orientation:landscape) and (min-width:640px) and (max-height:540px){
  .sk-map.sk-full {grid-template-columns:1fr minmax(268px,44%)}
  .sk-full .sk-top {grid-column:1/-1}
  .sk-full .sk-views {grid-column:2;grid-row:3/5}
  .sk-full .sk-angle {bottom:calc(var(--south) + 60px)}
  .sk-full .sk-labels {margin:0}
}
@media (max-height:310px),(max-height:380px) and (max-width:639px) {
  .sk-full .sk-views,.sk-full .sk-angle {display:none}
  .sk-full .sk-tools {grid-auto-flow:column}
  .sk-full .sk-caption span {display:none}
}
</style>
<div class="sk-map">
  <div class="sk-top">
    <select data-sk="pick" aria-label="Map target"></select>
    <button type="button" data-sk="full" aria-pressed="false">Full screen</button>
  </div>
  <div class="sk-views" role="group" aria-label="Sky views">
    <span data-sk="hint" hidden>Tap a target name or ring</span>
    <button type="button" data-sk="frame">Fit FOV</button>
    <button type="button" data-sk="sweep" hidden>Sweep</button>
    <button type="button" data-sk="default">Default</button>
    <button type="button" data-sk="dome">All sky</button>
  </div>
  <div class="sk-panel">
    <canvas tabindex="0" aria-label="Local sky, true azimuth. Drag to pan, pinch to zoom, or use arrow and plus and minus keys."></canvas>
    <div class="sk-caption"><strong data-sk="clock"></strong><span data-sk="loc"></span></div>
    <div class="sk-tools">
      <button type="button" data-sk="in" aria-label="Zoom in">+</button>
      <button type="button" data-sk="out" aria-label="Zoom out">−</button>
      <button type="button" data-sk="lock" class="sk-small" aria-label="Follow the selected object">Lock</button>
    </div>
    <div class="sk-angle" data-sk="angle"></div>
  </div>
  <div class="sk-info">
    <div class="sk-readout"><strong data-sk="state"></strong><span data-sk="coords"></span></div>
    <div data-sk="wiki" hidden></div>
  </div>
  <input type="range" min="0" step="0.001" class="sk-range" data-sk="time" aria-label="Minutes after evening twilight">
  <div class="sk-labels"><span data-sk="from"></span><span data-sk="when"></span><span data-sk="to"></span></div>
  <div class="sk-controls">
    <button type="button" data-sk="live">Live</button>
    <button type="button" data-sk="play">Play</button>
    <button type="button" data-sk="best">Best block</button>
    <button type="button" data-sk="lines" aria-pressed="true">Lines</button>
    <button type="button" data-sk="labels" aria-pressed="true">Names</button>
    <button type="button" data-sk="mask" aria-pressed="true">Mask</button>
  </div>
  <div class="sk-fine" data-sk="info"></div>
  <div class="sk-fine">Tap a target name or ring to select it. Drag or pinch to explore. Fit FOV shows the sensor rectangle and enclosing circle. Restore returns to your previous view. Default follows the target at 97°. Dark areas show obstructions.</div>
  <div class="sk-fine" data-sk="reference"></div>
  <div class="sk-fine" data-sk="notice"></div>
</div>`;
const compass=['N','NE','E','SE','S','SW','W','NW'];
const dir = az => compass[Math.round(wrap(az)/45)%8];
const mint='#63e1c5', gold='#ffbf78', red='#ff8b89';
const shortName = s => (s.startsWith('Mosaic:')?'▦ ':'') + s.replace(/^Mosaic:\s*/,'').split(/\s*\/\s*|\s*\(|,|\s+-\s+/)[0].slice(0,22);
const dist=(a,b)=>hypot(a[0]-b[0],a[1]-b[1]);
const isOn=(p,w,h,extra=0)=>p&&p[0]>=-extra&&p[1]>=-extra&&p[0]<=w+extra&&p[1]<=h+extra;
function dotAt(c,[x,y],size,color,outline=false) {
  c.beginPath();c.arc(x,y,size,0,turn);
  if(outline){ c.strokeStyle=color;c.lineWidth=1.2;c.stroke(); }
  else{ c.fillStyle=color;c.fill(); }
}
function line(c,points,color,width=1,limit=Infinity) {
  c.beginPath();let last=null;
  for(const p of points) {
    if(p){ if(last&&dist(last,p)<limit)c.lineTo(...p); else c.moveTo(...p); }
    last=p;
  }
  c.strokeStyle=color;c.lineWidth=width;c.stroke();
}
function drawField(c,proj,centre,roll,field,color,ring=true,native=null){
  const [h,a]=centre, basis=axes(h,a), x=tan(field[0]*rad/2),y=tan(field[1]*rad/2);
  let d=hypot(x,y);
  const frame=[],circle=[];
  if(native&&ring){
    // Angular sum of the native half-diagonal and maximum tile offset.
    const radius=(w,h)=>atan(hypot(tan(w*rad/2),tan(h*rad/2)));
    d=tan(radius(...native)+radius(max(0,field[0]-native[0]),max(0,field[1]-native[1])));
  }
  for(let i=0;i<=96;i++){
    const t=i*turn/96, u=i/24;
    if(ring)circle.push(proj(offset(basis,d*cos(t),d*sin(t))));
    const dx=u<1 ? 2*u-1 : u<2 ? 1 : u<3 ? 5-2*u : -1;
    const dy=u<1 ? -1 : u<2 ? 2*u-3 : u<3 ? 1 : 7-2*u;
    frame.push(proj(offset(basis,...rot(dx*x,dy*y,roll*rad))));
  }
  if(ring){
    // Keep the longer dashes of a mosaic frame separate from its sweep ring.
    c.save();c.setLineDash([4,4]);line(c,circle,color,1.3);c.restore();
  }
  line(c,frame,color,1.6);
  if(ring&&!native) {c.globalAlpha=.07;c.fillStyle=color;c.fill();c.globalAlpha=1}
}
function drawGrid(c,proj,w,h,camera) {
  const span=camera.span;
  const step=span>=75?15:span>=35?10:span>=16?5:span>=8?2:span>=3?1:.5;
  // Increase sampling near the zenith, where many meridians converge.
  const N=span<12?240:120;
  const reach=4*atan(tan(span*rad/4)*hypot(w,h)/min(w,h))*deg/2;
  const high=min(90,camera.alt+reach+1),low=max(0,camera.alt-reach-1);
  const labels=[];
  function grid(points,text,color){
    line(c,points,color,1,max(w,h)*.8);
    const p=points.find(p=>p&&p[0]>=9&&p[0]<=w-34&&p[1]>=65&&p[1]<=h-45&&!(p[0]>w-91&&p[1]<225));
    if(p&&labels.every(q=>dist(p,q)>62)){
      labels.push(p);c.fillStyle='#779aba';c.font='11px -apple-system,Arial,sans-serif';c.fillText(text,p[0]+1,p[1]-3);
    }
  }
  const astep=max(1,step);
  for(let a=0;a<360;a+=astep){
    if(high<89 && abs(diff(a-camera.az))*cos(high*rad)>reach*2+10)continue;
    const pts=[];
    for(let i=0;i<=N/2;i++)pts.push(proj(ray(low+2*(high-low)*i/N,a)));
    grid(pts,a+'°','#7ab7de21');
  }
  for(let h0=0;h0<90;h0+=step){
    if(h0>high||h0<low)continue;
    const pts=[];
    for(let i=0;i<=N;i++)pts.push(proj(ray(h0,360*i/N)));
    grid(pts,'+'+h0+'°',h0===0?'#496985':'#6899c12b');
  }
}

function atlas(plan){
  const objects=new Map();
  for(const o of plan.catalog || []) objects.set(o.name,o);
  for(const o of plan.targets || []){
    for(const m of o.members || [])objects.set(m.name,m);
    objects.set(o.name,o);
  }
  return [...objects.values()].filter(o=>Number.isFinite(o.ra)&&Number.isFinite(o.dec));
}
function longest(o) {
  return (o && o.windows || []).reduce((best,p)=>p[1]-p[0]>best[1]-best[0]?p:best,[0,0]);
}
function selectedStatus(obj,minute,within,allowed) {
  if(!allowed)return ['Blocked',red];
  if(!within)return ['Outside selected night',gold];
  if(!Array.isArray(obj.windows))return ['Centre clear · unplanned',gold];
  if(obj.windows.some(win=>minute>=win[0]&&minute<win[1]))return ['Full field clear',mint];
  return [obj.members && obj.members.length?'No shared field':'Field clipped',gold];
}
let current=null;
function stop(){
  if(current)current.dispose();
  current=null;
}
function show(root,plan,selectedName,onPick,initialMinute,preferences={},onChange){
  stop();
  root.innerHTML=template;
  const el=k=>root.querySelector('[data-sk="'+k+'"]');
  const canvas=root.querySelector('canvas'),ctx=canvas.getContext('2d');
  const objects=atlas(plan);
  const known=new Set();
  for(const o of objects){
    for(const id of o.name.toUpperCase().match(/(?:NGC|IC|M)\s*\d+/g)||[])known.add(id.replace(/\s/g,''));
  }
  const byName=new Map(objects.map(o=>[o.name,o]));
  const profile={...(plan.profile || {mode:'rect',limits:plan.limits})};
  profile.tests=(profile.blocks||[]).map(compileBlock);
  const outlines=outline(profile);
  const defaultSpan=97;
  const camera={alt:45,az:0,span:defaultSpan};
  // Keep the return view local to this plan. A new site, scope or mount
  // must never inherit the old instrument's fitted field or pointing.
  let savedView=null, fitted=null;
  const start=plan.startUTC, len=plan.minutes;
  const format=new Intl.DateTimeFormat('en-GB',{timeZone:plan.timezone,month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',timeZoneName:'short'});
  let chosen=byName.get(selectedName);
  let live=false,playing=false,follow=false,disposed=false,fid=0,starsData=null,loadFailed=false;
  let markerList=[],targetLabels=[];
  let reference=null,awaiting=false,referenceFailed=false;
  let shadeMap=null, shadeKey='', settled=0, moving=false;
  const pressed=(k,on)=>el(k).setAttribute('aria-pressed',String(on));
  const enabled=k=>el(k).getAttribute('aria-pressed')==='true';
  const layers=['mask','lines','labels'];
  for(const key of layers)pressed(key,preferences?.[key]!==false);
  const order=objects.slice().sort((a,b)=>a.name.localeCompare(b.name,'en',{numeric:true}));
  el('pick').replaceChildren(new Option('No target · night sky',''),...order.map(o=>new Option(o.name,o.name)));
  el('time').max=len;el('from').textContent=plan.start;el('to').textContent=plan.end;
  el('loc').textContent=plan.site+' · '+(plan.mount==='eq'?'EQ':'Alt/Az');
  function sweepField(){
    const field=chosen?.imaging?.field;
    return Array.isArray(field)&&field.some((v,i)=>v>plan.scopeFov[i]+1e-4)?field:null;
  }
  function fit(which){
    const sweep=which==='sweep'&&sweepField();
    fitted=sweep?'sweep':'frame';
    follow=true;
    camera.span=clip(hypot(...(sweep||plan.scopeFov))*1.6,.45,201);
  }
  function view(which){
    if(!chosen)which='dome';
    if(which==='default'||which==='dome'){
      follow=which==='default';
      if(follow)camera.span=defaultSpan;
      else Object.assign(camera,{alt:90,az:180,span:194});
      fitted=savedView=null;
    }else if(which===fitted){
      Object.assign(camera,savedView.camera);
      follow=savedView.follow;
      fitted=savedView=null;
    }else{
      // Switching between the sensor and mosaic keeps one return point.
      // A tracked view follows the chosen target at the current time. A
      // manually positioned view returns to its exact local coordinates.
      if(!savedView)savedView={camera:{...camera},follow};
      fit(which);
    }
    sync();queue();
  }
  function syncView(){
    pressed('default',!fitted&&follow&&camera.span===defaultSpan);
    pressed('dome',!fitted&&!follow&&camera.span===194&&camera.alt===90&&camera.az===180);
    pressed('lock',follow);
  }
  function sync(){
    syncView();
    const name=chosen?.name||'';
    if(el('pick').value!==name)el('pick').value=name;
    el('hint').hidden=!!chosen;
    for(const k of ['frame','default','lock'])el(k).hidden=!chosen;
    el('sweep').hidden=!sweepField();
    el('frame').textContent=fitted==='frame'?'Restore':'Fit FOV';
    el('sweep').textContent=fitted==='sweep'?'Restore':'Sweep';
    pressed('frame',fitted==='frame');pressed('sweep',fitted==='sweep');
    el('best').textContent=!chosen||chosen.imaging?.best?'Best block':'Longest';
    el('best').disabled=!chosen?.windows?.length;
    pressed('live',live); pressed('play',playing);
    el('play').textContent=playing?'Pause':'Play';
  }
  function showWiki(){
    const link=chosen&&window.Wiki?.link(chosen);
    el('wiki').hidden=!link;
    el('wiki').innerHTML=link||'';
  }
  function queue(interactive=false){
    if(disposed)return;
    if(interactive){
      moving=true;clearTimeout(settled);
      settled=setTimeout(()=>{moving=false;queue()},150);
    }
    if(!fid)fid=requestAnimationFrame(()=>{fid=0;paint()});
  }
  function manual(){ live=false;playing=false;sync(); }
  function best(){
    if(!chosen)return;
    const [a,b]=chosen.imaging?.best||longest(chosen);
    el('time').value=b>a?(a+b)/2:len/2;
    follow=true;manual();queue();
  }
  function pick(name){
    if(name&&!byName.has(name))return;
    const previous=chosen;
    chosen=byName.get(name);
    if(!chosen||!previous)view(chosen?'default':'dome');
    else{
      follow=true;
      if(fitted)fit(fitted);
      sync();queue();
    }
    showWiki();
    if(onPick)onPick(name);
  }
  function zoom(scale){
    camera.span=clip(camera.span*scale,.45,201);
    syncView();queue(true);
  }
  function pan(dx,dy){
    follow=false;
    const unit=4*tan(camera.span*rad/4)*deg/min(canvas.clientWidth,canvas.clientHeight);
    camera.az=wrap(camera.az-dx*unit/max(.15,cos(camera.alt*rad)));
    camera.alt=clip(camera.alt+dy*unit,-90,90);
    syncView();queue(true);
  }

  function paint(){
    if(disposed || !canvas.clientWidth || !canvas.clientHeight)return;
    const w=canvas.clientWidth,h=canvas.clientHeight,px=min(window.devicePixelRatio || 1,2);
    if(canvas.width!==Math.round(w*px)||canvas.height!==Math.round(h*px)){
      canvas.width=Math.round(w*px);canvas.height=Math.round(h*px);
    }
    const c=ctx;c.setTransform(px,0,0,px,0,0);
    const unix=live ? Date.now()/1000 : start+60*Number(el('time').value);
    const minute=(unix-start)/60,within=minute>=0&&minute<=len;
    if(live)el('time').value=clip(minute,0,len);
    const here=observer(unix,plan.latitude,plan.longitude,plan.elevation || 0);
    const center=chosen?here(chosen.ra,chosen.dec):null, [alt,az]=center||[];
    if(follow&&center){camera.alt=alt;camera.az=az}
    const xy=project(camera,w,h), pos=(a,b)=>xy(ray(a,b));
    const starPos=(ra,dec)=>{const [h,a]=here(ra,dec);return h<0?null:pos(h,a)};
    const currentPoint=center&&pos(alt,az);
    const [status,color]=!chosen?['Sky overview',mint]:
      alt<0 ? ['Below horizon',red] : selectedStatus(chosen,minute,within,inside(profile,alt,az));
    const roll=chosen?angle(plan,alt,az):null,field=plan.scopeFov;
    const sweep=sweepField();
    const mosaic=!!sweep;
    el('state').textContent=status;el('state').style.color=color;
    el('coords').textContent=chosen?'Alt '+alt.toFixed(1)+'° · Az '+az.toFixed(1)+'° '+dir(az):plan.scope;
    el('angle').textContent=dir(camera.az)+' '+camera.az.toFixed(1)+'°  /  '+camera.alt.toFixed(1)+'° alt  ·  '+camera.span.toFixed(1)+'° view';
    el('clock').textContent=format.format(new Date(unix*1000));
    el('when').textContent=live?'Live':playing?'Playing':!chosen&&abs(minute-len/2)<.001?'Midpoint':'Night';
    el('info').textContent=plan.scope+' · '+field.map(v=>Number(v.toFixed(3))+'°').join(' × ')+(chosen?' · '+roll.toFixed(1)+'° roll':'')+
      (mosaic?' · Dashed sweep '+sweep.map(v=>Number(v.toFixed(2))+'°').join(' × '):'');
    el('notice').textContent=!within?'Live time is outside this plan. No scheduled windows or Moon overlay are shown.':
      loadFailed?'Star overlay unavailable. Check your local catalog.':!starsData?'Loading the local star catalog…':'';

    const bg=c.createRadialGradient(.5*w,.55*h,0,.5*w,.55*h,.67*max(w,h));
    bg.addColorStop(0,'#123052');bg.addColorStop(.7,'#0b1c3c');bg.addColorStop(1,'#07142a');
    c.fillStyle=bg;c.fillRect(0,0,w,h);
    drawGrid(c,xy,w,h,camera);
    const labels=[], label=(p,s,col,priority,px=12,style='500',name=null)=>{
      if(isOn(p,w,h))labels.push({p,s,col,priority,px,style,name});
    };
    if(starsData) {
      const byId=new Map(starsData.stars.map(s=>[s.id,starPos(s.ra,s.dec)]));
      if(enabled('lines')){
        for(const cs of starsData.data){
          for(const [a,b] of cs.shapes || []){
            const one=byId.get(String(a)),two=byId.get(String(b));
            if(!one||!two||dist(one,two)>max(w,h)*4)continue;
            line(c,[one,two],'#74a4d75c',1);
          }
          if(camera.span>15)label(starPos(cs.targetRa,cs.targetDe),cs.id.toUpperCase(),'#8faad3',6,11,'600');
        }
      }
      for(const s of starsData.stars){
        const p=byId.get(s.id);
        if(!isOn(p,w,h,7))continue;
        const r=clip(2.15-.31*s.mag,.6,3.2);
        if(s.mag<2.8){
          const glow=c.createRadialGradient(...p,0,...p,r*5);
          glow.addColorStop(0,'#bcd9ff85');glow.addColorStop(1,'#77c3ff00');
          dotAt(c,p,r*5,glow);
        }
        dotAt(c,p,r,s.mag<2?'#ffffff':'#cfe4ff');
        if(s.mag<(camera.span>60?1.9:3.0))label(p,s.name,'#dbe9ff',3+s.mag*.11,11);
      }
    }

    // Add the skyline after plotting the sky so a blocked star remains faintly visible.
    if(enabled('mask')){
      const key=[w,h,camera.alt,camera.az,camera.span,moving||playing].join(':');
      if(!shadeMap || shadeKey!==key){
        shadeMap=shade(camera,w,h,profile,moving||playing);shadeKey=key;
      }
      c.drawImage(shadeMap,0,0,w,h);
      for(const path of outlines)line(c,path.map(xy),'#66debbba',1.25,max(w,h)*.8);
    }
    for(let i=0;i<8;i++){
      const p=pos(0,45*i);
      if(!isOn(p,w,h,-3))continue;
      dotAt(c,p,2.4,'#b6d2ff');
      label(p,compass[i],'#b6d2ff',1.8,12,'700');
    }
    if(within && plan.moon) {
      const moon=atMinute(plan.moon.track,minute);
      if(moon && moon[0]>0){
        const m=pos(...moon);
        if(isOn(m,w,h,20)){
          const size=clip(.23*min(w,h)/camera.span,5,50);
          dotAt(c,m,size,'#ffe4b2');dotAt(c,m,size+4,'#ffe4b242',true);
          label([m[0]+size,m[1]],'Moon',gold,1.3,12,'600');
        }
      }
    }
    // A close view includes faint SIMBAD objects, even those too small
    // for the active size filter. Draw reported full extents, when known.
    const close=camera.span<22;
    if(close&&!reference&&!awaiting&&!referenceFailed){
      awaiting=true;
      references().then(all=>{reference=all;queue()}).catch(()=>{referenceFailed=true;queue()});
    }
    if(close && reference){
      for(const o of reference){
        const [h1,a1]=here(o.ra,o.dec);
        if(h1<0)continue;
        const p=pos(h1,a1);
        if(!isOn(p,w,h,4))continue;
        const recorded=known.has(o.id);
        const area=o.ellipse;
        if(!o.star && area && area.a>0 && area.b>0 && area.a*min(w,h)/camera.span>5){
          const basis=axes(h1,a1),pa=rad*(90+skyAngle(plan,h1,a1)+(area.r||0));
          const u=tan(rad*area.a/2),v=tan(rad*area.b/2),outer=[];
          for(let i=0;i<=60;i++){
            const t=turn*i/60;
            outer.push(xy(offset(basis,...rot(u*cos(t),v*sin(t),pa))));
          }
          line(c,outer,'#a9bafa88',1.25,max(w,h)*.8);
        }
        if(recorded || o.star)continue;
        dotAt(c,p,1.9,'#a0b7ed');
        if(o.mag<12||camera.span<7)label(p,o.id,'#a9bdec',7+o.mag*.02,11);
      }
    }
    el('reference').textContent=close&&reference?'Close views include additional catalog objects and approximate SIMBAD outlines.':'';
    if(close&&referenceFailed)el('reference').textContent='Detailed catalog unavailable.';
    markerList=[];
    for(const obj of objects){
      const [a,b]=here(obj.ra,obj.dec), p=pos(a,b);
      if(!isOn(p,w,h,7))continue;
      const picked=obj===chosen;
      if(!picked && (a<0 || (obj.members && obj.members.length)))continue;
      const ok=inside(profile,a,b);
      const isClear=within&&ok&&obj.windows&&obj.windows.some(win=>minute>=win[0]&&minute<win[1]);
      const ink=picked?color:isClear?mint:ok?'#ecbc85':'#788fab';
      const size=picked?4.5:camera.span<12?4:2.6;
      const ring=picked||ok||camera.span<40;
      if(ring)dotAt(c,p,size,ink,true);
      else dotAt(c,p,1.6,ink);
      markerList.push([p,obj.name,ring]);
      if(picked || isClear || ok || camera.span<30){
        const mag=Number.isFinite(obj.mag)?obj.mag:12;
        if(!picked&&camera.span>60&&mag>9&&w<540)continue;
        label(p,shortName(obj.name),ink,picked?0:(isClear?2:4)+mag*.035,picked?14:12,picked?'700':'500',obj.name);
      }
    }
    if(isOn(currentPoint,w,h, max(w,h)*1.5)){
      if(mosaic){
        c.setLineDash([9,5]);drawField(c,xy,center,plan.mount==='eq'?roll:skyAngle(plan,alt,az),sweep,'#c7a8ff',plan.mount!=='eq',field);c.setLineDash([]);
      }
      drawField(c,xy,center,roll,field,color);
      dotAt(c,currentPoint,2,color);
      if(camera.span>field[0]*12)dotAt(c,currentPoint,11,color,true);
    }
    const occupied=expanded?
      [[0,0,w,60],[0,60,min(w-58,213),118],[w-68,60,w,219],[0,h-(w>=640&&h<=540?58:112),w,h]]:
      [[0,0,min(w-58,213),64],[w-62,0,w,160],[0,h-40,230,h]];
    targetLabels=[];
    for (const {p:[x,y],s,col,priority,px,style,name} of labels.sort((a,b)=>a.priority-b.priority)){
      if(!enabled('labels')&&priority>0)continue;
      c.font=style+' '+px+'px -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif';
      const ww=c.measureText(s).width;
      const offset=priority===0?16:7;
      const candidates=[[x+offset,y-5],[x-offset-ww,y-5],[x+offset,y+px+5],[x-offset-ww,y+px+5]];
      for(const [u,v] of candidates){
        if(u<5||v-px<5||u+ww>w-5||v>h-5)continue;
        if(occupied.some(([l,t,r,b])=>u+ww+6>=l&&v+5>=t&&u-6<=r&&v-px-4<=b))continue;
        // A label hit area must not cover an adjacent object's ring.
        if(markerList.some(([[a,b],,ring])=>ring&&a>=u-4&&a<=u+ww+4&&b>=v-px-4&&b<=v+4))continue;
        c.fillStyle=col;c.lineWidth=3.5;c.lineJoin='round';c.strokeStyle='#06132bea';
        c.strokeText(s,u,v);c.fillText(s,u,v);occupied.push([u,v-px,u+ww,v]);
        // Only register labels actually drawn. Keep the full catalogue key
        // even when two objects have the same abbreviated caption.
        if(name)targetLabels.push({name,left:u,top:v-px,right:u+ww,bottom:v});
        break;
      }
    }
  }

  const map=root.querySelector('.sk-map'), pane=root.closest('#scrollPane');
  let expanded=false,scrollTop=0,background=[];
  function expand(on){
    if(expanded===on)return;
    expanded=on;
    if(on){
      scrollTop=pane?.scrollTop||0;
      // Avoid a jump when the map leaves the page flow. Block interaction
      // with the concealed tabs, settings and night selector until Exit.
      root.style.minHeight=root.getBoundingClientRect().height+'px';
      for(let node=root;node.parentElement&&node!==document.body;node=node.parentElement){
        for(const other of node.parentElement.children){
          if(other===node||other.hidden||other.inert||other.tagName==='SCRIPT')continue;
          other.inert=true;
          background.push(other);
        }
      }
    }
    document.body.classList.toggle('sk-expanded',on);
    map.classList.toggle('sk-full',on);
    pressed('full',on);
    el('full').textContent=on?'Exit':'Full screen';
    if(!on){
      for(const other of background)other.inert=false;
      background=[];
      root.style.minHeight='';
      if(pane)pane.scrollTop=scrollTop;
    }
    if(!disposed){
      el('full').focus({preventScroll:true});
      resized();
    }
  }
  function escape(e){
    if(expanded&&e.key==='Escape'){e.preventDefault();expand(false)}
  }
  window.addEventListener('keydown',escape);
  el('full').onclick=()=>expand(!expanded);
  el('pick').oninput=el('pick').onchange=e=>{
    if(e.target.value!==(chosen?.name||''))pick(e.target.value);
  };
  for(const key of ['frame','sweep','default','dome'])el(key).onclick=()=>view(key);
  el('lock').onclick=()=>{follow=!!chosen&&!follow;sync();queue()};
  el('in').onclick=()=>zoom(.59);el('out').onclick=()=>zoom(1/.59);
  el('best').onclick=best;
  for(const key of layers)el(key).onclick=()=>{
    pressed(key,!enabled(key));queue();
    if(onChange)onChange(Object.fromEntries(layers.map(k=>[k,enabled(k)])));
  };
  el('time').oninput=()=>{manual();queue(true)};
  el('live').onclick=()=>{live=!live;playing=false;sync();queue()};
  el('play').onclick=()=>{playing=!playing;live=false;if(+el('time').value>=len-.5)el('time').value=0;sync();queue()};
  let lastLive=0;
  const timer=setInterval(()=>{
    if(playing){
      const m=+el('time').value+2;
      if(m>=len){playing=false;sync()}
      el('time').value=min(m,len);queue();
    } else if(live&&Date.now()-lastLive>1500){lastLive=Date.now();queue()}
  },300);

  let pointers=new Map(), dragged=false, down=null, tolerance=4;
  function point(e){
    const box=canvas.getBoundingClientRect();
    return [e.clientX-box.left,e.clientY-box.top];
  }
  function tap([x,y]){
    // Text is drawn over the markers. In a crowded field even the closest
    // ring to the middle of a label often belongs to a different object.
    const text=targetLabels.find(t=>x>=t.left-2&&x<=t.right+2&&y>=t.top-2&&y<=t.bottom+2);
    if(text){pick(text.name);return}
    let nearest, radius=19;
    for(const [[a,b],name] of markerList){
      const d=hypot(a-x,b-y);
      if(d<radius){nearest=name;radius=d}
    }
    if(nearest)pick(nearest);
  }
  canvas.onpointerdown=e=>{
    // An embedded WebView can deny explicit capture. Touch still delivers
    // the tap to the canvas through its implicit capture.
    try{canvas.setPointerCapture?.(e.pointerId)}catch{}
    tolerance=e.pointerType==='touch'?10:4;
    down=point(e);pointers.set(e.pointerId,down);
    dragged=pointers.size>1;
  };
  canvas.onpointermove=e=>{
    if(!pointers.has(e.pointerId))return;
    const last=pointers.get(e.pointerId), p=point(e);
    pointers.set(e.pointerId,p);
    if(pointers.size>1){
      const other=[...pointers].find(([id])=>id!==e.pointerId)[1];
      if(dist(p,other)>4 && dist(last,other)>4)zoom(dist(last,other)/dist(p,other));
    }else if(dragged||dist(p,down)>tolerance){
      dragged=true;pan(p[0]-last[0],p[1]-last[1]);
    }
  };
  canvas.onpointerup=e=>{
    if(!pointers.delete(e.pointerId)||dragged||pointers.size)return;
    // Aim at the original contact even if the fingertip shifts on lift.
    if(dist(point(e),down)<=tolerance)tap(down);
  };
  canvas.onpointercancel=canvas.onlostpointercapture=e=>pointers.delete(e.pointerId);
  canvas.onwheel=e=>{e.preventDefault();zoom(Math.exp(clip(e.deltaY*.002,-.5,.5)))};
  canvas.onkeydown=e=>{
    const action={'+':()=>zoom(.7),'=':()=>zoom(.7),'-':()=>zoom(1/.7),ArrowUp:()=>pan(0,20),
      ArrowDown:()=>pan(0,-20),ArrowLeft:()=>pan(20,0),ArrowRight:()=>pan(-20,0)}[e.key];
    if(typeof action==='function'){action();e.preventDefault()}
  };
  const resized=()=>{shadeMap=null;queue()};
  const watcher=typeof ResizeObserver==='function'?new ResizeObserver(resized):null;
  if(watcher)watcher.observe(canvas);
  window.addEventListener('resize',resized);
  current={
    queue,
    dispose(){
      disposed=true;clearInterval(timer);clearTimeout(settled);cancelAnimationFrame(fid);
      expand(false);
      window.removeEventListener('keydown',escape);
      if(watcher)watcher.disconnect();
      window.removeEventListener('resize',resized);
      for(const e of root.querySelectorAll('.sk-map button,.sk-map select,.sk-map input,.sk-map canvas')){
        for(const k of ['onclick','oninput','onchange','onwheel','onkeydown','onpointerup','onpointerdown','onpointermove','onpointercancel','onlostpointercapture'])e[k]=null;
      }
    }
  };
  showWiki();
  if(chosen)best();
  else{
    const minute=(Date.now()/1000-start)/60;
    live=!Number.isFinite(initialMinute)&&minute>=0&&minute<len;
    el('time').value=len/2;
    view('dome');
  }
  if(Number.isFinite(initialMinute))el('time').value=clip(initialMinute,0,len);
  constellations().then(all=>{starsData=all;queue()}).catch(()=>{
    loadFailed=true;queue();
  });
}
window.Sky={show,stop,refresh(){if(current)current.queue()},position,stars,bounds,inside,angle};
})();
