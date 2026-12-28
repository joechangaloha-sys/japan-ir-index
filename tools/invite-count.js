// Temporary, aggregate source attribution. Only panel activations send a count.
(() => {
  const start = Date.parse('2026-12-29T00:00:00+09:00');
  const end = Date.parse('2027-01-28T00:00:00+09:00');
  if (location.origin !== 'https://japanirindex.com' || window.top !== window) return;
  const key = 'invitation-source-20261229';
  const ttl = 30 * 60 * 1000;
  function clear() {
    try { sessionStorage.removeItem(key); } catch {}
  }
  const loaded = Date.now();
  if (loaded < start || loaded >= end) {
    if (loaded >= end) clear();
    return;
  }
  // Only return one of these public categories. Never return arbitrary link text.
  const channels = 'google bing yahoo baidu other-search x linkedin facebook instagram note substack email chatgpt other-ai partner other-social other-referral internal unknown'.split(' ');
  function fromHost(h) {
    const site = d => h === d || h.endsWith('.' + d);
    if (site(location.hostname.replace(/^www\./, ''))) return 'internal';
    if (['google.com','google.co.jp','google.com.hk','google.co.uk','google.com.tw','google.co.kr','google.com.sg','google.ca','google.de','google.fr'].some(site)) return 'google';
    if (site('bing.com')) return 'bing';
    if (site('yahoo.co.jp') || site('yahoo.com')) return 'yahoo';
    if (site('baidu.com')) return 'baidu';
    if (['duckduckgo.com','naver.com','yandex.ru','sogou.com','ecosia.org','search.brave.com'].some(site)) return 'other-search';
    if (site('t.co') || site('twitter.com') || site('x.com')) return 'x';
    if (site('linkedin.com') || site('lnkd.in')) return 'linkedin';
    if (site('facebook.com') || site('fb.com')) return 'facebook';
    if (site('instagram.com')) return 'instagram';
    if (site('note.com')) return 'note';
    if (site('substack.com') || site('substackcdn.com')) return 'substack';
    if (site('chatgpt.com') || site('chat.openai.com')) return 'chatgpt';
    if (['claude.ai','perplexity.ai','gemini.google.com','copilot.microsoft.com','deepseek.com'].some(site)) return 'other-ai';
    if (site('japanirindex.com') || site('chinajapandeals.com')) return 'partner';
    if (['weibo.com','weixin.qq.com','line.me','reddit.com','threads.net','bsky.app','youtube.com'].some(site)) return 'other-social';
    return 'other-referral';
  }
  function incoming() {
    const tags = new URLSearchParams(location.search);
    const src = (tags.get('utm_source') || '').toLowerCase();
    const medium = (tags.get('utm_medium') || '').toLowerCase();
    if (['google','bing','yahoo','baidu','x','linkedin','facebook','instagram','note','substack','chatgpt','email'].includes(src)) return src;
    if (src === 'twitter') return 'x';
    if (src === 'chatgpt.com') return 'chatgpt';
    if (['email','newsletter','e-mail'].includes(medium)) return 'email';
    if (['social','social-media'].includes(medium) && !document.referrer) return 'other-social';
    if (!document.referrer) return 'unknown';
    try {
      const url = new URL(document.referrer);
      if (!['http:','https:'].includes(url.protocol)) return 'unknown';
      if (['mail.google.com','outlook.live.com','outlook.office.com','mail.yahoo.co.jp','mail.yahoo.com'].includes(url.hostname)) return 'email';
      if (url.hostname === 'gemini.google.com') return 'other-ai';
      return fromHost(url.hostname.replace(/\.$/, ''));
    } catch { return 'unknown'; }
  }

  // Never extend the original deadline on an internal hop or a refresh.
  function read(now) {
    try {
      const [category, until] = JSON.parse(sessionStorage.getItem(key));
      if (channels.includes(category) && Number.isFinite(until) &&
          until > now && until <= Math.min(now + ttl, end)) return [category, until];
    } catch {}
    clear();
    return null;
  }
  const entry = incoming();
  const reload = window.performance?.getEntriesByType?.('navigation')?.[0]?.type === 'reload';
  const previous = entry === 'internal' || reload ? read(loaded) : null;
  const source = previous ? previous[0] : reload ? 'unknown' : entry;
  const expiry = previous ? previous[1] : Math.min(loaded + ttl, end);
  if (!previous) {
    clear();
    if (!reload && entry !== 'internal' && entry !== 'unknown') {
      try { sessionStorage.setItem(key, JSON.stringify([entry, expiry])); } catch {}
    }
  }
  // A background tab may suspend timers. Always enforce expiry when reading too.
  setTimeout(() => { read(Date.now()); }, Math.max(0, expiry - Date.now()));
  window.addEventListener('pageshow', e => { if (e.persisted) read(Date.now()); });
  const code = document.currentScript?.dataset.panel;
  if (!code || !/^(en|ja)-[a-z0-9-]+$/.test(code)) return;
  const target = document.querySelector('main .reader-invite .invite-action a');
  if (!target) return;
  let last = 0;
  function count(event) {
    if (!event.isTrusted || event.defaultPrevented) return;
    if (event.button !== (event.type === 'auxclick' ? 1 : 0)) return;
    const now = Date.now();
    if (now < start || now >= end || now - last < 1500) return;
    last = now;
    const label = now < expiry ? source : 'unknown';
    fetch('/assets/invite-30d/' + label + '/' + code + '.txt', {
      method: 'HEAD', mode: 'same-origin', credentials: 'omit',
      referrerPolicy: 'no-referrer', cache: 'no-store', keepalive: true
    }).catch(() => {});
  }
  target.addEventListener('click', count);
  target.addEventListener('auxclick', count);
})();
