/* Offline calibration for rectilinear photos. All image processing stays on-device.
   Camera coordinates (right, up, forward) correspond to (east, up, north).
   Astrometry.net WCS files map the original, uncropped pixels directly to ICRS. */
(() => {
  'use strict';
  const d = Math.PI / 180;
  const wrap = a => (a % 360 + 360) % 360;
  const clamp = x => Math.max(-1, Math.min(1, x));
  const scale = (u, a) => u.map(x => x*a);
  const add = (u,v) => u.map((x,i) => x+v[i]);
  const dot = (u,v) => u[0]*v[0]+u[1]*v[1]+u[2]*v[2];
  const unit = u => scale(u, 1/Math.hypot(...u));
  const cross = (a,b) => [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const angle = (a,b) => Math.acos(clamp(dot(a,b)))/d;
  const vector = (az,alt) => [Math.sin(d*az)*Math.cos(d*alt),Math.sin(d*alt),Math.cos(d*az)*Math.cos(d*alt)];
  const dir = v => [wrap(Math.atan2(v[0],v[2])/d),Math.asin(clamp(v[1]))/d];

  function solve(points, width, height) {
    // Match the angular separation of every pair to estimate one focal length.
    const stars = points.map(p => vector(p.az,p.alt));
    const rays = f => points.map(p => unit([p.x-width/2,height/2-p.y,f]));
    const error = f => {
      const r = rays(f);
      let sum = 0;
      for(let i=1;i<r.length;i++) for(let j=0;j<i;j++)
        sum += (angle(r[i],r[j])-angle(stars[i],stars[j]))**2;
      return sum;
    };
    let area=0, baseline=0;
    for(const a of points) for(const b of points) {
      baseline = Math.max(baseline, Math.hypot(a.x-b.x,a.y-b.y));
      for(const c of points)
        area=Math.max(area,Math.abs((b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x)));
    }
    if(area < width*height*.015 || baseline < Math.max(width,height)*.25)
      throw Error('Spread the references across the image in a wider triangle.');
    const diagonal = Math.hypot(width,height);
    let lo = diagonal*.15, hi = diagonal*16;
    for(let i=0;i<42;i++) {
      const left = (lo*2+hi)/3, right = (lo+hi*2)/3;
      if(error(left)<error(right)) hi=right; else lo=left;
    }
    const f=(lo+hi)/2, r=rays(f);
    // Level both mean vectors and solve the remaining roll by 2-D least squares.
    function basis(vectors) {
      const z=unit(vectors.reduce(add));
      const x=unit(cross(Math.abs(z[1])<.9 ? [0,1,0] : [1,0,0], z));
      return [x,cross(z,x),z];
    }
    const [x,y,z]=basis(r), [u,v,w]=basis(stars);
    let co=0,si=0;
    r.forEach((a,i)=>{
      const b=stars[i];
      co+=dot(a,x)*dot(b,u)+dot(a,y)*dot(b,v);
      si+=dot(a,x)*dot(b,v)-dot(a,y)*dot(b,u);
    });
    const roll = Math.atan2(si,co), c=Math.cos(roll), s=Math.sin(roll);
    const right=add(scale(u,c),scale(v,s)), up=add(scale(u,-s),scale(v,c));
    function rotate(q) {return add(add(scale(right,dot(q,x)),scale(up,dot(q,y))),scale(w,dot(q,z)))}
    const errs=r.map((a,i)=>angle(rotate(a),stars[i]));
    const max=Math.max(...errs);
    if(!Number.isFinite(max)||max>2||f<diagonal*.151||f>diagonal*15.99)
      throw Error('Inconsistent references. Check the time, points, lens distortion and image orientation.');
    return {map:(px,py)=>dir(rotate(unit([px-width/2,height/2-py,f]))),
      max, rms:Math.sqrt(errs.reduce((a,b)=>a+b*b,0)/r.length), fov:2*Math.atan(diagonal/(2*f))/d};
  }

  // Read the primary FITS header of a solved TAN / TAN-SIP image.
  function wcsMap(text,width,height,toHorizontal,flip) {
    const cards=text.startsWith('SIMPLE  =') && !text.slice(0,80).includes('\n')
      ? text.match(/[\s\S]{1,80}/g) : text.split(/\r?\n/);
    const h=Object.create(null);
    for(const row of cards) {
      if(/^END\s*$/.test(row)) break;
      const m=row.match(/^([A-Z0-9_]+)\s*=\s*(?:'([^']*)'|([-+0-9.DE]+))/);
      if(m) h[m[1]]=m[2]!=null ? m[2].trim() : Number(m[3].replace('D','E'));
    }
    const w=h.IMAGEW||h.NAXIS1, v=h.IMAGEH||h.NAXIS2;
    const keys=['CD1_1','CD1_2','CD2_1','CD2_2','CRVAL1','CRVAL2','CRPIX1','CRPIX2'];
    if(!/^RA---TAN(-SIP)?$/.test(h.CTYPE1)||!/^DEC--TAN(-SIP)?$/.test(h.CTYPE2)||
      !keys.every(k=>Number.isFinite(h[k]))||!(w>0&&v>0)||
      !(Math.abs(h.CD1_1*h.CD2_2-h.CD1_2*h.CD2_1)>1e-14)||
      (h.CUNIT1&&h.CUNIT1!=='deg')||(h.CUNIT2&&h.CUNIT2!=='deg')||
      (h.EQUINOX&&h.EQUINOX!==2000)||(h.RADESYS&&!['ICRS','FK5'].includes(h.RADESYS)))
      throw Error('Use an ICRS TAN or TAN-SIP solution with CD matrix, pixel dimensions and coordinates in degrees.');
    if(Math.abs(w/v*height/width-1)>.01)
      throw Error('Image and WCS dimensions disagree. Check orientation and crop.');
    const terms=Object.keys(h).filter(k=>/^[AB]_\d+_\d+$/.test(k)).map(k=>[...k.split('_'),h[k]]);
    const cr=h.CRVAL2*d, cs=Math.cos(cr), sn=Math.sin(cr);
    return (x,y)=>{
      const a=x*w/width+.5-h.CRPIX1,b=(flip?height-y:y)*v/height+.5-h.CRPIX2;
      let p=a,q=b;
      for(const [which,i,j,c] of terms){
        const delta=c*a**Number(i)*b**Number(j);
        if(which==='A')p+=delta; else q+=delta;
      }
      const xi=(h.CD1_1*p+h.CD1_2*q)*d, eta=(h.CD2_1*p+h.CD2_2*q)*d;
      const ra=wrap(h.CRVAL1+Math.atan2(xi,cs-eta*sn)/d);
      const dec=Math.atan2(sn+cs*eta,Math.hypot(xi,cs-eta*sn))/d;
      return toHorizontal(ra,dec);
    };
  }

  // Extract compact local peaks before applying the obstruction paint layer.
  // Bright windows and hot pixels can remain. Pattern consensus rejects them.
  function peaks(luma,w,h){
    const hits=[];
    for(let y=5;y<h-5;y++)for(let x=5;x<w-5;x++){
      const i=y*w+x,b=luma[i];
      if(b<18||b<=luma[i-1]||b<luma[i+1]||b<=luma[i-w]||b<luma[i+w])continue;
      let sky=0,bright=0;
      for(let dy=-4;dy<=4;dy+=4)for(let dx=-4;dx<=4;dx+=4)if(dx||dy){
        const q=luma[i+dx+dy*w];
        bright=Math.max(bright,q);sky+=q;
      }
      sky/=8;
      if(b-sky<13||b-bright<5)continue;
      let sx=0,sy=0,m=0;
      for(let k=-2;k<=2;k++)for(let j=-2;j<=2;j++){
        const power=Math.max(0,luma[i+j+k*w]-sky-5);
        sx+=power*j;sy+=power*k;m+=power;
      }
      if(m<1.12*(b-sky-5))continue;
      hits.push({x:x+.5+sx/m,y:y+.5+sy/m,score:Math.sqrt(m*(b-sky))});
    }
    hits.sort((a,b)=>b.score-a.score);
    const out=[];
    for(const p of hits){
      if(out.every(q=>(q.x-p.x)**2+(q.y-p.y)**2>32))out.push(p);
      if(out.length>=42)break;
    }
    return out;
  }

  function identify(luma,w,h,fov,catalog,project){
    // A known diagonal sets an initial scale. Try rotations from pairs of
    // detected peaks and equally spaced stars, then vote with all other peaks.
    if(!(fov>=15&&fov<=95))throw Error('Use a diagonal field between 15° and 95°.');
    const f=Math.hypot(w,h)/2/Math.tan(fov*d/2);
    const hits=peaks(luma,w,h);
    const failure='No reliable star match. Check the UTC time and field size, or mark references by hand.';
    if(hits.length<6)throw Error('Fewer than six compact peaks found. Try a darker exposure or mark references by hand.');
    const camera=hits.map(p=>unit([p.x-w/2,h/2-p.y,f]));
    const targets=catalog.map(star=>{
      const [az,alt]=project(star.ra,star.dec);
      return {star,az,alt,v:vector(az,alt)};
    }).filter(s=>s.alt>=0&&s.star.mag<5.6);
    // Duplicate neighbours in a sparse hash so each lookup needs one cell.
    const cells=new Map(),cell=x=>Math.round(x*95)+100;
    const key=(a,b,c)=>a*65536+b*256+c;
    for(const t of targets){
      const [a,b,c]=t.v.map(cell);
      for(let i=a-1;i<=a+1;i++)for(let j=b-1;j<=b+1;j++)for(let k=c-1;k<=c+1;k++){
        const s=key(i,j,k);
        if(!cells.has(s))cells.set(s,[]);
        cells.get(s).push(t);
      }
    }
    const pairs={};
    const axis=(a,b)=>{const z=unit(cross(a,b));return [a,cross(z,a),z]};
    for(let i=1;i<targets.length;i++)for(let j=0;j<i;j++){
      const a=targets[i].v,b=targets[j].v,r=angle(a,b);
      if(r<4||r>fov+1)continue;
      const n=Math.floor(r*2);
      if(!pairs[n])pairs[n]=[];
      pairs[n].push([r,a,b]);
    }
    let best=[],merit=0,other=0;
    const minDot=Math.cos(.43*d);
    function vote(frame,orientation){
      const [X,Y,Z]=orientation;
      const matched=[],seen=new Set();
      let value=0;
      for(let i=0;i<frame.length;i++){
        const [u,v,w]=frame[i];
        const x=u*X[0]+v*Y[0]+w*Z[0],y=u*X[1]+v*Y[1]+w*Z[1],z=u*X[2]+v*Y[2]+w*Z[2];
        const near=cells.get(key(cell(x),cell(y),cell(z)));
        if(!near)continue;
        let cos=minDot,chosen=null;
        for(const t of near){
          const q=x*t.v[0]+y*t.v[1]+z*t.v[2];
          if(q>cos&&!seen.has(t)){cos=q;chosen=t}
        }
        if(chosen){
          seen.add(chosen);
          matched.push({x:hits[i].x,y:hits[i].y,...chosen});
          value+=1-.25*(1-cos)/(1-minDot);
        }
      }
      if(matched.length<5)return;
      const same=best.some(a=>matched.some(b=>a.star===b.star&&a.x===b.x&&a.y===b.y));
      if(value>merit){
        if(!same)other=merit;
        best=matched;merit=value;
      }else if(!same&&value>other)other=value;
    }
    for(let i=1;i<Math.min(15,camera.length);i++)for(let j=0;j<i;j++){
      const a=camera[i],b=camera[j],distance=angle(a,b);
      if(distance<4)continue;
      const basis=axis(a,b),frame=camera.map(q=>basis.map(b=>dot(q,b)));
      const n=Math.floor(distance*2);
      for(let k=n-1;k<=n+1;k++)for(const [r,u,v] of pairs[k]||[]){
        if(Math.abs(r-distance)<.39){vote(frame,axis(u,v));vote(frame,axis(v,u))}
      }
    }
    if(best.length<6||merit-other<1)throw Error(failure);
    best=best.slice(0,20);
    const result=solve(best,w,h);
    if(result.rms>.24||result.max>.48||Math.abs(result.fov/fov-1)>.05)throw Error(failure);
    return best.map(({x,y,star})=>({x,y,star}));
  }

  function cutoff(hist) {
    // Otsu's threshold gives an editable starting point for a twilight silhouette.
    let all=0,total=0;
    hist.forEach((n,i)=>{all+=n;total+=i*n});
    let left=0,u=0,best=-1,threshold=128;
    for(let i=0;i<255;i++){
      left+=hist[i];u+=i*hist[i];
      if(!left||left===all)continue;
      const score=(total*left-all*u)**2/(left*(all-left));
      if(score>best){best=score;threshold=i+1}
    }
    return threshold;
  }

  // Project the reviewed sky pixels onto an angular grid. Missing directions stay
  // closed. Overlapping photos taken from the same viewpoint can extend a strip.
  const bins=360, rows=180;
  function raster(w,h,map,open) {
    const total=new Uint32Array(bins*rows),clear=new Uint32Array(bins*rows);
    const step=Math.max(1,Math.floor(Math.max(w,h)/420));
    for(let y=0;y<h;y+=step)for(let x=0;x<w;x+=step){
      const [az,alt]=map(x+.5,y+.5);
      if(!(alt>=0&&alt<=90&&Number.isFinite(az)))continue;
      const i=Math.round(wrap(az))%bins*rows+Math.min(rows-1,Math.floor(alt*2));
      total[i]++; if(open(y*w+x))clear[i]++;
    }
    return total.map((n,i)=>n&&clear[i]>=.84*n ? 1:0);
  }

  function combine(parts) {
    const columns=Array(bins).fill(null);
    for(let a=0;a<bins;a++){
      let bottom=0,longest=0;
      for(let k=0;k<=rows;k++){
        if(k===rows||!parts.some(g=>g[a*rows+k])){
          const size=k-bottom;
          if(size>=4&&size>longest){
            // Trim half a degree from each measured edge for pixel quantization.
            columns[a]=[a,(bottom+1)/2,(k-1)/2];longest=size;
          }
          bottom=k+1;
        }
      }
    }
    let gap=0,run=0,start=0;
    for(let a=0;a<bins*2;a++){
      run=columns[a%bins]?0:run+1;
      if(run>gap){gap=run;start=(a+1)%bins}
    }
    if(gap>bins-3) throw Error('Too little connected sky. Check the mask, orientation, time and threshold.');
    const points=[];
    for(let i=0;i<=(gap?bins-gap-1:bins);i++){
      const a=(start+i)%bins;
      // Keep gaps shut. Interpolating directly to [0,0] would invent a
      // triangular clear area below the preceding lower boundary.
      const here=columns[a];
      if(!here&&columns[(a+359)%360])points.push([wrap(a-.999),0,0]);
      points.push(here||[a,0,0]);
      if(!here&&columns[(a+1)%360])points.push([wrap(a+.999),0,0]);
    }
    if(!points.some((p,i)=>i>0&&p[2]>p[1]&&points[i-1][2]>points[i-1][1]))
      throw Error('No continuous sky strip found. Adjust the selection.');
    return points;
  }

  let current = () => false;
  function show(container,plan,onSave){
    let dirty = false;
    current = () => dirty && container.contains(root);
    container.innerHTML=`
      <style>
      .pc { min-width:0; overflow-wrap:anywhere; }
      .pc .pair {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
      .pc .pair .all {grid-column:1/-1}
      .pc .pair label,.pc button,.pc select,.pc input {min-width:0;max-width:100%}
      .pc .row {display:flex;flex-wrap:wrap;gap:8px;align-items:center}
      .pc select,.pc input:not([type=checkbox]) {display:block;width:100%;margin-top:5px}
      .pc input[type=checkbox]{vertical-align:middle}
      .pc canvas {display:block;width:100%;height:auto;background:#091729;border-radius:12px}
      .pc [data-pc=board]{touch-action:none;cursor:crosshair;max-height:58vh;object-fit:contain}
      .pc :is(.row,.pair,p,details,canvas,h3){margin:10px 0}
      .pc [role=status]{color:var(--gold,#ffd48b)}
      .pc :is(p,label,summary){font-size:14px;line-height:1.45}
      .pc summary{cursor:pointer;color:var(--accent,#63e1c5)}
      .pc .step {color:var(--accent,#63e1c5);font-weight:600;letter-spacing:.04em}
      .pc .button {background:var(--accent,#63e1c5);color:#082633}
      .pc [hidden]{display:none!important}
      .pc .row button{flex-grow:1}
      .pc .row button[aria-pressed=true]{border-color:var(--accent,#63e1c5);color:var(--accent,#63e1c5)}
      </style>
      <div class="pc">
      <div class="card">
        <h3>Map a wide-angle photo</h3>
        <p data-pc="context"></p>
        <p>Use an upright, unmirrored twilight frame with a bright sky. Take it as close as possible to the imaging lens. Overlap neighbouring frames and keep the viewpoint fixed. Check nearby edges with the telephoto lens.</p>
        <label>Photo on this device<input data-pc="file" type="file" accept="image/*"></label>
        <div class="row"><button type="button" data-pc="photos" hidden>Pythonista Photos</button></div>
        <small>Images stay on this device. Only the reviewed mask is saved. Stage each image before opening the next one. Leaving this tool discards unfinished work.</small>
        <p role="status" data-pc="load"></p>
      </div>
      <div data-pc="work" hidden>
      <div class="card">
        <span class="step">01 &nbsp; Orient the image</span>
        <p>Enter the actual capture time in UTC for star positions or a solved image. For measured directions the time is optional.</p>
        <div class="pair">
        <label class="all">Capture time · UTC<input data-pc="time" type="datetime-local" step="1"></label>
        <label class="all">Registration<select data-pc="source"><option value="manual">Measured directions</option><option value="star">Named stars</option><option value="wcs">Solved image · WCS</option></select></label>
        <div data-pc="starbox" class="all" hidden>
          <label>Reference star<select data-pc="star"></select></label>
          <details>
            <summary>Find a star pattern automatically</summary>
            <p>Use an uncropped wide frame with six or more bright catalog stars. Check UTC first. Automatic matching is experimental. This replaces the current anchors on success. Confirm the matches on the photo before you use them.</p>
            <label>Diagonal field in degrees · DWARF mini preset<input type="number" step="any" min="15" max="95" data-pc="diagonal" value="50.59"></label>
            <div class="row"><button type="button" data-pc="match">Match local stars</button></div>
            <p role="status" data-pc="matchMsg"></p>
          </details>
        </div>
        <label data-pc="azbox">True azimuth °<input data-pc="az" type="number" step="any" min="0" max="360" placeholder="0–360"></label>
        <label data-pc="altbox">Altitude °<input data-pc="alt" type="number" step="any" min="0" max="90" placeholder="0–90"></label>
        <div data-pc="wcsbox" class="all" hidden>
          <label>Matching .wcs or FITS header<input type="file" data-pc="wcs"></label>
          <label><input type="checkbox" data-pc="flip" checked> FITS row 1 is at the bottom</label>
          <small>Use the exact original orientation, with a matching TAN or TAN-SIP solution. Check the angles below. Toggle row order if needed.</small>
        </div></div>
        <p data-pc="tip">Set the direction, then tap its location. Add at least three widely separated references forming a triangle. Four or more are better. Use a rectilinear image without a digital crop.</p>
        <div class="row" data-pc="refs"><button type="button" data-pc="undo">Undo reference</button><button type="button" data-pc="clear">Clear references</button></div>
        <p data-pc="points"></p>
        <p role="status" data-pc="fit"></p>
        <div class="row" data-pc="tools">
          <button type="button" data-tool="point">Reference</button>
          <button type="button" data-tool="sky">Paint sky</button>
          <button type="button" data-tool="wall">Paint wall</button>
        </div>
        <canvas data-pc="board" aria-label="Photograph with reference markers and teal sky overlay"></canvas>
        <p data-pc="touch" role="status"></p>
        <span class="step">02 &nbsp; Check the teal sky</span>
        <p>Adjust brightness until the overlay follows the opening. Paint over mistakes, including lights and dark clouds. Use a smaller brush near the edges.</p>
        <div class="pair">
          <label>Brightness cut<input type="range" min="0" max="255" data-pc="cut"></label>
          <label>Brush size<input type="range" min="1" max="20" value="5" data-pc="size"></label>
        </div>
        <div class="row"><button type="button" data-pc="auto">Auto detect</button><button type="button" data-pc="blank">Start dark</button><button type="button" data-pc="unpaint">Undo stroke</button></div>
        <p>Each direction keeps the widest connected sky band. Unseen regions remain closed. Trace any posts or isolated obstacles in the profile editor after saving.</p>
        <div class="row"><button class="button" data-pc="stage" type="button">Add this view to the map</button></div>
        <p role="status" data-pc="stageMsg"></p>
      </div></div>
      <div data-pc="review" class="card" hidden>
        <span class="step">03 &nbsp; Review the combined mask</span>
        <p data-pc="summary"></p>
        <canvas width="680" height="270" data-pc="graph" aria-label="Measured upper and lower altitude limits against true azimuth"></canvas>
        <p>To extend the map, load an overlapping image above and add it. Check the joined profile before saving. One-degree samples trim 0.5° from each vertical edge. Height and lens differences can cause extra error.</p>
        <div class="row"><button type="button" data-pc="remove">Remove last view</button><button type="button" data-pc="more">Add another photo</button></div>
        <label>Inward allowance in degrees<input data-pc="margin" type="number" min="0" max="15" step="any" value="1"></label>
        <p><label><input type="checkbox" data-pc="confirm"> Replace this setup’s opening with the reviewed mask. Keep exclusion polygons.</label></p>
        <div class="row"><button class="button" data-pc="save" type="button" disabled>Save measured profile</button></div>
        <p role="status" data-pc="saveMsg"></p>
      </div>
      </div>`;
    const root=container.querySelector('.pc'), el=name=>root.querySelector('[data-pc="'+name+'"]');
    const text=(k,s)=>el(k).textContent=s;
    text('context',[plan.site,plan.scope,plan.mount==='eq'?'EQ':'Alt/Az'].join(' · '));
    el('margin').value=Math.max(1, Number(plan.profile.margin)||0);
    const board=el('board'),brush=board.getContext('2d');
    const back=document.createElement('canvas'), ink=back.getContext('2d',{willReadFrequently:true});
    const staged=[];
    let w,h,pixels,luma,paint,history=[],otsu,tool='point',drawing=null,refs=[],stars=[];
    let solution=null,wcs=null,mask=null,loading=0;
    const timestamp=()=>{
      const seconds=Date.parse(el('time').value+'Z')/1000;
      if(!Number.isFinite(seconds)) throw Error('Enter the photo capture time in UTC.');
      return seconds;
    };
    function projector(){
      const seconds=timestamp();
      return (ra,dec)=>{
        const [alt,az]=window.Sky.position(ra,dec,seconds,plan.latitude,plan.longitude,plan.elevation||0);
        return [az,alt];
      };
    }
    function fit(){
      solution=null;
      const sky=refs.some(p=>p.star);
      try {
        if(el('source').value==='wcs'){
          text('points','');
          if(!wcs)throw Error('Select the matching solved header.');
          solution={map:wcsMap(wcs,w,h,projector(),el('flip').checked),max:0};
          const [a,b]=solution.map(w/2,h/2),[u,v]=solution.map(w/2,h*.2);
          text('fit','WCS centre '+a.toFixed(2)+'° az · '+b.toFixed(2)+'° alt. Upper centre '+u.toFixed(2)+'° az · '+v.toFixed(2)+'° alt.');
          text('points','');
        }else{
          text('points','');
          const proj=sky?projector():null;
          const anchors=refs.map(p=>{
            if(!p.star)return p;
            const [az,alt]=proj(p.star.ra,p.star.dec);
            return {...p,az,alt};
          });
          text('points',anchors.map((p,i)=>(i+1)+' · '+(p.star?p.star.name+' ':'')+p.az.toFixed(1)+'° / '+p.alt.toFixed(1)+'°').join('   '));
          if(anchors.length<3)throw Error((3-anchors.length)+' more references needed.');
          if(anchors.some(p=>p.alt<0))throw Error('A reference is below the horizon. Check time and site.');
          solution=solve(anchors,w,h);
          text('fit','Diagonal '+solution.fov.toFixed(1)+'° · RMS '+solution.rms.toFixed(2)+'° · worst residual '+solution.max.toFixed(2)+'°. Check an extra reference near each boundary.');
        }
      } catch(e){solution=null;text('fit',e.message)}
      el('stage').disabled=!solution;
      el('undo').disabled=el('clear').disabled=!refs.length;
      el('unpaint').disabled=!history.length;
      text('stageMsg','');text('touch','');text('matchMsg','');
    }
    function draw(){
      if(!pixels)return;
      const frame=brush.createImageData(w,h),p=frame.data,cut=Number(el('cut').value);
      p.set(pixels);
      for(let i=0;i<luma.length;i++){
        if(paint[i]===1||(!paint[i]&&luma[i]>=cut)){
          const t=i*4;p[t]*=.44;p[t+1]=p[t+1]*.45+113;p[t+2]=p[t+2]*.45+100;
        }
      }
      brush.putImageData(frame,0,0);
      if(el('source').value==='wcs')return;
      const size=Math.max(7,Math.max(w,h)/58);
      refs.forEach(({x,y},i)=>{
        brush.beginPath();brush.arc(x,y,size,0,2*Math.PI);
        brush.lineWidth=Math.max(1,size/8);brush.strokeStyle='#ffcb85';brush.stroke();
        brush.fillStyle='#061322';brush.fillRect(x+size,y-size,2.4*size,size*1.6);
        brush.fillStyle='#ffcb85';brush.font='bold '+size*1.35+'px sans-serif';brush.fillText(i+1,x+size*1.4,y+size*.3);
      });
    }
    function mode(which){
      tool=which;
      root.querySelectorAll('[data-tool]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.tool===which)));
    }
    const sourceChange=()=>{
      const k=el('source').value;
      el('azbox').hidden=el('altbox').hidden=k!=='manual';
      el('starbox').hidden=k!=='star';
      el('wcsbox').hidden=k!=='wcs';
      el('refs').hidden=el('tip').hidden=k==='wcs';
      root.querySelector('[data-tool="point"]').textContent=k==='wcs'?'Inspect':'Reference';
      mode('point');fit();draw();
    };
    function starList(){
      try{
        const proj=projector();
        stars.forEach((s,i)=>{
          const [az,alt]=proj(s.ra,s.dec);
          el('star').options[i].textContent=s.name+' · '+az.toFixed(1)+'° az / '+alt.toFixed(1)+'° alt';
        });
      }catch(e){stars.forEach((s,i)=>el('star').options[i].textContent=s.name)}
    }
    function openPhoto(blob){
      if(!blob)return;
      const serial=++loading;
      const image=new Image(),url=URL.createObjectURL(blob);
      text('load','Opening image…');
      image.onerror=()=>{
        URL.revokeObjectURL(url);
        if(serial===loading) text('load','Cannot decode this image. Try JPEG or PNG.');
      };
      image.onload=()=>{
        URL.revokeObjectURL(url);
        if(serial!==loading||!container.contains(root))return;
        try{
          const ratio=Math.min(1,1024/Math.max(image.naturalWidth,image.naturalHeight));
          w=Math.round(image.naturalWidth*ratio);h=Math.round(image.naturalHeight*ratio);
          if(Math.min(w,h)<50)throw Error('Choose a larger image.');
          back.width=board.width=w;back.height=board.height=h;
          ink.drawImage(image,0,0,w,h);
          pixels=ink.getImageData(0,0,w,h).data;
          const hist=new Uint32Array(256);
          luma=new Uint8Array(w*h);paint=new Int8Array(w*h);
          for(let i=0;i<luma.length;i++){
            const t=4*i;
            luma[i]=(54*pixels[t]+183*pixels[t+1]+19*pixels[t+2])>>8;
            hist[luma[i]]++;
          }
          otsu=cutoff(hist);el('cut').value=otsu;
          history=[];refs=[];drawing=null;wcs=null;el('wcs').value='';el('time').value='';
          el('work').hidden=false;dirty=true;
          text('load','Image '+image.naturalWidth+' × '+image.naturalHeight+' · automatic brightness cut '+otsu);
          sourceChange();starList();
        }catch(e){el('work').hidden=true;text('load',e.message)}
      };
      image.src=url;
    }
    function position(event){
      // Account for object-fit letterboxing on tall images in a short viewport.
      const rect=board.getBoundingClientRect();
      const f=Math.min(rect.width/w,rect.height/h);
      return [(event.clientX-rect.left-rect.width/2)/f+w/2,(event.clientY-rect.top-rect.height/2)/f+h/2];
    }
    function anchor(x,y){
      try{
        const source=el('source').value;
        if(source==='wcs'){
          if(!solution)throw Error('Load a valid WCS solution.');
          const [a,b]=solution.map(x,y);
          text('touch','Here '+a.toFixed(2)+'° az · '+b.toFixed(2)+'° alt');
          return;
        }
        if(refs.length>=20)throw Error('Use up to 20 references.');
        if(source==='star'){
          const star=stars[el('star').selectedIndex];
          if(!star)throw Error('Select a reference star.');
          if(refs.some(p=>p.star===star))throw Error('Choose a different star.');
          const [,alt]=projector()(star.ra,star.dec);
          if(alt<0)throw Error('This star is below the horizon at the selected time.');
          refs.push({x,y,star});
        }else{
          if(['az','alt'].some(k=>!el(k).value||!el(k).validity.valid))throw Error('Enter both angles before tapping the photo.');
          refs.push({x,y,az:Number(el('az').value),alt:Number(el('alt').value)});
          el('az').value=el('alt').value='';
        }
        fit();draw();
      }catch(e){text('touch',e.message)}
    }
    function stroke(x,y){
      const size=Math.max(1,Math.min(w,h)*Number(el('size').value)/200);
      const [x0,y0]=drawing.last;
      const n=Math.max(1,Math.ceil(Math.hypot(x0-x,y0-y)/size*2));
      for(let j=1;j<=n;j++){
        const a=x0+(x-x0)*j/n,b=y0+(y-y0)*j/n;
        for(let cy=Math.max(0,Math.ceil(b-size));cy<=Math.min(h-1,b+size);cy++){
          const dx=Math.sqrt(Math.max(0,size*size-(cy-b)**2));
          const start=Math.max(0,Math.ceil(a-dx)),end=Math.min(w,Math.floor(a+dx)+1);
          if(start<end)paint.fill(tool==='sky'?1:-1,cy*w+start,cy*w+end);
        }
      }
      drawing.last=[x,y];draw();
    }
    board.onpointerdown=e=>{
      if(drawing)return;
      const [x,y]=position(e);
      if(x<0||y<0||x>w||y>h)return;
      if(tool==='point'){anchor(x,y);return}
      if(board.setPointerCapture)board.setPointerCapture(e.pointerId);
      drawing={id:e.pointerId,last:[x,y]};
      history.push(paint.slice());if(history.length>8)history.shift();
      el('unpaint').disabled=false;stroke(x,y);
    };
    board.onpointermove=e=>{if(drawing&&drawing.id===e.pointerId)stroke(...position(e))};
    board.onpointerup=board.onpointercancel=board.onlostpointercapture=e=>{
      if(drawing&&drawing.id===e.pointerId)drawing=null;
    };
    root.querySelectorAll('[data-tool]').forEach(btn=>btn.onclick=()=>mode(btn.dataset.tool));
    el('file').onchange=e=>{openPhoto(e.target.files[0]);e.target.value=''};
    el('photos').hidden=!plan.pythonista;
    el('photos').onclick=async()=>{
      el('photos').disabled=true;
      try{
        const response=await fetch('photo',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});
        if(!response.ok)throw Error((await response.json()).error);
        openPhoto(await response.blob());
      }catch(e){text('load',e.message)}
      finally{el('photos').disabled=false}
    };
    el('match').onclick=()=>{
      if(!stars.length){text('matchMsg','Waiting for the local star catalog.');return}
      try{
        const matches=identify(luma,w,h,Number(el('diagonal').value),stars,projector());
        refs=matches;mode('point');fit();draw();
        text('matchMsg',matches.length+' candidate stars. Verify the markers below and check the fitting error.');
      }catch(e){text('matchMsg',e.message)}
    };
    el('source').onchange=sourceChange;
    el('time').oninput=()=>{starList();fit()};
    el('flip').onchange=fit;
    el('wcs').onchange=async e=>{
      const file=e.target.files[0],serial=loading;
      wcs=null;fit();
      if(!file)return;
      try{
        const header=await file.slice(0,131072).text();
        if(serial!==loading||file!==el('wcs').files[0])return;
        wcs=header;fit();
      }catch(e){text('fit',e.message)}
    };
    el('undo').onclick=()=>{refs.pop();fit();draw()};
    el('clear').onclick=()=>{refs=[];fit();draw()};
    el('cut').oninput=draw;
    el('auto').onclick=()=>{paint.fill(0);history=[];el('cut').value=otsu;fit();draw()};
    el('blank').onclick=()=>{history=[];paint.fill(-1);mode('sky');fit();draw()};
    el('unpaint').onclick=()=>{if(history.length)paint=history.pop();el('unpaint').disabled=!history.length;draw()};
    function review(){
      el('review').hidden=!staged.length;
      el('confirm').checked=false;el('save').disabled=true;text('saveMsg','');
      if(!staged.length){mask=null;return}
      mask=combine(staged.map(s=>s.grid));
      const worst=Math.max(...staged.map(s=>s.max));
      el('margin').value=Math.max(Number(el('margin').value),Math.ceil(worst*10)/10);
      text('summary',staged.length+' view'+(staged.length===1?'':'s')+' · '+mask[0][0]+'° to '+mask[mask.length-1][0]+'° true azimuth · '+mask.length+' points');
      const g=el('graph').getContext('2d');
      g.fillStyle='#091729';g.fillRect(0,0,680,270);
      const span=wrap(mask[mask.length-1][0]-mask[0][0])||360;
      const X=i=>54+(i===mask.length-1?span:wrap(mask[i][0]-mask[0][0]))*594/span, Y=h=>225-2.25*h;
      g.font='23px sans-serif';g.lineWidth=1;g.textAlign='right';
      for(let h=0;h<=90;h+=30){
        g.fillStyle='#9fb4c9';g.fillText(h+'°',45,Y(h)+6);
        g.fillStyle='#274154';g.fillRect(54,Y(h),594,1);
      }
      g.textAlign='center';
      const n=Math.min(4,span);
      for(let i=0;i<=n;i++){
        const a=Math.round(i/n*span);
        g.fillStyle='#9fb4c9';g.fillText(wrap(mask[0][0]+a)+'°',54+a*594/span,256);
      }
      g.beginPath();
      mask.forEach((p,i)=>g.lineTo(X(i),Y(p[2])));
      for(let i=mask.length-1;i>=0;i--)g.lineTo(X(i),Y(mask[i][1]));
      g.closePath();g.strokeStyle='#63e1c5';g.lineWidth=2;g.fillStyle='#185251';g.fill();g.stroke();
    }
    el('stage').onclick=()=>{
      if(!solution)return;
      try{
        if(staged.length>=24)throw Error('A session supports up to 24 photographs.');
        const cut=Number(el('cut').value);
        const grid=raster(w,h,solution.map,i=>paint[i]===1||(!paint[i]&&luma[i]>=cut));
        combine([grid]);
        staged.push({grid,max:solution.max});
        review();
        el('work').hidden=true;pixels=luma=paint=null;history=[];
        board.width=back.width=1;
        text('load','Map updated. Load another view or review the mask below.');
        el('review').scrollIntoView({block:'center'});
      }catch(e){text('stageMsg',e.message)}
    };
    el('remove').onclick=()=>{staged.pop();review();dirty=!!staged.length||!el('work').hidden;text('load',staged.length?'Map updated.':'Choose an image to start again.')};
    el('more').onclick=()=>el('file').click();
    el('confirm').onchange=()=>el('save').disabled=!el('confirm').checked;
    el('save').onclick=async()=>{
      if(!mask||!el('confirm').checked)return;
      const margin=Number(el('margin').value);
      if(!el('margin').value||!el('margin').validity.valid||margin<Math.max(...staged.map(s=>s.max))){
        text('saveMsg','Choose an allowance at least as large as the worst registration residual, up to 15°.');return;
      }
      el('save').disabled=true;dirty=false;text('saveMsg','Saving…');
      try{
        await onSave({...plan.profile,mode:'mask',mask,margin});
        text('saveMsg','Profile saved.');
      }catch(e){dirty=true;text('saveMsg',e.message);el('save').disabled=false}
    };
    window.Sky.stars().then(list=>{
      stars=list.slice().sort((a,b)=>Number(a.name.startsWith('HIP '))-Number(b.name.startsWith('HIP '))||a.name.localeCompare(b.name));
      stars.forEach((s,i)=>el('star').add(new Option(s.name,String(i))));
      starList();
    }).catch(()=>text('load','Star catalog unavailable. Use measured directions or a solved image.'));
  }
  window.PhotoCalibration={show,dirty:()=>current()};
})();
