// Count trusted activations of the approved newsletter panels only.
// 30 calendar days in Tokyo. No browser storage, identifiers, query or referrer.
(() => {
  const start = Date.parse('2026-12-29T00:00:00+09:00');
  const end = Date.parse('2027-01-28T00:00:00+09:00');
  const target = document.querySelector('main .reader-invite .invite-action a');
  if (!target || location.origin !== 'https://japanirindex.com') return;
  const code = document.currentScript.dataset.panel;
  if (!/^(en|ja)-[a-z0-9-]+$/.test(code)) return;
  let last = 0;
  function count(event) {
    if (!event.isTrusted || event.defaultPrevented) return;
    if (event.button !== (event.type === 'auxclick' ? 1 : 0)) return;
    const now = Date.now();
    if (now < start || now >= end || now - last < 1500) return;
    last = now;
    // HEAD avoids transferring any content. Keep normal link navigation independent.
    fetch('/assets/invite-30d/' + code + '.txt', {
      method: 'HEAD', mode: 'same-origin', credentials: 'omit',
      referrerPolicy: 'no-referrer', cache: 'no-store', keepalive: true
    }).catch(() => {});
  }
  target.addEventListener('click', count);
  target.addEventListener('auxclick', count);
})();
