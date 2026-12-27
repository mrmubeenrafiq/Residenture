// node tools/news/test_news.js   checks every issue in every language, and that the sign-up box is on every off-plan page
const fs = require('fs'), path = require('path'), os = require('os'), assert = require('assert'), { execFileSync } = require('child_process');
const ROOT = path.resolve(__dirname, '../..'), { build, projects } = require('./build_issue.js'), cfg = JSON.parse(fs.readFileSync(path.join(__dirname, 'issues.json'), 'utf8'));
const read = f => fs.readFileSync(path.join(ROOT, f), 'utf8'), out = fs.mkdtempSync(path.join(os.tmpdir(), 'news-')), all = projects(), seen = new Set();
for (const is of cfg.issues) {
  const r = build(is.no, { out }), slugs = r.meta.projects, set = slugs.map(s => all.find(x => x.slug === s)); slugs.forEach(s => { assert(!seen.has(s), s + ' is in two issues'); seen.add(s); });
  for (const l of ['en', 'fr', 'ar', 'zh', 'ru']) {
    const h = r.files[l].html, t = r.files[l].txt, w = `issue ${is.no} ${l}: `;
    assert(h.includes('{{UNSUB}}') && t.includes('{{UNSUB}}'), w + 'stop link'); assert(!/undefined|NaN|\[PRICE|\u2014/.test(h + t), w + 'gap or long dash');
    assert(cfg.address && h.replace(/&nbsp;/g, ' ').split(cfg.address).length === 2 && t.split(cfg.address).length === 2, w + 'postal address once in the footer');
    assert(Buffer.byteLength(h) < 100000, w + 'Gmail cuts emails over 102 KB');
    const refs = new Set([...h.matchAll(/Ref%20(NL-[A-Z0-9]+)/g)].map(m => m[1])); assert.strictEqual(refs.size, slugs.length, w + 'one WhatsApp ref per project');
    for (const m of h.matchAll(/wa\.me\/(\d+)/g)) assert.strictEqual(m[1], '971565879150');
    const outside = set.filter(x => /Sharjah/.test(x.l)).length; assert.strictEqual(h.split('805477').length - 1, slugs.length - outside, w + 'permit number on Dubai projects only');
    for (const m of h.matchAll(/https:\/\/dubaipropertynest\.com(\/[^"?]*)/g)) { const f = m[1].replace(/^\/(fr|ar|zh|ru)(?=\/)/, ''); assert(fs.existsSync(path.join(ROOT, f)), w + 'dead link ' + m[1]); }
  }
}
const pages = all.filter(x => x.ad); for (const x of pages) { assert(seen.has(x.slug), x.n + ' is in no issue'); assert.strictEqual(read(x.page + '/index.html').split('<!--films-->').length, 2, x.page + ' needs the sign-up box once (node tools/news/add_signup.js)'); }
const sum = () => pages.map(x => read(x.page + '/index.html')).join('') + read('index.html'); const a = sum();
execFileSync('node', [path.join(__dirname, 'add_signup.js')], { cwd: ROOT }); assert.strictEqual(sum(), a, 'add_signup.js must change nothing on a second run');
console.log(`ok: ${cfg.issues.length} issues, 5 languages, ${pages.length} project pages`);
