// Builds one issue of the off-plan films email, in the five site languages, from the live off-plan list in index.html.
//   node tools/news/build_issue.js 1                 -> tools/news/out/01/{en,fr,ar,zh,ru}.{html,txt} and meta.json
// Prices, handover and payment plan always come from the website, so the email can never say something else than the project page.
// Before each issue: compare the three projects with Reelly, correct the site if something moved, then write the day into "checked" in issues.json.
// Sending is separate and off by default: see news() in tools/vault/vault_daily.py. {{UNSUB}} is filled in per person there.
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
  for (const x of all) if (x.ad) {
    const f = path.join(x.ad, 'index.html'); x.page = x.ad.replace(/\//g, '');
    const m = fs.existsSync(path.join(ROOT, f)) && read(f).match(/<p class="sub">([^<]*)<\/p>/);
    x.blurb = m ? m[1].replace(/&#x27;/g, '’').replace(/&amp;/g, '&') : '';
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

function build(no, opt = {}) {
  const cfg = opt.cfg || JSON.parse(read('tools/news/issues.json')), S = JSON.parse(read('tools/news/strings.json')), all = projects(), T = translators();
  const is = cfg.issues.find(x => x.no === no); if (!is) throw new Error('No issue ' + no);
  const get = s => { const x = all.find(p => p.slug === s); if (!x || !x.ad) throw new Error('Not on the off-plan list, or no page of its own: ' + s); if (!x.fp) throw new Error('No price on the site for ' + s); return x; };
  const more = is.more.slice(); if (is.newest) { const used = new Set(cfg.issues.flatMap(i => [i.main, ...i.more])), fresh = all.find(x => x.ad && x.fp && !used.has(x.slug)); if (fresh) more.push(fresh.slug); }
  const main = get(is.main), rest = more.map(get), set = [main, ...rest];
  const prices = {}; for (const x of all) if (x.fp && x.ad) prices[x.slug] = x.fp;
  const prevF = path.join(opt.out || path.join(ROOT, 'tools/news/out'), String(no - 1).padStart(2, '0'), 'meta.json'), prev = fs.existsSync(prevF) ? JSON.parse(fs.readFileSync(prevF, 'utf8')).prices : {};
  const moved = Object.keys(prices).filter(s => prev[s] && prev[s] !== prices[s]).slice(0, 5);
  const files = {}, subject = {};
  for (const l of LANGS) {
    const x = S[l], t = T[l], rtl = l === 'ar', st = rtl ? 'right' : 'left', en = rtl ? 'left' : 'right', lx = l === 'en' ? '' : '/' + l;
    const F = rtl ? "Tajawal,'Segoe UI',Tahoma,Arial,sans-serif" : l === 'zh' ? "Montserrat,'PingFang SC','Microsoft YaHei',Arial,sans-serif" : 'Montserrat,Arial,Helvetica,sans-serif';
    const date = t(nice(cfg.checked)), tag = p => `?utm_source=newsletter&utm_medium=email&utm_campaign=films-${String(no).padStart(2, '0')}&utm_content=${p.slug}`;
    const page = p => `${SITE}${lx}${p.ad}${tag(p)}`, homes = p => { const o = cfg.homes[p.slug]; return o ? o[l] || t(o.en) : t(p.t); };
    const by = p => fill(x.by, { d: p.d, l: t(p.l) }), price = p => t('AED ' + p.fp), plan = p => p.p ? t(p.p.replace(/ \(.*/, '')) + (p.pp ? (l === 'zh' ? '，' : rtl ? '، ' : ', ') + (l === 'en' || l === 'fr' || l === 'ru' ? t(p.pp).toLowerCase() : t(p.pp)) : '') : '';
    const facts = p => [[x.homes, homes(p)], p.h && [x.handover, t(p.h)], p.p && [x.plan, plan(p)]].filter(Boolean);
    const blurb = p => { const b = t(p.blurb.replace(/’/g, l === 'en' ? '’' : "'")), k = p.n + ':'; return b.startsWith(k) || b.startsWith(p.n + '：') || b.startsWith(p.n + '\u00a0:') || b.startsWith(p.n + ' :') ? b.slice(p.n.length).replace(/^[\s\u00a0:：]+/, '').replace(/^./u, c => c.toUpperCase()) : b; };
    const note = p => p.so ? x.from1 : /reported by agents/.test(p.fs) ? x.launch : '';
    subject[l] = fill(x.subject, { theme: is.theme[l], k: set.length });
    const pre = fill(x.pre, { a: main.n, b: rest[0].n, date });
    const td = (s, c) => `<td align="${/text-align/.test(s) ? en : st}" style="font-family:${F};${/text-align/.test(s) ? '' : `text-align:${st};`}${s}">${c}</td>`, row = (s, c) => `<tr>${td(s, c)}</tr>`;
    const pic = (p, w) => p.film ? `<a href="${esc(page(p))}" target="_blank" style="text-decoration:none"><img src="${IMG}${p.page}.jpg" width="${w}" alt="${esc(p.n + '. ' + x.watch)}" style="display:block;width:100%;max-width:${w}px;height:auto;border:0;border-radius:2px;font-family:${F};font-size:14px;color:#223777;background:#E9ECF4"></a>` : '';
    const btn = (href, label, bg, fg, bd) => `<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr><td bgcolor="${bg}" style="background:${bg};border:1px solid ${bd};border-radius:2px;text-align:center"><a href="${esc(href)}" target="_blank" style="display:inline-block;padding:13px 20px;font-family:${F};font-size:15px;line-height:20px;font-weight:700;color:${fg};text-decoration:none">${esc(label)}</a></td></tr></table>`;
    const link = (href, label) => `<a href="${esc(href)}" target="_blank" style="font-family:${F};font-size:14px;line-height:22px;font-weight:700;color:#223777;text-decoration:underline">${esc(label)}</a>`;
    const factRows = (p, fs1) => facts(p).map(([k, v]) => `<tr>${td(`padding:3px 0;font-size:${fs1}px;line-height:20px;color:#4A4A4A`, `${esc(k)}: <span style="font-weight:700;color:#1A1A1A">${esc(v)}</span>`)}</tr>`).join('');
    const permit = p => outside(p) ? '' : row('padding:10px 0 0;font-size:11px;line-height:16px;color:#4A4A4A', esc(x.permit));
    const T0 = `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%">`;
    const priceBox = (p, big) => `${T0}<tr><td style="border-${st}:3px solid #D4A017;padding-${st}:14px">${T0}${row('font-size:12px;line-height:18px;color:#4A4A4A', esc(x.from))}${row(`font-size:${big}px;line-height:${big + 8}px;font-weight:700;color:#D4A017`, esc(price(p)))}${note(p) ? row('font-size:11px;line-height:16px;color:#4A4A4A;padding-bottom:4px', esc(note(p))) : ''}${factRows(p, big > 22 ? 14 : 13)}</table></td></tr></table>`;
    const short = p => `<div class="col" style="display:inline-block;width:100%;max-width:266px;vertical-align:top;text-align:${st}" dir="${rtl ? 'rtl' : 'ltr'}">${T0}${p.film ? `<tr><td style="padding:0 0 12px">${pic(p, 266)}</td></tr>` : ''}${row('font-size:18px;line-height:24px;font-weight:700;color:#223777', esc(p.n))}${row('padding:2px 0 12px;font-size:13px;line-height:19px;color:#4A4A4A', esc(by(p)))}<tr><td>${priceBox(p, 20)}</td></tr>${permit(p)}<tr><td align="${st}" style="padding:12px 0 4px">${link(waLink(p), x.wa2)}</td></tr><tr><td align="${st}" style="padding:4px 0 32px">${link(page(p), p.film ? x.watch : x.see)}</td></tr></table></div>`;
    const two = []; for (let i = 0; i < rest.length; i += 2) two.push(rest.slice(i, i + 2));
    const social = [['instagram', 'Instagram', 'https://www.instagram.com/dubaipropertynest/'], ['linkedin', 'LinkedIn', 'https://www.linkedin.com/company/dubai-property-nest/'], ['facebook', 'Facebook', 'https://www.facebook.com/profile.php?id=61596986734446'], ['x', 'X', 'https://x.com/DxbPropertyNest']];
    const html = `<!DOCTYPE html>
<html lang="${l === 'zh' ? 'zh-CN' : l}" dir="${rtl ? 'rtl' : 'ltr'}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><meta name="supported-color-schemes" content="light"><meta name="robots" content="noindex"><meta name="x-apple-disable-message-reformatting"><title>${esc(subject[l])}</title>
<style>body{margin:0;padding:0;-webkit-text-size-adjust:100%}@media (max-width:599px){.sheet{width:100%!important}.pad{padding-left:20px!important;padding-right:20px!important}.col{max-width:100%!important}.col img{max-width:100%!important}.gap{display:none!important}.h1{font-size:26px!important;line-height:32px!important}.full,.full table{width:100%!important}.full a{display:block!important}.tagl{font-size:13px!important}}</style></head>
<body style="margin:0;padding:0;background:#FFFFFF"><div style="display:none;max-height:0;overflow:hidden;opacity:0;font-size:1px;line-height:1px;color:#FFFFFF">${esc(pre)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#FFFFFF"><tr><td align="center">
<table role="presentation" class="sheet" width="600" cellpadding="0" cellspacing="0" border="0" style="width:600px;max-width:600px">
<tr><td class="pad" style="padding:22px 24px 20px">${T0}<tr><td align="${st}"><a href="${SITE}${lx}/" target="_blank"><img src="${IMG}logo.png" width="190" height="30" alt="Dubai Property Nest" style="display:block;border:0;width:190px;height:auto"></a></td>${td(`text-align:${en};font-size:12px;line-height:18px;color:#4A4A4A`, `${esc(x.lab)}<br>${esc(fill(x.issue, { n: no }))}`)}</tr></table></td></tr>
<tr><td class="pad" style="padding:6px 24px 22px">${T0}<tr><td class="h1" align="${st}" style="text-align:${st};font-family:${F};font-size:30px;line-height:37px;font-weight:700;color:#223777">${esc(is.theme[l])}</td></tr>${row('padding:8px 0 0;font-size:15px;line-height:23px;color:#4A4A4A', esc(x.intro))}</table></td></tr>
<tr><td>${pic(main, 600)}</td></tr>
<tr><td class="pad" style="padding:22px 24px 8px">${T0}${row('font-size:24px;line-height:30px;font-weight:700;color:#223777', esc(main.n))}${row('padding:3px 0 10px;font-size:14px;line-height:20px;color:#4A4A4A', esc(by(main)))}${main.blurb ? row('padding:0 0 18px;font-size:15px;line-height:23px;color:#1A1A1A', esc(blurb(main))) : ''}<tr><td>${priceBox(main, 28)}</td></tr>${permit(main)}<tr><td class="full" align="${st}" style="padding:20px 0 14px">${btn(waLink(main), x.wa, '#168F4A', '#FFFFFF', '#168F4A')}</td></tr><tr><td align="${st}" style="padding:0 0 34px;text-align:${st}">${link(page(main), x.watch)}</td></tr></table></td></tr>
${two.map(r => `<tr><td class="pad" align="${st}" style="padding:0 24px;font-size:0">${r.map(short).join('<span class="gap" style="display:inline-block;width:20px;font-size:0">&nbsp;</span>')}</td></tr>`).join('\n')}
${moved.length ? `<tr><td class="pad" style="padding:0 24px 28px">${T0}${row('padding:0 0 6px;font-size:16px;line-height:22px;font-weight:700;color:#223777', esc(x.moved))}${moved.map(s => row('padding:2px 0;font-size:14px;line-height:21px;color:#1A1A1A', esc(fill(x.movedl, { name: all.find(p => p.slug === s).n, old: t('AED ' + prev[s]), new: t('AED ' + prices[s]) })))).join('')}</table></td></tr>` : ''}
<tr><td class="pad" style="padding:0 24px 30px">${T0}<tr><td style="border-${st}:3px solid #223777;padding-${st}:14px">${T0}${row('font-size:16px;line-height:22px;font-weight:700;color:#223777', esc(x.tip))}${row('padding:4px 0 0;font-size:15px;line-height:23px;color:#1A1A1A', esc(is.tip[l]))}</table></td></tr></table></td></tr>
<tr><td class="pad" style="padding:0 24px 28px">${T0}${row('font-size:14px;line-height:22px;color:#4A4A4A', `${esc(x.fwd)} ${link(`${SITE}/subscribe/?list=offplan&p=email-${no}&lang=${l}`, x.fwd2)}`)}</table></td></tr>
<tr><td class="pad" style="padding:0 24px 24px">${T0}${row('font-size:12px;line-height:18px;color:#4A4A4A', `${esc(fill(x.src, { date }))}<br>${esc(x.why)} <a href="{{UNSUB}}" target="_blank" style="color:#223777;text-decoration:underline;font-weight:700">${esc(x.stop)}</a>${cfg.address ? `<br><span dir="ltr">Dubai Property Nest, ${esc(cfg.address).replace(/ (?=\d)/g, '&nbsp;')}</span>` : ''}`)}</table></td></tr>
<tr><td bgcolor="#223777" style="background:#223777;padding:20px 24px" class="pad">${T0}<tr><td align="${st}" valign="middle"><img src="${IMG}logo-white.png" width="150" height="16" alt="Dubai Property Nest" style="display:block;border:0;width:150px;height:auto"></td><td align="${en}" valign="middle"><table role="presentation" cellpadding="0" cellspacing="0" border="0" dir="ltr"><tr><td class="tagl" align="center" style="font-family:Georgia,'Times New Roman',serif;font-style:italic;font-size:15px;line-height:20px;color:#FFFFFF;white-space:nowrap">Homes, Land and Beyond</td></tr><tr><td align="center" style="padding:8px 0 0"><table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>${social.map(([f, n, u]) => `<td style="padding:0 7px"><a href="${u}" target="_blank"><img src="${IMG}i-${f}.png" width="17" height="17" alt="${n}" style="display:block;border:0;width:17px;height:17px"></a></td>`).join('')}</tr></table></td></tr><tr><td align="center" style="padding:9px 0 0;font-family:${F};font-size:12px;line-height:16px"><a href="${SITE}${lx}/" target="_blank" style="color:#FFFFFF;text-decoration:underline">dubaipropertynest.com</a></td></tr></table></td></tr></table></td></tr>
</table></td></tr></table></body></html>
`;
    const txt = [is.theme[l], x.lab + ', ' + fill(x.issue, { n: no }), '', ...set.flatMap(p => [p.n, by(p), `${x.from}: ${price(p)}`, note(p), ...facts(p).map(f => f.join(': ')), outside(p) ? '' : x.permit, `${p.film ? x.watch : x.see}: ${page(p)}`, `${x.wa2}: ${waLink(p)}`].filter(Boolean).concat('')),
      ...(moved.length ? [x.moved, ...moved.map(s => fill(x.movedl, { name: all.find(p => p.slug === s).n, old: t('AED ' + prev[s]), new: t('AED ' + prices[s]) })), ''] : []), `${x.tip}: ${is.tip[l]}`, '', fill(x.src, { date }), x.why, `${x.stop}: {{UNSUB}}`, cfg.address ? 'Dubai Property Nest, ' + cfg.address : '', 'WhatsApp +971 56 587 9150', 'dubaipropertynest.com'].join('\n') + '\n';
    files[l] = { html, txt };
  }
  const meta = { issue: no, checked: cfg.checked, address: cfg.address, projects: set.map(x => x.slug), subject, prices };
  if (opt.write !== false) { const d = path.join(opt.out || path.join(ROOT, 'tools/news/out'), String(no).padStart(2, '0')); fs.mkdirSync(d, { recursive: true });
    for (const l of LANGS) for (const e of ['html', 'txt']) fs.writeFileSync(path.join(d, `${l}.${e}`), files[l][e]);
    fs.writeFileSync(path.join(d, 'meta.json'), JSON.stringify(meta, null, 1) + '\n'); }
  return { files, meta };
}
module.exports = { build, projects, outside, code, LANGS };
if (require.main === module) { const n = +process.argv[2]; if (!n) { console.error('Which issue? node tools/news/build_issue.js 1'); process.exit(1); } const r = build(n); console.log(`Issue ${n}: ${r.meta.projects.join(', ')}\n${Object.values(r.meta.subject).join('\n')}`); }
