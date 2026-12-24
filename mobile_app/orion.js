// Only the local process talks to Vaonis. No profile token or password storage.
const SingularityDraft = (() => {
  const el=id=>document.getElementById('orion'+id);
  let connection=null, pending=null, expiry=null, serial=0, busy=false;
  let detected=null, instruments=[], bindings=[], filterCodes={};
  const message=(text='',kind='')=>{
    el('Message').textContent=text;
    el('Message').dataset.result=kind;
  };
  function disarm(){
    pending=null;
    el('Approval').hidden=true;
    el('Consent').checked=false;
    el('ManualConsent').checked=false;
    el('ManualApproval').hidden=true;
    el('Trim').hidden=true;
    el('Create').disabled=true;
  }
  function invalidateSelection(){
    ++serial;
    disarm();
    message();
    el('Selected').textContent='';
    el('Skipped').hidden=true;
    el('Exclusions').textContent='';
  }
  function invalidate(){
    invalidateSelection();
    el('Card').hidden=true;
    el('ManualHint').hidden=!el('Manual').checked;
    el('Password').value='';
    el('Email').value='';
  }
  function forget(){
    clearTimeout(expiry);
    connection=null;
    disarm();
    el('Site').replaceChildren();
    el('Device').replaceChildren();
    el('Binding').replaceChildren();
    el('LinkNote').textContent='';
    el('Codes').textContent='';
    el('Filter').textContent='';
    instruments=[];bindings=[];filterCodes={};
    el('Other').value='';
    el('Resumable').checked=false;
    el('Count').textContent='';
    el('Report').replaceChildren();
    el('Account').hidden=true;
    el('Verify').hidden=true;
    el('Login').hidden=false;
    el('Email').value=el('Password').value='';
  }
  function populateDevices(){
    const names=new Set(instruments);
    if(detected)names.add(detected.instrument);
    const choices=Array.from(names, n=>new Option(n,n));
    if(names.size>1)choices.unshift(new Option('Scegli il Passenger…',''));
    choices.push(new Option('Inserisci nome Wi-Fi…','other'));
    el('Device').replaceChildren(...choices);
    if(detected)el('Device').value=detected.instrument;
    el('Device').onchange();
  }
  function device(data){
    if(data.instrument){
      detected={instrument:data.instrument,filter:data.mountedFilter};
      if(connection)populateDevices();
    }
  }
  function bind(plan,job,strategy,request,list,changed){
    el('Card').hidden=false;
    const baseName='AstroScope '+plan.date+' V2.6 ';
    const defaultName=()=>baseName+(el('Advanced').checked?'B':'A');
    el('Name').value=defaultName();
    const mode=plan.imaging.exposure.filter;
    const labels={astro:'No filter',cls:'CLS',dual:'Dual'};
    const codes={astro:'NONE',cls:'CLS',dual:'DUAL'};
    const filter=labels[mode]||'?';
    const deviceName=()=>el('Device').value==='other'?el('Other').value.trim():el('Device').value;
    const advanced=()=>el('Advanced').checked;
    const matches=()=>bindings.filter(b=>b.instrument===deviceName()&&b.mode===mode);
    el('Binding').onchange=()=>{
      invalidateSelection();
      const source=matches().find(b=>b.key===el('Binding').value);
      const live=detected?.instrument===deviceName()?detected.filter:null;
      const last={NONE:'No filter',DUAL:'Dual',CLS:'CLS'}[live]||live;
      el('Filter').textContent=(deviceName()||'Passenger')+' / '+filter+
        (last?' · ultima lettura: '+last:'');
      const observed=filterCodes[deviceName()]||{};
      el('Codes').textContent=Object.entries(labels).map(([m,title])=>
        title+': '+(observed[m]?.join(' · ')||'nessun riferimento')
      ).join('\n')+(observed.other?'\nAltri: '+observed.other.join(' · '):'')+
        '\nSono esclusi i piani con nome AstroScope.';
      const note=source?'Copia solo strumento e filtro. Valore nel profilo: '+source.code+'. ':
        'Codice nel profilo: '+codes[mode]+'. ';
      el('LinkNote').textContent=note+((source?source.sameAsV2:matches().some(b=>b.sameAsV2))?
        'Il profilo contiene un collegamento uguale alla V2. Per modificare il piano verifica che Singularity sia collegata al telescopio.':
        'Controlla strumento e filtro in Singularity prima di avviare.');
    };
    el('Device').onchange=el('Other').oninput=()=>{
      el('OtherLabel').hidden=el('Device').value!=='other';
      const choices=matches();
      const select=el('Binding');
      select.replaceChildren(new Option('Codice standard · '+codes[mode],''),
        ...choices.map(b=>new Option(b.name+' · '+b.date+' · '+b.code,b.key)));
      const preferred=choices.find(b=>b.code===JSON.stringify(codes[mode]));
      if(preferred)select.value=preferred.key;
      select.onchange();
    };
    el('Resumable').onchange=invalidateSelection;
    el('Generic').onchange=el('Advanced').onchange=()=>{
      invalidateSelection();
      if([baseName+'A',baseName+'B'].includes(el('Name').value))el('Name').value=defaultName();
      el('Generic').parentElement.classList.toggle('chosen',!advanced());
      el('Advanced').parentElement.classList.toggle('chosen',advanced());
      el('ModeHelp').textContent=advanced()?
        'Advanced observation · associa la bozza al nome Wi-Fi del Passenger e al filtro scelto in Setup.':
        'Nessun vincolo di strumento o filtro. Non crea acquisizioni multi-notte. Il piano resta nel profilo.';
      el('AdvancedFields').hidden=!advanced();
      if(!advanced())el('Resumable').checked=false;
      el('Resumable').disabled=!advanced();
    };
    el('Advanced').onchange();
    el('Device').onchange();
    const selected=()=>Array.from(list.querySelectorAll('input:checked'),box=>+box.value);
    const signature=()=>JSON.stringify([job,strategy,selected(),el('Name').value,el('Site').value,el('Manual').checked,
                                       advanced(),deviceName(),el('Binding').value,el('Resumable').checked]);
    el('Site').onchange=el('Name').oninput=invalidateSelection;
    el('Manual').onchange=()=>{
      invalidateSelection();
      el('ManualHint').hidden=!el('Manual').checked;
    };
    const approved=()=>pending && el('Consent').checked && (!pending.newManuals||el('ManualConsent').checked);
    el('Consent').onchange=el('ManualConsent').onchange=()=>{el('Create').disabled=!approved();};

    function report(data){
      const root=el('Report');
      root.replaceChildren();
      el('Count').textContent='Server Vaonis · '+data.count+(data.count===1?' piano':' piani')+' · '+new Date(data.checked).toLocaleTimeString();
      const heading=document.createElement('p');
      const issues=data.rows.filter(r=>r.issues.length);
      const diff=data.comparison, comparison=document.createElement('p');
      const previous=data.comparedWith?new Date(data.comparedWith).toLocaleTimeString():'';
      const info={first:'Prima lettura. Ripeti la diagnosi dopo aver aperto Singularity su un solo dispositivo.',
                  same:'Stessi ID e versioni della lettura delle '+previous+'.',
                  changed:'Variazioni dalla lettura delle '+previous+':',
                  ambiguous:'Confronto non disponibile: ID o versioni mancanti o duplicati.'};
      comparison.textContent=(diff.code?'Impronta libreria: '+diff.code+'\n':'')+
        [info[diff.state],...diff.changes].join('\n');
      comparison.className=diff.state==='ambiguous'?'amber':'accent';
      root.append(comparison);
      if(data.count){
        const save=document.createElement('button');
        save.textContent='Salva copia locale dei piani del server';
        save.onclick=()=>run('backup',data.snapshot);
        const note=document.createElement('small');
        note.id='orionBackupStatus';
        note.style.display='block';
        note.textContent='Solo questa lettura. Contiene dati personali. Non include le bozze rimaste solo sul telefono.';
        root.append(save,note);
      }
      heading.textContent='Generici: '+(data.modes.generic||0)+' · legati: '+(data.modes.linked||0)+
        (data.modes.inconsistent?' · da verificare: '+data.modes.inconsistent:'')+'\n'+
        (data.pairs.length?data.pairs.join('\n')+'\n':'')+
        'AstroScope: '+data.astroCount+' · altri: '+(data.count-data.astroCount)+'. '+
        (data.count===0?'Elenco del server vuoto.':issues.length?
        'Piani da controllare: '+issues.length+'.':'Nessuna anomalia rilevata nei campi controllati.')+
        (data.manualCheck?'':' Target manuali non verificabili.')+
        ' La lettura non conferma la sincronizzazione sul telefono.';
      root.append(heading);
      if(data.rows.some(row=>row.ticket)){
        const note=document.createElement('p');
        note.textContent='Prima prova Singularity sul Wi-Fi di casa. Se le bozze compaiono, non correggerle. I codici sono verificati sul client Android, non sul decoder iOS.';
        root.append(note);
      }
      const ok=document.createElement('details'), title=document.createElement('summary');
      ok.open=data.count<=8;
      title.textContent='Altri piani sul server ('+(data.rows.length-issues.length)+')';
      ok.append(title);
      for(const row of data.rows){
        const line=document.createElement('p');
        const type=row.mode==='linked'?'Legato'+(row.device?' · '+row.device:''):
          row.mode==='generic'?'Generico':'Collegamento da verificare';
        line.textContent=row.name+' · '+row.count+(row.count===1?' blocco':' blocchi')+'\n'+type+' · filtro '+row.filter;
        if(row.start)line.textContent+='\nInizio: '+new Date(row.start).toLocaleString()+' (ora dispositivo)';
        line.textContent+='\nID breve '+row.tag+' · versione '+row.versionTag;
        if(row.issues.length){
          line.className='amber';
          line.textContent+='\n'+row.issues.join(' · ');
        }
        (row.issues.length?root:ok).append(line);
        if(!row.ticket)continue;
        const panel=document.createElement('details'), caption=document.createElement('summary');
        caption.textContent='Correzione facoltativa · '+row.filter+' → '+row.replacement;
        const label=document.createElement('label'), box=document.createElement('input');
        label.className='choice';box.type='checkbox';
        label.append(box,'Autorizzo il backup locale e la modifica del filtro e della versione di “'+row.name+'” nel profilo. Nessuna cancellazione o attivazione.');
        const button=document.createElement('button');
        button.textContent='Correggi solo questa bozza';
        button.disabled=true;
        box.onchange=()=>{button.disabled=!box.checked;};
        button.onclick=()=>{if(box.checked&&!busy)run('repair',row.ticket);};
        panel.append(caption,label,button);root.append(panel);
      }
      if(data.rows.length>issues.length)root.append(ok);
      if(data.count&&diff.state!=='ambiguous')removalOptions(root,data);
    }

    function removalOptions(root,data){
      const panel=document.createElement('details'), title=document.createElement('summary');
      title.textContent='Gestisci rimozione dal server';
      const note=document.createElement('p');
      note.textContent='La rimozione può propagarsi a tutti i dispositivi. Chiudi Singularity sugli altri dispositivi. “Solo AstroScope” controlla il nome, non l’autore. La copia contiene tutti i piani del server, può sincronizzarsi su iCloud e non garantisce il ripristino.';
      const fields=document.createElement('fieldset');
      const review=document.createElement('button');
      const boxes=[];
      const picked=()=>boxes.filter(b=>b.checked).map(b=>b.value);
      const count=()=>{
        review.disabled=!picked().length;
        review.textContent='Verifica selezione e salva backup ('+picked().length+')';
      };
      for(const [text,match] of [['Solo AstroScope',r=>/^AstroScope\b/i.test(r.name)],
                                 ['Tutti',()=>true],['Nessuno',()=>false]]){
        const button=document.createElement('button');
        button.textContent=text;
        button.onclick=()=>{boxes.forEach((b,i)=>{b.checked=match(data.rows[i]);});count();};
        fields.append(button);
      }
      for(const row of data.rows){
        const label=document.createElement('label'), box=document.createElement('input');
        label.className='choice';box.type='checkbox';box.value=row.tag;box.onchange=count;
        boxes.push(box);
        label.append(box,row.name+' · '+row.tag+(row.start?' · '+new Date(row.start).toLocaleString():''));
        fields.append(label);
      }
      review.onclick=()=>run('prepare-removal',{snapshot:data.snapshot,selection:picked()});
      count();
      panel.append(title,note,fields,review);
      root.append(panel);
    }

    function removalReview(data){
      const root=el('Report');
      root.replaceChildren();
      const summary=document.createElement('p');
      summary.textContent='Backup locale verificato: '+data.backup+'\n\nDa eliminare dal profilo:\n'+
        data.labels.map(label=>'• '+label).join('\n')+'\n\nPiani che resteranno: '+data.remaining+'.';
      const label=document.createElement('label'), input=document.createElement('input');
      const phrase='ELIMINA '+data.names.length;
      input.autocomplete='off';input.spellcheck=false;
      label.append('Per confermare entro 3 minuti scrivi '+phrase+'. L’azione può propagarsi a tutti i dispositivi.',input);
      const remove=document.createElement('button'), cancel=document.createElement('button');
      remove.className='amber';remove.textContent='Elimina le bozze selezionate';remove.disabled=true;
      input.oninput=()=>{remove.disabled=input.value!==phrase;};
      remove.onclick=()=>{if(input.value===phrase&&!busy)run('remove',{ticket:data.ticket,phrase:input.value});};
      cancel.textContent='Annulla';cancel.onclick=()=>run('audit');
      root.append(summary,label,cancel,remove);
      root.scrollIntoView({block:'start'});
    }

    async function run(verb,ticket){
      if(busy)return;
      const trim=verb==='trim';
      const test=verb==='test';
      if(trim||test)verb='selection';
      const body={action:'orion-'+verb,connection,manual:el('Manual').checked};
      if(test)body.manual=false;
      if(verb==='repair')Object.assign(body,{confirm:true,ticket});
      if(verb==='backup')Object.assign(body,{confirm:true,snapshot:ticket});
      if(verb==='prepare-removal')Object.assign(body,ticket);
      if(verb==='remove')Object.assign(body,ticket,{confirm:true});
      if(['repair','create','remove','audit'].includes(verb))el('Report').replaceChildren();
      if(verb==='login'){
        body.email=el('Email').value.trim();
        body.password=el('Password').value;
        el('Password').value='';
      }
      if(verb==='selection'||verb==='review'||verb==='create'){
        Object.assign(body,{job,strategy,observatory:el('Site').value});
        if(verb==='review'&&!selected().length){
          message('Seleziona almeno un campo prima dell’anteprima.','error');
          return;
        }
        if(trim)body.selected=selected();
        if(verb!=='selection')Object.assign(body,{
          selected:selected(),name:el('Name').value.trim(),advanced:advanced(),
          instrument:advanced()?deviceName():null,binding:advanced()?el('Binding').value:null,
          resumable:advanced()&&el('Resumable').checked
        });
      }
      if(verb==='create'){
        if(!approved()||signature()!==pending.signature)return;
        body.confirm=true;
        body.confirmManual=el('ManualConsent').checked;
        body.ticket=pending.ticket;
        el('Verify').hidden=false;
      }
      const generation=++serial;
      disarm();
      busy=el('Fields').disabled=true;
      message(verb==='remove'?'Verifica e rimozione in corso. Non ripetere la richiesta…':
        verb==='create'?'Creazione e rilettura in corso. Non ripetere l’invio…':
        verb==='repair'?'Backup, correzione e rilettura in corso…':'Controllo in corso…');
      try{
        const result=await request('night-files',body);
        if(verb==='disconnect')forget();
        if(verb==='remove'){
          el('Verify').hidden=true;
          bindings=[];filterCodes={};instruments=[];
          populateDevices();
          el('Count').textContent='Ripeti la diagnosi per rileggere il server.';
          message(result.message,result.verified?'verified':'error');
          el('Message').scrollIntoView({block:'center'});
          return;
        }
        if(verb==='login'){
          connection=result.connection;
          el('Email').value='';
          el('Login').hidden=true;
          el('Account').hidden=false;
          el('Count').textContent='Profilo collegato · '+result.count+(result.count===1?' piano':' piani')+' al momento dell’accesso';
          el('Site').replaceChildren(...result.sites.map(s=>new Option(s.name,s.key)));
          if(result.sites.length>1)el('Site').prepend(new Option('Scegli osservatorio…','',true,true));
          instruments=result.instruments||[];
          bindings=result.bindings||[];
          filterCodes=result.filterCodes||{};
          populateDevices();
          clearTimeout(expiry);
          expiry=setTimeout(()=>{forget();message('Sessione locale scaduta. Accedi di nuovo.');},900000);
        }
        if(generation!==serial){
          if(verb==='create')message('Schermata cambiata. Rileggi ultimo invio prima di proseguire.','error');
          return;
        }
        if(verb==='audit'){report(result);message();return;}
        if(verb==='prepare-removal'){removalReview(result);message();return;}
        if(verb==='backup'&&el('BackupStatus')){
          el('BackupStatus').textContent=result.message;
          message();return;
        }
        if(verb==='repair'){
          el('Count').textContent='Profilo collegato · ripeti la diagnosi per aggiornare i dati';
          if(result.verified)el('Verify').hidden=true;
        }
        if(verb==='selection'){
          if(test){
            const first=result.allowed[0];
            if(!first){
              message('Nessun campo di catalogo compatibile. Prova un’altra strategia o sera. Selezione invariata.','error');
              return;
            }
            list.querySelectorAll('input').forEach(box=>{box.checked=+box.value===first;});
            el('Manual').checked=false;
            el('ManualHint').hidden=true;
            el('Resumable').checked=false;
            el('Generic').checked=true;
            el('Name').value=defaultName();
            el('Generic').onchange();
            changed();
            el('Selected').textContent='Prova A/B · #'+first+' · '+plan.schedules[strategy][first-1][4]+
              '. Crea A, poi seleziona B senza cambiare i blocchi. Nessun invio automatico.';
            return;
          }
          const ids=new Set(result.allowed);
          list.querySelectorAll('input').forEach(box=>{box.checked=ids.has(+box.value);});
          changed();
          el('Selected').textContent=ids.size ?
            ids.size+(ids.size===1?' campo preselezionato.':' campi preselezionati.')+' Verifica gli orari in anteprima.' :
            'Nessun campo compatibile. Prova un’altra strategia o una sera futura.';
          if(result.manualCount)el('Selected').textContent+=' Campi manuali: '+result.manualCount+'.';
          el('Skipped').hidden=!result.excluded.length;
          el('Skipped').open=!ids.size;
          el('SkipCount').textContent='Esclusi: '+result.excluded.length+' · motivi';
          el('Exclusions').textContent=result.excluded.join('\n');
          return;
        }
        message(result.message||'',result.verified===true?'verified':result.verified===false?'error':'');
        if(verb==='review'&&result.ticket){
          pending={ticket:result.ticket,signature:signature(),newManuals:result.newManuals};
          if(result.newManuals){
            el('ManualApproval').hidden=false;
            el('ManualText').textContent='Autorizzo la creazione dei nuovi target manuali elencati ('+result.newManuals+') nel profilo Vaonis.';
          }
          el('Approval').hidden=false;
        }
      }catch(error){
        if(verb==='disconnect')forget();
        if(verb==='remove'){
          message(error.message+' Rileggi la libreria prima di altre operazioni.','error');
          el('Message').scrollIntoView({block:'center'});
          return;
        }
        if(verb==='audit'&&generation===serial){
          el('Count').textContent='Lettura non riuscita. Nessun aggiornamento del confronto.';
          el('Report').querySelectorAll('details button').forEach(button=>button.disabled=true);
        }
        if(generation===serial||verb==='create')message(error.message,'error');
        if(generation===serial&&verb==='review'&&error.message.startsWith('Blocchi da rivedere:'))el('Trim').hidden=false;
      }finally{
        busy=el('Fields').disabled=false;
      }
    }
    for(const [button,verb] of Object.entries({Connect:'login',Disconnect:'disconnect',Select:'selection',Trim:'trim',Test:'test',
      Review:'review',Create:'create',Verify:'verify',Audit:'audit'}))el(button).onclick=()=>run(verb);
  }
  document.addEventListener('visibilitychange',()=>{
    if(document.hidden){
      el('Password').value='';
      if(el('Report').querySelector('input')){
        el('Report').replaceChildren();
        message('Conferme sospese. Ripeti la diagnosi per gestire le bozze.');
      }
      if(pending){disarm();message('Ripeti l’anteprima dopo il ritorno in AstroScope.');}
    }
  });
  return {bind,invalidate,invalidateSelection,device};
})();
