// Languages and currencies: makes /fr/ /ar/ /zh/ /ru/ copies of every page from the finished English pages.
// Called by build_pages.js on every push. Can also run alone after an English page changed:  node tools/build_languages.js
//   Words:    i18n/src/<lang>.json   ("site" = shared pages and forms, "projects" = project page texts)
//   Engine:   js/dpn-i18n.js         (the same file translates in the visitor's browser)
//   Output:   /<lang>/<page>/index.html, i18n/<lang>.js, i18n/gen/*, sitemap.xml, i18n/missing.txt (English texts that still need translating)
// A page where more than 15% of the texts have no translation is left out for that language, so nobody sees a half-translated page.
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const ROOT = path.resolve(__dirname, '..'), SITE = 'https://dubaipropertynest.com';
const LANGS = { fr: { n: 'Français', h: 'fr', tag: 'fr', loc: 'fr_FR', s: 'FR' }, ar: { n: 'العربية', h: 'ar', tag: 'ar', loc: 'ar_SA', s: 'ع' }, zh: { n: '中文', h: 'zh', tag: 'zh-CN', loc: 'zh_CN', s: '中' }, ru: { n: 'Русский', h: 'ru', tag: 'ru', loc: 'ru_RU', s: 'RU' } };
// Folders that are not translated here: tools and files, the owner's board, and /guides/ (each guide is written for one country already).
const SKIP_DIRS = /^(\..*|vault|tools|api|js|geo|i18n|subscribe|guides|dpn-images|dpn-video|lands-cards|node_modules|fr|ar|zh|ru)$/;
const MAX_MISSING = 0.15;
const hash = s => crypto.createHash('sha1').update(s).digest('hex').slice(0, 10);
const read = f => fs.readFileSync(path.join(ROOT, f), 'utf8');
const write = (f, s) => { const p = path.join(ROOT, f); fs.mkdirSync(path.dirname(p), { recursive: true }); if (!fs.existsSync(p) || fs.readFileSync(p, 'utf8') !== s) fs.writeFileSync(p, s); };

function findPages(dir = '', out = []) {
  for (const d of fs.readdirSync(path.join(ROOT, dir), { withFileTypes: true })) {
    if (d.isDirectory()) { if (dir || !SKIP_DIRS.test(d.name)) findPages(path.join(dir, d.name), out); }
    else if (d.name === 'index.html') out.push(dir === '' ? '/' : '/' + dir.split(path.sep).join('/') + '/');
  }
  return out;
}

const CSS = `.lng.lng{background:none;border:0;border-radius:0;padding:0;margin:0}.lng{position:relative;font:600 13px/1 Montserrat,Arial,sans-serif;z-index:61}.lng summary{display:flex;align-items:center;gap:6px;list-style:none;cursor:pointer;color:#223777;padding:0 10px;height:36px;border:1px solid #223777;border-radius:2px;white-space:nowrap}.lng summary::-webkit-details-marker{display:none}.lng summary svg{width:15px;height:15px;fill:none;stroke:currentColor;stroke-width:1.5}.lng summary:focus-visible{outline:2px solid #D4A017;outline-offset:2px}.lng div{position:absolute;top:calc(100% + 6px);inset-inline-end:0;min-width:148px;background:#fff;border-inline-start:3px solid #D4A017;box-shadow:0 10px 30px rgba(14,20,45,.2);padding:6px 0}.lng a{display:block;padding:12px 16px;color:#223777;text-decoration:none;font-weight:500;font-size:14px;letter-spacing:0;text-align:start}.lng a:hover,.lng a.on{background:#F5F1E8}.lng a.on{font-weight:700}`
  + `header:not(.top)>.lng{position:absolute;inset-inline-end:3.5vw;top:22px;z-index:45}header:not(.top){position:relative}@media(min-width:1320px){header:not(.top)>.lng{position:relative;inset:auto;margin-inline-start:18px;flex:none}header:not(.top)>nav{margin-inline-start:auto}header nav>*,header nav a{white-space:nowrap}}@media(min-width:1320px) and (max-width:1439px){header:not(.top)>nav{column-gap:14px}header:not(.top)>nav a{letter-spacing:0;font-size:13px}header:not(.top)>nav a.cta{padding:10px 14px;margin-inline-start:0}}@media(max-width:820px){header:not(.top)>.lng{inset-inline-end:auto;inset-inline-start:11.3vw;top:auto;bottom:13px}header:not(.top)>.lng summary{height:30px;padding:0 8px;gap:5px;font-size:12px}header:not(.top)>.lng summary svg{width:13px;height:13px}header:not(.top)>.lng div{inset-inline-end:auto;inset-inline-start:0}}`
  + `.scrhint svg{flex:none}.tiles>*,.top~* li{min-width:0}.tile b{overflow-wrap:anywhere}.top .lng summary{color:#fff;border-color:rgba(255,255,255,.6);border-radius:6px;height:auto;padding:9px 10px;font-size:.85rem;line-height:1.35}@media(max-width:600px){.top{position:relative}.top .lng{position:absolute;top:calc(100% + 10px);inset-inline-end:12px}.scrhint svg{flex:none}.tiles>*,.top~* li{min-width:0}.tile b{overflow-wrap:anywhere}.top .lng summary{background:rgba(20,32,74,.82);border-color:rgba(255,255,255,.75);padding:7px 10px}}`
  + `.fx{letter-spacing:.01em;text-transform:none;font-size:.8em;font-weight:500;color:#4A4A4A;white-space:normal;unicode-bidi:isolate}.fxb{display:block;margin-top:3px;font-size:13px;line-height:1.4;font-family:Montserrat,Arial,sans-serif}.tile .fxb{color:#fff;font-size:11px;letter-spacing:0}.pm .fxb,.cta .fx,.hero .sub .fx{color:inherit}.fxn{display:block;font:400 12px/1.5 Montserrat,Arial,sans-serif;color:#4A4A4A;margin-top:8px}.fxn a{color:inherit;text-decoration:underline}.tiles+.fxn{color:rgba(255,255,255,.85)}`;
