// Only the location button starts a request. The caller decides when to save.
(() => {
  'use strict';
  function deviceZone() {
    // Intl reports the device zone, which users can review before saving.
    // Avoid UTC offsets, which do not describe daylight saving transitions.
    try {
      const zone = Intl.DateTimeFormat().resolvedOptions().timeZone;
      if (zone && !/^[+-]/.test(zone)) return zone;
    } catch { /* Leave the time zone editable on older hosts. */ }
    return '';
  }

  function validPoint(latitude, longitude) {
    return Number.isFinite(latitude) && Math.abs(latitude) <= 90 &&
           Number.isFinite(longitude) && Math.abs(longitude) <= 180;
  }

  function zoneFor(latitude, longitude) {
    // The local boundary map is approximate near coasts and zone borders.
    // A remote site should never silently inherit the device's time zone.
    if (!validPoint(latitude, longitude) || typeof tzlookup !== 'function') return '';
    try { return tzlookup(latitude, longitude) || ''; }
    catch { return ''; }
  }

  function browserFix() {
    return new Promise((resolve, reject) => {
      const fail = code => {
        clearTimeout(deadline);
        const reason = code === 1 ? 'Location permission denied.' :
          code === 3 ? 'Location request timed out.' : 'Location unavailable in this browser.';
        reject(Error(reason + ' Enter coordinates manually.'));
      };
      // Permission prompts may outlive the browser's own position timeout.
      const deadline = setTimeout(() => fail(3), 20000);
      try {
        navigator.geolocation.getCurrentPosition(position => {
          clearTimeout(deadline);
          if (!position?.coords) return fail();
          const {coords, timestamp} = position;
          if (!Number.isFinite(timestamp) || Date.now() - timestamp > 30000) return fail(3);
          // Browser altitude uses the ellipsoid. Keep the site's sea-level height editable.
          resolve({latitude:coords.latitude, longitude:coords.longitude, accuracy:coords.accuracy});
        }, error => fail(error?.code), {maximumAge:0, enableHighAccuracy:true, timeout:15000});
      } catch { fail(); }
    });
  }

  async function fill() {
    const native = options.pythonista ? await request('geolocation', {}) : {native:false};
    const fix = native.native === false ? await browserFix() : native;
    const {latitude, longitude, accuracy} = fix;
    if (!validPoint(latitude, longitude) ||
        (accuracy != null && (!Number.isFinite(accuracy) || accuracy < 0))) {
      throw Error('Invalid GPS reading. Try again or enter coordinates manually.');
    }
    return {...fix, timezone:zoneFor(latitude, longitude) || deviceZone()};
  }

  window.GeoLocation = {fill, deviceZone, zoneFor};
})();
