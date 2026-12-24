
const NightFiles = (() => {
  const el=id=>document.getElementById(id);
  let gen=0, token=null, timer=null, sending=false;
  let lastHost='192.168.88.1';
  let continuation=null;
  const selections=new Map();
  let selectionJob=null;
  function base(params){
    const p=new URLSearchParams(params);
    for(const k of ['deepmin','deepmax','threshold','miniafter'])p.delete(k);
    return p.toString();
  }
  function extend(params){
    if(continuation && base(params)===continuation.base)params.set('miniafter',continuation.key);
    else continuation=null;
  }
  async function replan(key){
    if(sending)return;
    disarm();
    const params=new URLSearchParams(queryString());
    params.delete('miniafter');
    continuation=key?{key,base:base(params)}:null;
    await calculate();
    if(el('results').hidden&&key){
      continuation=null;
      el('status').textContent+=' Riprova per tornare alla notte intera.';
    }
    if(!el('results').hidden)el('nightExport').scrollIntoView({block:'start'});
  }
  function disarm() {
    clearInterval(timer); timer=null; token=null;
    el('nightArm').hidden=true;
    el('nightConsent').checked=false;
    el('sendNight').disabled=true;
  }
  function reset(keepSelectionPanel=false){
    ++gen; disarm();
    if(keepSelectionPanel)SingularityDraft.invalidateSelection();
    else SingularityDraft.invalidate();
    for(const id of ['nightPreview','savedNights','deviceTools','afterNight']) el(id).hidden=true;
    el('probeNight').disabled=true;
    el('nightStatus').textContent='';
  }
  function show(plan,strategy,slots,request){
    reset();
    const mini=plan.scopeId==='dwarf_mini';
    const d=plan.deep, summary=el('deepSummary');
    summary.hidden=!d;
    if(d){
      summary.textContent=d.sky+' · '+(d.auto?'Auto · ':'')+'min. '+d.minMinutes+' min netti per oggetto · max '+d.maxObjects+' a notte. '+
        (!mini&&d.leadMinutes?'Anticipo per stasera: '+d.leadMinutes+' min. ':'')+
        (plan.miniAfter?d.booked+' già sul Mini + '+slots.length+' proposti. ':'')+
        (d.reason||(!d.available?'Limite raggiunto.':!slots.length?'Nessun blocco compatibile. Controlla la strategia e la visibilità.':''));
    }
    el('nightExport').hidden=!mini && plan.scopeId!=='vespera_passenger';
    if(el('nightExport').hidden)return;
    const job=NightFiles.job, list=el('bookings'), host=el('nightHost'), status=el('nightStatus');
    const consent=el('nightConsent'),send=el('sendNight'),probe=el('probeNight');
    el('miniTitle').textContent=mini?'Mini Sync · RC4':'Vespera Passengers · Singularity V2.6';
    const direct=mini&&plan.mount==='altaz';
    if(selectionJob!==job){selections.clear();selectionJob=job;}
    const saved=selections.get(strategy);
    el('miniOptions').hidden=!direct;
    el('nightChoices').hidden=mini&&!direct;
    el('miniRange').textContent=plan.miniAfter
      ? 'Dopo il piano che termina il '+plan.miniAfter+'. Il ricalcolo seleziona tutti i nuovi campi. Controlla la lista.'
      : 'Notte intera · solo campi singoli. Se hai già programmato il Mini, leggi la coda e ricalcola prima di inviare.';
    el('fullNight').hidden=!plan.miniAfter;
    el('fullNight').onclick=()=>replan(null);
    el('nightHelp').textContent=mini
      ? 'Piani sul Mini legge la coda e permette di ricalcolare dopo l’ultimo piano della notte. Per inviare, seleziona i campi, premi Review plan e Check device. Controlla la notte e gli orari prima di confermare. Solo Alt/Az, campi singoli e gain manuale.'
      : 'Stato Passenger legge il telescopio via Wi-Fi (UTC). Review plan → Confronta usa gli orari del sito. Per la sola bozza usa Internet e non premere Start plan in Singularity.';
    host.value=mini?lastHost:'10.0.0.1';
    el('passengerStatus').hidden=mini;
    probe.textContent=mini?'Check device':'Confronta';
    el('plansNight').hidden=el('recoverNight').hidden=!mini;
    el('deviceTools').hidden=false;
    list.replaceChildren();
    function count(){
      const checked=list.querySelectorAll('input:checked'),n=checked.length;
      if(selectionJob===job)selections.set(strategy,new Set(Array.from(checked,b=>+b.value)));
      el('miniCount').textContent=n+' di '+slots.length+' selezionati';
      el('reviewNight').disabled=el('saveNight').disabled=!n;
    }
    function changed(){
      reset(true);count();
      el('deviceTools').hidden=false;
      if(sending)status.textContent='Invio in corso. Verifica la ricevuta prima di proseguire.';
    }
    function all(value){
      if(sending)return;
      list.querySelectorAll('input').forEach(box=>{box.checked=value;});
      changed();
    }
    el('allNight').onclick=()=>all(true);
    el('noneNight').onclick=()=>all(false);
    slots.forEach((s,i)=>{
      const label=document.createElement('label'), box=document.createElement('input');
      box.type='checkbox'; box.checked=!saved||saved.has(i+1); box.value=i+1;
      box.onchange=changed;
      const clock=v=>String(v).replace(/^(\d\d:\d\d):00 /,'$1 ');
      const days=(plan.miniDays||plan.passengerDays)?.[strategy]?.[i];
      const date=days?days[0]+' ':'';
      const nextDay=days&&days[0]!==days[1]?days[1]+' ':'';
      const interval=direct||!mini?date+clock(s[2])+' – '+nextDay+clock(s[3]):s[2];
      const duration=direct?' · '+Math.round(s[1]-s[0])+' min':'';
      const progress=(direct||!mini)&&s[5]<1?' · parziale '+(s[5]<.001?'<0,1':Math.min(99.9,100*s[5]).toFixed(1).replace('.',','))+'% del residuo':'';
      if(mini)label.append(box,' '+interval+' · '+s[4]+duration+progress);
      else{
        const detail=document.createElement('span'), name=document.createElement('b'), timing=document.createElement('small');
        detail.className='bookingText';
        name.textContent='#'+(i+1)+' · '+s[4]+' · '+secText((s[1]-s[0])*60);
        timing.textContent=interval+progress;
        detail.append(name,timing);
        label.append(box,detail);
      }
      list.append(label);
    });
    count();
    if(!mini)SingularityDraft.bind(plan,job,strategy,request,list,changed);
    host.oninput=()=>{++gen;disarm();el('afterNight').hidden=true;status.textContent='';};
    function arm(value){
      token=value;
      const until=Date.now()+178000;
      el('nightArm').hidden=false;
      function countdown(){
        const left=Math.ceil((until-Date.now())/1000);
        if(left<=0){disarm();status.textContent='Conferma scaduta. Ripeti Check device.';return;}
        el('nightTimer').textContent='Conferma entro '+Math.floor(left/60)+':'+String(left%60).padStart(2,'0');
      }
      timer=setInterval(countdown,1000);countdown();
    }
    function lockUI(value){
      for(const id of ['nightHost','plansNight','recoverNight','probeNight','reviewNight','saveNight','openNight','copyNight','afterNight','fullNight','allNight','noneNight'])
        el(id).disabled=value;
      list.querySelectorAll('input').forEach(e=>{e.disabled=value;});
    }
    async function run(action){
      if(sending)return;
      const selected=Array.from(list.querySelectorAll('input:checked'),b=>+b.value);
      const commit=action==='sync';
      if(commit&&(!mini||!token||!consent.checked||send.disabled))return;
      if(action==='inspect'&&probe.disabled)return;
      const body={action,selected,strategy,job,file:el('nightFile').value,host:host.value.trim(),token,confirm:commit};
      if(action==='queue')body.timezone=plan.timezone||'UTC';
      if(mini&&body.host)lastHost=body.host;
      const current=++gen;
      disarm();
      el('afterNight').hidden=true;
      if(commit){sending=true;lockUI(true);}
      if(['open','files','preview','save'].includes(action)){
        probe.disabled=true;el('deviceTools').hidden=false;
      }
      if(!commit)el('saveNight').disabled=action==='open'||!selected.length;
      if(['open','files','preview'].includes(action))el('nightPreview').hidden=true;
      status.textContent=commit?'Invio e verifica. Lascia aperta la schermata…':'Controllo in corso…';
      try{
        const data=await request('night-files',body);
        if(current!==gen)return;
        if(!mini&&data.instrument)SingularityDraft.device(data);
        status.textContent=data.message||'';
        if(action==='queue'&&data.afterKey&&direct){
          el('afterNight').hidden=false;
          el('afterNight').onclick=()=>{if(current===gen)return replan(data.afterKey);};
        }
        if(data.files){
          el('nightFile').replaceChildren(...data.files.map(f=>new Option(f,f)));
          el('savedNights').hidden=!data.files.length;
          if(!data.files.length)status.textContent='Nessuna bozza salvata.';
        }
        if(data.restore){
          SingularityDraft.invalidateSelection();
          el('saveNight').disabled=false;
          list.querySelectorAll('input').forEach(b=>{b.checked=data.restore.includes(+b.value);});
          count();
        }
        if(data.text){
          el('nightPreview').hidden=false;el('nightText').value=data.text;el('nightText').scrollTop=0;
        }
        if(action==='preview'){
          el('deviceTools').hidden=false;el('savedNights').hidden=true;probe.disabled=false;
          status.textContent=data.count+' di '+slots.length+' blocchi · '+data.warnings+' da rivedere. Nessun invio.';
        }
        if(action==='inspect'&&mini&&data.token&&!document.hidden)arm(data.token);
      }catch(err){
        if(current===gen)status.textContent=commit?
          'Risposta non disponibile. Non ripetere l’invio. Usa Verifica ultimo invio. '+err.message:err.message;
      }finally{
        if(commit){
          sending=false;lockUI(false);
          if(current!==gen){probe.disabled=true;status.textContent='Schermata cambiata. Verifica ultimo invio prima di proseguire.';}
        }
      }
    }
    for(const [id,action] of Object.entries({passengerStatus:'passenger-status',reviewNight:'preview',saveNight:'save',openNight:'files',
        readNight:'open',plansNight:'queue',probeNight:'inspect',recoverNight:'recover',sendNight:'sync'}))
      el(id).onclick=()=>run(action);
    consent.onchange=()=>{send.disabled=!consent.checked||!token||sending;};
    el('copyNight').onclick=async()=>{
      const f=el('nightText');f.focus();f.select();
      try{await navigator.clipboard.writeText(f.value);if(!token)status.textContent='Scheda copiata.';}
      catch(_){if(!token)status.textContent='Seleziona Copia nel menu.';}
    };
  }
  document.addEventListener('visibilitychange',()=>{
    if(document.hidden&&!sending){
      if(token)el('nightStatus').textContent='Conferma sospesa. Ripeti Check device.';
      ++gen;disarm();el('afterNight').hidden=true;
    }
  });
  return {show,reset,job:null,extend};
})();
