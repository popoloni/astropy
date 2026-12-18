// Build links offline. Only the user's click leaves the local planner.
(() => {
  'use strict';
  const base = 'https://en.wikipedia.org/wiki/';
  // Use catalogue IDs before descriptive names. Some nicknames in the
  // catalogues are shared between several objects or describe part of one.
  const titles = new Map(Object.entries({
    M1:'Crab Nebula', M16:'Eagle Nebula', M31:'Andromeda Galaxy',
    M33:'Triangulum Galaxy', M42:'Orion Nebula', M45:'Pleiades', M51:'Whirlpool Galaxy',
    NGC1499:'California Nebula', NGC2237_44:'Rosette Nebula',
    NGC884_869:'Double Cluster', NGC6960:'Veil Nebula', NGC6992:'Veil Nebula',
    ACO1060:'Hydra Cluster', ACO3526:'Centaurus Cluster',
    BARNARD72:'Snake Nebula', BARNARD150:'Seahorse Nebula', COLLINDER399:'Collinder 399',
    E_NEBULA:'E Nebula', GRUS_QUARTET:'Grus Quartet', GUM39:'IC 2872',
    MELOTTE25:'Melotte 25', MELOTTE111:'Coma Star Cluster', POLARIS:'Polaris',
    RCW38:'RCW 38', RHO_OPH:'Rho Ophiuchi cloud complex',
    SIMEIS147:'Simeis 147', SIMEIS147SPAGHETTINEBULA:'Simeis 147',
    'SH2-140':'Sh 2-140', 'SH2-155':'Sh 2-155', 'SH2-170':'Sh 2-170'
  }));
  // These entries have no confirmed individual article. Use title lookup,
  // which can also find a future article or a mention in a catalogue list.
  const lookup = new Set([
    'IC1795','IC4685','IC4606','IC5068',
    'NGC1708','NGC1750','NGC2112','NGC2184','NGC2215','NGC2234','NGC2252',
    'NGC2318','NGC2358','NGC2396','NGC2409','NGC2428','NGC2448','NGC2482',
    'NGC2571','NGC2925','NGC3680','NGC5045','NGC5381','NGC5593','NGC6416',
    'NGC6568','NGC6625','NGC6726','NGC6728','NGC6793','NGC6991','NGC7039',
    'NGC7082','NGC7281','NGC7762'
  ]);
  function subject(target) {
    const first = target?.members?.length ? target.members[0] : target;
    return typeof first?.name === 'string' ? first.name.trim() : '';
  }
  function url(target) {
    const name = subject(target);
    if (!name) return '';
    const primary = name.split(/[/(]/,1)[0].trim();
    const id = primary.replace(/\s/g,'').toUpperCase().replace(/^MESSIER(?=\d)/,'M')
      .replace(/^(M|NGC|IC)0+(?=[1-9])/,'$1');
    const known = titles.get(id);
    if (known) return base + encodeURIComponent(known.replace(/ /g,'_'));
    const match = /^(M|NGC|IC)([1-9]\d*)$/.exec(id);
    if (match) {
      const [,prefix,number] = match;
      if (lookup.has(id)) return base + 'Special:Search?search=' + prefix + '%20' + number;
      if (prefix === 'M' && +number <= 110) return base + 'Messier_' + number;
      if (prefix === 'NGC' && +number <= 7840) return base + 'NGC_' + number;
      if (prefix === 'IC' && +number <= 5386) return base + 'IC_' + number;
    }
    // Unknown or custom names should never create arbitrary links.
    const query = name.replace(/^(Barnard|GUM|LDN)(\d+)/i, '$1 $2');
    return base + 'Special:Search?search=' + encodeURIComponent(query);
  }
  function link(target) {
    const href = url(target);
    if (!href) return '';
    const label = ('Wikipedia · ' + subject(target)).replace(/[&<>"']/g,
      c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'})[c]);
    return `<a class="wiki" data-wiki target="_blank" rel="noopener noreferrer" href="${href}" title="${label}" aria-label="${label}">Wikipedia</a>`;
  }
  window.Wiki = {url, link};
})();
