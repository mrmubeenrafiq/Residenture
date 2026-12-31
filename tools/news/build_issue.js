// Builds one issue of the off-plan films email, in the five site languages, from the live off-plan list in index.html.
//   node tools/news/build_issue.js 1 --open          -> tools/news/out/01-open/en.{html,txt}: the same email for people who did not sign up. Nothing sends this one.
//   node tools/news/build_issue.js 1                 -> tools/news/out/01/{en,fr,ar,zh,ru}.{html,txt} and meta.json
// Prices and handover always come from the website; the payment steps, hooks and reasons to buy come from projects.json, and the steps must add up to the plan on the website.
// Before each issue: compare the projects with the current listings (sources go in tools/offplan_ledger.csv, never in the text), correct the site and projects.json if something moved, then write the day into "checked" of the issue in issues.json and of its projects in projects.json (without one, the shared day at the top of each file counts).
// Sending is separate and off by default: see news() in tools/vault/vault_daily.py. {{UNSUB}} and {{HI}} (the greeting, with or without a first name) are filled in per person there.
const fs = require('fs'), path = require('path'), vm = require('vm');
const ROOT = path.resolve(__dirname, '../..'), SITE = 'https://dubaipropertynest.com', WA = '971565879150', IMG = SITE + '/dpn-images/news/';
const LANGS = ['en', 'fr', 'ar', 'zh', 'ru'];
const read = f => fs.readFileSync(path.join(ROOT, f), 'utf8');
const esc = s => String(s).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const fill = (s, o) => s.replace(/\{(\w+)\}/g, (_, k) => { if (o[k] === undefined) throw new Error('No value for {' + k + '} in: ' + s); return o[k]; });

function projects() {
  const s = read('index.html'), cut = (a, b) => { const i = s.indexOf(a), j = s.indexOf(b, i); if (i < 0 || j < 0) throw new Error('index.html changed: ' + a); return s.slice(i, j); };
  const c = vm.createContext({}), slug = s.match(/lslug=([^;]+);/)[1];
  const all = JSON.parse(vm.runInContext(cut('const LAUNCH=[', 'const ALLP=') + `;const lslug=${slug};JSON.stringify(LAUNCH.concat(HOTP).map(x=>({slug:lslug(x.n),n:x.n,d:x.d,l:x.l,t:x.t,h:x.h||'',p:x.p||'',pp:x.pp||'',fp:x.fp||'',so:x.so||'',fs:x.fs||'',ad:x.ad||''})))`, c));
  const words = JSON.parse(read('tools/news/projects.json')).p;
  for (const x of all) if (x.ad) {
    if (words[x.slug] && words[x.slug].handover) x.h = words[x.slug].handover; // the developer's own date where the website list still shows another one
    const f = path.join(x.ad, 'index.html'); x.page = x.ad.replace(/\//g, '');
    const g = fs.existsSync(path.join(ROOT, f)) && read(f).replace(/<(style|script)[\s\S]*?<\/\1>/g, '').match(/<h2[^>]*>Location<\/h2>\s*<p[^>]*>([^<]*)<\/p>/);
    x.where = g ? g[1].replace(/&#x27;/g, "'").replace(/&amp;/g, '&').trim() : ''; // the sentence under Location on the project page
    x.film = fs.existsSync(path.join(ROOT, 'dpn-images/news', x.page + '.jpg'));
  }
  return all;
}
// The website's own translator (js/dpn-i18n.js) with its dictionaries, so names, prices and dates read the same as on the site.
function translators() {
  const w = { DPN_BUILD: 1 }; w.window = w; vm.runInContext(read('js/dpn-i18n.js').replace(/\}\)\(window\);?\s*$/, '})(this);'), vm.createContext(w));
  const T = { en: s => s };
  for (const l of LANGS.slice(1)) { const d = JSON.parse(read(`i18n/src/${l}.json`)), t = w.DPNL.make(l, Object.assign({}, d.projects, d.site), []);
    T[l] = s => { const n = Object.keys(t.miss).length, r = t.t(s, false); if (Object.keys(t.miss).length > n) throw new Error(`No ${l} translation for: ${s}`); return r; }; }
  return T;
}
const outside = x => /Sharjah|Abu Dhabi|Ajman|Ras Al Khaimah|Umm Al Quwain|Fujairah/.test(x.l); // the Dubai permit number is never used outside Dubai
const code = x => x.slug.toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 14);                  // same project codes as the Facebook (FB-) and LinkedIn (LI-) posts
const waLink = x => `https://wa.me/${WA}?text=` + encodeURIComponent(`Hi, please send me the price list and floor plans for ${x.n}. Ref NL-${code(x)}`);
const nice = iso => { const [y, m, d] = iso.split('-'); return `${+d} ${['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][m - 1]} ${y}`; };

