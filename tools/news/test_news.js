// node tools/news/test_news.js   checks every issue in every language, and that the sign-up box is on every off-plan page
const fs = require('fs'), path = require('path'), os = require('os'), assert = require('assert'), { execFileSync } = require('child_process');
const ROOT = path.resolve(__dirname, '../..'), { build, projects } = require('./build_issue.js'), cfg = JSON.parse(fs.readFileSync(path.join(__dirname, 'issues.json'), 'utf8'));
const W = JSON.parse(fs.readFileSync(path.join(__dirname, 'projects.json'), 'utf8')), num = s => +s.replace(/[^\d]/g, '');
const read = f => fs.readFileSync(path.join(ROOT, f), 'utf8'), out = fs.mkdtempSync(path.join(os.tmpdir(), 'news-')), all = projects(), seen = new Set();
for (const is of cfg.issues) {
  const r = build(is.no, { out }), slugs = r.meta.projects, set = slugs.map(s => all.find(x => x.slug === s)); assert(slugs.length <= 4, 'issue ' + is.no + ': four projects at most'); slugs.forEach(s => { assert(!seen.has(s), s + ' is in two issues'); seen.add(s); });
  for (const l of ['en', 'fr', 'ar', 'zh', 'ru']) {
    const h = r.files[l].html, t = r.files[l].txt, w = `issue ${is.no} ${l}: `;
    assert(h.includes('{{UNSUB}}') && t.includes('{{UNSUB}}'), w + 'stop link'); assert(!/undefined|NaN|\[PRICE|\u2014/.test(h + t), w + 'gap or long dash');
    assert(cfg.address && h.replace(/&nbsp;/g, ' ').split(cfg.address).length === 2 && t.split(cfg.address).length === 2, w + 'postal address once in the footer');
    assert(h.split('{{HI}}').length === 2 && t.startsWith('{{HI}}') && r.meta.hi[l][0].includes('{name}') && !r.meta.hi[l][1].includes('{'), w + 'one greeting, with and without a name');
    assert(h.indexOf('/dpn-images/news/' + set[0].page) < h.indexOf('{{HI}}'), w + 'the film comes first');
    for (const x of set) { const p = W.p[x.slug]; for (const s of [p.hook[l], p.case[l]]) assert(h.includes(s.replace(/&/g, '&amp;').replace(/"/g, '&quot;')) && t.includes(s), w + x.slug + ' words'); }
    assert(Buffer.byteLength(h) < 100000, w + 'Gmail cuts emails over 102 KB');
    const refs = new Set([...h.matchAll(/Ref%20(NL-[A-Z0-9]+)/g)].map(m => m[1])); assert.strictEqual(refs.size, slugs.length, w + 'one WhatsApp ref per project');
    for (const m of h.matchAll(/wa\.me\/(\d+)/g)) assert.strictEqual(m[1], '971565879150');
    const outside = set.filter(x => /Sharjah/.test(x.l)).length; assert.strictEqual(h.split('805477').length - 1, slugs.length - outside, w + 'permit number on Dubai projects only');
    for (const m of h.matchAll(/https:\/\/dubaipropertynest\.com(\/[^"?]*)/g)) { const f = m[1].replace(/^\/(fr|ar|zh|ru)(?=\/)/, ''); assert(fs.existsSync(path.join(ROOT, f)), w + 'dead link ' + m[1]); }
  }
}
// The amounts of every project add up to its starting price, and no text makes a promise we cannot prove.
for (const is of cfg.issues) { const t = build(is.no, { write: false }).files.en.txt; for (const s of [is.main, ...is.more]) { const x = all.find(p => p.slug === s), at = t.indexOf('\n' + x.n + '\n'), part = t.slice(at).split('Also offered')[0].split('Amounts are')[0];
  const a = [...part.matchAll(/^- [^:]+: AED ([\d,]+) \((\d+)%/gm)]; assert(Math.abs(a.reduce((q, m) => q + num(m[1]), 0) - num(x.fp)) <= a.length, s + ': the steps do not add up to the price'); assert.strictEqual(a.reduce((q, m) => q + +m[2], 0), 100, s); } }
const words = JSON.stringify([W.p, W.grow, W.market]); assert(!/guarantee|will rise|will grow|appreciat|discount|cheaper|used to cost|buyer.s market|last chance|hurry|only today|AED [\d,]{5,}/i.test(words), 'a promise, an old price, an offer or a typed price in projects.json');
for (const s in W.p) for (const k of ['hook', 'case']) assert.deepStrictEqual(Object.keys(W.p[s][k]).sort(), ['ar', 'en', 'fr', 'ru', 'zh'], s + ' ' + k);
assert.throws(() => build(1, { write: false, words: { ...W, checked: '2026-01-01', p: Object.fromEntries(Object.entries(W.p).map(([k, v]) => [k, { ...v, checked: undefined }])) } }), /both on the same day/); { const b = JSON.parse(JSON.stringify(W)); b.p[cfg.issues[0].main].checked = '2026-01-01'; assert.throws(() => build(1, { write: false, words: b }), /both on the same day/); b.p[cfg.issues[0].main] = JSON.parse(JSON.stringify(W.p[cfg.issues[0].main])); b.p[cfg.issues[0].main].steps[1][4][0] = 6; assert.throws(() => build(1, { write: false, words: b }), /single payments/); } { const b = JSON.parse(JSON.stringify(W)); b.p[cfg.issues[0].main].steps[0][1] = 30; assert.throws(() => build(1, { write: false, words: b }), /add up|website says/); }
const pages = all.filter(x => x.ad); for (const x of pages) { assert(seen.has(x.slug), x.n + ' is in no issue'); assert.strictEqual(read(x.page + '/index.html').split('<!--films-->').length, 2, x.page + ' needs the sign-up box once (node tools/news/add_signup.js)'); }
const sum = () => pages.map(x => read(x.page + '/index.html')).join('') + read('index.html'); const a = sum();
const op = require('./build_issue').build(1, { write: false, open: true }).files.en; for (const v of [op.html, op.txt]) { assert(!/signed up for our|confirmed by email|UNSUB|friend/.test(v), 'the open version must not say they signed up'); assert(/reply STOP/.test(v)); }
assert.strictEqual(require('./build_issue').build(1, { write: false, open: true }).meta.projects.length, 2, 'the open version keeps its two projects');
{ const B = require('./build_issue'), c = JSON.parse(require('fs').readFileSync(require('path').join(__dirname, 'issues.json'), 'utf8')), seen = [], subj = new Set();
  for (let k = 1; B.openIssue(c, k); k++) { const m = B.build(k, { write: false, open: true }).meta; seen.push(...m.projects); subj.add(m.subject.en); assert(/films and full payment plans$/.test(m.subject.en)); }
  const all = c.issues.flatMap(i => [i.main, ...i.more]); assert.deepStrictEqual(seen, all, 'the open emails show every project once'); const n = c.issues.reduce((a, i) => a + Math.ceil((1 + i.more.length) / 2), 0); assert.strictEqual(subj.size, n);
  const a = require('./build_answers').answers(); assert.strictEqual(Object.keys(a.subjects).length, n); assert.deepStrictEqual(Object.keys(a.open).map(Number), Array.from({ length: n }, (_, i) => i + 1), 'the emails are numbered without a gap'); assert.deepStrictEqual(a.open[1], ['palm-central-private-residences', 'shahrukhz-residences']); }
execFileSync('node', [path.join(__dirname, 'add_signup.js')], { cwd: ROOT }); assert.strictEqual(sum(), a, 'add_signup.js must change nothing on a second run');
require('../test_no_sources.js').check(); // never say where our data came from
console.log(`ok: ${cfg.issues.length} issues, 5 languages, ${pages.length} project pages`);
