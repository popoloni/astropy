/* Manage named viewpoints in the local planner. Nothing is written while browsing. */
window.Observatories = (() => {
  'use strict';
  const root = document.getElementById('observatories');
  const styles = document.createElement('style');
  styles.textContent = `
    #observatories { overflow-wrap:anywhere; padding-bottom:16px }
    #observatories h2 { font-size:21px; letter-spacing:-.4px }
    #observatories label { display:grid; min-width:0; gap:4px; align-content:start }
    #observatories textarea { width:100%; min-height:128px; -webkit-user-select:text; user-select:text }
    #observatories .obs-head { padding:8px 0 0 }
    #observatories .obs-head button { font-size:13px; padding-inline:11px }
    #observatories .obs-actions { display:flex; flex-wrap:wrap; gap:6px; margin-top:10px }
    #observatories .obs-actions button { padding:8px; flex:auto; font-size:13px }
    #observatories .obs-actions button:first-child { color:var(--accent) }
    #observatories .obs-danger { color:var(--red) }
    html[data-red] #observatories .obs-danger { color:var(--text); border-color:var(--dim) }
    #observatories .obs-cards { display:grid; gap:10px; margin-top:12px }
    #observatories .obs-cards .card { margin:0 }
    #observatories .obs-meta { font-size:13px; margin-top:6px }
    #observatories .obs-tag { font-size:12px; font-weight:500; color:var(--dim) }
    #observatories .obs-cta { margin-top:14px; width:100% }
    #observatories .obs-actions a { display:flex; align-items:center; justify-content:center;
      padding:8px 16px; border-radius:10px; text-decoration:none; font-size:14px; font-weight:600 }
    #observatories .obs-footer { display:flex; flex-wrap:wrap; gap:8px; margin-top:16px }
    #observatories .obs-footer button { flex:auto }
    #obsDirty { border-color:var(--gold) }
    #obsError, #obsInfo { margin-top:10px }
    #obsError:empty, #obsInfo:empty, #obsGPSStatus:empty { display:none }
    #obsGPS, #obsGPSStatus { grid-column:1/-1 }
    #obsGPS { color:var(--accent) }
    #obsFile { font-size:14px; padding:8px }
    @media(min-width:660px) {
      #observatories .obs-cards { grid-template-columns:repeat(2,minmax(0,1fr)) }
      #observatories .obs-site { grid-column:1/-1 }
      #observatories .obs-site .obs-actions { max-width:440px }
      #observatories .obs-cta { width:auto; padding-inline:28px }
    }
    @media(max-width:370px) {
      #observatories .obs-actions button { font-size:12px; padding-inline:5px }
      #observatories .obs-head button { padding-inline:7px }
      #observatories .obs-head h2 { font-size:18px }
      #observatories .grid { gap:9px }
    }`;
  document.head.append(styles);

  const labels = {site:'location', balcony:'balcony', position:'tripod position'};
  const title = s => s[0].toUpperCase()+s.slice(1);
  const maxBytes = 16 * 1024 * 1024;
  const message = '<p id="obsError" class="amber" role="alert"></p>';
  const cancel = '<button type="button" id="obsCancel">Cancel</button>';
  let locationId, balcony, position, busy, dirty, exportURL;
  const site = () => options.observatories[locationId];
  const current = () => ({location:locationId, balcony:balcony.id, position:position.id});

  function choose(id, positionId, balconyId) {
    locationId = id;
    const list = site().balconies;
    balcony = list.find(b => b.id===balconyId) ||
      list.find(b => b.positions.some(p => p.id===positionId)) || list[0];
    position = balcony.positions.find(p => p.id===positionId) || balcony.positions[0];
  }
  function releaseFile() {
    if (exportURL) URL.revokeObjectURL(exportURL);
    exportURL = null;
  }
  function screen(content, reset=true) {
    releaseFile();
    busy = dirty = false;
    root.innerHTML = content;
    if (reset) $('scrollPane').scrollTop = 0;
  }
  function error(text) {
    $('obsError').textContent = text;
    if (text) $('obsError').scrollIntoView({block:'nearest'});
  }
  function open(id, positionId) {
    choose(id, positionId);
    root.hidden = false;
    browse();
  }
  function close() {
    if (busy) return;
    if (dirty) return checkDraft(close);
    releaseFile();
    root.replaceChildren();
    finishObservatories(locationId, position.id);
  }

  function card(kind, canDelete, info='') {
    const tag = title(kind);
    const button = (action, text) =>
      `<button id="obs${text}${tag}" data-action="${action}" data-kind="${kind}"
       aria-label="${text} ${labels[kind]}" class="${action==='delete'?'obs-danger':''}">${text}</button>`;
    return `<div class="card obs-${kind}">
      <div class="row spread"><label class="over" for="obs${tag}">${title(labels[kind])}</label>
      ${kind==='site'&&!canDelete?'<span class="obs-tag">Built-in · protected</span>':''}</div>
      <select class="tools" id="obs${tag}"></select>
      ${info}
      <div class="obs-actions">
        ${button('create','Add')}${button('edit','Edit')}${button('duplicate','Duplicate')}
        ${canDelete?button('delete','Delete'):''}
      </div>
    </div>`;
  }
  function browse(info='', reset=true) {
    const s = site(), sky = options.exposure.sites[locationId];
    const meta = `<p class="obs-meta">${esc(+s.latitude.toFixed(5))}°, ${esc(+s.longitude.toFixed(5))}° ·
      ${esc(s.elevation??0)} m · ${esc(s.timezone)} · Bortle ${esc(sky.bortle)}
      ${sky.sqm!=null?' · SQM '+esc(sky.sqm):''}</p>`;
    screen(`<fieldset id="obsFields">
      <div class="row spread obs-head">
        <h2 id="obsTitle">Observatories</h2>
        <div class="row"><button id="obsImport">Import</button><button id="obsExport">Export</button></div>
      </div>
      <p class="accent" id="obsInfo" role="status">${esc(info)}</p>
      ${message}
      <div class="obs-cards">
        ${card('site', !s.protected, meta)}
        ${card('balcony', s.balconies.length>1)}
        ${card('position', balcony.positions.length>1)}
      </div>
      <button class="primary obs-cta" id="obsUse">Use this position</button>
      <p class="obs-meta">In Setup, choose the telescope and mount. Measure their view in Balcony → Opening.</p>
    </fieldset>`, reset);
    const rows = list => list.map(item => [item.id, item.name]);
    choices('obsSite', Object.entries(options.observatories).map(([id,s]) => [id, s.name]), locationId);
    choices('obsBalcony', rows(s.balconies), balcony.id);
    choices('obsPosition', rows(balcony.positions), position.id);
    const change = update => e => {
      const {id, value} = e.target, focused = document.activeElement===e.target;
      update(value);
      browse('',false);
      if (focused) $(id).focus({preventScroll:true});
    };
    $('obsSite').onchange = change(id => choose(id));
    $('obsBalcony').onchange = change(id => choose(locationId, null, id));
    $('obsPosition').onchange = e => choose(locationId, e.target.value);
    root.querySelectorAll('button[data-action]').forEach(button => {
      const {action, kind} = button.dataset;
      button.onclick = () => action==='delete' ? confirmRemoval(kind) : edit(action, kind);
    });
    $('obsUse').onclick = close;
    $('obsImport').onclick = importForm;
    $('obsExport').onclick = () => submit({kind:'site', action:'export'});
  }

  // Keep the draft in the DOM while the user decides whether to discard it.
  function checkDraft(next) {
    if (busy) return;
    if (!dirty) return next();
    if ($('obsDirty')) return $('obsDirty').scrollIntoView({block:'center'});
    $('obsFields').disabled = true;
    root.insertAdjacentHTML('afterbegin', `<div class="card" id="obsDirty" role="alert">
      <h3>Discard unsaved changes?</h3>
      <div class="obs-footer"><button id="obsDiscard">Discard</button>
      <button id="obsKeep" class="primary">Keep editing</button></div></div>`);
    $('obsDiscard').onclick = () => { dirty=false; next(); };
    $('obsKeep').onclick = () => { $('obsDirty').remove(); $('obsFields').disabled=false; };
    $('obsKeep').focus();
    $('obsDirty').scrollIntoView({block:'center'});
  }
  function changeForm(heading, fields, saveLabel, onSave) {
    screen(`<form class="card" id="obsForm" novalidate>
      <fieldset id="obsFields">
        <h2 id="obsTitle">${esc(heading)}</h2>
        <div class="grid tools">${fields}</div>
        ${message}
        <div class="obs-footer">${cancel}<button id="obsSave" class="primary" type="submit">${esc(saveLabel)}</button></div>
      </fieldset>
    </form>`);
    $('obsCancel').onclick = () => checkDraft(browse);
    $('obsForm').oninput = () => { dirty=true; error(''); };
    $('obsForm').onsubmit = event => {
      event.preventDefault();
      if (busy || $('obsFields').disabled || $('obsSave').disabled) return;
      try { onSave(); } catch (e) { error(e.message); }
    };
  }
  async function submit(command) {
    if (busy) return;
    const body = {...current(), ...command};
    busy = $('obsFields').disabled = true;
    error('');
    try {
      const result = await manageObservatory(body);
      if (command.action==='export') return exportForm(result.profile);
      choose(result.location, result.position);
      const outcome = {create:'added', edit:'saved', duplicate:'duplicated', delete:'deleted', import:'imported'};
      let info = title(labels[command.kind])+' '+outcome[command.action]+'.';
      if (command.action==='create') {
        if (command.kind==='site') info += ' New locations start with a full sky.';
        info += ' Check Balcony → Opening before planning.';
      }
      browse(info);
    } catch (e) {
      busy = $('obsFields').disabled = false;
      error(e.message);
    }
  }
  const itemName = kind => ({site:site(), balcony, position})[kind].name;
  function copyName(kind) {
    const rows = kind==='site' ? Object.values(options.observatories) :
      kind==='balcony' ? site().balconies : balcony.positions;
    const used = new Set(rows.map(item => item.name.toLowerCase()));
    const original = Array.from(itemName(kind));
    for (let n=1; ; n++) {
      const suffix = n===1 ? ' copy' : ' copy '+n;
      const candidate = original.slice(0, 64-suffix.length).join('').trimEnd()+suffix;
      if (!used.has(candidate.toLowerCase())) return candidate;
    }
  }
  function confirmRemoval(kind) {
    const scope = kind==='site' ? 'all its balconies and positions' :
      kind==='balcony' ? 'all its positions' : 'this position';
    screen(`<fieldset class="card" id="obsFields">
      <p class="over">${esc(site().name)}${kind==='position'?' · '+esc(balcony.name):''}</p>
      <h2 id="obsTitle">Delete ${esc(itemName(kind))}?</h2>
      <p class="tools">This permanently removes ${scope}, including every saved opening,
        edge check and log entry there. Cancel and export the location first to keep a backup.</p>
      ${message}
      <div class="obs-footer">${cancel}<button id="obsConfirm" class="obs-danger">Delete ${labels[kind]}</button></div>
    </fieldset>`);
    $('obsCancel').onclick = () => browse();
    $('obsConfirm').onclick = () => submit({kind, action:'delete'});
  }

  // Signed text also accepts a decimal comma on keyboards that don't show
  // a minus sign on the numeric keypad. Never turn a blank into latitude zero.
  function decimal(id) {
    const s = $(id).value.trim().replace('−','-').replace(',','.');
    return /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i.test(s) ? Number(s) : NaN;
  }
  function coordinate(key, low, high) {
    const value = decimal('obs'+key);
    if (!(value>=low && value<=high)) throw Error(key+' must be between −'+Math.abs(low)+' and '+high+'.');
    return value;
  }
  function siteFields(editing) {
    const s = editing ? site() : {elevation:0};
    const sky = editing ? options.exposure.sites[locationId] : {bortle:5};
    return `
      <button type="button" id="obsGPS">Use current location</button>
      <p class="full" id="obsGPSStatus" role="status"></p>
      <label>Latitude (°)<input id="obsLatitude" value="${esc(s.latitude??'')}" placeholder="45.5167" required></label>
      <label>Longitude (°)<input id="obsLongitude" value="${esc(s.longitude??'')}" placeholder="9.2167" required></label>
      <p class="full">Use negative degrees for south or west. Check the suggested time zone, especially near borders.</p>
      <label class="full">Time zone (IANA)
        <input id="obsTimezone" list="obsZones" autocomplete="off" autocapitalize="none" spellcheck="false"
          value="${esc(s.timezone??GeoLocation.deviceZone())}" placeholder="Europe/Rome" required>
      </label>
      <datalist id="obsZones"></datalist>
      <label>Elevation (m)<input id="obsElevation" value="${esc(s.elevation??0)}" required></label>
      <label>Bortle class<select id="obsBortle">${Array.from({length:9},(_,i)=>
        `<option value="${i+1}"${i+1===sky.bortle?' selected':''}>${i+1}</option>`).join('')}</select></label>
      ${sky.sqm!=null?`<p class="full amber">Measured SQM ${esc(sky.sqm)} overrides Bortle. Edit or clear it in Setup.</p>`:''}
      <p class="full">${editing?'Changes apply to every balcony here. Use Add for a different site.':
        'New locations start with a full sky. Measure your opening in Balcony after saving.'}</p>`;
  }
  function bindLocation() {
    const latitude = $('obsLatitude'), longitude = $('obsLongitude'), zone = $('obsTimezone');
    const gps = $('obsGPS'), hint = $('obsGPSStatus'), save = $('obsSave');
    const zones = new Set(['UTC', GeoLocation.deviceZone(), ...Object.values(options.observatories).map(s=>s.timezone)]);
    if (Intl.supportedValuesOf) {
      try { Intl.supportedValuesOf('timeZone').forEach(tz=>zones.add(tz)); } catch {}
    }
    for (const tz of zones) if (tz) $('obsZones').append(new Option(tz, tz));
    let manualZone = false, changes = 0;
    zone.oninput = () => { manualZone = Boolean(zone.value.trim()); changes++; };
    $('obsElevation').oninput = () => { changes++; };
    latitude.oninput = longitude.oninput = () => {
      changes++;
      if (manualZone) return;
      zone.value = GeoLocation.zoneFor(decimal('obsLatitude'),decimal('obsLongitude'));
      hint.textContent = zone.value ? 'Check the time zone suggested from your coordinates.' : 'Enter both coordinates or set the time zone manually.';
    };
    gps.onclick = async () => {
      const initial = changes;
      gps.disabled = save.disabled = true;
      hint.textContent = 'Finding your location…';
      error('');
      try {
        const fix = await GeoLocation.fill();
        if (!gps.isConnected) return;
        if (changes!==initial) {
          hint.textContent = 'Kept your manual changes. Tap again to use GPS.';
          return;
        }
        latitude.value = fix.latitude;
        longitude.value = fix.longitude;
        if (fix.elevation!=null) $('obsElevation').value=fix.elevation;
        if (!manualZone) zone.value = fix.timezone;
        dirty = true;
        hint.textContent = (fix.accuracy!=null ? 'Accuracy ±'+Math.round(fix.accuracy)+' m. ' : '')+
          'Check the time zone and elevation before saving.';
      } catch (e) {
        if (gps.isConnected) { hint.textContent=''; error(e.message); }
      } finally {
        gps.disabled = save.disabled = false;
      }
    };
  }
  function edit(action, kind) {
    const editing = action==='edit', duplicate = action==='duplicate';
    const name = editing ? itemName(kind) : duplicate ? copyName(kind) : '';
    const description = duplicate ? 'Copies the openings and imaging settings. Log entries and edge checks stay with the original.' :
      kind==='site' ? '' : site().name + (kind==='position'?' · '+balcony.name:'');
    const geography = kind==='site' && !duplicate;
    const fields = `
      ${description?`<p class="full">${esc(description)}</p>`:''}
      <label class="full">${title(labels[kind])} name<input id="obsName" value="${esc(name)}" required></label>
      ${geography?siteFields(editing):''}`;
    const verb = {create:'Add', edit:'Edit', duplicate:'Duplicate'}[action];
    changeForm(verb+' '+labels[kind], fields, 'Save '+(kind==='position'?'position':labels[kind]), () => {
      const values = {name:$('obsName').value.trim()};
      if (!values.name) throw Error('Enter a name.');
      if (geography) {
        Object.assign(values, {
          latitude:coordinate('Latitude',-90,90), longitude:coordinate('Longitude',-180,180),
          elevation:coordinate('Elevation',-500,9000), timezone:$('obsTimezone').value.trim(),
          bortle_index:Number($('obsBortle').value)
        });
        if (!values.timezone) throw Error('Enter a time zone such as Europe/Rome.');
      }
      submit({action,kind,values});
    });
    if (geography) bindLocation();
  }

  function importForm() {
    changeForm('Import location', `
      <p class="full">Restore all balconies, positions, openings and history as a new location.
      Matching names get a number. Existing locations stay unchanged.</p>
      <label class="full">Choose an AstroScope export
        <input type="file" id="obsFile" accept=".json,application/json,text/plain"></label>
      <label class="full">Or paste the exported JSON
        <textarea id="obsJSON" autocapitalize="none" spellcheck="false" rows="6"></textarea></label>`,
      'Import as new', () => {
        const profile = $('obsJSON').value.trim();
        if (new Blob([profile]).size > maxBytes/2) throw Error('Choose a file up to 8 MB.');
        try { JSON.parse(profile); }
        catch { throw Error('Check the JSON or choose a complete export file.'); }
        // Keep the original text so the server can reject duplicate keys.
        submit({action:'import',kind:'site',profile});
      });
    const picker = $('obsFile'), input = $('obsJSON'), save = $('obsSave');
    input.oninput = () => { picker.value = ''; save.disabled = false; };
    picker.onchange = async () => {
      const file = picker.files[0];
      if (!file) return;
      picker.disabled = input.disabled = save.disabled = true;
      error('');
      try {
        if (file.size > maxBytes/2) throw Error('Choose a file up to 8 MB.');
        const bytes = await file.arrayBuffer();
        input.value = new TextDecoder('utf-8', {fatal:true}).decode(bytes);
        save.disabled = false;
        if (input.isConnected) dirty = true;
      } catch (e) {
        picker.value = '';
        if (picker.isConnected) error(file.size>maxBytes/2 ? e.message : 'Cannot read this file. Paste the exported JSON instead.');
      } finally {
        // A failed read must never submit a previous file by mistake.
        picker.disabled = input.disabled = false;
      }
    };
  }
  function exportForm(profile) {
    screen(`<div class="card">
      <p class="over">Export location</p><h2 id="obsTitle">${esc(site().name)}</h2>
      <p class="tools">Includes precise coordinates, balconies, positions, telescope openings and history.
      Keep this file private.</p>
      <div class="obs-actions">
        <a id="obsDownload" class="primary" download="AstroScope-observatory.json" target="_blank" rel="noopener">Save JSON</a>
        <button id="obsCopy">Copy JSON</button>
      </div>
      <label class="tools">If saving is unavailable, copy this text to a file.
        <textarea id="obsJSON" readonly spellcheck="false" rows="7"></textarea>
      </label>
      <p id="obsInfo" role="status" class="accent"></p>
      <button class="obs-cta" id="obsCancel">Done</button>
    </div>`);
    const output = $('obsJSON'), hint = $('obsInfo');
    output.value = JSON.stringify(profile);
    const file = new Blob([output.value], {type:'application/json'});
    try {
      exportURL = URL.createObjectURL(file);
      $('obsDownload').href = exportURL;
    } catch {
      $('obsDownload').hidden = true;
    }
    $('obsCopy').onclick = async () => {
      try {
        await navigator.clipboard.writeText(output.value);
        hint.textContent = 'Copied. Save the text in a private file.';
      } catch {
        output.focus();
        output.select();
        output.setSelectionRange(0, output.value.length);
        hint.textContent = 'Touch and hold the selected text, then choose Copy.';
      }
    };
    $('obsCancel').onclick = () => browse();
  }

  root.addEventListener('keydown', event => {
    if (event.key!=='Escape' || busy) return;
    event.preventDefault();
    const back = $('obsKeep') || $('obsCancel');
    if (back) back.click();
    else close();
  });
  return {open,close};
})();