// Per-language type rules. Arabic letters must never be letter-spaced (it breaks the joins).
const LCSS = {
  ar: `.lrv:after{transform:scaleX(-1)}.pdpl:after{left:29px!important;right:auto!important;border-width:14px 0 14px 22px!important;border-color:transparent transparent transparent #fff!important}svg{direction:ltr}*{letter-spacing:0!important}header nav a,header nav button{font-size:15px!important}h1,h2,h3{line-height:1.35!important}.lab,.tile small{font-size:13px!important}.wm i,.pwm i,.ftg,.tvbrand span,.lgm{direction:ltr}.ddb::after,.lnk{letter-spacing:0}input[type=tel],input[type=email]{direction:ltr;text-align:right}`,
  zh: `.lab{letter-spacing:.1em!important;font-size:12px}h1,h2,h3{line-height:1.3!important;font-weight:500}`,
  ru: `.lab{letter-spacing:.12em!important}.btn{letter-spacing:.06em!important}h1{overflow-wrap:break-word}@media(min-width:1440px) and (max-width:1599px){header:not(.top)>nav{column-gap:16px}header:not(.top)>nav a{letter-spacing:0;font-size:13px}header:not(.top)>nav a.cta{padding:10px 16px}}`,
  fr: `.lab{letter-spacing:.16em!important}.btn{letter-spacing:.1em!important}@media(min-width:1440px) and (max-width:1599px){header:not(.top)>nav{column-gap:16px}header:not(.top)>nav a{letter-spacing:0;font-size:13px}header:not(.top)>nav a.cta{padding:10px 16px}}`
};
// The stand-alone project pages have their own small top bar, tiles and fixed bottom buttons, so longer words need less room there.
const ADCSS = {
  ar: `.scrhint{white-space:normal;width:max-content;max-width:calc(100vw - 32px)}`,
  zh: `.top .btn{white-space:nowrap}.tile{padding:12px 4px}.tile b{font-size:clamp(.7rem,3.1vw,1rem);word-break:keep-all}`,
  ru: `.tile{padding:12px 6px}.tile small{font-size:clamp(.5rem,2.3vw,.62rem);letter-spacing:0;overflow-wrap:anywhere}.tile b{font-size:clamp(.8rem,3.7vw,1rem)}.scrhint{white-space:normal;width:max-content;max-width:calc(100vw - 32px);font-size:12px}.sticky .btn{font-size:.85rem;text-align:center;padding:10px 8px}@media(max-width:600px){.top .btn{font-size:.72rem;padding:9px 8px}.top .call{gap:6px}}h1,h2,li,p{overflow-wrap:anywhere;hyphens:auto}`,
  fr: `.tile{padding:12px 6px}.tile small{font-size:.62rem;letter-spacing:.03em;overflow-wrap:anywhere}.tile b{font-size:clamp(.78rem,3.7vw,1rem)}.scrhint{white-space:normal;width:max-content;max-width:calc(100vw - 32px);font-size:12px}.sticky .btn{font-size:.85rem;text-align:center;padding:10px 8px}@media(max-width:600px){.top .btn{font-size:.76rem;padding:9px 9px}.top .call{gap:6px}}h1,h2,li,p{overflow-wrap:anywhere;hyphens:auto}`
};
const FONT = { ar: ["Montserrat,Tajawal", "'Cormorant Garamond','Markazi Text'"], zh: ["Montserrat,'PingFang SC','Hiragino Sans GB','Microsoft YaHei','Noto Sans SC'", "'Cormorant Garamond','PingFang SC','Hiragino Sans GB','Microsoft YaHei','Noto Sans SC'"] };
const GLOBE = '<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.6"/><path d="M1.4 8h13.2M8 1.4c4.4 4.2 4.4 9 0 13.2M8 1.4c-4.4 4.2-4.4 9 0 13.2"/></svg>';
const menu = (p, cur, has) => `<details class="lng" translate="no"><summary aria-label="Language: English, Français, العربية, 中文, Русский">${GLOBE}<span>${cur === 'en' ? 'EN' : LANGS[cur].s}</span></summary><div><a data-l="en" lang="en" hreflang="en" href="${p}"${cur === 'en' ? ' class="on"' : ''}>English</a>${Object.keys(LANGS).filter(has).map(l => `<a data-l="${l}" lang="${LANGS[l].tag}" hreflang="${LANGS[l].h}" href="/${l}${p}"${cur === l ? ' class="on"' : ''}>${LANGS[l].n}</a>`).join('')}</div></details>`;
const headBlock = (p, cur, has, v, ad) => `<!--i18n-->${cur === 'en' ? '' : '<meta name="google" content="notranslate">'}<link rel="alternate" hreflang="en" href="${SITE}${p}">${Object.keys(LANGS).filter(has).map(l => `<link rel="alternate" hreflang="${LANGS[l].h}" href="${SITE}/${l}${p}">`).join('')}<link rel="alternate" hreflang="x-default" href="${SITE}${p}"><style>${CSS}${(ad && cur !== 'ar' && cur !== 'zh' ? '' : LCSS[cur]) || ''}${ad && ADCSS[cur] || ''}</style>${cur === 'en' ? '' : `<script src="/i18n/${cur}.js?v=${v[cur]}"></script>`}<script src="/js/dpn-i18n.js?v=${v.engine}"></script><!--/i18n-->`;