// The open version carries two projects, so each issue makes two of them: open 1 and 2 from issue 1, open 3 and 4 from issue 2, and so on, until every project was shown.
function openIssue(cfg, k) {
  // numbered without gaps, because the sender goes from one number to the next
  const parts = cfg.issues.flatMap(is => { const all = [is.main, ...is.more]; return [1, 2].map(part => ({ is, part, slugs: all.slice(part * 2 - 2, part * 2) })).filter(o => o.slugs.length); });
  return parts[k - 1] || null;
}

function build(no, opt = {}) {
  const cfg = opt.cfg || JSON.parse(read('tools/news/issues.json')), S = JSON.parse(read('tools/news/strings.json')), OL = opt.open ? ['en'] : LANGS, all = projects(), T = translators(), W = opt.words || JSON.parse(read('tools/news/projects.json'));
  const src = opt.open && openIssue(cfg, no), is = opt.open ? src && src.is : cfg.issues.find(x => x.no === no); if (!is) throw new Error('No issue ' + no);
  const slugs = opt.open ? src.slugs : [is.main, ...is.more], day = opt.open ? slugs.map(s => (W.p[s] || {}).checked || W.checked).sort()[0] : is.checked || cfg.checked; // the open version carries the older of its two dates
  if (!opt.open) for (const s of slugs) { const d = (W.p[s] || {}).checked || W.checked; if (d !== day) throw new Error(`${s} was checked on ${d}, issue ${no} on ${day}: check both on the same day`); }
  const get = s => { const x = all.find(p => p.slug === s); if (!x || !x.ad) throw new Error('Not on the off-plan list, or no page of its own: ' + s); if (!x.fp) throw new Error('No price on the site for ' + s); return x; };
  for (const s of slugs) { const w = W.p[s], x = get(s); if (!w) throw new Error('No words and payment steps in projects.json for ' + s);
    const sum = k => w.steps.filter(q => k.includes(q[0])).reduce((a, q) => a + q[1], 0), site = /^(\d+)\/(\d+)/.exec(x.p);
    if (sum('bwchp') !== 100) throw new Error(s + ': the payment steps add up to ' + sum('bwchp') + '%');
    for (const q of w.steps) if (q[4] && (q[4].length !== q[2] || q[4].reduce((a, b) => a + b, 0) !== q[1])) throw new Error(s + ': the single payments do not add up to the step');
    if (!w.loc && !x.where) throw new Error('No location sentence for ' + s);
    if (site && +site[1] !== sum('bwc')) throw new Error(`${s}: the website says ${x.p}, projects.json has ${sum('bwc')}% before the keys`); }
  const [main, ...rest] = slugs.map(get), set = [main, ...rest];
  const prices = {}; for (const x of all) if (x.fp && x.ad) prices[x.slug] = x.fp;
  const prevF = path.join(opt.out || path.join(ROOT, 'tools/news/out'), String(no - 1).padStart(2, '0'), 'meta.json'), prev = !opt.open && fs.existsSync(prevF) ? JSON.parse(fs.readFileSync(prevF, 'utf8')).prices : {};
  const moved = Object.keys(prices).filter(s => prev[s] && prev[s] !== prices[s]).slice(0, 5);
  // --open: for people who did not sign up. It never says they did, and it stops by a reply, because they have no unsubscribe page.
  if (opt.open) Object.assign(S.en, JSON.parse(read('tools/news/strings_open.json')));
  const files = {}, subject = {};
  for (const l of OL) {
    const x = S[l], t = T[l], rtl = l === 'ar', st = rtl ? 'right' : 'left', en = rtl ? 'left' : 'right', lx = l === 'en' ? '' : '/' + l;
    const F = rtl ? "Tajawal,'Segoe UI',Tahoma,Arial,sans-serif" : l === 'zh' ? "Montserrat,'PingFang SC','Microsoft YaHei',Arial,sans-serif" : 'Montserrat,Arial,Helvetica,sans-serif';
    const date = t(nice(day)), tag = p => `?utm_source=newsletter&utm_medium=email&utm_campaign=films-${String(no).padStart(2, '0')}&utm_content=${p.slug}`;
    const page = p => `${SITE}${lx}${p.ad}${tag(p)}`, homes = p => { const o = cfg.homes[p.slug]; return o ? o[l] || t(o.en) : t(p.t); };
    const by = p => fill(x.by, { d: p.d, l: t(p.l) }), price = p => t('AED ' + p.fp);
    const pc = n => l === 'fr' ? n + '\u00a0%' : n + '%', aed = n => t('AED ' + Math.round(n).toLocaleString('en-US')), num = p => +p.fp.replace(/,/g, ''), w = p => W.p[p.slug];
    const label = q => q[0] === 'w' ? fill(x['kw' + q[2]] || x.kw, { n: q[2] }) : q[0] === 'p' ? fill(x.kp, { n: q[2] }) : x['k' + q[0]];
    const part = (p, q) => q[0] !== 'c' || !q[2] ? '' : q[3] ? fill(x['ke' + q[2]] || x.ke, { n: q[2], e: pc(q[3]) }) + ` (${aed(num(p) * q[3] / 100)})` : fill(x['kn' + q[2]] || x.kn, { n: q[2] });
    const steps = p => w(p).steps.map(q => ({ k: q[0], label: label(q), part: part(p, q), pct: pc(q[1]), n: q[1], amt: aed(num(p) * q[1] / 100), each: (q[4] || []).map((e, i) => ({ label: fill(x.ki, { n: i + 1 }), pct: pc(e), amt: aed(num(p) * e / 100) })) }));
    const alt = p => (w(p).alt || []).map(a => fill(a[3] ? x.a4 : x.a3, { a: pc(a[0]), b: pc(a[1]), c: pc(a[2]), n: a[3] })).map(a => fill(x.alt, { a }))[0] || '';
    const place = p => [w(p).loc ? w(p).loc[l] : t(p.where), ...(w(p).grow || []).map(g => Array.isArray(g) ? fill(W.grow[g[0]][l], { area: t(g[1]), y: l === 'fr' || l === 'ru' ? g[2].replace('.', ',') : g[2] }) : W.grow[g][l])];
    const facts = p => [[x.homes, homes(p)], p.h && [x.handover, t(p.h)], w(p).built && [x.built, fill(x.builtv, { p: pc(w(p).built[0]), date: t(nice(w(p).built[1])) })], w(p).left && [x.left, fill(x.leftv, { n: w(p).left, date })]].filter(Boolean);
    const note = p => p.so ? x.from1 : /Not yet published/.test(p.fs) ? x.launch : '';
    subject[l] = fill(x.subject, { theme: is.theme[l] + (opt.open && src.part === 2 ? ', part two' : '') });
    const pre = fill(x.pre, { a: main.n, amt: steps(main)[0].amt });
    const td = (s, c) => `<td align="${/text-align/.test(s) ? en : st}" style="font-family:${F};${/text-align/.test(s) ? '' : `text-align:${st};`}${s}">${c}</td>`, row = (s, c) => `<tr>${td(s, c)}</tr>`;
    const pic = (p, w) => p.film ? `<a href="${esc(page(p))}" target="_blank" style="text-decoration:none"><img src="${IMG}${p.page}.jpg" width="${w}" alt="${esc(p.n + '. ' + x.watch)}" style="display:block;width:100%;max-width:${w}px;height:auto;border:0;border-radius:2px;font-family:${F};font-size:14px;color:#223777;background:#E9ECF4"></a>` : '';
    const btn = (href, label, bg, fg, bd) => `<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr><td bgcolor="${bg}" style="background:${bg};border:1px solid ${bd};border-radius:2px;text-align:center"><a href="${esc(href)}" target="_blank" style="display:inline-block;padding:13px 20px;font-family:${F};font-size:15px;line-height:20px;font-weight:700;color:${fg};text-decoration:none">${esc(label)}</a></td></tr></table>`;
    const link = (href, label) => `<a href="${esc(href)}" target="_blank" style="font-family:${F};font-size:14px;line-height:22px;font-weight:700;color:#223777;text-decoration:underline">${esc(label)}</a>`;
    const factRows = (p, fs1) => facts(p).map(([k, v]) => `<tr>${td(`padding:3px 0;font-size:${fs1}px;line-height:20px;color:#4A4A4A`, `${esc(k)}: <span style="font-weight:700;color:#1A1A1A">${esc(v)}</span>`)}</tr>`).join('');
    const permit = p => outside(p) ? '' : row('padding:10px 0 0;font-size:11px;line-height:16px;color:#4A4A4A', esc(x.permit));
    const T0 = `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%">`;
    const C = { b: '#D4A017', w: '#223777', c: '#223777', h: '#7C88B0', p: '#BCC3D9' };
    // The first payment is the big number; when it is a large part of the price (over 20%) the starting price leads and the first payment stands under it.
    const gold = (p, big) => { const s0 = steps(p)[0], F1 = [x.first, s0.amt], F2 = [x.from, price(p)], lead = s0.n > 20 ? F2 : F1, under = s0.n > 20 ? F1 : F2, bk = fill(x.bookp, { p: s0.pct });
      return `${T0}<tr><td style="border-${st}:4px solid #D4A017;padding-${st}:14px">${T0}${row('font-size:13px;line-height:18px;font-weight:700;color:#1A1A1A', esc(lead[0]))}${row(`font-size:${big}px;line-height:${big + 8}px;font-weight:700;color:#D4A017`, esc(lead[1]))}${row('font-size:13px;line-height:19px;color:#4A4A4A', `${lead === F1 ? esc(bk) + '. ' : ''}${esc(under[0])}: <span style="font-weight:700;color:#D4A017;white-space:nowrap">${esc(under[1])}</span>${lead === F1 ? '' : '. ' + esc(bk)}`)}${note(p) ? row('font-size:11px;line-height:16px;color:#4A4A4A;padding-top:2px', esc(note(p))) : ''}</table></td></tr></table>`; };
    const bar = (p, h) => `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;table-layout:fixed"><tr>${steps(p).map((q, i, all) => `<td width="${q.n}%" height="${h}" bgcolor="${C[q.k]}" style="box-sizing:border-box;width:${q.n}%;height:${h}px;font-size:0;line-height:0;background:${C[q.k]}${i < all.length - 1 ? `;border-${en}:2px solid #FFFFFF` : ''}">&nbsp;</td>`).join('')}</tr></table>`;
    const stepRows = (p, f) => steps(p).map((q, i) => `<tr><td width="18" valign="top" style="width:18px;padding:${f > 13 ? 12 : 9}px 0 0"><div style="width:9px;height:9px;font-size:0;line-height:0;background:${C[q.k]}">&nbsp;</div></td>${td(`vertical-align:top;padding:7px 0;font-size:${f}px;line-height:20px;color:#1A1A1A${i ? '' : ';font-weight:700'}`, `${esc(q.label)}${q.part ? `<br><span style="font-size:12px;line-height:17px;color:#4A4A4A">${esc(q.part)}</span>` : ''}`)}${td(`text-align:${en};vertical-align:top;padding:7px 0;font-size:${f}px;line-height:20px;white-space:nowrap;color:#1A1A1A`, `<span style="font-weight:700;color:${i ? '#223777' : '#D4A017'}">${esc(q.amt)}</span><br><span style="font-size:12px;line-height:17px;color:#4A4A4A">${esc(q.pct)}</span>`)}</tr>${q.each.map(e => `<tr><td></td>${td('padding:3px 0;font-size:13px;line-height:18px;color:#4A4A4A', esc(e.label))}${td(`text-align:${en};padding:3px 0;font-size:13px;line-height:18px;white-space:nowrap;color:#4A4A4A`, `${esc(e.amt)} (${esc(e.pct)})`)}</tr>`).join('')}`).join('');
    const head = (s, f) => row(`padding:0 0 6px;font-size:${f}px;line-height:${f + 6}px;font-weight:700;color:#223777`, esc(s));
    const pay = (p, f) => `${T0}${head(x.steps, f + 2)}<tr><td style="padding:4px 0 4px">${bar(p, f > 13 ? 14 : 10)}</td></tr><tr><td>${T0}${stepRows(p, f)}</table></td></tr>${alt(p) ? row('padding:4px 0 0;font-size:13px;line-height:19px;color:#1A1A1A', esc(alt(p))) : ''}${row('padding:4px 0 0;font-size:12px;line-height:17px;color:#4A4A4A', esc(outside(p) ? x.feeo : x.fee))}</table>`;
    const why = (p, f) => `${T0}${head(x[w(p).angle], f + 2)}${row(`padding:0 0 14px;font-size:${f}px;line-height:${f + 8}px;color:#1A1A1A`, esc(w(p).case[l]))}${head(x.loc, f + 2)}${place(p).map(z => row(`padding:0 0 6px;font-size:${f}px;line-height:${f + 8}px;color:#1A1A1A`, esc(z))).join('')}</table>`;
    // Every project gets the same full block: film, headline, price, payment steps, reason to buy, location, WhatsApp button.
    const block = (p, hi) => `<tr><td>${pic(p, 600)}</td></tr>
<tr><td class="pad" style="padding:20px 24px 8px">${T0}${hi}<tr><td class="h1" align="${st}" style="padding:8px 0 4px;text-align:${st};font-family:${F};font-size:30px;line-height:37px;font-weight:700;color:#223777">${esc(w(p).hook[l])}</td></tr>${row('padding:0 0 18px;font-size:14px;line-height:20px;color:#4A4A4A', `<span style="font-weight:700;color:#223777">${esc(p.n)}</span><br>${esc(by(p))}`)}<tr><td style="padding:0 0 24px">${gold(p, 36)}</td></tr><tr><td style="padding:0 0 4px">${pay(p, 15)}</td></tr><tr><td class="full" align="${st}" style="padding:18px 0 24px">${btn(waLink(p), x.wa, '#168F4A', '#FFFFFF', '#168F4A')}</td></tr><tr><td>${why(p, 15)}</td></tr><tr><td style="padding:10px 0 0">${T0}${factRows(p, 14)}</table></td></tr>${permit(p)}<tr><td align="${st}" style="padding:12px 0 40px;text-align:${st}">${link(page(p), p.film ? x.watch : x.see)}</td></tr></table></td></tr>`;
    const nm = i => rest[i] && rest[i].n, week = rest.length ? fill(x['week' + set.length], { a: main.n, b: nm(0), c: nm(1), d: nm(2) }) : fill(x.week, { n: main.n });
    const social = [['instagram', 'Instagram', 'https://www.instagram.com/dubaipropertynest/'], ['linkedin', 'LinkedIn', 'https://www.linkedin.com/company/dubai-property-nest/'], ['facebook', 'Facebook', 'https://www.facebook.com/profile.php?id=61596986734446'], ['x', 'X', 'https://x.com/DxbPropertyNest']];
    const html = `<!DOCTYPE html>
<html lang="${l === 'zh' ? 'zh-CN' : l}" dir="${rtl ? 'rtl' : 'ltr'}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><meta name="supported-color-schemes" content="light"><meta name="robots" content="noindex"><meta name="x-apple-disable-message-reformatting"><title>${esc(subject[l])}</title>
<style>body{margin:0;padding:0;-webkit-text-size-adjust:100%}@media (max-width:599px){.sheet{width:100%!important}.pad{padding-left:20px!important;padding-right:20px!important}.h1{font-size:26px!important;line-height:32px!important}.full,.full table{width:100%!important}.full a{display:block!important}.tagl{font-size:13px!important}}</style></head>
<body style="margin:0;padding:0;background:#FFFFFF"><div style="display:none;max-height:0;overflow:hidden;opacity:0;font-size:1px;line-height:1px;color:#FFFFFF">${esc(pre)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#FFFFFF"><tr><td align="center">
<table role="presentation" class="sheet" width="600" cellpadding="0" cellspacing="0" border="0" style="width:600px;max-width:600px">
<tr><td class="pad" style="padding:14px 24px 12px">${T0}<tr><td align="${st}"><a href="${SITE}${lx}/" target="_blank"><img src="${IMG}logo.png" width="170" height="27" alt="Dubai Property Nest" style="display:block;border:0;width:170px;height:auto"></a></td>${td(`text-align:${en};font-size:12px;line-height:17px;color:#4A4A4A`, `${esc(is.theme[l])}<br>${esc(fill(x.issue, { n: no }))}`)}</tr></table></td></tr>
${block(main, row('font-size:15px;line-height:23px;color:#1A1A1A', `{{HI}} ${esc(week)}`))}
${rest.map(p => block(p, '')).join('\n')}
${moved.length ? `<tr><td class="pad" style="padding:0 24px 28px">${T0}${row('padding:0 0 6px;font-size:16px;line-height:22px;font-weight:700;color:#223777', esc(x.moved))}${moved.map(s => row('padding:2px 0;font-size:14px;line-height:21px;color:#1A1A1A', esc(fill(x.movedl, { name: all.find(p => p.slug === s).n, old: t('AED ' + prev[s]), new: t('AED ' + prices[s]) })))).join('')}</table></td></tr>` : ''}
<tr><td class="pad" style="padding:0 24px 30px">${T0}<tr><td style="border-${st}:3px solid #223777;padding-${st}:14px">${T0}${row('font-size:16px;line-height:22px;font-weight:700;color:#223777', esc(x.tip))}${row('padding:4px 0 0;font-size:15px;line-height:23px;color:#1A1A1A', esc(is.tip[l]))}${row('padding:16px 0 0;font-size:16px;line-height:22px;font-weight:700;color:#223777', esc(x.mk))}${row('padding:4px 0 0;font-size:15px;line-height:23px;color:#1A1A1A', esc(W.market[is.market][l]))}</table></td></tr></table></td></tr>
<tr><td class="pad" style="padding:0 24px 28px">${T0}${row('font-size:14px;line-height:22px;color:#4A4A4A', `${esc(x.fwd)} ${link(`${SITE}/subscribe/?list=offplan&p=email-${no}&lang=${l}`, x.fwd2)}`)}</table></td></tr>
<tr><td class="pad" style="padding:0 24px 24px">${T0}${row('font-size:12px;line-height:18px;color:#4A4A4A', `${esc(fill(x.src, { date }))}<br>${esc(x.why)}${opt.open ? '' : ` <a href="{{UNSUB}}" target="_blank" style="color:#223777;text-decoration:underline;font-weight:700">${esc(x.stop)}</a>`}${cfg.address ? `<br><span dir="ltr">Dubai Property Nest, ${esc(cfg.address).replace(/ (?=\d)/g, '&nbsp;')}</span>` : ''}`)}</table></td></tr>
<tr><td bgcolor="#223777" style="background:#223777;padding:20px 24px" class="pad">${T0}<tr><td align="${st}" valign="middle"><img src="${IMG}logo-white.png" width="150" height="16" alt="Dubai Property Nest" style="display:block;border:0;width:150px;height:auto"></td><td align="${en}" valign="middle"><table role="presentation" cellpadding="0" cellspacing="0" border="0" dir="ltr"><tr><td class="tagl" align="center" style="font-family:Georgia,'Times New Roman',serif;font-style:italic;font-size:15px;line-height:20px;color:#FFFFFF;white-space:nowrap">Homes, Land and Beyond</td></tr><tr><td align="center" style="padding:8px 0 0"><table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>${social.map(([f, n, u]) => `<td style="padding:0 7px"><a href="${u}" target="_blank"><img src="${IMG}i-${f}.png" width="17" height="17" alt="${n}" style="display:block;border:0;width:17px;height:17px"></a></td>`).join('')}</tr></table></td></tr><tr><td align="center" style="padding:9px 0 0;font-family:${F};font-size:12px;line-height:16px"><a href="${SITE}${lx}/" target="_blank" style="color:#FFFFFF;text-decoration:underline">dubaipropertynest.com</a></td></tr></table></td></tr></table></td></tr>
</table></td></tr></table></body></html>
`;
    const txt = [`{{HI}} ${week}`, `${is.theme[l]}, ${fill(x.issue, { n: no })}`, '', ...set.flatMap(p => [p.n, w(p).hook[l], by(p), `${p.film ? x.watch : x.see}: ${page(p)}`, '', `${x.first}: ${steps(p)[0].amt} (${fill(x.bookp, { p: steps(p)[0].pct })})`, `${x.from}: ${price(p)}`, note(p) || null, '', x.steps, ...steps(p).flatMap(q => [`- ${q.label}: ${q.amt} (${q.pct}${q.part ? ', ' + q.part : ''})`, ...q.each.map(e => `  ${e.label}: ${e.amt} (${e.pct})`)]), alt(p) || null, outside(p) ? x.feeo : x.fee, '', x[w(p).angle], w(p).case[l], '', x.loc, ...place(p), '', ...facts(p).map(f => f.join(': ')), outside(p) ? null : x.permit, `${x.wa2}: ${waLink(p)}`, '', ''].filter(z => z !== null)),
      ...(moved.length ? [x.moved, ...moved.map(s => fill(x.movedl, { name: all.find(p => p.slug === s).n, old: t('AED ' + prev[s]), new: t('AED ' + prices[s]) })), ''] : []), `${x.tip}: ${is.tip[l]}`, `${x.mk}: ${W.market[is.market][l]}`, '', fill(x.src, { date }), x.why, ...(opt.open ? [] : [`${x.stop}: {{UNSUB}}`]), cfg.address ? 'Dubai Property Nest, ' + cfg.address : '', 'WhatsApp +971 56 587 9150', 'dubaipropertynest.com'].join('\n') + '\n';
    files[l] = { html, txt };
  }
  const meta = { issue: no, checked: day, address: cfg.address, projects: set.map(x => x.slug), subject, hi: Object.fromEntries(OL.map(l => [l, [S[l].hi, S[l].hi0]])), prices };
  if (opt.write !== false) { const d = path.join(opt.out || path.join(ROOT, 'tools/news/out'), String(no).padStart(2, '0') + (opt.open ? '-open' : '')); fs.mkdirSync(d, { recursive: true });
    for (const l of OL) for (const e of ['html', 'txt']) fs.writeFileSync(path.join(d, `${l}.${e}`), files[l][e]);
    fs.writeFileSync(path.join(d, 'meta.json'), JSON.stringify(meta, null, 1) + '\n'); }
  return { files, meta };
}
module.exports = { build, openIssue, projects, outside, code, LANGS };
if (require.main === module) { const n = +process.argv[2]; if (!n) { console.error('Which issue? node tools/news/build_issue.js 1'); process.exit(1); } const r = build(n, { open: process.argv.includes('--open') }); console.log(`Issue ${n}: ${r.meta.projects.join(', ')}\n${Object.values(r.meta.subject).join('\n')}`); }
