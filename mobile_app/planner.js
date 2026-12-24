
'use strict';
const $ = id => document.getElementById(id);
const esc = value => String(value).replace(/[&<>"']/g, c =>
  ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'})[c]);
const group = t => t.members.length > 0;
const dot = color => `<i class="dot" style="--c:${color}"></i>`;
const note = message => `<p class="card">${esc(message)}</p>`;
const range = w => esc(w[2]) + ' – ' + esc(w[3]);
function duration(minutes) {
  const m = Math.round(minutes);
  return m < 60 ? m + 'm' : Math.floor(m / 60) + 'h ' + (m % 60) + 'm';
}
function choices(id, entries, value) {
  const select = $(id);
  select.replaceChildren(...entries.map(([key, label]) => new Option(label, key)));
  if (value != null && entries.some(([k]) => k === value)) select.value = value;
}
let plan,options,selected='',tab='sky',fieldTab='editor',planMode='run',chartMode='height',series=[];
let seq=0,debounce,pending=null,renderedKey=null,posting=false,timer,discardAction=null;
const pane=$('scrollPane'), ruler=$('ruler');
const tabs=document.querySelectorAll('#tabs button');
function syncNavigation(){
  const ready=!$('results').hidden;
  for(const button of tabs)button.disabled=!ready||!!draft;
  ruler.hidden=!ready||tab!=='targets'||!$('settings').hidden;
  if(!ruler.hidden)scale();
}
function revealPanel(){
  // Move only the content. The menu and clock are siblings of the scroll pane.
  pane.scrollTop+= $(tab).getBoundingClientRect().top-pane.getBoundingClientRect().top-8;
}
const buttons=(parent,key,val)=>$(parent).querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset[key]===val)));
const fieldSize=a=>a.map(v=>Number(v.toFixed(3))+'°').join(' × ');
const mountLabel=v=>v==='eq'?'EQ':'Alt/Az';
function secText(n){
  // Minute offsets in the night payload carry a few microseconds of rounding.
  const centis=Math.round(n*100),h=Math.floor(centis/360000),m=Math.floor(centis/6000)%60,s=(centis%6000)/100;
  return [h?h.toLocaleString('en')+'h':'',m?m+'m':'',s||(!h&&!m)?s+' s':''].filter(Boolean).join(' ');
}
function toast(message){
  $('toast').textContent=message;$('toast').hidden=false;
  clearTimeout(timer); timer=setTimeout(()=>$('toast').hidden=true,4200);
}
function guard(next){
  if(posting)return;
  if(tab==='balcony'&&((fieldTab==='editor'&&BalconyEditor.dirty())||(fieldTab==='photo'&&PhotoCalibration.dirty?.()))){
    discardAction=next;$('changes').hidden=false;$('changes').scrollIntoView({block:'center'});
  }else next();
}
$('leave').onclick=()=>{const go=discardAction;$('changes').hidden=true;discardAction=null;if(fieldTab==='editor')BalconyEditor.discard();else if(fieldTab==='photo')field();if(go)go()};
$('stay').onclick=()=>{$('changes').hidden=true;discardAction=null;$('fieldBody').scrollIntoView({block:'center'})};
function settings(open) {
  $('settings').hidden=!open;$('edit').setAttribute('aria-expanded',String(open));
  $('edit').textContent=open?'Close':'Setup';
  $('results').inert=open;
  syncNavigation();
}
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function request(path,body,job){
  const init={cache:'no-store'};
  if(body)Object.assign(init,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  const profile=path==='night-files' && body?.action?.startsWith('orion-');
  if(profile)init.headers['X-AstroScope-Profile']='Singularity';
  if(job)init.headers={'X-Night-Request':job.id};
  let failures=0;
  const deadline=performance.now()+180000;
  while(!job||job.token===seq){
    if(job&&performance.now()>deadline)
      throw Error('The local planner has not finished after three minutes. Stop and rerun main.py, then check the selected setup.');
    let res,data;
    // Keep individual WebView requests short, even on a slow phone. Polls
    // and transport retries use the same job. Never replay a logbook write.
    const controller=new AbortController();
    const timeout=setTimeout(()=>controller.abort(),path==='night-files'?55000:body?30000:15000);
    try{
      res=await fetch(path,{...init,redirect:'error',signal:controller.signal});
      data=await res.json();
    }catch(error){
      if(path==='geolocation')throw Error('Cannot reach the local planner. Enter coordinates manually.');
      if(path==='observatories'&&body?.action==='export')throw Error('Export failed. Reopen Observatories and try again.');
      if(profile)throw Error('Risposta locale non ricevuta. Verifica la libreria prima di riprovare.');
      if(body)throw Error('Save could not be confirmed. Check the saved values before repeating it.');
      if(++failures>=3)throw Error('Cannot reach the local planner. Tap Try again. If it stays offline, stop and rerun main.py.');
      if(job&&job.token===seq)$('status').textContent='Reconnecting to the local planner…';
      await delay(350*failures);
      continue;
    }finally{clearTimeout(timeout)}
    if(!res.ok)throw Error(data.error||'Unable to load this night.');
    if(res.status!==202||!job)return data;
    if(job.token!==seq)return;
    $('status').textContent='Calculating the night for '+job.name+'…';
    await delay(240);
  }
}
function redLight(on){
  document.documentElement.toggleAttribute('data-red',on);
  document.querySelector('meta[name=theme-color]').content=on?'#000000':'#081322';
  $('redLight').setAttribute('aria-pressed',String(on));
  $('redLight').textContent=on?'Colour':'Night';
}
redLight(document.documentElement.hasAttribute('data-red'));
$('redLight').onclick=async()=>{
  const red=!document.documentElement.hasAttribute('data-red');
  redLight(red);$('redLight').disabled=true;
  try{await request('display',{red})}
  catch{toast('Mode applied here. Could not save the choice for next launch.')}
  finally{$('redLight').disabled=false}
};
// The local server's origin changes after a restart. Store the last usable
// view alongside the red-light preference, independently of the logbook.
let resume, skyLayers={}, ledgerTarget='', queryTimer;
let queuedView=null, savingView=false, lastView='';
function remember(){
  if(!plan || $('results').hidden || !renderedKey)return;
  // Only use the setup actually returned by the planner. A draft can be
  // open or the user may be trying a new rig that fails to calculate.
  const setup=new URLSearchParams(renderedKey);
  const snapshot=JSON.stringify({
    ...setupID(), date:setup.get('date')||'', evening:plan.date,
    
    deepmin:setup.get('deepmin')||$('deepmin').value,
    deepmax:setup.get('deepmax')||$('deepmax').value,
    passengerlead:setup.get('passengerlead')||$('passengerlead').value,
    threshold:+setup.get('threshold'), twilight:plan.twilight,
    multi:setup.get('multi')==='1', dedup:setup.get('dedup')==='1',
    tab,fieldTab,planMode,chartMode,selected,ledgerTarget,...skyLayers,
    sort:$('sort').value, kind:$('kind').value, query:$('query').value,
    pathChoice:$('pathChoice').value, at:$('at').value, strategy:$('strategy').value
  });
  if(snapshot===lastView)return;
  queuedView=lastView=snapshot;
  if(!savingView)flushView();
}
async function flushView(){
  // Coalesce rapid switches. A late write must never undo a newer selection.
  savingView=true;
  while(queuedView){
    const body=queuedView;queuedView=null;
    try{
      const response=await fetch('preferences',{method:'POST',keepalive:true,
        headers:{'Content-Type':'application/json'},body});
      if(!response.ok)throw Error();
    }catch{
      if(!queuedView){lastView='';toast('Could not save this view. Check the project folder.')}
    }
  }
  savingView=false;
}
function viewpoints(position,balconyId){
  const balconies=options.observatories[$('location').value].balconies;
  const balcony=balconies.find(b=>b.id===balconyId)||
    balconies.find(b=>b.positions.some(p=>p.id===position))||balconies[0];
  const populate=(id,list,value,standard)=>{
    choices(id,list.map(item=>[item.id,item.name]),value);
    $(id).parentElement.hidden=list.length===1 && list[0].name===standard;
  };
  populate('balconySelect',balconies,balcony.id,'Main balcony');
  populate('position',balcony.positions,position,'Main position');
}
// Only the manager can change the directory. Re-read it on entry so a
// second browser or an interrupted write cannot leave a stale revision.
$('manageObservatories').onclick=async()=>{
  if(posting)return;
  if(draft){toast('Save or cancel the exposure edits before managing observatories.');return}
  const site=$('location').value, position=$('position').value;
  posting=true;invalidate();$('fields').disabled=$('edit').disabled=true;
  $('status').textContent='Loading observatories…';
  try{
    options=await request('options');
    Observatories.open(options.locations[site]?site:options.location,position);
    $('status').hidden=$('settings').hidden=true;
    $('edit').textContent='Back';
    $('edit').setAttribute('aria-controls','observatories');
  }catch(e){
    $('status').textContent=e.message;
    $('retry').hidden=false;
    $('status').scrollIntoView({block:'nearest'});
  }finally{posting=false;$('fields').disabled=$('edit').disabled=false}
};
async function manageObservatory(body){
  const result=await request('observatories',{...body,revision:options.exposure.revision});
  if(body.action!=='export'){
    const {locations,observatories,exposure}=result;
    Object.assign(options,{locations,observatories,exposure});
  }
  return result;
}
function finishObservatories(location,position){
  $('observatories').hidden=true;
  $('edit').setAttribute('aria-controls','settings');
  choices('location',Object.entries(options.locations),location);
  viewpoints(position);
  exposureForm();
  settings(true);
  pane.scrollTop=0;
  calculate();
}
function restoreSetup(saved){
  resume=saved;
  $('deepmin').value=saved.deepmin||'auto';
  $('deepmax').value=saved.deepmax||'6';
  $('passengerlead').value=saved.passengerlead||'60';
  tab=saved.tab||'sky';fieldTab=saved.fieldTab||'editor';
  planMode=saved.planMode||'run';chartMode=saved.chartMode||'height';
  for(const key of ['mask','lines','labels'])skyLayers[key]=saved[key]??true;
  for(const key of ['multi','dedup'])$(key).checked=saved[key]??true;
  $('sort').value=saved.sort||'opening';$('kind').value=saved.kind||'all';
  $('date').value=saved.date||'';
  $('twilight').value=saved.twilight||options.twilight;
  $('threshold').value=saved.threshold??options.threshold;
  choices('location',Object.entries(options.locations),saved.location||options.location);
  viewpoints(saved.position);
  choices('scope',Object.entries(options.scopes),saved.scope||options.scope);
  mounts(saved.mount);exposureForm();
}
function restoreNight(){
  const saved=resume;
  resume=null;
  if(!saved)return;
  // Do not reopen yesterday's filtered list or follow a stale mosaic.
  if(saved.evening===plan.date&&saved.location===plan.siteId&&(saved.position||'main')===plan.position&&
     saved.scope===plan.scopeId&&saved.mount===plan.mount){
    selected=saved.selected||'';ledgerTarget=saved.ledgerTarget||'';
    $('query').value=saved.query||'';
    if(saved.at && [...$('at').options].some(o=>o.value===saved.at))$('at').value=saved.at;
    return saved.pathChoice;
  }
}
document.addEventListener('click',async event=>{
  const link=event.target.closest('a[data-wiki]');
  if(!link||!plan?.nativeLinks)return;
  event.preventDefault();
  try{await request('wikipedia',{url:link.href})}
  catch{toast('Could not open Safari. Touch and hold the Wikipedia link to copy it.')}
});

function setupID(){
  return {location:plan.siteId,position:plan.position,scope:plan.scopeId,mount:plan.mount};
}
function writePayload(values){
  return {...values,setup:setupID(),revision:plan.revision};
}
async function save(values){
  if(posting)throw Error('A save is already in progress.');
  posting=true;$('fields').disabled=$('edit').disabled=true;
  const anchor=pane.scrollTop;
  try{
    const saved=await request('edit',writePayload(values));
    options.exposure.revision=saved.revision;
    settings(false);
    $('fields').disabled=false;
    await calculate();
    if($('results').hidden){
      $('status').textContent='Saved. Only the night refresh failed. '+$('status').textContent;
    }else{
      toast('Saved · night recalculated');
      pane.scrollTop=anchor;
    }
  }finally{posting=false;$('fields').disabled=$('edit').disabled=false}
}
// Drafts follow the site or camera, even if both selectors change before Save.
let draft=null;
function skyNote(){
  const mag=options.exposure.zenith[+$('bortle').value-1];
  $('sqm').placeholder='~'+mag.toFixed(2);
  $('skyNote').textContent=($('sqm').value?'Measured SQM overrides Bortle':'Estimated from Bortle')+
    ' · '+($('sqm').value||mag.toFixed(2))+' mag/arcsec² at zenith. Moonlight is added separately.';
}
function exposureForm(){
  const id=$('location').value, key=$('scope').value, prefs=options.exposure;
  $('homeRig').hidden=id===options.location && key===options.scope;
  $('homeRig').textContent='Use '+options.locations[options.location]+' · '+options.scopes[options.scope];
  const site=draft?.sites[id]||prefs.sites[id], cam=draft?.cameras[key]||prefs.cameras[key];
  const general=draft?.general||prefs.general, hw=prefs.hardware[key];
  $('siteSky').textContent='Sky · '+options.locations[id];
  $('cameraName').textContent='Exposure · '+options.scopes[key];
  choices('bortle',prefs.zenith.map((v,i)=>[String(i+1),String(i+1)]),String(site.bortle));
  $('sqm').value=site.sqm??'';
  skyNote();
  choices('filter',Object.entries(hw.filters),cam.filter);
  $('gainTitle').textContent=hw.limits?'Gain'+(hw.gainUnit?' '+hw.gainUnit:'')+' ('+hw.limits.join('–')+')':'Device gain';
  $('gain').disabled=!hw.limits;
  $('gain').placeholder=hw.default;
  $('gain').min=hw.limits?.[0]??'';$('gain').max=hw.limits?.[1]??'';
  $('gain').value=cam.gain??'';
  $('gainNote').textContent=hw.limits?'Leave blank for the device default. The planner uses '+hw.reference+(hw.gainUnit?' '+hw.gainUnit:'')+' as its reference. No settings are sent to the camera.':'Gain is set by the telescope.';
  $('snr').value=general.snr;$('spectrum').value=general.spectrum;
  $('readNoise').value=cam.readNoise??'';$('dark').value=cam.dark;
  $('throughput').value=+(100*cam.throughput).toFixed(8);
}
function editExposure(event){
  if(posting)return;
  if(event.target.id==='gain'&&event.type==='input')$('readNoise').value='';
  const optional=id=>$(id).value===''?null:+$(id).value;
  draft=draft||{sites:{},cameras:{}};
  draft.sites[$('location').value]={bortle:+$('bortle').value,sqm:optional('sqm')};
  draft.cameras[$('scope').value]={filter:$('filter').value,gain:optional('gain'),
    readNoise:optional('readNoise'),dark:+$('dark').value,throughput:+$('throughput').value/100};
  draft.general={snr:+$('snr').value,spectrum:$('spectrum').value};
  skyNote();
  if(debounce||pending){invalidate();$('status').hidden=true}
  $('expStatus').hidden=false;
  $('expStatus').textContent='View updated night saves your edits. Cancel discards them.';
  $('edit').textContent='Cancel';
  syncNavigation();
}
$('exposureControls').oninput=editExposure;
$('resetSensor').onclick=()=>{
  $('readNoise').value='';$('dark').value=.05;$('throughput').value=32;
  editExposure({target:$('resetSensor')});
};
async function applyExposure(){
  const setup={location:$('location').value,position:$('position').value,scope:$('scope').value,mount:$('mount').value};
  posting=true;invalidate();
  $('edit').disabled=$('fields').disabled=true;
  $('expStatus').textContent='Saving exposure settings…';
  try{
    options.exposure=await request('edit',{setup,action:'exposure',revision:options.exposure.revision,...draft});
    draft=null;$('expStatus').hidden=true;
    exposureForm();
    settings(false);pane.scrollTop=0;
    $('fields').disabled=false;
    await calculate();
  }catch(e){
    $('expStatus').textContent=e.message;
    $('status').hidden=true;
  }finally{posting=false;$('edit').disabled=$('fields').disabled=false}
}
function mounts(savedMount){
  const inst=options.instruments[$('scope').value];
  const prev=savedMount||$('mount').value;
  choices('mount',inst.mounts.map(k=>[k,mountLabel(k)]),prev);
  
  const deep=['dwarf_mini','vespera_passenger'].includes($('scope').value)&&$('mount').value==='altaz';
  $('deepPrefs').hidden=!deep;
  $('deepmin').disabled=$('deepmax').disabled=!deep;
  $('passengerLeadLabel').hidden=$('passengerlead').disabled=!deep||$('scope').value!=='vespera_passenger';
  const supported=inst.has_mosaic_mode&&(!inst.mosaic_requires_eq||$('mount').value==='eq');
  $('optics').textContent=inst.sensor_model+' · '+inst.aperture_mm+' mm · '+fieldSize(inst.native_fov_deg)+
    (supported?' · Mosaic '+fieldSize(inst.mosaic_fov_deg):inst.mosaic_requires_eq?' · Switch to EQ for mosaics':' · Single frame');
}
function invalidate(){
  NightFiles.reset();
  ++seq;clearTimeout(debounce);debounce=null;
  pending=null;renderedKey=null;
  Sky.stop();BalconyEditor.stop();
  $('results').hidden=$('retry').hidden=true;
  syncNavigation();
  $('status').hidden=false;
  $('status').textContent='Checking camera clearance, Moon and imaging windows…';
}
function queryString(){
  const params=new URLSearchParams(new FormData($('settings')));
  for(const k of ['multi','dedup'])params.set(k,$(k).checked?'1':'0');
  NightFiles.extend(params);return params.toString();
}
async function calculate() {
  const key=queryString();
  if(pending&&pending.key===key)return pending.done;
  invalidate();
  if(!$('settings').checkValidity()){
    settings(true);$('status').textContent='Check your settings to calculate the night.';return;
  }
  if(posting)$('fields').disabled=true;
  const job={token:seq,key,id:Date.now().toString(36)+'-'+Math.random().toString(36).slice(2),
    name:options.locations[$('location').value]+' · '+options.scopes[$('scope').value]};
  pending=job;
  job.done=refresh(job);
  return job.done;
}
async function refresh(job){
  try{
    const data=await request('plan?'+job.key,null,job);
    if(job.token!==seq)return;
    const requested=new URLSearchParams(job.key);
    if(data.siteId!==requested.get('location')||data.position!==requested.get('position')||data.scopeId!==requested.get('scope')||
       data.mount!==requested.get('mount')||(requested.get('date')&&data.date!==requested.get('date')))
      throw Error('The returned night does not match the setup. Tap Try again.');
    if(plan && (plan.date!==data.date || plan.siteId!==data.siteId || plan.position!==data.position ||
        plan.scopeId!==data.scopeId || plan.mount!==data.mount)){
      selected=ledgerTarget=$('query').value='';
      $('pathChoice').value='all';
    }
    const launching=!plan;
    plan=data;
    NightFiles.job=job.id;
    $('status').hidden=true;
    render();
    if(launching && location.hash==='#singularity' && data.scopeId==='vespera_passenger'){
      settings(false);
      planMode='run';
      showTab('schedule');
      $('nightExport').open=$('orionCard').open=true;
      $('orionCard').scrollIntoView({block:'start'});
    }
    if(launching&&tab==='sky'&&$('settings').hidden)revealPanel();
    renderedKey=job.key;
    remember();
  }catch(e){
    if(job.token!==seq)return;
    $('results').hidden=true;$('status').hidden=false;
    $('status').textContent=e.message;$('retry').hidden=false;
    syncNavigation();
    if(!$('settings').hidden)$('status').scrollIntoView({block:'nearest'});
  }finally{if(pending===job)pending=null}
}
function queue(){
  if(posting)return;
  mounts();
  if(draft)return;
  invalidate();
  debounce=setTimeout(calculate,360);
}
async function load(){
  $('retry').hidden=true;
  try{
    options=await request('options');
    restoreSetup(options.preferences||{});
    $('edit').disabled=false;
    await calculate();
  }catch(e){$('status').hidden=false;$('status').textContent=e.message;$('retry').hidden=false}
}
function step(days){
  guard(()=>{
    const d=new Date(plan.date+'T00:00:00Z');d.setUTCDate(d.getUTCDate()+days);
    $('date').value=d.toISOString().slice(0,10);calculate();
  });
}
$('prev').onclick=()=>step(-1);$('next').onclick=()=>step(1);
$('edit').onclick=()=>!$('observatories').hidden?Observatories.close():guard(()=>{
  const cancel=!!draft;
  if(cancel){draft=null;$('expStatus').hidden=true;exposureForm()}
  settings($('settings').hidden);pane.scrollTop=0;
  if(cancel&&($('results').hidden||queryString()!==renderedKey))calculate();
});
$('auto').onclick=()=>{$('date').value='';queue()};
$('homeRig').onclick=()=>{
  $('location').value=options.location;
  viewpoints();
  $('scope').value=options.scope;
  exposureForm();
  queue();
};
$('settings').onchange=e=>{
  if($('exposureControls').contains(e.target)){editExposure(e);return}
  if(e.target.id==='location')viewpoints();
  if(e.target.id==='balconySelect')viewpoints(null,e.target.value);
  if(e.target.id==='location'||e.target.id==='scope')exposureForm();
  queue();
};
$('threshold').oninput=queue;
$('settings').onsubmit=e=>{
  e.preventDefault();
  if(posting)return;
  if(draft){applyExposure();return}
  settings(false);pane.scrollTop=0;
  // A failed automatic preview has no debounce timer. Explicit submit must
  // retry it, but should reuse a successful or still-running identical night.
  if($('results').hidden||renderedKey!==queryString())calculate();
};
$('retry').onclick=()=>options?calculate():load();
function overview(){
  const p=plan,moon=p.moon,inst=p.imaging.instrument;
  $('evening').textContent=new Date(p.date+'T00:00:00Z').toLocaleDateString('en-GB',
    {weekday:'short',day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});
  $('site').textContent=[p.site,p.scope,mountLabel(p.mount)].join(' · ');
  function clock(t){const [label,zone]=t.split(' ');return esc(label)+' <small>'+esc(zone)+'</small>'}
  $('times').innerHTML=`<div class="clock"><span>${clock(p.start)}</span><span class="arrow">→</span>
      <span>${clock(p.end)}</span></div>
      <p>${duration(p.minutes)} · ${esc(p.twilight)} twilight · ${esc(p.timezone)}</p>`;
  const f=p.profile,opening=f.mode==='physical'?'Physical opening':f.mode==='mask'?'Measured mask':'Angular limits';
  $('facts').innerHTML=`<details><summary>${esc(moon.phase)} · ${moon.illumination}% · ${opening}</summary>
    <p>Moonrise ${esc(moon.rise||'—')} · Moonset ${esc(moon.set||'—')}</p>
    <p>Sunset ${esc(p.sunset)} · Sunrise ${esc(p.sunrise)} · Bortle ${p.bortle}</p>
    <p>${f.mode==='rect'?'Alt '+f.limits.slice(0,2).join('°–')+'° · Az '+f.limits.slice(2).join('°–')+'°':opening} · ${f.margin}° inward · ${f.blocks.length} exclusions</p>
    <p>${esc(inst.sensor_model)} · ${inst.pixel_size_um} µm · ${p.aperture} mm aperture · ${inst.focal_length_mm} mm focal length</p>
    <p>Native ${fieldSize(p.scopeFov)} · ${p.mosaicEnabled?'Mosaic '+fieldSize(p.mosaicFov):inst.mosaic_requires_eq?'Mosaics require EQ':'Single frame'}</p>
    <p>${esc(p.imaging.exposure.filterLabel)} · Gain ${esc(p.imaging.exposure.gainLabel)} · SNR ${p.imaging.exposure.snr}</p>
    <p>Frames ${p.imaging.frame}s · Setup ${p.imaging.overhead}s</p></details>`;
}
// All positions use elapsed minutes. Both occurrences of 02:00 have their own offset.
const percent = n => 100 * n / (plan.minutes || 1) + '%';
function scale() {
  if(!plan||ruler.hidden)return;
  // Match the actual bars, including on hosts with a permanent scrollbar.
  const width=$('list').getBoundingClientRect().width;
  if(!width)return;
  ruler.style.width=width+'px';
  const ticks=[[0,plan.start],...plan.ticks,[plan.minutes,plan.end]];
  const changed=plan.start.split(' ')[1]!==plan.end.split(' ')[1];
  ruler.classList.toggle('zones',changed);
  ruler.innerHTML=ticks.map(([m,label])=>{
    const [time,zone]=label.split(' ');
    return `<span style="left:${percent(m)}">${esc(time)}${changed?'<b>'+esc(zone)+'</b>':''}</span>`;
  }).join('');
  // The ends are aligned to the edges, the intermediate ticks are centred.
  // Reserve the rendered widths of both endpoints before choosing labels.
  const labels=Array.from(ruler.children);
  const boxes=labels.map(el=>el.getBoundingClientRect());
  let right=boxes[0].right;
  const limit=boxes[boxes.length-1].left;
  for(let i=1;i<labels.length-1;i++){
    const box=boxes[i];
    if(box.left<right+9||box.right>limit-9)labels[i].hidden=true;
    else right=box.right;
  }
}
function bar(windows, moon = [], multi = false, focus = '') {
  const spans = (periods, color) => periods.map(([a, b]) =>
    `<i class="${color==='amber'?'moon':color==='lilac'?'multi':'visible'}" style="left:${percent(a)};width:${percent(b-a)};--c:var(--${color})"></i>`).join('');
  return `<span class="bar" aria-hidden="true">${spans(windows, multi ? 'lilac' : 'cyan')}
    ${spans(moon,'amber')}${focus === '' ? '' : `<i class="cursor" style="left:${percent(focus)}"></i>`}</span>`;
}
function selectTarget(name){
  selected=name;
  $('pathChoice').value=series.some(t=>t.name===name)?name:'all';
}
function entry(t, focus = '') {
  const row = document.createElement('details');
  row.className = 'entry';
  row.innerHTML = `<summary><span class="name"><span class="rank">${Math.round(t.imaging.score||0)}</span> ${esc(t.name)}</span><span class="time">${duration(Math.max(...t.windows.map(w=>w[1]-w[0])))}</span>
    ${bar(t.windows, t.moon, t.multi, focus)}</summary>`;
  const summary=row.firstElementChild;
  if(t.name===selected)summary.setAttribute('aria-current','true');
  // Select synchronously. A delayed toggle can arrive after the next tap
  // has already opened Sky or replaced the list with a different night.
  summary.onclick = event => {
    event.preventDefault();
    row.open=!row.open;
    if(!row.open)return;
    if($('list').contains(row)){
      selectTarget(t.name);
      for(const other of $('list').querySelectorAll('summary[aria-current]'))
        other.removeAttribute('aria-current');
      summary.setAttribute('aria-current','true');
      remember();
    }
    if(row.children.length===1)row.append(detail(t));
  };
  return row;
}
function explain(t){
  const g=t.imaging.grid, e=t.imaging.exposure, c=plan.imaging.exposure;
  if(!g)return '';
  const count=g.requiredColumns?g.requiredColumns+' × '+g.requiredRows+' = ':'';
  const full=g.crop?'<p class="amber">Full coverage needs '+count+g.requiredPanels+' panels. '+(plan.scopeId==='dwarf_mini'&&plan.mount==='altaz'?'Mini Sync excludes this crop.':'Only the native crop is scheduled.')+'</p>':'';
  return full+`<details class="explain"><summary>Exposure and panels</summary>
    <p><strong>Planned grid</strong> ${g.columns} × ${g.rows} · ${g.panels} ${g.panels===1?'panel':'panels'}${g.panels>1?' · ≥'+Math.round(g.overlap*100)+'% overlap':''}</p>
    ${g.note?'<p>'+esc(g.note)+'</p>':''}
    ${e?`<p><strong>Per panel</strong> ${e.framesPerPanel} × ${plan.imaging.frame} s · ${secText(e.perPanel)}</p>
    <p>${esc(c.filterLabel)} · Gain ${esc(c.gainLabel)} · ${Number(c.readNoise.toFixed(2))} e⁻ ${c.calibrated?'measured':'assumed'} read noise</p>
    <p><strong>Moon</strong> ×${e.moonFactor.toFixed(3)} integration vs moonless · sky ${e.background.toFixed(2)} mag/arcsec²</p>
    <p>Sky ${Number(e.skyRate.toPrecision(3))} e⁻/px/s · ${Number(e.sub95.toPrecision(2))} s per frame for ≤5% read-noise loss${e.sub95>plan.imaging.instrument.exposure_limits[plan.mount]?' (above mount limit)':''}. Check tracking and saturation.</p>
    <p>Bortle ${c.bortle} · ${c.measured?'SQM':'Estimated zenith'} ${c.sqm.toFixed(2)} · SNR ${c.snr} over 3 × 3 px</p>
    <p>${esc(e.method)} · ${e.surface.toFixed(2)} mag/arcsec² · ${esc(e.spectrum)} · ${Number(e.sourceRate.toPrecision(3))} e⁻/px/s</p>
    <p>Goal averaged over clear windows. Booked times follow the sky during each block.</p>
    ${e.warnings.map(x=>'<p class="amber">'+esc(x)+'</p>').join('')}` : ''}
    </details>`;
}
function detail(t) {
  const info = document.createElement('div');
  info.className = 'info';
  const exposure = [t.exposure == null ? null : secText(t.imaging.goal),
    t.frames == null ? null : esc(t.frames) + ' frames',
    t.panels == null ? null : esc(t.panels) + (t.panels === 1 ? ' panel' : ' panels')].filter(Boolean).join(' · ');
  info.innerHTML = `
    <p><strong>${esc(t.type)}</strong> · ${group(t) ? 'Est. mag' : 'Mag'} ${t.mag == null ? '—' : Number(t.mag).toFixed(2)} · ${group(t)&&t.imaging.grid?.target?fieldSize(t.imaging.grid.target):esc(t.fov || 'FOV unknown')}</p>
    <div class="object-ref"><p>RA ${Number(t.ra).toFixed(3)}° · Dec ${Number(t.dec).toFixed(3)}°</p>${window.Wiki?.link?.(t)||''}</div>
    <p><strong>${group(t) ? 'Shared visibility' : 'Visible'}</strong> ${t.windows.map(range).join(', ')}</p>
    <p><strong>Exposure</strong> ${exposure || 'Unavailable'}${t.multi ? ' · Multi-night' : ''}</p>
    ${explain(t)}
    ${t.imaging.best?'<p><strong>Best individual block</strong> '+range(t.imaging.best)+' · '+secText((t.imaging.best[1]-t.imaging.best[0])*60)+(t.imaging.bestProgress<1?' · Partial':'')+'</p>':''}
    <p>Logged ${secText(t.imaging.logged||0)} · Remaining ${secText(t.imaging.remaining||0)} · Priority ${t.imaging.priority}/5</p>
    <p>Clearance checked over ${fieldSize(t.imaging.field)} · Longest ${duration(Math.max(...t.windows.map(w=>w[1]-w[0])))}</p>
    ${(t.imaging.reason||t.imaging.crop)?'<p class="amber">'+esc([t.imaging.reason,t.imaging.crop].filter(Boolean).join(' · '))+'</p>':''}
    ${t.exits.length?'<p>'+t.exits.map((edge,i)=>esc(t.windows[i][3])+' · '+esc(edge)).join('<br>')+'</p>':''}
    ${t.moon.length ? `<p class="amber">Moon interference · ${t.moon.map(range).join(', ')}</p>` : ''}
    <div class="tools row"><button data-go="sky">Sky</button><button data-go="tracks">Charts</button><button data-go="ledger">Log time</button></div>
    ${Charts.altitude(plan,[t])}
    <details><summary>Time, altitude and azimuth</summary>
      ${t.tracks.flat().map(([,alt,az,time]) =>
        `<p>${esc(time)} · Alt ${esc(alt)}° · Az ${esc(az)}°</p>`).join('')}
    </details>`;
  info.querySelectorAll('button[data-go]').forEach(b=>b.onclick=()=>jump(t.name,b.dataset.go));
  if (group(t)) {
    const members = document.createElement('h2');
    members.textContent = 'Mosaic members · ' + t.members.length;
    info.append(members, ...t.members.map(m => entry(m)));
  }
  return info;
}
function targetList() {
  const search = text => text.toLowerCase().replace(/\s/g, '');
  const q = search($('query').value), at = $('at').value;
  const matches = t => search(t.name + ' ' + t.type).includes(q);
  const visible = t => at === '' || t.windows.some(([a,b]) => a <= +at && +at < b);
  const kind = $('kind').value;
  // A group can be out of view while one of its members is observable.
  // Show matching individuals for time and object filters, even with dedup enabled.
  const rows = new Map();
  for (const t of plan.targets) {
    if (visible(t)) rows.set(t.name, t);
    if (!visible(t) || ['single', 'moon', 'multi'].includes(kind)) {
      for (const m of t.members) if (visible(m)) rows.set(m.name, m);
    }
  }
  const items = Array.from(rows.values()).filter(t => {
    if (!matches(t) && !t.members.some(matches)) return false;
    switch (kind) {
      case 'groups': return group(t);
      case 'single': return !group(t);
      case 'multi': return t.multi;
      case 'moon': return t.moon.length;
      default: return true;
    }
  });
  const sort=$('sort').value;
  if(sort==='score')items.sort((a,b)=>b.imaging.score-a.imaging.score);
  if(sort==='longest')items.sort((a,b)=>Math.max(...b.windows.map(w=>w[1]-w[0]))-Math.max(...a.windows.map(w=>w[1]-w[0])));
  if(sort==='name')items.sort((a,b)=>a.name.localeCompare(b.name,'en',{numeric:true}));
  if(sort==='opening')items.sort((a,b)=>a.windows[0][0]-b.windows[0][0]);
  $('count').textContent = `${items.length} shown · ${plan.count} targets · ${plan.targets.filter(group).length} mosaics · Score / longest block`;
  $('list').replaceChildren(...items.map(t => entry(t, at)));
  if (!items.length) $('list').innerHTML = note(plan.targets.length ?
    'No matches. Try a different time or clear the filters.' :
    'No visible objects. Try another site, evening or minimum visibility.');
}
$('sort').onchange=$('at').onchange=$('kind').onchange=()=>{targetList();remember()};
$('query').oninput=()=>{targetList();clearTimeout(queryTimer);queryTimer=setTimeout(remember,200)};
$('query').onchange=remember;
document.addEventListener('visibilitychange',()=>{if(document.hidden)remember()});
window.addEventListener('pagehide',remember);
window.addEventListener('resize',scale);
if(window.ResizeObserver){
  let width=0;
  new ResizeObserver(([entry])=>{
    const next=entry.contentRect.width;
    if(next!==width){width=next;scale()}
  }).observe($('list'));
}
if(document.fonts)document.fonts.ready.then(scale);

function jump(name,dest,atMinute){
  selectTarget(name);
  if(dest==='ledger'){ledgerTarget=name;planMode='ledger';dest='schedule'}
  showTab(dest,atMinute);
  revealPanel();
}
function paths(){
  const key=$('pathChoice').value;
  const root=$('plots');
  buttons('chartModes','mode',chartMode);
  const obj=series.find(t=>t.name===key);
  const items=obj?[obj]:key==='all'?plan.targets:plan.targets.filter(group);
  if(obj)selected=obj.name;
  remember();
  if(!items.length){root.innerHTML=note(key==='all'?'No clear targets in this view.':'No mosaic groups are available.');return}
  const draw=rows=>(chartMode==='path'?'':Charts.altitude(plan,rows))+(chartMode==='height'?'':Charts.path(plan,rows));
  if(key==='grid'){
    root.innerHTML='<div class="grid">'+items.map(g=>`<article class="card"><h2>${esc(g.name)}</h2>
      <p>${g.windows.map(range).join(', ')}</p>
      ${draw(g.members.map((m,i)=>({...m,tracks:g.sharedTracks[i],windows:g.windows})))}
      <div class="key">${g.members.map((m,i)=>`<span>${dot(Charts.color(i))}${esc(m.name)}</span>`).join('')}</div>
      <button class="tools" data-focus="${esc(g.name)}">Group details</button></article>`).join('')+'</div>';
  }else{
    root.innerHTML=`<div class="card">${draw(items)}
      ${obj?'':'<p>Tap a track or choose an object for details.</p>'}</div>`;
    if(obj){
      const d=detail(obj);d.querySelector('.alt-chart')?.remove();root.append(d);
      d.querySelector('[data-go="tracks"]').hidden=true;
    }
  }
  root.onclick=e=>{
    const hit=e.target.closest('[data-focus]');if(!hit)return;
    $('pathChoice').value=hit.dataset.focus;paths();$('chartModes').scrollIntoView({block:'center'});
  };
}
$('pathChoice').onchange=paths;
$('chartModes').onclick=e=>{if(e.target.dataset.mode){chartMode=e.target.dataset.mode;paths()}};
const strategies={best_imaging_window:'Best imaging window',longest_duration:'Longest duration',max_objects:'Most objects',
  optimal_snr:'Optimal SNR',minimal_mosaic:'Fewest mosaic panels',difficulty_balanced:'Balanced difficulty',mosaic_groups:'Mosaic groups'};
function schedule(){
  buttons('planModes','view',planMode);remember();
  $('runView').hidden=planMode!=='run';$('planTools').hidden=planMode==='run';
  if(planMode!=='run'){
    Field.imaging($('planTools'),plan,planMode,series,ledgerTarget||selected,save,
      name=>{ledgerTarget=name;remember()});return;
  }
  const slots=plan.schedules[$('strategy').value];
  NightFiles.show(plan, $('strategy').value, slots, request);
  const total=slots.reduce((s,w)=>s+w[1]-w[0],0);
  $('budget').textContent=slots.length+' blocks · '+secText(total*60)+' imaging · '+plan.imaging.overhead+' s setup per block · '+plan.imaging.exposure.filterLabel+' · Gain '+plan.imaging.exposure.gainLabel;
  $('slots').innerHTML=slots.length?slots.map(w=>{
    const t=series.find(t=>t.name===w[4]),secs=(w[1]-w[0])*60;
    const copies=Math.round(secs/plan.imaging.frame);
    const affected=t&&t.moon.some(m=>m[1]>w[0]&&m[0]<w[1]);
    return `<article class="slot"><strong>${esc(w[4])}</strong>
      <div class="row spread"><span class="accent">${range(w)}</span>${secText(secs)}</div>
      ${bar([w])}<p style="margin-top:8px">${copies} × ${plan.imaging.frame}s · ${t?.panels||1} ${t?.panels>1?'panels · '+(copies/t.panels)+' frames each':'panel'}
      ${w[5]<1?' · Partial integration · '+(w[5]<.001?'&lt;0.1':Math.min(99.9,100*w[5]).toFixed(1))+'% of remaining goal':''}${affected?' · Moon nearby':''}</p>${t?.imaging.crop?'<p class="amber">'+esc(t.imaging.crop)+'</p>':''}
      <div class="row tools"><button data-slot="sky">Sky</button><button data-slot="tracks">Charts</button><button data-slot="ledger">Log time</button></div></article>`;
  }).join(''):note('No exposures fit this strategy for the selected night.');
  $('slots').querySelectorAll('article').forEach((a,i)=>a.querySelectorAll('[data-slot]').forEach(b=>b.onclick=()=>jump(slots[i][4],b.dataset.slot,(slots[i][0]+slots[i][1])/2)));
}
$('planModes').onclick=e=>{if(e.target.dataset.view){planMode=e.target.dataset.view;schedule()}};
$('strategy').onchange=schedule;
function field(){
  buttons('fieldTabs','tool',fieldTab);remember();
  const box=$('fieldBody');box.replaceChildren();box.onclick=null;
  const onSave=async profile=>{const before=fieldTab;fieldTab='editor';
    try{await save({action:'profile',profile})}catch(err){fieldTab=before;throw err}};
  if(fieldTab==='photo')PhotoCalibration.show(box,plan,onSave);
  else if(fieldTab==='observed')Field.observed(box,plan,selected,save,()=>request('fit',writePayload({})),onSave);
  else{
    BalconyEditor.show(box,plan,onSave);
    if(plan.hasPrevious){
      const undo=document.createElement('button');undo.textContent='Restore previous opening';undo.className='tools';
      undo.onclick=()=>guard(()=>save({action:'restore'}).catch(e=>toast(e.message)));box.append(undo);
    }
  }
}
$('fieldTabs').onclick=e=>{
  const tool=e.target.dataset.tool;
  if(tool&&fieldTab!==tool)guard(()=>{BalconyEditor.stop();fieldTab=tool;field()});
};
$('copy').onclick = async () => {
  try {
    await navigator.clipboard.writeText(plan.report);
  } catch {
    const selection = window.getSelection();
    selection.selectAllChildren($('reportText'));
    $('copied').textContent = 'Report selected. Use Copy in the selection menu.';
    if (!document.execCommand || !document.execCommand('copy')) return;
    selection.removeAllRanges();
  }
  $('copied').textContent = 'Report copied.';
};

function showTab(next,atMinute){
  Sky.stop();BalconyEditor.stop();tab=next;
  for(const button of tabs){
    const active=button.dataset.tab===tab;
    button.setAttribute('aria-pressed',String(active));$(button.dataset.tab).hidden=!active;
  }
  if(tab!=='balcony')$('fieldBody').replaceChildren();
  if(tab!=='sky')$('sky').replaceChildren();
  if(tab==='targets')targetList();
  syncNavigation();
  if(tab==='tracks')paths();
  if(tab==='sky')Sky.show($('sky'),plan,selected,name=>{
    selectTarget(name);remember();
  },atMinute,skyLayers,layers=>{skyLayers=layers;remember()});
  if(tab==='schedule')schedule();
  if(tab==='balcony')field();
  remember();
}
for(const button of tabs)button.onclick=()=>{
  const next=button.dataset.tab;
  if(tab===next){settings(false);pane.scrollTop=0;return}
  const scrolled=pane.scrollTop>0;
  guard(()=>{
    settings(false);showTab(next);
    if(scrolled)revealPanel();
    else pane.scrollTop=0;
  });
};
function render(){
  overview();
  const all=new Map();
  for(const t of plan.targets){all.set(t.name,t);for(const m of t.members)all.set(m.name,m)}
  series=[...all.values()].sort((a,b)=>b.imaging.score-a.imaging.score);
  const savedStrategy=resume?.strategy||$('strategy').value;
  choices('at',[['','Whole night'],...plan.ticks]);
  const prev=restoreNight()||$('pathChoice').value;
  if(!all.has(selected)&&!plan.catalog.some(t=>t.name===selected))selected='';
  choices('pathChoice',[['all','All targets'],['groups','Mosaic groups'],['grid','Mosaic grid'],...series.map(t=>[t.name,t.name])],
    ['groups','grid'].includes(prev)&&plan.targets.some(group)?prev:
      prev!=='all'&&all.has(selected)?selected:'all');
  if(!plan.mosaicEnabled&&$('kind').value==='groups')$('kind').value='all';
  const modes=Object.entries(strategies).filter(([k])=>k in plan.schedules&&(plan.mosaicEnabled||k!=='mosaic_groups'));
  choices('strategy',modes,modes.some(([k])=>k===savedStrategy)?savedStrategy:'best_imaging_window');
  $('reportText').textContent=plan.report;$('copied').textContent='';
  // Invalidate even hidden panels. They will be rebuilt from this snapshot on demand.
  for(const id of ['list','slots','planTools','plots','fieldBody','sky'])$(id).replaceChildren();
  $('results').hidden=false;
  showTab(tab);
}
syncNavigation();
load();
