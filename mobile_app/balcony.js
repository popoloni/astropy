/* Local, dependency-free obstruction editor. All measurements refer to the imaging lens.
   Drafts are isolated from the last successful plan until the server accepts them. */
(() => {
  'use strict';
  const css = `
  .be {--a:var(--accent,#63e1c5);--g:var(--gold,#ffbf78);--bd:var(--line,#263c51);--tx:var(--ink,#f1f7ff);--sub:var(--dim,#9fb4c9);--fault:var(--red,#ff8b89);color:var(--tx);min-width:0}
  .be * {box-sizing:border-box}
  .be .be-flex {display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
  .be .be-title {font-size:11px;letter-spacing:1.55px;color:var(--a);font-weight:700;text-transform:uppercase}
  .be h2,.be h3 {margin:0;line-height:1.28}
  .be h2 {font-size:19px;margin:3px 0}
  .be h3 {font-size:16px}
  .be p {font-size:13px;color:var(--sub);margin:7px 0 0;line-height:1.45}
  .be .be-meta {font-size:13px;color:var(--sub);overflow-wrap:anywhere}
  .be button,.be input,.be textarea {font-family:inherit;min-width:0;min-height:42px}
  .be button {font-size:13px;padding:7px 11px;line-height:1.25}
  .be button:disabled {opacity:.5}
  .be .be-mini {min-height:36px;font-size:13px;padding:6px 9px}
  .be .be-apply {background:var(--a);color:#08261f;border:none;min-height:45px;padding:10px 16px;font-size:14px}
  .be .be-mode {display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:4px;padding:4px;border:1px solid var(--bd);background:#071521;border-radius:12px;margin:14px 0}
  .be .be-mode button {border-radius:8px;border:1px solid transparent;color:var(--sub);background:none;padding:6px 3px}
  .be .be-mode button[aria-pressed=true] {background:#143c3e;color:var(--a);border-color:#2b6964}
  .be .be-cols,.be .be-pair,.be .be-phys {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
  .be .be-box {padding:12px;background:#0a1828;border:1px solid var(--bd);border-radius:14px;min-width:0}
  .be .be-box>.be-flex {min-height:36px}
  .be .be-box svg {display:block;width:100%;height:auto;max-height:225px;touch-action:none;user-select:none;-webkit-user-select:none;overflow:visible;margin:6px 0}
  .be svg text {font-family:inherit;fill:var(--sub);font-variant-numeric:tabular-nums;pointer-events:none}
  .be svg [data-handle] {cursor:grab}
  .be svg [data-handle]:active {cursor:grabbing}
  .be .be-pair {gap:8px}
  .be .be-phys {margin-top:12px}
  .be label {display:block;font-size:13px;line-height:1.35;color:var(--sub);min-width:0}
  .be input[type=number],.be textarea {width:100%;margin-top:4px;color:var(--tx);font-size:16px;padding:8px;background:#0b1c2f;border:1px solid var(--bd);border-radius:9px}
  .be input[aria-invalid=true] {border-color:var(--fault)}
  .be textarea {resize:vertical;min-height:145px;font:13px/1.5 ui-monospace,Menlo,monospace;-webkit-user-select:text;user-select:text}
  .be label.be-check {display:flex;align-items:center;gap:7px;min-height:42px}
  .be .be-check input {width:20px;min-height:20px;height:20px;margin:0;accent-color:var(--a)}
  .be .be-num {font-size:13px;line-height:1.25;color:var(--a);font-weight:600}
  .be .be-alert {color:var(--g)}
  .be .be-error {color:var(--fault);overflow-wrap:anywhere;font-weight:600}
  .be .be-error:empty {display:none}
  .be .be-space {margin-top:13px}
  .be .be-gridline {border-top:1px solid var(--bd);padding-top:13px;margin-top:13px}
  .be .be-sky {position:relative;background:#081726;border-radius:10px;overflow:hidden;margin-top:10px}
  .be .be-sky svg {width:100%;height:auto;display:block;touch-action:pan-y;user-select:none;-webkit-user-select:none}
  .be .be-sky svg.be-active {touch-action:none;cursor:crosshair}
  .be .be-buttons {display:flex;gap:7px;flex-wrap:wrap;align-items:center;margin-top:10px}
  .be details {padding:0;border-top:1px solid var(--bd);margin-top:12px}
  .be summary {font-weight:600;color:var(--tx);font-size:14px;cursor:pointer;min-height:42px;padding:12px 0}
  .be .be-values {max-height:300px;overflow:auto;-webkit-overflow-scrolling:touch}
  .be .be-r {display:grid;grid-template-columns:repeat(3,minmax(0,1fr)) 38px;gap:6px;align-items:end}
  .be .be-r.be-r2 {grid-template-columns:repeat(2,minmax(0,1fr)) 38px}
  .be .be-r.be-selected input {border-color:#5f988e}
  .be .be-r span {font-size:12px;color:var(--sub)}
  .be .be-r input[type=number] {padding:6px}
  .be .be-r button {padding:5px;font-size:19px}
  .be .be-saving {pointer-events:none;opacity:.65}
  .be .be-bar {display:flex;align-items:center;justify-content:space-between;gap:9px;flex-wrap:wrap;padding-top:12px;border-top:1px solid var(--bd);margin-top:12px}
  .be .be-bar span {flex:1;min-width:70px;font-size:13px}
  .be [hidden] {display:none!important}
  @media(max-width:620px){.be .be-cols {grid-template-columns:minmax(0,1fr)}.be .be-box {padding:10px}.be .be-cols .be-box svg {max-height:190px}.be .be-apply {padding:10px 12px}}
  @media(min-width:710px){.be .be-phys {grid-template-columns:repeat(4,minmax(0,1fr))}}
  `;
  const clone = obj => JSON.parse(JSON.stringify(obj));
  const esc = s => String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
  const wrap = a => (a%360 + 360)%360, clamp = (x,l,h)=>Math.max(l, Math.min(h,x));
  const round = x=>Math.round(x*100)/100, rad = Math.PI/180;
  const span = (a,b) => a===0 && b===360 ? 360 : wrap(b-a);
  function unwrap(rows) {
    let a=rows[0][0];
    return rows.map(([v,...rest],i)=>{
      if(i) a+=span(rows[i-1][0],v)||360;
      return [a,...rest];
    });
  }
  const pos=(x,y,r,d)=>[x+r*Math.sin(d*rad), y-r*Math.cos(d*rad)];
  const line=(a,b,color,width=1)=>`<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" stroke="${color}" stroke-width="${width}"/>`;
  const text=(x,y,t,size=13,color='var(--sub)',anchor='middle')=>`<text x="${x}" y="${y}" text-anchor="${anchor}" font-size="${size}" style="fill:${color}">${esc(t)}</text>`;
  const path=(p,c,w=1.5,bg='none')=>`<path d="M${p.map(p=>p.join(',')).join('L')}" fill="${bg}" stroke="${c}" stroke-width="${w}" stroke-linejoin="round"/>`;
  const handle=([x,y],id,col='var(--a)',size=7)=>`<g data-handle="${id}"><circle cx="${x}" cy="${y}" r="${size}" fill="${col}" stroke="#0a1828" stroke-width="2"/><circle cx="${x}" cy="${y}" r="${size+9}" fill="transparent"/></g>`;
  const range=(n,fn)=>Array.from({length:n},(_,i)=>fn(i));
  const numeric=(key,value,min,max,label)=>`<input data-val="${key}" aria-label="${esc(label)}" type="number" step="any" min="${min}" max="${max}" required value="${Number.isFinite(value)?value:''}" >`;
  const unit=(name,caption,value,min=0,max=360)=>`<label>${esc(caption)}${numeric(name,value,min,max,caption)}</label>`;
  const dimensions=['left','right','bottom','top'];
  const positive=['depth','left','right','top'];
  const known=['mode','mask','blocks','limits','margin','roll','movement','heading','bottom',...positive,...dimensions.map(d=>d+'Depth')];
  let api;
  function show(container,plan,onSave) {
    const limits = [...plan.limits];
    const base=src=>Object.assign({limits:limits.slice(),mode:'rect',blocks:[],mask:[],margin:.5,roll:0,movement:0},
      Object.fromEntries(known.filter(k=>src && src[k]!=null).map(k=>[k,clone(src[k])])));
    let saved=base(plan.profile), p=clone(saved), edited=false,saving=false, polygon=null, moving=null, graph=null, highlight=-1;
    const mount=plan.mount==='eq'?'EQ':'Alt/Az';
    const host=document.createElement('div');
    host.className='be card';container.replaceChildren(host);
    const $=q=>host.querySelector(q), all=q=>[...host.querySelectorAll(q)];
    const set=(q,v)=>{if($(q))$(q).textContent=v};
    const setInput=(q,v)=>{const input=$('[data-val="'+q+'"]');if(input)input.value=v};
    function changed(){
      edited=true;
      set('[data-badge]','Unsaved changes');
      $('[data-badge]').className='be-alert';
      set('[data-error]','');
    }
    function dimensionsOnly(){
      return dimensions.some(d=>Number.isFinite(p[d+'Depth']));
    }
    function edge(key){return p[key+'Depth']??p.depth}
    function cleanProfile(){
      const out=clone(p);
      if(out.mode!=='physical' && ![...positive,'heading','bottom'].every(k=>Number.isFinite(p[k]))){
        [...positive,'heading','bottom',...dimensions.map(k=>k+'Depth')].forEach(k=>delete out[k]);
      }
      if(out.mode!=='mask' && (!out.mask.length || !validMask(out.mask))) delete out.mask;
      return out;
    }
    function validMask(rows){
      if(!Array.isArray(rows)||rows.length<2||rows.length>1000||rows.some(r=>!Array.isArray(r)||r.length!==3||!r.every(Number.isFinite)||r[0]<0||r[0]>360||r[1]<0||r[2]>90||r[2]<r[1]))return false;
      const t=unwrap(rows),last=t[t.length-1],s=last[0]-t[0][0];
      return !t.some((r,i)=>i && r[0]<=t[i-1][0]) && s<360.000001 && (s<359.999999 || (last[1]===t[0][1]&&last[2]===t[0][2]));
    }
    function validPolygon(pts) {
      if(!Array.isArray(pts)||pts.length<3||pts.length>512||pts.some(r=>!Array.isArray(r)||r.length!==2||!r.every(Number.isFinite)||r[0]<0||r[0]>360||r[1]<0||r[1]>90))return false;
      let acc=0,x=0,area=0;
      for(let i=0;i<pts.length;i++){
        const [a,b]=pts[i],[u,v]=pts[(i+1)%pts.length],d=wrap(u-a+180)-180;
        if(Math.abs(d)===180 || (!d && b===v))return false;
        acc+=d;area+=x*v-(x+d)*b;x+=d;
      }
      return Math.abs(acc)<1e-6&&Math.abs(area)>1e-8;
    }
    function issue(){
      if(!(Array.isArray(p.limits)&&p.limits.length===4&&p.limits.every(Number.isFinite)))return 'Enter all four limits.';
      const [a,b,c,d]=p.limits;
      if(a<0||b>90||a>=b||c<0||d<0||c>360||d>360||!span(c,d))return 'Check the angle limits. Use 0° to 360° for a full turn.';
      if(!Number.isFinite(p.margin)||p.margin<0||p.margin>20||!Number.isFinite(p.roll)||Math.abs(p.roll)>360)return 'Use a buffer of 0–20° and a rotation of −360° to 360°.';
      if(p.mode==='mask'&&!validMask(p.mask))return 'Enter at least two clockwise bearings up to one full turn. Keep the lower edge below the upper one. A full loop needs matching ends.';
      if(p.mode==='physical'){
        if(![...positive,'heading','bottom','movement'].every(k=>Number.isFinite(p[k])))return 'Fill in each measurement to preview the opening.';
        if(p.heading<0||p.heading>360||positive.some(k=>p[k]<.01||p[k]>100000)||Math.abs(p.bottom)>100000||p.movement<0||p.movement>10000)return 'Check the heading, distances and lens movement.';
        const offset=p.movement+Number(plan.aperture||0)/20;
        if(dimensions.some(k=>!Number.isFinite(edge(k))||edge(k)<=offset||edge(k)>100000))return 'Each setback must exceed lens radius plus movement ('+round(offset)+' cm).';
        if(p.top/edge('top')<=p.bottom/edge('bottom'))return 'The bottom edge hides the entire opening. Check its sign and setback.';
      }
      if(!p.blocks.every(validPolygon))return 'Check exclusion shapes. Use three or more distinct corners and join nearby bearings.';
      return '';
    }
    function checked(){
      const error=issue();
      if(error||polygon)throw Error(error||'Finish or cancel the new obstruction first.');
      return cleanProfile();
    }
    function domain(){
      const [, ,a,b]=p.limits;
      if(p.mode==='rect')return [a,span(a,b)];
      if(p.mode==='physical'){
        const left=Math.atan2(p.left,edge('left'))/rad,right=Math.atan2(p.right,edge('right'))/rad;
        return [wrap(p.heading-left),left+right];
      }
      const m=unwrap(p.mask);return [m[0][0],m[m.length-1][0]-m[0][0]];
    }
    function bounds(a){
      if(p.mode==='rect')return p.limits.slice(0,2);
      if(p.mode==='physical'){
        const c=Math.cos((a-p.heading)*rad);
        return [Math.max(0,Math.atan2(p.bottom*c,edge('bottom'))/rad),Math.atan2(p.top*c,edge('top'))/rad];
      }
      const m=unwrap(p.mask);
      for(let i=1;i<m.length;i++){
        const [x,b,t]=m[i-1],[u,v,w]=m[i];
        if(a<=u+.000001){const q=(a-x)/(u-x);return [b+q*(v-b),t+q*(w-t)]}
      }
      return m[m.length-1].slice(1);
    }
    function sample(){
      const [start,width]=domain(),count=Math.max(4,Math.ceil(width/(p.mode==='physical'?5:30)));
      return range(count+1,i=>{const a=start+width*i/count;
        return [Math.round(wrap(a)*1e6)/1e6,...bounds(a).map(round)]});
    }
    function angular(){
      return `<div class="be-cols">
       <div class="be-box"><div class="be-flex"><h3>Altitude</h3><span data-alt class="be-num"></span></div>
        <svg data-tilt viewBox="0 0 282 190" role="img" aria-label="Drag the lower and upper altitude handles"></svg>
        <div class="be-pair">${unit('limits.0','Lower edge °',p.limits[0],0,90)}${unit('limits.1','Upper edge °',p.limits[1],0,90)}</div>
       </div>
       <div class="be-box"><div class="be-flex"><h3>Azimuth</h3><button data-a="turn" class="be-mini">Full 360°</button></div>
        <svg data-az viewBox="0 0 282 190" role="img" aria-label="Drag the clockwise start and end bearings"></svg>
        <div class="be-pair">${unit('limits.2','From °',p.limits[2])}${unit('limits.3','Clockwise to °',p.limits[3])}</div>
       </div></div>
       <p>Drag the handles or enter angles. Gold marks the start and mint marks the end. Use true north at 0° and east at 90°.</p>`;
    }
    function measuringGuide(){
      const axis=(a,b,c='var(--a)')=>line(a,b,c,2);
      const lens=(x,y)=>`<circle cx="${x}" cy="${y}" r="5" fill="var(--a)"/>`+text(x,y+21,'Lens');
      // These teach the reference axes before the first measurements are available.
      return `<details><summary>Where to place the tape</summary>
        <div class="be-cols">
          <div class="be-box"><h3>Looking down</h3>
          <svg viewBox="0 0 270 162" role="img" aria-label="Look straight out towards the front edge. Measure to the left and right from that point.">
            ${path([[20,36],[120,134],[250,36]],'var(--bd)',1.3,'#18525677')}
            ${line([20,34],[20,116],'#557087',7)+line([250,34],[250,116],'#557087',7)}
            ${axis([20,36],[120,36],'var(--g)')+axis([120,36],[250,36])+axis([120,36],[120,134])}
            ${path([[120,48],[132,48],[132,36]],'var(--sub)',1)}
            ${text(70,23,'Left',14,'var(--g)')+text(186,23,'Right',14,'var(--a)')+text(110,78,'Setback',13,'var(--tx)','end')+lens(120,134)}
          </svg></div>
          <div class="be-box"><h3>Looking from the side</h3>
          <svg viewBox="0 0 270 162" role="img" aria-label="Measure the ceiling height above the lens. A rail below the lens has a negative height.">
            ${path([[166,20],[36,102],[166,137]],'var(--bd)',1.3,'#18525677')}
            ${line([20,17],[169,17],'#557087',7)+line([166,137],[166,157],'#557087',7)}
            ${axis([36,102],[166,102])+axis([166,20],[166,102],'var(--g)')+axis([166,102],[166,137])}
            ${text(97,95,'Setback',13,'var(--tx)')+text(179,62,'Ceiling +',14,'var(--g)','start')+text(179,125,'Rail −',14,'var(--a)','start')+lens(36,102)}
          </svg></div>
        </div><p>These sketches show the reference directions. The sky preview uses your actual measurements. If the front edges are staggered, measure a separate perpendicular setback for each.</p>
      </details>`;
    }
    function physical(){
      return `<p>Measure from the centre of the imaging lens in centimetres. Look straight out, perpendicular to the front edge. Use that direction for the true bearing.</p>
       ${measuringGuide()}
       <div class="be-phys">
        ${unit('heading','True bearing °',p.heading)}
        ${unit('depth','Setback (cm)',p.depth,.01,100000)}
        ${unit('left','Left reach (cm)',p.left,.01,100000)}
        ${unit('right','Right reach (cm)',p.right,.01,100000)}
        ${unit('top','Ceiling above (cm)',p.top,.01,100000)}
        ${unit('bottom','Rail vs lens (cm)',p.bottom,-100000,100000)}
        ${unit('movement','Lens travel ± (cm)',p.movement,0,10000)}
       </div>
       <p>Setback is the perpendicular distance to the front edge. Measure left and right from the point straight ahead. A rail 12 cm below the lens is −12. Allow for movement while tracking and changes in tripod position.</p>
       <label class="be-check"><input type="checkbox" data-depth ${dimensionsOnly()?'checked':''}>Different setbacks for each edge</label>
       <div class="be-phys" data-depths ${dimensionsOnly()?'':'hidden'}>
       ${dimensions.map((k,i)=>unit(k+'Depth',['Left','Right','Rail','Ceiling'][i]+' depth (cm)',edge(k),.01,100000)).join('')}</div>
       <div class="be-num be-space" data-physical></div>`;
    }
    function measured(){
      return `<div class="be-flex"><h3>Trace the opening</h3><button data-a="add" class="be-mini">+ Bearing</button></div>
      <p>Follow the edge clockwise. Drag a coloured handle in the preview or edit the table. Add a bearing at the widest gap for finer control.</p>
      <div class="be-r be-space"><span>Azimuth °</span><span>Lower °</span><span>Upper °</span></div>
      <div class="be-values">${p.mask.map((v,i)=>`<div class="be-r">${v.map((a,j)=>numeric('mask.'+i+'.'+j,a,0,j?90:360,['Azimuth','Lower','Upper'][j]+' '+(i+1))).join('')}<button data-a="del" data-i="${i}" aria-label="Remove bearing ${i+1}" ${p.mask.length<=2?'disabled':''}>×</button></div>`).join('')}</div>`;
    }
    function render(){
      highlight=-1;
      const content=p.mode==='rect'?angular():p.mode==='physical'?physical():measured();
      host.innerHTML=`<style>${css}</style><div class="be-form">
      <div class="be-flex"><div><div class="be-title">Sky opening</div><h2>${esc(plan.site)}</h2></div>
      <button data-a="reset" class="be-mini">Site defaults</button></div>
      <div class="be-meta">${esc(plan.scope)} · ${mount} · ${plan.scopeFov.map(n=>round(n)+'°').join(' × ')}</div>
      <div class="be-mode" role="group" aria-label="Opening geometry">${[['rect','Angles'],['physical','Dimensions'],['mask','Measured']].map(([key,title])=>`<button data-mode="${key}" aria-pressed="${p.mode===key}">${title}</button>`).join('')}</div>
      ${content}
      <div class="be-space be-flex"><h3>Opening in the sky</h3><span class="be-num" data-span></span></div>
      <div class="be-sky"><svg data-chart role="img" aria-label="Altitude by azimuth with excluded areas"></svg></div>
      <p data-warning class="be-alert"></p>
      <p data-point class="be-num" hidden></p>
      <p data-buffer class="be-alert" hidden></p>
      <p>Mint shows unobstructed sight lines. Coral marks obstructions. The planner also checks the camera frame and the clearance buffer.</p>
      <div data-actions></div>
      <div class="be-pair be-gridline">
       ${unit('margin','Inward buffer °',p.margin,0,20)}
       ${unit('roll','Camera rotation °',p.roll,-360,360)}
      </div>
      <p>Allow for pointing uncertainty. Positive rotation tilts the frame’s right edge upwards. ${mount==='EQ'?'The EQ model also applies the parallactic angle.':'Use the camera angle relative to the horizon.'}</p>
      <details><summary>Import or copy this profile</summary>
       <p>Copy the text to keep a backup. Paste a profile or copied Balcony Field worksheet to load it as a draft for this setup. Check all measurements before applying.</p>
       <textarea data-json spellcheck="false" aria-label="Profile JSON"></textarea>
       <div class="be-buttons"><button data-a="copy">Copy profile</button><button data-a="load">Load draft</button></div>
       <p data-import></p>
      </details>
      <p class="be-error" role="alert" data-error></p>
      <div class="be-bar"><span data-badge class="${edited?'be-alert':'be-meta'}">${edited?'Unsaved changes':'Current setup'}</span>
      <button data-a="cancel">Revert</button><button data-a="save" class="be-apply">Apply &amp; replan</button></div></div>`;
      all('button').forEach(b=>b.type='button');moving=null;
      actions();
      draw();
    }
    function actions(){
      const r=$('[data-actions]');
      if(polygon){
        r.innerHTML=`<p class="be-alert">Tap each corner in the preview. Add at least three, then close the shape. Drag a corner to move it.</p>
         <div class="be-buttons"><button data-a="finish">Close shape</button><button data-a="undo">Undo point</button><button data-a="abort">Cancel</button></div>`;
      }else{
        r.innerHTML=`<div class="be-buttons"><button data-a="draw">+ Draw obstruction</button>
        ${p.mode!=='mask'?'<button data-a="trace">Trace as points</button>':''}</div>
        ${p.blocks.map((block,i)=>`<details><summary>Obstruction ${i+1} · ${block.length} corners</summary>
          <div class="be-r be-r2"><span>Azimuth °</span><span>Altitude °</span></div>
          <div class="be-values">${block.map((v,j)=>`<div class="be-r be-r2">${v.map((q,k)=>numeric(['blocks',i,j,k].join('.'),q,0,k?90:360,['Azimuth','Altitude'][k]+' vertex '+(j+1))).join('')}<button data-a="vertex" data-i="${i}" data-j="${j}" aria-label="Remove corner ${j+1}" ${block.length<=3?'disabled':''}>×</button></div>`).join('')}</div>
          <div class="be-buttons"><button data-a="remove" data-i="${i}">Remove obstruction ${i+1}</button></div>
        </details>`).join('')}`;
      }
      r.querySelectorAll('button').forEach(b=>b.type='button');
      all('[data-mode]').forEach(b=>b.disabled=!!polygon);
    }
    function dials(){
      const [a,b,c,d]=p.limits,s=span(c,d);
      set('[data-alt]',round(b-a)+'° opening');
      const tilt=(v,r=136)=>pos(62,156,r,90-v);
      const arc=(f,v,w,n=90)=>range(n+1,i=>f(v+(w-v)*i/n));
      const origin=[62,156];
      $('[data-tilt]').innerHTML=
        [0,30,60,90].map(t=>line(origin,tilt(t),'var(--bd)')+text(...tilt(t,156).map((v,i)=>v+(i?4:0)),t+'°',12)).join('')+
        [45,90,136].map(r=>path(arc(v=>tilt(v,r),0,90),'var(--bd)',1)).join('')+
        path([origin,...arc(v=>tilt(v),a,b),origin],'var(--a)',1.7,'#18525699')+
        range(19,i=>line(tilt(i*5,136),tilt(i*5,i%3===0?144:140),'var(--sub)')).join('')+
        line(origin,tilt(a),'var(--g)',2)+line(origin,tilt(b),'var(--a)',2)+
        text(211,182,'Horizon',12)+text(28,85,'Up',12)+
        handle(tilt(a),'lower','var(--g)',9)+handle(tilt(b,Math.abs(a-b)<10?110:136),'upper','var(--a)',9);
      const compass=(v,r=69)=>pos(141,95,r,v);
      $('[data-az]').innerHTML=
        [34,69].map(r=>`<circle cx="141" cy="95" r="${r}" fill="none" stroke="var(--bd)"/>`).join('')+
        path([[141,95],...arc(v=>compass(v),c,c+s,180),[141,95]],s===360?'none':'var(--a)',1.4,'#18525699')+
        range(72,i=>line(compass(i*5,71),compass(i*5,i%3===0?78:74),'var(--sub)')).join('')+
        ['N','E','S','W'].map((l,i)=>text(...compass(i*90,87).map((u,v)=>u+(v?4:0)),l,12,i===0?'var(--g)':'var(--tx)')).join('')+
        '<circle cx="141" cy="95" r="29" fill="#0b1c2f" stroke="var(--bd)"/>'+
        text(141,99,round(s)+'°',13,'var(--tx)')+line(compass(c,30),compass(c),'var(--g)',2)+line(compass(d,30),compass(d),'var(--a)',2)+
        handle(compass(c),'from','var(--g)',9)+handle(compass(d,s<17||s>343?44:69),'to','var(--a)',9);
    }
    function chart(){
      const svg=$('[data-chart]'), W=clamp(svg.clientWidth||350,260,1000),H=clamp(W*.45,192,300);
      const [start,width]=domain(),mid=start+width/2;
      const view=Math.min(360,Math.max(10,width*1.12)),from=mid-view/2;
      const x=a=>35+(W-48)*(a-from)/view,y=h=>H-27-h*(H-38)/90;
      const near=a=>mid+wrap(a-mid+180)-180;
      graph={x,y,from,view,mid,W,H};
      svg.setAttribute('viewBox','0 0 '+W+' '+H);
      const vals=p.mode==='mask'?unwrap(p.mask):range(p.mode==='rect'?2:101,i=>{
        const a=start+width*i/(p.mode==='rect'?1:100);return [a,...bounds(a)];
      });
      const bottom=vals.map(([a,b])=>[x(a),y(b)]),top=vals.map(([a,,t])=>[x(a),y(t)]);
      let content=path([...bottom,...top.slice().reverse(),bottom[0]],'#2a7f7c',1,'#145955b0');
      content+=path(bottom,'var(--g)',1.7)+path(top,'var(--a)',1.7);
      for(let h=0;h<=90;h+=15){
        content+=line([x(from),y(h)],[x(from+view),y(h)],'#98c2dc28')+text(27,y(h)+4,h+'°',11,'var(--sub)','end');
      }
      const cols=clamp(Math.floor((W-60)/58),3,10);
      content+=range(cols+1,i=>{
        const a=from+view*i/cols;
        return line([x(a),y(0)],[x(a),y(90)],'#98c2dc28')+text(x(a),H-8,round(Math.round(wrap(a)*10)/10)+'°',11,'var(--sub)',i===cols?'end':i===0?'start':'middle');
      }).join('');
      if(!polygon&&p.mode==='mask'){
        const dense = vals.length > (W-48)/9;
        let last=-Infinity;
        content+=vals.map(([a,b,t],i)=>{
          const u=x(a),selected=i===highlight;
          if(dense&&!selected&&u-last<10&&i<vals.length-1)return '';
          last=u;
          const size=selected?7:dense?3.5:5;
          return (selected?line([u,y(b)],[u,y(t)],'white',1.25):'')+
            handle([u,y(b)],'mask.'+i+'.1','var(--g)',size)+handle([u,y(t)],'mask.'+i+'.2','var(--a)',size);
        }).join('');
      }
      svg.classList.toggle('be-active',!!polygon||p.mode==='mask'||!!p.blocks.length);
      const shapes=polygon?[...p.blocks,polygon]:p.blocks;
      shapes.forEach((shape,i)=>{
        if(!shape.length)return;
        let v=near(shape[0][0]);
        const angular=shape.map(([a,h])=>[v+=wrap(a-v+180)-180,h]);
        const draft=i===p.blocks.length;
        for(const shift of [-360,0,360]){
          const screen=angular.map(([a,h])=>[x(a+shift),y(h)]);
          if(screen.every(([u])=>u<x(from))||screen.every(([u])=>u>x(from+view)))continue;
          if(screen.length>=2)content+=`<svg x="35" y="11" width="${W-48}" height="${H-38}" overflow="hidden"><g transform="translate(-35 -11)">`+
            path(draft?screen:[...screen,screen[0]],'var(--fault)',1.8,'#ac444b70')+'</g></svg>';
          if(!draft){
            const sx=screen.reduce((acc,[u])=>acc+u,0)/screen.length,sy=screen.reduce((acc,[,v])=>acc+v,0)/screen.length;
            if(sx>=x(from)&&sx<=x(from+view))content+=text(sx,sy+4,i+1,13,'#fff');
          }
          if(!polygon||draft)screen.forEach((point,j)=>{
            if(point[0]>=x(from)&&point[0]<=x(from+view))content+=handle(point,draft?'draft.'+j:'blocks.'+i+'.'+j,'var(--fault)',5);
          });
        }
      });
      svg.innerHTML=content;
      set('[data-span]',Math.abs(width-360)<1e-6?'All bearings · 360°':round(wrap(start))+'° → '+round(wrap(start+width))+'° · '+round(width)+'° wide');
      const marker=p.mode==='mask'&&p.mask[highlight];
      $('[data-point]').hidden=!marker;
      if(marker)set('[data-point]','Bearing '+round(marker[0])+'° · altitude '+round(marker[1])+'° to '+round(marker[2])+'°');
      const transfer=p.mode==='mask'&&[...positive,'heading','bottom'].every(k=>Number.isFinite(p[k]));
      $('[data-buffer]').hidden=!transfer;
      if(transfer){
        const radius=(p.movement||0)+(plan.aperture||0)/20;
        const extra=Math.asin(radius/Math.min(...dimensions.map(edge)))/rad;
        set('[data-buffer]','A measured outline uses the angular buffer alone. Check that it covers lens size and travel'+(Number.isFinite(extra)?' (up to '+Math.ceil(extra*10)/10+'° for these dimensions)':'')+'.');
      }
      if(p.mode==='physical'){
        const [low,high]=bounds(p.heading);
        set('[data-physical]','Straight ahead · '+round(low)+'° to '+round(high)+'°');
      }
    }
    function draw(){
      if(p.mode==='rect'&&p.limits.every(Number.isFinite))dials();
      const error=issue();
      set('[data-warning]',error);
      $('.be-sky').hidden=!!error;
      $('[data-a=save]').disabled=!!error||!!polygon||saving;
      if($('[data-a=finish]'))$('[data-a=finish]').disabled=!validPolygon(polygon);
      if($('[data-a=undo]'))$('[data-a=undo]').disabled=!polygon.length;
      ['draw','trace','add'].forEach(k=>{const btn=$('[data-a='+k+']');if(btn)btn.disabled=!!error});
      if(!error)chart();else{
        $('[data-point]').hidden=$('[data-buffer]').hidden=true;
        set('[data-span]','');set('[data-physical]','');
        graph=null;
      }
      if(!$('[data-json]').matches(':focus'))$('[data-json]').value=JSON.stringify(cleanProfile(),null,2);
    }
    function convert(event,svg){
      const point=svg.createSVGPoint();
      point.x=event.clientX;point.y=event.clientY;
      return point.matrixTransform(svg.getScreenCTM().inverse());
    }
    function setPoint(arr,i,a,h){
      arr[i]=[round(wrap(a)),round(clamp(h,0,90))];
    }
    const pointAt=(pt,g)=>[g.from+clamp((pt.x-35)/(g.W-48),0,1)*g.view,clamp((g.H-27-pt.y)*90/(g.H-38),0,90)];
    function move(event){
      if(!moving||moving.id!==event.pointerId)return;
      const {svg,idLabel,model}=moving;
      const pt=convert(event,svg);
      if(['upper','lower'].includes(idLabel)){
        const val=Math.round(Math.atan2(Math.max(0,156-pt.y),Math.max(0,pt.x-62))/rad*10)/10;
        if(idLabel==='upper')p.limits[1]=Math.max(round(p.limits[0]+.1),val);
        else p.limits[0]=Math.min(round(p.limits[1]-.1),val);
        p.limits.forEach((v,i)=>setInput('limits.'+i,v));
      }else if(['from','to'].includes(idLabel)){
        let a=Math.round(wrap(Math.atan2(pt.x-141,95-pt.y)/rad)*10)/10;
        if(a===360&&idLabel==='from')a=0;
        if(a===0&&idLabel==='to')a=360;
        const i=idLabel==='from'?2:3;
        if(!span(i===2?a:p.limits[2],i===3?a:p.limits[3]))return;
        p.limits[i]=a;setInput('limits.'+i,a);
      }else{
        const [a,h]=pointAt(pt,model),[name,j,k]=idLabel.split('.');
        if(name==='draft')setPoint(polygon,+j,a,h);
        if(name==='blocks'){
          setPoint(p.blocks[j],+k,a,h);
          p.blocks[j][k].forEach((v,i)=>setInput(idLabel+'.'+i,v));
        }
        if(name==='mask'){
          const i=+j, other=3-(+k), val=round(+k===1?Math.min(h,p.mask[i][other]):Math.max(h,p.mask[i][other]));
          const m=unwrap(p.mask),n=m.length-1,loop=Math.abs(m[n][0]-m[0][0]-360)<.000001;
          const linked=loop&&(i===0||i===n);
          // Keep the edge handles anchored at the ends. Type a new end bearing in the table.
          if(i&&i<n&&m[i+1][0]-m[i-1][0]>.25){
            p.mask[i][0]=round(wrap(clamp(a,m[i-1][0]+.1,m[i+1][0]-.1)));
            setInput('mask.'+i+'.0',p.mask[i][0]);
          }
          p.mask[i][k]=val;setInput(idLabel,val);
          if(linked){p.mask[n-i][k]=val;setInput('mask.'+(n-i)+'.'+k,val)}
        }
      }
      changed();draw();
    }
    function selectPoint(i,scroll){
      if(highlight===i)return;
      const parent=$('.be-values'),row=parent.children[i];
      if(!row)return;
      const old=parent.querySelector('.be-selected');
      if(old)old.classList.remove('be-selected');
      highlight=i;row.classList.add('be-selected');
      if(scroll)parent.scrollTop+=row.getBoundingClientRect().top-parent.getBoundingClientRect().top-parent.clientHeight/2+row.clientHeight/2;
    }
    host.onfocusin=e=>{
      const key=e.target.dataset.val;
      if(key&&key.startsWith('mask.')){selectPoint(+key.split('.')[1],false);draw()}
    };
    host.onpointerdown=e=>{
      if(saving||moving||e.button!==0)return;
      const svg=e.target.closest('svg[data-chart],svg[data-tilt],svg[data-az]');
      if(!svg)return;
      const target=e.target.closest('[data-handle]');
      if(!target){
        if(polygon&&graph&&svg.hasAttribute('data-chart')){
          const pt=convert(e,svg);
          if(pt.x<35||pt.x>graph.W-13||pt.y<11||pt.y>graph.H-27)return;
          if(polygon.length>=512){set('[data-warning]','Close this shape before adding another.');return}
          setPoint(polygon,polygon.length,...pointAt(pt,graph));changed();draw();
        }
        return;
      }
      e.preventDefault();svg.setPointerCapture(e.pointerId);
      // Select the nearest centre when several finger-sized hit areas overlap.
      const pt=convert(e,svg);
      let nearest=Infinity,idLabel=target.dataset.handle;
      for(const node of svg.querySelectorAll('[data-handle]')){
        const dot=node.firstElementChild,dist=Math.hypot(+dot.getAttribute('cx')-pt.x,+dot.getAttribute('cy')-pt.y);
        if(dist<nearest){nearest=dist;idLabel=node.dataset.handle}
      }
      moving={svg,id:e.pointerId,idLabel,model:graph};
      if(idLabel.startsWith('mask.')){selectPoint(+idLabel.split('.')[1],true);draw()}
    };
    host.onpointermove=move;
    host.onpointerup=host.onpointercancel=host.onlostpointercapture=e=>{
      if(moving&&moving.id===e.pointerId)moving=null;
    };
    host.oninput=e=>{
      const key=e.target.dataset.val;
      if(!key)return;
      const parts=key.split('.'),last=parts.pop();
      const row=parts.reduce((obj,k)=>obj[k],p);
      row[last]=e.target.valueAsNumber;
      const invalid=!e.target.validity.valid;
      e.target.setAttribute('aria-invalid',String(invalid));
      if(key==='depth'&&!$('[data-depth]').checked)dimensions.forEach(k=>setInput(k+'Depth',row[last]));
      changed();draw();
    };
    host.onchange=e=>{
      if(!e.target.hasAttribute('data-depth'))return;
      $('[data-depths]').hidden=!e.target.checked;
      dimensions.forEach(k=>{
        if(e.target.checked)p[k+'Depth']=p.depth;else delete p[k+'Depth'];
        setInput(k+'Depth',p.depth);
      });
      changed();draw();
    };
    function original(value){
      // A transferable profile contains only geometric settings, never scripts or markup.
      if(value&&value.units==='cm unless marked'){
        if(value.example)throw Error('Use measured worksheet values. The unedited example is illustrative.');
        value={mode:'physical',heading:value['True heading (°)'],depth:value.Setback,
          left:value['Left distance'],right:value['Right distance'],top:value['Top above lens'],bottom:value['Bottom vs lens'],
          movement:value['Lens movement ±'],margin:value['Pointing error (°)'],roll:p.roll,blocks:p.blocks};
      }
      if(!value||typeof value!=='object'||!['rect','physical','mask'].includes(value.mode))throw Error('Paste a single geometry profile with a mode.');
      const next=base(value);
      if(!Array.isArray(next.blocks)||next.blocks.length>64||!next.blocks.every(validPolygon))throw Error('Invalid obstruction vertices.');
      if(!Array.isArray(next.mask)||next.mask.length>1000||(next.mask.length&&!validMask(next.mask)))throw Error('Invalid outline. Check the clockwise order and edge heights.');
      for(const k of known){
        if(!['mode','mask','blocks','limits'].includes(k)&&k in next&&!Number.isFinite(next[k]))throw Error('Expected a number for '+k+'.');
      }
      const last=p;p=next;
      const err=issue();
      if(err){p=last;throw Error(err)}
      return next;
    }
    function revert(){
      p=clone(saved);edited=false;polygon=null;render();
    }
    async function save(){
      const values=checked();
      saving=true;$('.be-form').classList.add('be-saving');$('.be-form').inert=true;
      set('[data-badge]','Recalculating…');set('[data-error]','');
      edited=false;
      try{
        await onSave(values);
        saved=base(values);
        if(host.isConnected){p=clone(saved);render();set('[data-badge]','Applied')}
      }catch(e){
        edited=true;set('[data-badge]','Unsaved changes');throw e;
      }finally{
        saving=false;$('.be-form').classList.remove('be-saving');$('.be-form').inert=false;
        if(host.isConnected)draw();
      }
    }
    async function click(e){
      const button=e.target.closest('button');
      if(!button||saving)return;
      const {mode,a}=button.dataset,i=Number(button.dataset.i);
      if(mode){
        if(mode===p.mode)return;
        if(p.mode==='rect'&&issue()){
          const [a,b,c,d]=p.limits;
          if(!p.limits.every(Number.isFinite)||a<0||b>90||a>=b||c<0||c>360||d<0||d>360||!span(c,d)){
            set('[data-warning]','Fix the angle limits or revert before changing modes.');
            return;
          }
        }
        if(mode==='mask'&&!p.mask.length){
          if(!issue())p.mask=sample();
          else{const last=p.mode;p.mode='rect';p.mask=sample();p.mode=last}
        }
        p.mode=mode;changed();render();return;
      }
      switch(a){
        case 'cancel':return revert();
        case 'reset':p=base(null);polygon=null;changed();render();return;
        case 'save':return save();
        case 'turn':
          p.limits[2]=0;p.limits[3]=360;setInput('limits.2',0);setInput('limits.3',360);changed();draw();return;
        case 'trace':
          p.mask=sample();p.mode='mask';changed();render();return;
        case 'add':{
          if(p.mask.length>=1000)throw Error('The measured outline supports up to 1,000 bearings.');
          const m=unwrap(p.mask);
          let at=1;
          for(let n=2;n<m.length;n++)if(m[n][0]-m[n-1][0]>m[at][0]-m[at-1][0])at=n;
          const q=m[at].map((x,k)=>(x+m[at-1][k])/2);
          p.mask.splice(at,0,[Math.round(wrap(q[0])*1e6)/1e6,round(q[1]),round(q[2])]);
          changed();render();
          const focus=$('[data-val="mask.'+at+'.0"]');
          focus.scrollIntoView({block:'nearest'});focus.focus();
          return;
        }
        case 'del':p.mask.splice(i,1);changed();render();return;
        case 'draw':
          if(p.blocks.length>=64)throw Error('The profile supports up to 64 obstructions.');
          polygon=[];actions();draw();return;
        case 'finish':
          p.blocks.push(polygon);polygon=null;changed();actions();draw();return;
        case 'abort':polygon=null;actions();draw();return;
        case 'undo':polygon.pop();draw();return;
        case 'remove':p.blocks.splice(i,1);changed();actions();draw();return;
        case 'vertex':p.blocks[i].splice(Number(button.dataset.j),1);changed();actions();draw();
          all('[data-actions] details')[i].open=true;return;
        case 'copy':{
          const box=$('[data-json]');
          let body;
          try{body=JSON.stringify(checked(),null,2)}catch(e){set('[data-import]',e.message);return}
          box.value=body;
          try{
            await navigator.clipboard.writeText(body);set('[data-import]','Profile copied.');
          }catch(e){
            box.focus();box.select();box.setSelectionRange(0,body.length);
            set('[data-import]','Text selected. Choose Copy to keep the profile.');
          }
          return;
        }
        case 'load':{
          const box=$('[data-json]');
          try{
            if(box.value.length>1500000)throw Error('This profile is too large.');
            p=original(JSON.parse(box.value));polygon=null;changed();render();
            set('[data-badge]','Imported draft');
          }catch(e){set('[data-import]',e instanceof SyntaxError?'The pasted text is not valid JSON.':e.message)}
          return;
        }
      }
    }
    host.onclick=e=>click(e).catch(err=>{
      set('[data-error]',err.message||'Unable to apply this profile.');
    });
    function resize(){
      if(host.isConnected&&host.clientWidth>0&&!moving)draw();
    }
    render();
    let observer;
    if(window.ResizeObserver){
      let previous=host.clientWidth;
      observer=new ResizeObserver(()=>{
        if(previous!==host.clientWidth){previous=host.clientWidth;resize()}
      });observer.observe(host);
    }
    if(api)api.stop();
    api={dirty:()=>edited||!!polygon,profile:checked,discard:revert,stop:()=>{if(observer)observer.disconnect()},refresh:resize};
  }
  window.BalconyEditor={show,dirty:()=>api?api.dirty():false,discard:()=>api&&api.discard(),
    profile:()=>api&&api.profile(),refresh:()=>api&&api.refresh(),stop:()=>api&&api.stop()};
})();
