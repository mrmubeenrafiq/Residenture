// Checks the language pages and currencies. Run: node tools/build_pages.js && node tools/test_languages.js
// Uses a small local copy of the site; the country, the exchange rates and the vault are stand-ins, nothing leaves this computer.
const fs = require('fs'), path = require('path'), http = require('http');
const chromium = process.env.DPN_BROWSER ? require(process.env.DPN_BROWSER) : require('playwright').chromium;
const { findPages } = require('./build_languages');
const ROOT = path.resolve(__dirname, '..'), L = ['fr', 'ar', 'zh', 'ru'], SITE = 'https://dubaipropertynest.com';
let pass = 0; const bad = [], ok = (n, c, x) => { if (c) pass++; else { bad.push(n + (x !== undefined ? ' -> ' + JSON.stringify(x).slice(0, 300) : '')); } };
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml' };
const RATE = { EUR: .25, SAR: 1.021103, CNY: 1.8, RUB: 22, INR: 25 };
let vault = [], rateCalls = 0, ratesDown = false;
const srv = http.createServer((q, r) => {
  const u = new URL(q.url, 'http://x'), json = o => { r.writeHead(200, { 'Content-Type': 'application/json' }); r.end(JSON.stringify(o)); };
  if (u.pathname === '/geo/') return json({ c: q.headers['x-test-country'] || '' });
  if (u.pathname === '/api/rates.php') { rateCalls++; const c = u.searchParams.get('c'); return json(ratesDown || !RATE[c] ? {} : { c, r: RATE[c], d: '26 Dec 2026' }); }
  if (u.pathname === '/api/vault.php') { let b = ''; q.on('data', x => b += x).on('end', () => { vault.push(JSON.parse(b)); json({ ok: 1 }); }); return; }
  const f = path.join(ROOT, decodeURIComponent(u.pathname), u.pathname.endsWith('/') ? 'index.html' : '');
  if (!TYPES[path.extname(f)] || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] }); fs.createReadStream(f).pipe(r);
});