// Put the language button and the head block into a finished page (safe to run again and again).
function dress(html, p, cur, has, v) {
  html = html.replace(/<!--i18n-->[\s\S]*?<!--\/i18n-->\n?/g, '').replace(/<!--lng-->[\s\S]*?<!--\/lng-->/g, '');
  if (!/<link rel="canonical"/.test(html)) throw new Error('No canonical link on ' + p);
  // Browsers must not machine-translate our own translations: Chrome set to English turned the Chinese pages back into English (Dec 27, 2026). English pages stay open to it.
  if (cur !== 'en') html = html.replace(/<html\b([^>]*)>/, (_, a) => `<html${a.replace(/ (?:translate|class)="[^"]*"/g, '')} translate="no" class="notranslate">`);
  html = html.replace(/<\/head>/, () => headBlock(p, cur, has, v, /<div class="call">/.test(html)) + '\n</head>');
  if (!Object.keys(LANGS).some(has)) return html;
  const m = '<!--lng-->' + menu(p, cur, has) + '<!--/lng-->';
  if (/<nav id="nav"[^>]*><\/nav>/.test(html)) return html.replace(/<nav id="nav"[^>]*><\/nav>/, x => x + m);
  if (/<div class="call">/.test(html)) return html.replace('<div class="call">', x => x + m);
  return html.replace(/<\/header>/, x => m + x);
}

