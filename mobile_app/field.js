/* Profile-scoped history, integration and imaging preferences. */
window.Field=(()=>{
  function act(el,fn){
    return async evt=>{
      evt.preventDefault(); const b=evt.currentTarget;
      const submit=b.querySelector('button[type=submit]')||b;
      submit.disabled=true;
      try{await fn()}catch(err){
        const msg=el.querySelector('[data-error]');
        if(msg){msg.textContent=err.message;msg.scrollIntoView({block:'center'})}
        else toast(err.message);
      }finally{submit.disabled=false}
    };
  }
  const input=(key,label,value,min,max,step='any')=>
    `<label>${label}<input required type="number" step="${step}" min="${min}" max="${max}" name="${key}" value="${value}"></label>`;
  const heading=(p,title)=>`<div class="over">${esc(p.site)} · ${esc(p.scope)} · ${mountLabel(p.mount)}</div><h2>${title}</h2>`;
  const submit=title=>`<p data-error role="alert" class="full amber"></p><button class="full primary" type="submit">${title}</button>`;
  function options(rows,selected){
    return rows.map((r,i)=>`<option value="${i}" ${r.name===selected?'selected':''}>${esc(r.name)}</option>`).join('');
  }
  function history(root,data,op,format,save){
    const box=root.querySelector('[data-list]');
    box.innerHTML=data.map((entry,i)=>`<article class="history">${format(entry)}
      <button class="tools" data-remove="${i}">Remove entry</button></article>`).reverse().join('')||'<p class="tools">No entries for this setup yet.</p>';
    for(const b of box.querySelectorAll('button')){
      b.onclick=act(root,async()=>{
        if(!b.dataset.again){b.dataset.again='1';b.textContent='Tap again to remove';
          setTimeout(()=>{b.textContent='Remove entry';delete b.dataset.again},4000);return}
        await save({action:op,index:+b.dataset.remove});
      });
    }
  }
  // A replan rebuilds this form. The ledger selection can differ from the
  // chart/sky target and may even belong to an object below the horizon.
  let savingTarget;
  function imaging(root,p,view,rows,selected,save,onSelect){
    const im=p.imaging,inst=im.instrument;
    if(view==='weights'){
      const max=inst.exposure_limits[p.mount]||inst.max_exposure_sec;
      root.innerHTML=`<article class="card">${heading(p,'Exposure and transitions')}
        <p class="tools">${esc(inst.sensor_model)} · ${fieldSize(p.scopeFov)} · f/${inst.focal_ratio}</p>
        <p class="sectionNote">Allow for slewing, settling and autofocus before each target. Choose an exposure supported by your firmware. The planner uses a ${max} s cap in this mode.</p>
        <form class="grid tools">
        ${input('frame','Frame (seconds)',im.frame,inst.min_exposure_sec,max)}
        ${input('overhead','Setup (seconds)',im.overhead,0,3600)}
        <h3 class="full">Best imaging window</h3>
        <p class="full">Weights are relative. Zero ignores a factor. Clear field, time limits and complete frames always apply.</p>
        ${['Continuous time','Completion','Altitude','Moon avoidance','Framing','Priority'].map((title,i)=>input('w'+i,title,im.weights[i],0,100)).join('')}
        <p class="full">${esc(im.exposure.filterLabel)} · Gain ${esc(im.exposure.gainLabel)} · Bortle ${p.bortle} · SNR ${im.exposure.snr}. Change these in Setup. The Moon weight affects ranking. Lunar sky brightness always affects exposure.</p>
        <button type="button" class="full" id="weightReset">Reset weights</button>
        ${submit('Save and recalculate')}</form></article>`;
      const form=root.querySelector('form');
      root.querySelector('#weightReset').onclick=()=>[30,25,15,15,10,5].forEach((w,i)=>form.elements['w'+i].value=w);
      form.onsubmit=act(root,()=>save({action:'imaging',frame:+form.elements.frame.value,overhead:+form.elements.overhead.value,
        weights:im.weights.map((_,i)=>+form.elements['w'+i].value)}));
      return;
    }
    const names=new Map([...rows,...p.catalog].map(t=>[t.name,t]));
    for(const entry of p.log)if(!names.has(entry.name))names.set(entry.name,entry);
    const targets=Array.from(names.values()).sort((a,b)=>a.name.localeCompare(b.name,'en',{numeric:true}));
    root.innerHTML=`<article class="card">${heading(p,'Accepted integration')}
      <p class="tools">Log only accepted light frames. Totals include entries through the selected evening for this setup. Only ${esc(im.exposure.filterLabel)} counts. History shows all dates and filters. For mosaics, enter the combined time across equally exposed panels.</p>
      <form class="grid tools">
        <label class="full">Target<select name="object">${options(targets,savingTarget||selected)}</select></label>
        <p id="logged" class="full"></p>
        <label class="full">Local evening<input type="date" name="evening" required value="${p.date}"></label>
        ${input('minutes','Add minutes',0,0,1440)}${input('priority','Priority · 1–5',3,1,5,1)}
        <label class="full">Feature brightness · mag/arcsec²<input type="number" inputmode="decimal" name="surface" min="8" max="35" step="any" placeholder="Use catalogue mean"></label>
        <small class="full">Optional broadband surface brightness above the atmosphere for this target and setup. Leave blank for catalogue estimates. Applies across filters.</small>
        <small class="full">Use zero minutes to update only the priority.</small>
        ${submit('Save and replan')}
      </form><div data-list></div></article>`;
    const form=root.querySelector('form'),el=form.elements;
    function info(){
      const name=targets[+el.object.value]?.name;
      if(!name)return;
      const match=rows.find(t=>t.name===name);
      el.priority.value=im.priorities[name]||3;
      el.minutes.value='0';el.surface.value=im.surfaces[name]??'';
      $('logged').textContent=secText(im.progress[name]||0)+' accepted'+(match?.imaging.goal?' · '+secText(match.imaging.remaining)+' to go':'');
    }
    info();el.object.onchange=()=>{
      info();
      onSelect?.(targets[+el.object.value]?.name||'');
    };
    async function saveLedger(change){
      savingTarget=targets[+el.object.value]?.name;
      try{await save(change)}finally{savingTarget=undefined}
    }
    form.onsubmit=act(root,()=>saveLedger({action:'target',name:targets[+el.object.value].name,priority:+el.priority.value,surface:el.surface.value===''?null:+el.surface.value,seconds:+el.minutes.value*60,date:el.evening.value}));
    history(root,p.log,'undo',entry=>`<strong>${esc(entry.name)}</strong><p>${entry.date} · ${esc(entry.filter||'astro')} · ${secText(entry.seconds)} accepted</p>`,saveLedger);
  }
  function observed(root,p,selected,save,fit,apply){
    const catalog=p.catalog.slice().sort((a,b)=>a.name.localeCompare(b.name,'en',{numeric:true}));
    const edges={top:'Ceiling',bottom:'Lower edge',left:'Left wall',right:'Right wall',post:'Post'};
    const kinds={centre:'Centre on the edge',clip:'First clipping',clear:'Full frame clear',blocked:'Fully blocked'};
    const opts=o=>Object.entries(o).map(([v,k])=>`<option value="${v}">${k}</option>`).join('');
    root.innerHTML=`<article class="card">${heading(p,'Check an observed crossing')}
      <p class="tools">Use the centre of a known object, or enter the J2000 coordinates of the point in your image. Record the actual time of the crossing.</p>
      <form class="grid tools">
        <label class="full">Reference<select name="object">${options(catalog,selected)}<option value="-1">Enter coordinates</option></select></label>
        <div class="full grid" id="custom" hidden>${input('ra','RA in degrees',0,0,360)}${input('dec','Dec in degrees',0,-90,90)}</div>
        <label class="full">Observation time<input name="time" type="datetime-local" step="1" required></label>
        <label class="full">Clock<select name="clock"><option value="local">Site · ${esc(p.timezone)}</option><option value="UTC">UTC · use for repeated hours</option></select></label>
        <label>Edge<select name="edge">${opts(edges)}</select></label>
        <label>Event<select name="kind">${opts(kinds)}</select></label>
        <label class="full">Note<input name="note" maxlength="250" placeholder="Optional · frame or field note"></label>
        ${submit('Record observation')}
      </form>
      <div class="history"><h3>Refine the outline</h3>
        <p class="sectionNote">Ceiling and lower-edge centre crossings adjust the angular outline within 6° of each measurement. Clipping and clear-frame events are checks only. Edit side walls and posts under Opening.</p>
        ${p.profile.mode==='physical'?'<p class="amber">Use measured offsets below to adjust the physical distances. This preserves the pupil allowance.</p>':'<button id="review" class="tools">Preview refined mask</button><div id="preview"></div>'}
      </div>
      <div data-list></div></article>`;
    const form=root.querySelector('form'),el=form.elements;
    el.object.onchange=()=>{const hide=el.object.value!=='-1';$('custom').hidden=hide;el.ra.disabled=hide;el.dec.disabled=hide};
    el.object.onchange();
    const parts=Object.fromEntries(new Intl.DateTimeFormat('en-GB',{timeZone:p.timezone,year:'numeric',month:'2-digit',
      day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'}).formatToParts(new Date()).map(t=>[t.type,t.value]));
    el.time.value=parts.year+'-'+parts.month+'-'+parts.day+'T'+parts.hour+':'+parts.minute+':'+parts.second;
    form.onsubmit=act(root,()=>{
      const obj=catalog[+el.object.value]||{name:'Custom pointing',ra:+el.ra.value,dec:+el.dec.value};
      return save({action:'observation',time:el.time.value+(el.clock.value==='UTC'?'+00:00':''),
        name:obj.name,ra:obj.ra,dec:obj.dec,edge:el.edge.value,kind:el.kind.value,note:el.note.value});
    });
    const review=root.querySelector('#review');
    if(review)review.onclick=act(root,async()=>{
      const {profile}=await fit();
      const changes=profile.mask.map(([az,lo,hi])=>{const before=Sky.bounds(p.profile,az);return before?Math.max(Math.abs(lo-before[0]),Math.abs(hi-before[1])):0});
      $('preview').innerHTML=`<p class="tools">${profile.mask.length} points · maximum change ${Math.max(...changes).toFixed(2)}°. The previous opening is kept for undo.</p>
        <details><summary>Inspect the new outline</summary><pre style="overflow:auto"></pre></details><button class="primary">Apply refined mask</button>`;
      $('preview').querySelector('pre').textContent='Azimuth   Lower   Upper\n'+profile.mask.map(row=>row.map(v=>v.toFixed(2)).join('   ')).join('\n');
      $('preview').querySelector('button').onclick=act(root,()=>apply(profile));
    });
    history(root,p.observations,'forget',e=>`<strong>${esc(e.name)}</strong><p>${esc(e.time.replace('T',' '))}</p>
      <p>${edges[e.edge]} · ${kinds[e.kind]} · Alt ${e.alt.toFixed(2)}° · Az ${e.az.toFixed(2)}°</p>
      <p>At recording · ${esc(e.status)} ${esc(e.reason||'')}${e.predicted!=null&&e.kind==='centre'?' · Observed minus model '+(e.alt-e.predicted).toFixed(2)+'°':''}</p>
      <p>${esc(e.note)}</p>`,save);
  }
  return {imaging,observed};
})();
