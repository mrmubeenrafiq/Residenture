// The owner's rule (Dec 28, 2026): nothing we publish says where our data, prices or facts came from.
// No data supplier or portal names, no "Source: ...", no "checked <date>". Sources belong in tools/offplan_ledger.csv only.
// Named news and named market reports are allowed.
//   node tools/test_no_sources.js         pages and texts written by hand (index.html, project pages, guides, translations, emails, newsletter)
//   node tools/test_no_sources.js --all   also the generated pages; build_pages.js runs both on every push, and stops if a line comes back
const fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '..');
const BAD = [
  /reelly|dxb ?interact|property ?finder|bayut|dubizzle|property monitor|dubai data and statistics/i,
  /(?<![\w-])sources? ?: ?[A-Z\u0400-\u04ff\u0600-\u06ff]|المصدر ?:|来源：|Источник:/,
  /\bchecked (?:on )?(?:\$?\{|\d{1,2} [A-Z])|vérifiée?s? le (?:\{|\d)|تم التحقق منها|(?:\}|日)核实|核对日期|проверен[аоы]? (?:\{|\d)/i,
  /\(reported\)|\bas reported\b|reported by|agents report|(?:another|other) (?:listing|portal)s?\b|listing shows|between portals|\bdata from\b|according to (?:our|the) (?:data|listing)/i,
];
const read = f => fs.readFileSync(path.join(ROOT, f), 'utf8');
function files(dir = '', out = []) {
  for (const d of fs.readdirSync(path.join(ROOT, dir), { withFileTypes: true })) {
    if (d.name[0] === '.' || d.name === 'node_modules') continue;
    const f = path.posix.join(dir, d.name);
    if (d.isDirectory()) { if (!/^(tools|dpn-images|dpn-video|lands-cards|geo)$/.test(f)) files(f, out); }
    else if (/\.(html|js|json|php|txt|xml)$/.test(d.name) && f !== 'i18n/missing.txt') out.push(f);
  }
  return out;
}
const generated = (f, s) => /^(fr|ar|zh|ru)\//.test(f) || /^i18n\/([a-z]+\.js|gen\/)/.test(f) || (f !== 'index.html' && s.includes('window.__R='));
function scan(name, s) {
  const hits = [];
  s = s.replace(/data:[\w/+.;=-]+,[^"')\s]*/g, '');
  for (const r of BAD) { const m = s.match(r); if (m) hits.push(`${name}: ...${s.slice(Math.max(0, m.index - 50), m.index + 70).replace(/\s+/g, ' ')}...`); }
  return hits;
}
function check(all) {
  const hits = [];
  for (const f of files()) { const s = read(f); if (all || !generated(f, s)) hits.push(...scan(f, s)); }
  // every newsletter issue, every language, page and plain text
  const { build } = require('./news/build_issue'), cfg = JSON.parse(read('tools/news/issues.json'));
  for (const { no } of cfg.issues) for (const [l, f] of Object.entries(build(no, { write: false }).files)) for (const k of ['html', 'txt']) hits.push(...scan(`newsletter ${no} ${l} ${k}`, f[k]));
  if (hits.length) throw new Error('These say where our data came from, which we never publish:\n  ' + hits.join('\n  '));
}
module.exports = { check, scan };
if (require.main === module) { check(process.argv.includes('--all')); console.log('ok: no data source is named' + (process.argv.includes('--all') ? ', generated pages included' : '')); }
