// No direct LAN requests from the page. A saved sheet is never a device order.
const NightFiles = (() => {
  const el = id => document.getElementById(id);
  let generation = 0, token = null;
  function disarm() {
    token = null;
    el('nightArm').hidden = true;
    el('nightConsent').checked = false;
    el('sendNight').disabled = true;
  }
  function reset() {
    generation++;
    disarm();
    for (const id of ['nightPreview','savedNights','deviceTools']) el(id).hidden = true;
    el('nightStatus').textContent = '';
  }
  function show(plan, strategy, slots, request) {
    reset();
    const mini = plan.scopeId === 'dwarf_mini';
    el('nightExport').hidden = !mini && plan.scopeId !== 'vespera_passenger';
    if (el('nightExport').hidden) return;
    const job = NightFiles.job;
    const list = el('bookings'), status = el('nightStatus'), host = el('nightHost');
    host.value = '';
    el('reviewNight').disabled = el('saveNight').disabled = !slots.length;
    el('recoverNight').hidden = !mini;
    el('nightHelp').textContent = mini ?
      'DWARFLAB → Schedule → Sync. Direct Mini sync is experimental: Alt/Az, single fields, manual gain, identifiable reference plan required. Keep this app open until verified.' :
      'Use Singularity → Plan My Night → Start plan. Device check reads status only. Verify the sky zone, filter and saved target.';
    list.replaceChildren();
    slots.forEach((s, i) => {
      const label = document.createElement('label'), box = document.createElement('input');
      box.type = 'checkbox';
      box.checked = true;
      box.value = i+1;
      box.onchange = () => { reset(); el('saveNight').disabled = false; };
      label.append(box, ' '+s[2]+' · '+s[4]);
      list.append(label);
    });
    host.oninput = () => { generation++; disarm(); status.textContent = ''; };
    async function run(action) {
      const selected = Array.from(list.querySelectorAll('input:checked'), b => +b.value);
      const sending = action === 'sync';
      if (sending && (!token || !el('nightConsent').checked)) return;
      const body = {action, selected, strategy, job, file:el('nightFile').value,
                    host:host.value.trim(), token, confirm:sending};
      const current = ++generation;
      disarm();
      if (['open','files','preview','save'].includes(action)) el('deviceTools').hidden = true;
      el('saveNight').disabled = action === 'open' || !slots.length;
      if (['open','files','preview'].includes(action)) el('nightPreview').hidden = true;
      status.textContent = sending ? 'Sending once. Keep this app open…' : 'Checking…';
      try {
        const data = await request('night-files',body);
        if (generation !== current) return;
        status.textContent = data.message || '';
        if (data.files) {
          el('nightFile').replaceChildren(...data.files.map(f => new Option(f,f)));
          el('savedNights').hidden = !data.files.length;
          if (!data.files.length) status.textContent = 'No saved nights in this project.';
        }
        if (data.restore) {
          el('saveNight').disabled = false;
          list.querySelectorAll('input').forEach(box => { box.checked = data.restore.includes(+box.value); });
        }
        if (data.text) {
          el('nightPreview').hidden = false;
          el('nightText').value = data.text;
        }
        if (action === 'preview') {
          el('deviceTools').hidden = false;
          el('savedNights').hidden = true;
          status.textContent = data.count+' of '+slots.length+' blocks selected · '+data.warnings+' to review. Not scheduled.';
        }
        if (data.token) {
          token = data.token;
          el('nightArm').hidden = false;
        }
      } catch (error) {
        if (generation === current) status.textContent = error.message +
          (sending ? ' Verify last receipt before any further attempt.' : '');
      }
    }
    for (const [id,action] of Object.entries({reviewNight:'preview', saveNight:'save',
      openNight:'files', readNight:'open', probeNight:'inspect', recoverNight:'recover', sendNight:'sync'}))
      el(id).onclick = () => run(action);
    el('nightConsent').onchange = e => { el('sendNight').disabled = !e.target.checked || !token; };
    el('copyNight').onclick = async () => {
      const field = el('nightText');
      field.focus(); field.select();
      try {
        await navigator.clipboard.writeText(field.value);
        status.textContent = 'Sheet copied.';
      } catch (_) { status.textContent = 'Sheet selected. Use Copy in the selection menu.'; }
    };
  }
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) { generation++; disarm(); }
  });
  return {show, reset, job:null};
})();