function files(pages) {
  const has = new Set(pages), paths = u => { const p = u.split(/[?#]/)[0]; return /\.[a-z0-9]+$/i.test(p) ? fs.existsSync(path.join(ROOT, p)) : has.has(p) || L.some(l => p.startsWith(`/${l}/`) && has.has(p.slice(3))) || /^\/(vault|p|chat|subscribe)\//.test(p); };
  const digits = h => h.replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>|<!--lng-->[\s\S]*?<!--\/lng-->/g, '');
  for (const p of pages) {
    const en = fs.readFileSync(path.join(ROOT, p, 'index.html'), 'utf8');
    ok(`${p} EN has engine, button and 6 language links`, /dpn-i18n\.js\?v=/.test(en) && (en.match(/<details class="lng"/g) || []).length === 1 && (en.match(/rel="alternate" hreflang/g) || []).length === 6);
    ok(`${p} EN has no baked conversions`, !/class="fx/.test(en));
    for (const l of L) {
      const f = path.join(ROOT, l, p, 'index.html'); if (!fs.existsSync(f)) { ok(`${l}${p} exists`, false); continue; }
      const h = fs.readFileSync(f, 'utf8'), n = `/${l}${p}`;
      ok(n + ' lang', new RegExp(`<html[^>]*data-l="${l}"`).test(h) && (l !== 'ar' || /<html[^>]*dir="rtl"/.test(h)));
      ok(n + ' canonical', h.includes(`<link rel="canonical" href="${SITE}/${l}${p}">`));
      ok(n + ' alternates', [...L, 'en', 'x-default'].every(x => h.includes(`hreflang="${x}" href="${SITE}${L.includes(x) ? '/' + x : ''}${p}"`)));
      const links = [...digits(h).matchAll(/(?:href|data-ad)="(\/[^"\/][^"]*|\/)"/g)].map(m => m[1].replace(/&amp;/g, '&'));
      const dead = links.filter(u => !paths(u)); ok(n + ' links work', !dead.length, dead.slice(0, 3));
      const left = links.filter(u => { const q = u.split(/[?#]/)[0]; return q.endsWith('/') && has.has(q); }); ok(n + ' links stay in the language', !left.length, left.slice(0, 3));
      const src = [...h.matchAll(/<(?:script|link)[^>]*(?:src|href)="(\/i18n[^"?]*|\/js[^"?]*)/g)].map(m => m[1]).filter(x => !fs.existsSync(path.join(ROOT, x))); ok(n + ' files exist', !src.length, src);
      ok(n + ' WhatsApp number', [...h.matchAll(/wa\.me\/(\d+)/g)].every(m => m[1] === '971565879150'));
      ok(n + ' no long dash', !/[\u2014\u2015]/.test(digits(h).replace(/\u2014\u2014\u2014/g, '')) || /[\u2014\u2015]/.test(digits(en)));
    }
  }
}

// English words left in a translated text, once the names in i18n/keep.json, links and email addresses are taken out
const KEEP = JSON.parse(fs.readFileSync(path.join(ROOT, 'i18n/keep.json'), 'utf8')), rx = a => new RegExp('(?<![A-Za-z])(?:' + a.sort((x, y) => y.length - x.length).map(x => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')(?![A-Za-z])', 'gi');
const NAMES = rx([...KEEP.names, ...KEEP.typed]), FRN = rx([...KEEP.names, ...KEEP.typed, ...KEEP.places]);
const EN = /(?<![\p{L}-])(the|with|and|for|your|you|we|our|from|to|is|are|was|by|at|in|of|this|that|more|all|any|new|now|ready|view|see|home|homes|house|houses|bedrooms?|bathrooms?|prices?|sold|beds?|baths?|apartments?|townhouses?|villas for|mansions|land|plots?|offices?|street|road|city|village|town|beach(?!-volley)|park|call|open|close|search|choose|community|properties|property|handover|starting|request|availability|size|tap|click)(?!\p{L})/giu;
const english = (l, t) => { t = t.replace(/\S+@\S+|(?:https?:\/\/)?[a-z.]+\.com\S*/gi, ' ').replace(l === 'fr' ? FRN : NAMES, ' '); return (l === 'fr' ? t.match(EN) : t.match(/[A-Za-z]{2,}/g)) || []; };

(async () => {
  const pages = findPages(); files(pages);
  // translator: every number, price and date in the English text is still in the translation
  global.window = undefined; globalThis.DPN_BUILD = 1; require(path.join(ROOT, 'js/dpn-i18n.js')); const D = globalThis.DPNL;
  const src = Object.fromEntries(L.map(l => [l, JSON.parse(fs.readFileSync(path.join(ROOT, `i18n/src/${l}.json`), 'utf8'))]));
  for (const l of L) for (const g of ['site', 'projects']) for (const [k, v] of Object.entries(src[l][g])) {
    if (v === '=' || (l === 'zh' && /AED 200bn/.test(k) && /2000亿/.test(v))) continue; const t = s => [...new Set((s.match(/\{([a-cx]|[nmdqp]\d+)(?=[|}])/g) || []))].sort().join(), d = s => (s.replace(/\{[^}]*\}/g, '').match(/\d+/g) || []).sort().join();
    ok(`${l} "${k}" keeps its numbers`, t(k) === t(v) && d(k) === d(v), v);
  }
  const T = Object.fromEntries(L.map(l => [l, D.make(l, { ...src[l].projects, ...src[l].site })])), nb = s => s.replace(/\u00a0/g, ' ');
  ok('fr price', nb(T.fr.t('From AED 3,979,000')) === 'À partir de 3 979 000 AED', nb(T.fr.t('From AED 3,979,000')));
  ok('zh tab title', T.zh.t('Oceanz by Danube | Off-plan | Dubai Property Nest') === 'Oceanz，由Danube开发 | 期房 | Dubai Property Nest', T.zh.t('Oceanz by Danube | Off-plan | Dubai Property Nest'));
  ok('zh price', /3,979,000迪拉姆/.test(T.zh.t('From AED 3,979,000'))); ok('zh short price', /397万/.test(T.zh.t('AED 3.97M')), T.zh.t('AED 3.97M'));
  ok('ru date', nb(T.ru.t('Q4 2029')) === '4 кв. 2029'); ok('ar price', nb(T.ar.t('AED 3,979,000')) === '3,979,000 درهم');
  const msg = T.ru.url('https://wa.me/971565879150?text=' + encodeURIComponent('Nationality: Russia')); ok('WhatsApp text keeps English under the line', decodeURIComponent(msg).endsWith('———\nNationality: Russia'), decodeURIComponent(msg));

  { const e = D.make('en', {}); ok('AED 2 million is read as two million', /\ue0002000000f\ue001/.test(e.t('worth AED 2 million or more', 1)), e.t('worth AED 2 million or more', 1)); ok('fr million', nb(T.fr.t('AED 2 million')) === '2 M AED', T.fr.t('AED 2 million')); }
  ok('a visitor called Marina keeps the name', decodeURIComponent(T.zh.url('https://wa.me/971565879150?text=' + encodeURIComponent('Your name: Marina\nCommunity: Dubai Marina'))).includes('：Marina\n'));

  await new Promise(r => srv.listen(0, '127.0.0.1', r)); const base = 'http://127.0.0.1:' + srv.address().port, b = await chromium.launch();
  const open = async (u, { cc, tz = 'UTC', w = 390, ua, state } = {}) => { const c = await b.newContext({ viewport: { width: w, height: 844 }, timezoneId: tz, userAgent: ua, storageState: state, extraHTTPHeaders: cc ? { 'x-test-country': cc } : {} });
    await c.route(x => x.hostname !== '127.0.0.1', r => r.abort()); const p = await c.newPage(); p.errs = []; p.on('pageerror', e => p.errs.push(e.message)); await p.goto(base + u, { waitUntil: 'domcontentloaded' }); await p.waitForTimeout(1300); return p; };
  const at = p => new URL(p.url()).pathname + new URL(p.url()).search, one = (n, f) => f().catch(e => ok(n, false, e.message.split('\n')[0]));
  const go = (n, u, o, want) => one(n, async () => { const p = await open(u, o); ok(n, at(p) === want, at(p)); ok(n + ', no page errors', !p.errs.length, p.errs); await p.context().close(); });
  await Promise.all([
    go('France opens French', '/', { cc: 'FR' }, '/fr/'), go('Saudi opens Arabic', '/greenz/', { cc: 'SA' }, '/ar/greenz/'), go('China opens Chinese', '/off-plan/', { cc: 'CN' }, '/zh/off-plan/'),
    go('Russia opens Russian, campaign kept', '/greenz/?utm_source=vk&utm_campaign=x', { cc: 'RU' }, '/ru/greenz/?utm_source=vk&utm_campaign=x'),
    go('UAE stays English', '/', { cc: 'AE', tz: 'Asia/Dubai' }, '/'), go('Pakistan stays English', '/', { cc: 'PK', tz: 'Asia/Karachi' }, '/'), go('India stays English', '/greenz/', { cc: 'IN', tz: 'Asia/Kolkata' }, '/greenz/'),
    go('USA stays English', '/', { cc: 'US', tz: 'America/New_York' }, '/'), go('French phone in the UAE stays English', '/', { cc: 'AE', tz: 'Europe/Paris' }, '/'),
    go('Russian on a VPN opens Russian', '/', { cc: 'NL', tz: 'Europe/Moscow' }, '/ru/'), go('No country data, clock in Riyadh', '/', { tz: 'Asia/Riyadh' }, '/ar/'), go('No country data at all', '/', {}, '/'),
    go('Google is never moved', '/', { cc: 'FR', ua: 'Mozilla/5.0 (compatible; Googlebot/2.1)' }, '/'), go('Shared Arabic link stays Arabic in the UAE', '/ar/greenz/', { cc: 'AE' }, '/ar/greenz/')]);
  // Browsers may not machine-translate our own translations (Chrome turned the Chinese pages back into English), and must stay free to translate the English ones
  for (const p of pages) for (const l of ['', ...L]) { const f = path.join(ROOT, l, p, 'index.html'); if (!fs.existsSync(f)) continue; const h = fs.readFileSync(f, 'utf8'), on = /<meta name="google" content="notranslate">/.test(h) && /<html[^>]* translate="no" class="notranslate"/.test(h); ok(`/${l}${p} ${l ? 'is closed' : 'stays open'} to browser translation`, l ? on : !/notranslate|<html[^>]*translate=/.test(h)); }
  // Every language page as a visitor sees it, after loading and scrolling: no English left
  const todo = L.flatMap(l => pages.map(p => [l, p])), left = Object.fromEntries(L.map(l => [l, { pages: 0, texts: 0 }]));
  if (process.env.DPN_LEFT) for (const l of L) for (const h of ['#/properties/Penthouses', '#/properties/Mansions', '#/offplan/emaar', '#/c/business-bay/Apartments', '#/c/jumeirah-village-circle/']) todo.push([l, '/' + h]); else todo.push(...L.flatMap(l => ['/#/properties/Mansions', '/#/c/jumeirah-village-circle/'].map(p => [l, p])));
  await Promise.all([...Array(8)].map(async () => {
    const c = await b.newContext({ viewport: { width: 390, height: 844 } }); await c.route(x => x.hostname !== '127.0.0.1', r => r.abort()); let j;
    while ((j = todo.shift())) await one(`/${j[0]}${j[1]} opens`, async () => {
      const [l, u] = j, p = await c.newPage(); await p.goto(base + '/' + l + u, { waitUntil: 'domcontentloaded' }); await p.waitForTimeout(250);
      const t = await p.evaluate(async () => {
        document.querySelectorAll('details').forEach(d => { d.open = true; }); for (let y = 0; y < document.body.scrollHeight; y += 1200) { scrollTo(0, y); await new Promise(r => setTimeout(r, 8)); }
        const o = [document.title], w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); while (w.nextNode()) { const e = w.currentNode.parentElement; if (!e.closest('script,style,noscript,.lng,.fx,.fxn')) o.push(w.currentNode.data); }
        for (const a of ['alt', 'title', 'placeholder', 'aria-label']) document.querySelectorAll(`body [${a}]`).forEach(e => { if (!e.closest('.lng')) o.push(e.getAttribute(a)); });
        const d = document.querySelector('meta[name=description]'); if (d) o.push(d.content); return [...new Set(o.map(x => x.replace(/\s+/g, ' ').trim()))]; });
      const x = t.filter(s => english(l, s).length); if (x.length) { left[l].pages++; left[l].texts += x.length; }
      ok(`/${l}${u} has no English left`, !x.length, x.map(s => english(l, s).join(' ') + ' | ' + s)); await p.close(); });
    await c.close(); }));
  console.log('English left: ' + L.map(l => `${l} ${left[l].texts} texts on ${left[l].pages} pages`).join(', '));
  await one('owner mode', async () => { const p = await open('/?agent=on', { cc: 'FR', tz: 'Europe/Paris' }); ok('Owner copy mode is never moved', at(p).indexOf('/fr') < 0, at(p)); await p.context().close(); });
  await one('choice', async () => { const p = await open('/off-plan/greenz-by-danube/', { cc: 'FR' }); ok('starts French', at(p) === '/fr/off-plan/greenz-by-danube/', at(p));
    await p.click('.lng summary'); await p.click('.lng a[data-l=en]'); await p.waitForTimeout(1200); ok('one tap to English, same page', at(p) === '/off-plan/greenz-by-danube/', at(p));
    await p.goto(base + '/greenz/'); await p.waitForTimeout(1200); ok('English is remembered', at(p) === '/greenz/', at(p));
    await p.click('.lng summary'); await p.click('.lng a[data-l=zh]'); await p.waitForTimeout(1200); ok('and any other language', at(p) === '/zh/greenz/', at(p)); await p.context().close(); });
  const price = async (n, u, o, want, not) => one(n, async () => { const p = await open(u, o), t = nb(await p.evaluate(() => (document.querySelector('.pdpr') || document.querySelector('.tiles')).textContent)).replace(/[\u2066-\u2069\u200e\u200f\u202f]/g, m => m === '\u202f' ? ' ' : ''); ok(n, want.every(x => t.includes(x)) && !(not || []).some(x => t.includes(x)), t); await p.context().close(); });
  // the expected prices follow the price in index.html, so a corrected price does not break this check
  const P = +fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8').match(/n:'Greenz by Danube'[^\n]*?fp:'([\d,]+)'/)[1].replace(/,/g, '');
  const grp = (n, s) => String(n).replace(/\B(?=(\d{3})+$)/g, s), four = n => Number(n.toPrecision(4)), C = grp(P, ','), F = grp(P, ' '), usd = four(P / 3.6725), own = c => four(P * RATE[c]), lakh = n => { const t = String(n); return t.slice(0, -3).replace(/\B(?=(\d{2})+$)/g, ',') + ',' + t.slice(-3); };
  await Promise.all([
    price('USD and euro in France', '/fr/off-plan/greenz-by-danube/', { cc: 'FR' }, [F + ' AED', grp(usd, ' ') + ' $US', grp(own('EUR'), ' ') + ' €', 'Exchange Rate API']),
    price('USD and rouble in Russia', '/ru/off-plan/greenz-by-danube/', { cc: 'RU' }, [F + ' AED', grp(usd, ' ') + ' $', grp(own('RUB'), ' ') + ' ₽']),
    price('USD and riyal in Saudi', '/ar/off-plan/greenz-by-danube/', { cc: 'SA' }, [C + ' درهم', grp(usd, ',') + ' دولار', grp(own('SAR'), ',') + ' ريال']),
    price('USD and yuan in China', '/zh/off-plan/greenz-by-danube/', { cc: 'CN' }, [C + '迪拉姆', 'US$' + grp(usd, ','), '¥' + grp(own('CNY'), ',')]),
    price('USD and rupee in India', '/off-plan/greenz-by-danube/', { cc: 'IN' }, ['AED ' + C, '$' + grp(usd, ','), '₹' + lakh(own('INR'))]),
    price('only USD in the UAE', '/off-plan/greenz-by-danube/', { cc: 'AE' }, ['AED ' + C, '$' + grp(usd, ',')], ['Exchange Rate API', '·  '])]);
  ratesDown = true; await price('no rate: AED and USD only', '/fr/off-plan/greenz-by-danube/', { cc: 'FR' }, [F + ' AED', grp(usd, ' ') + ' $US'], ['€']); ratesDown = false;
  // the tab title stays translated after the page scripts have run, and after moving to another page
  for (const [l, u, a, b] of [['fr', '/fr/off-plan/', 'Sur plan', 'À propos'], ['ar', '/ar/communities/dubai-marina/', 'عقارات في دبي مارينا', null], ['ru', '/ru/off-plan/greenz-by-danube/', 'Greenz by Danube', null]]) await one(l + ' tab title', async () => { const p = await open(u, {}), sent = fs.readFileSync(path.join(ROOT, u, 'index.html'), 'utf8').match(/<title>([^<]*)/)[1].replace(/&nbsp;/g, '\u00a0');
    ok(l + ' tab title and search text', await p.title() === sent.trim() && sent.includes(a) && !/[Ff]ind apartments|Off-plan homes/.test(await p.evaluate(() => document.querySelector('meta[name=description]').content)), await p.title());
    if (b) { await p.evaluate(() => { location.hash = '#/about'; }); await p.waitForTimeout(500); ok(l + ' tab title on the next page', (await p.title()).includes(b), await p.title()); } await p.context().close(); });
  // forms: the vault still gets English field names and values
  for (const l of L) await one(l + ' ad form', async () => { vault = []; const p = await open(`/${l}/greenz/?utm_source=test&utm_campaign=c1`, {}); await p.evaluate(() => { window.__o = []; window.open = u => { window.__o.push(u); return null; }; });
    await p.evaluate(() => { const f = document.querySelector('form'); f.querySelectorAll('input:not([type=hidden])').forEach(i => { i.value = i.type === 'tel' ? '501234567' : 'Test Visitor'; }); f.querySelectorAll('select').forEach(s => { s.selectedIndex = Math.min(3, s.options.length - 1); s.dispatchEvent(new Event('change', { bubbles: true })); }); f.requestSubmit(); }).catch(() => {});
    await p.waitForTimeout(700); const a = (vault[0] || {}).a || {}, txt = Object.entries(a).filter(([k]) => k !== 'Name').flat().join(' ');
    ok(l + ' ad form saved in English', a.Name === 'Test Visitor' && a.Nationality && /^[\x00-\x7f]*$/.test(txt), vault); ok(l + ' ad form keeps campaign and landing page', /campaign=c1/.test(a.Campaign || '') && /greenz/.test(a['Landing page'] || ''), a); await p.context().close(); });
  await b.close(); srv.close();
  console.log(`${pass} checks passed, ${bad.length} failed`); bad.slice(0, 40).forEach(x => console.log('FAILED', x)); process.exit(bad.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