async function buildLanguages(browser) {
  let rtl; try { rtl = require('rtlcss'); } catch (e) { throw new Error('Run: npm install --no-save rtlcss'); }
  const pages = findPages().sort().filter(p => /<link rel="canonical"/.test(read(path.join('.', p, 'index.html'))) || console.log('Not translated, no canonical link: ' + p)), dict = {}, flat = {}, v = { engine: hash(read('js/dpn-i18n.js')) };
  for (const l in LANGS) { dict[l] = JSON.parse(read(`i18n/src/${l}.json`)); flat[l] = Object.assign({}, dict[l].projects, dict[l].site); }
  const tab = await browser.newPage(); await tab.goto('about:blank');
  await tab.evaluate(() => { window.DPN_BUILD = 1; }); await tab.addScriptTag({ content: read('js/dpn-i18n.js') });
  await tab.evaluate(d => { window.DICT = d; }, flat);
  const strip = h => h.replace(/<!--i18n-->[\s\S]*?<!--\/i18n-->\n?/g, '').replace(/<!--lng-->[\s\S]*?<!--\/lng-->/g, '');
  const translate = (html, l, paths) => tab.evaluate(([html, l, paths, tag]) => {
    const doc = new DOMParser().parseFromString(html, 'text/html'), T = DPNL.make(l, window.DICT[l], paths), pg = DPNL.Page(doc, T);
    doc.documentElement.lang = tag; doc.documentElement.setAttribute('data-l', l); if (l === 'ar') doc.documentElement.dir = 'rtl';
    // count the texts first, to know how much of the page is translated
    let n = 0; const w = doc.createTreeWalker(doc.body, NodeFilter.SHOW_TEXT); while (w.nextNode()) if (/[A-Za-z]{2,}/.test(w.currentNode.data) && !/^(SCRIPT|STYLE)$/.test(w.currentNode.parentNode.nodeName)) n++;
    pg.walk(doc.documentElement); pg.note();
    return { html: '<!DOCTYPE html>\n' + doc.documentElement.outerHTML, miss: T.miss, n };
  }, [html, l, paths, LANGS[l].tag]);

  // 1. translate everything, find pages that are not ready in a language
  const eng = {}, out = {}, missing = {}, ok = {};
  for (const p of pages) eng[p] = strip(read(path.join('.', p, 'index.html')));
  const run = async paths => { for (const l in LANGS) { out[l] = {}; missing[l] = {}; for (const p of pages) { if (paths && !paths[l].includes(p)) continue; const r = await translate(eng[p], l, paths ? paths[l] : pages); out[l][p] = r; for (const k in r.miss) (missing[l][k] = missing[l][k] || []).push(p); } } };
  await run(null);
  for (const l in LANGS) ok[l] = pages.filter(p => { const r = out[l][p], m = Object.values(r.miss).reduce((a, b) => a + b, 0); const good = m / Math.max(1, r.n) <= MAX_MISSING; if (!good) console.log(`Left out ${l} ${p}: ${m} of ${r.n} texts not translated`); return good; });
  if (Object.keys(LANGS).some(l => ok[l].length < pages.length)) await run(ok);
  await tab.close();

  // 2. dictionaries for the browser (shared texts only; project texts are already inside their pages)
  for (const l in LANGS) { const js = `window.DPN_DICT=${JSON.stringify({ d: dict[l].site, p: ok[l] })};\n`; v[l] = hash(js); write(`i18n/${l}.js`, js); }

  // 3. English pages get the button, the language links and the engine
  for (const p of pages) write(path.join('.', p, 'index.html'), dress(eng[p], p, 'en', l => ok[l].includes(p), v));

  // Country guides (/guides/) are written per country, so they are not translated. They get the price conversion, and visitors are sent to a guide's own Arabic page when it has one.
  (function guides(d) { for (const e of fs.existsSync(path.join(ROOT, d)) ? fs.readdirSync(path.join(ROOT, d), { withFileTypes: true }) : []) {
    const f = path.join(d, e.name); if (e.isDirectory()) { guides(f); continue; } if (e.name !== 'index.html') continue;
    write(f, strip(read(f)).replace('</head>', () => `<!--i18n--><style>${CSS.slice(CSS.indexOf('.fx{'))}</style><script src="/js/dpn-i18n.js?v=${v.engine}"></script><!--/i18n-->\n</head>`));
  } })('guides');

  // 4. language pages: right-to-left styles, fonts, addresses, and big shared scripts and styles moved to files the browser keeps
  const gen = new Set(), genFile = (kind, body) => { const f = `i18n/gen/${kind}-${hash(body)}.${kind === 's' ? 'css' : 'js'}`; if (!gen.has(f)) { gen.add(f); write(f, body); } return '/' + f; };
  for (const l in LANGS) {
    const fixCss = c => { if (l === 'ar') c = rtl.process(c); if (FONT[l]) c = c.replace(/Montserrat/g, FONT[l][0]).replace(/(["'])Cormorant Garamond\1/g, FONT[l][1]); return c; };
    const made = new Set();
    for (const p of ok[l]) {
      let h = out[l][p].html; const url = SITE + '/' + l + p;
      h = h.replace(/<link rel="canonical" href="[^"]*">/, `<link rel="canonical" href="${url}">`).replace(/<meta property="og:url" content="[^"]*">/, `<meta property="og:url" content="${url}">`)
        .replace(/<meta property="og:locale" content="[^"]*">/, `<meta property="og:locale" content="${LANGS[l].loc}">`);
      const og = p.match(/^\/([a-z0-9-]+)\/$/), jpg = og && `dpn-images/og/${og[1]}.jpg`; // WhatsApp shows JPG previews only
      if (jpg && fs.existsSync(path.join(ROOT, jpg))) h = h.replace(/<meta property="og:image" content="[^"]*">/, `<meta property="og:image" content="${SITE}/${jpg}">`);
      if (l === 'ar') h = h.replace(/family=Montserrat:wght@400;500;600;700/g, 'family=Montserrat:wght@400;500;600;700&amp;family=Tajawal:wght@400;500;700&amp;family=Markazi+Text:wght@400;500;600').replace(/ style="([^"]*(?:left|right)[^"]*)"/g, (_, s) => ` style="${rtl.process(s.replace(/&quot;/g, "'"))}"`);
      h = h.replace(/<style([^>]*)>([\s\S]*?)<\/style>/g, (_, a, c) => { c = fixCss(c); return c.length > 20000 ? `<link rel="stylesheet"${a} href="${genFile('s', c)}">` : `<style${a}>${c}</style>`; });
      h = h.replace(/<script>([\s\S]*?)<\/script>/g, (x, c) => c.length > 2500 ? `<script src="${genFile('a', c)}"></script>` : x);
      write(path.join(l, p, 'index.html'), dress(h, p, l, x => ok[x].includes(p), v)); made.add(path.join(l, p, 'index.html'));
    }
    // remove pages that no longer exist in English
    const old = []; (function f(d) { if (fs.existsSync(path.join(ROOT, d))) for (const e of fs.readdirSync(path.join(ROOT, d), { withFileTypes: true })) e.isDirectory() ? f(path.join(d, e.name)) : old.push(path.join(d, e.name)); })(l);
    for (const f of old) if (!made.has(f)) fs.unlinkSync(path.join(ROOT, f));
  }
  for (const f of fs.existsSync(path.join(ROOT, 'i18n/gen')) ? fs.readdirSync(path.join(ROOT, 'i18n/gen')) : []) if (!gen.has('i18n/gen/' + f)) fs.unlinkSync(path.join(ROOT, 'i18n/gen', f));

  // 5. to-do list of untranslated texts, and the sitemap
  write('i18n/missing.txt', Object.keys(LANGS).map(l => `[${l}] ${Object.keys(missing[l]).length}\n` + Object.keys(missing[l]).sort().map(k => `${k}\t${missing[l][k].slice(0, 3).join(' ')}`).join('\n')).join('\n\n') + '\n');
  if (fs.existsSync(path.join(ROOT, 'sitemap.xml'))) {
    const sm = read('sitemap.xml'), day = {}; for (const m of sm.matchAll(/<loc>([^<]*)<\/loc><lastmod>([^<]*)</g)) day[m[1]] = m[2];
    const base = Object.keys(day).filter(u => !/\.com\/(fr|ar|zh|ru)\//.test(u)), today = new Date().toISOString().slice(0, 10), rows = [];
    for (const u of base) rows.push([u, day[u]]);
    for (const l in LANGS) for (const p of ok[l]) if (day[SITE + p]) rows.push([SITE + '/' + l + p, today]);
    write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + rows.map(([u, d]) => `  <url><loc>${u}</loc><lastmod>${d}</lastmod></url>`).join('\n') + '\n</urlset>\n');
  }
  console.log(`Languages: ${Object.keys(LANGS).map(l => `${l} ${ok[l].length}/${pages.length} pages, ${Object.keys(missing[l]).length} texts missing`).join('; ')}`);
}
module.exports = { buildLanguages, dress, findPages };
if (require.main === module) (async () => { const b = await (process.env.DPN_BROWSER ? require(process.env.DPN_BROWSER).launch() : require('playwright').chromium.launch()); await buildLanguages(b); await b.close(); })().catch(e => { console.error(e); process.exit(1); });
