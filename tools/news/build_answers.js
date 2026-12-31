// Facts for the ready answers to newsletter replies, one entry per off-plan project, in English.
//   node tools/news/build_answers.js      -> tools/news/out/answers.json (read by tools/vault/news_replies.py)
// Prices, home types and handover come from the website list, the payment steps and location from projects.json: the same figures the newsletter prints.
// build_pages.js runs this on every push, so an answer never shows another price than the website.
const fs = require('fs'), path = require('path');
const { projects, openIssue } = require('./build_issue.js');
const ROOT = path.resolve(__dirname, '../..'), SITE = 'https://dubaipropertynest.com';
const json = f => JSON.parse(fs.readFileSync(path.join(__dirname, f), 'utf8'));

// What readers call a project. Only words that point to one project.
const ALIAS = {
  'the-grounds-by-aldar': ['the grounds', 'grounds by aldar'], 'palm-springs': ['palm springs', 'palm spring'],
  'palm-central-private-residences': ['palm central', 'palm jebel ali'], 'shahrukhz-residences': ['shahrukhz', 'shahrukh', 'shah rukh', 'shahrukh khan', 'srk'],
  'lagoons-valencia': ['valencia', 'damac lagoons', 'lagoons'], 'azizi-florence': ['florence'], 'chelsea-residences-final-tower': ['chelsea'],
  'tilal-binghatti': ['tilal'], 'greenz-by-danube': ['greenz'], 'the-willows-sobha-sanctuary': ['willows', 'sobha sanctuary'],
  'creek-views-iv': ['creek views', 'creek view'], 'greencrest': ['greencrest', 'green crest'], 'golf-vale': ['golf vale', 'golfvale'],
  'damac-islands-phase-2': ['damac islands', 'damac island'], 'damac-riverside-views': ['riverside views', 'damac riverside', 'riverside'],
  'azizi-milan': ['milan'], 'azizi-venice': ['venice'], 'oceanz': ['oceanz', 'oceans by danube'], 'mercedes-benz-places': ['mercedes', 'mercedes benz'],
  'bugatti-residences': ['bugatti'], 'burj-binghatti-jacob-and-co-residences': ['burj binghatti', 'jacob and co', 'jacob & co', 'jacob co'],
  'six-senses-residences': ['six senses', '6 senses'], 'eden-house-the-park': ['eden house'], 'damac-district': ['damac district'],
  'dugasta-paradise': ['dugasta paradise', 'paradise view', 'paradise'], 'al-haseen-residences-5': ['al haseen', 'haseen'], 'astra-residences': ['astra'],
  'provenza-residences': ['provenza'], 'the-wilds': ['the wilds', 'wilds'],
};
const MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const aed = n => 'AED ' + Math.round(n).toLocaleString('en-US');
const LABEL = { b: () => 'On booking', w: n => `Within ${n} month${n > 1 ? 's' : ''}`, c: () => 'While it is built', h: () => 'When you get the keys', p: n => `Over ${n} months after the keys` };

function answers() {
  const words = json('projects.json'), cfg = json('issues.json'), S = json('strings.json').en, p = {};
  for (const x of projects().filter(x => x.ad)) {
    const w = words.p[x.slug]; if (!w) throw new Error('No words in projects.json for ' + x.slug);
    if (!ALIAS[x.slug]) throw new Error('Add the names readers use for ' + x.slug + ' to ALIAS in build_answers.js');
    const from = +x.fp.replace(/,/g, ''); if (!from) throw new Error('No price on the site for ' + x.slug);
    const steps = w.steps.map(([k, pct, n, each]) => { const part = k === 'c' && n ? `, ${n} payments${each ? ` of ${each}%` : ''}` : '';
      return `${LABEL[k](n)}: ${pct}% (${aed(from * pct / 100)}${part})`; });
    const alt = (w.alt || []).slice(0, 1).map(a => `Another plan: ${a[0]}% on booking, ${a[1]}% while it is built, ${a[2]}% ${a[3] ? `over ${a[3]} months after the keys` : 'with the keys'}.`)[0] || '';
    const built = w.built ? `At the last inspection, in ${MON[+w.built[1].slice(5, 7) - 1]} ${w.built[1].slice(0, 4)}, it was ${w.built[0]}% built.` : '';
    p[x.slug] = { n: x.n, by: x.d, area: x.l, url: SITE + x.ad, from, homes: /\d/.test(x.t) ? x.t : (cfg.homes[x.slug] || {}).en || x.t, // the website's own words, without the newsletter's "one left"
      handover: x.h, steps, alt, built,
      note: x.so ? S.from1 : /Not yet published/.test(x.fs) ? S.launch : '', loc: !w.loc ? x.where : w.metro ? w.loc.en.replace('the metro', w.metro + ' metro station') : w.loc.en, metro: !!w.metro, why: w.case.en,
      fee: /Sharjah/.test(x.l) ? 'Registration and admin fees are extra.' : 'The 4% Dubai Land Department fee and admin fees are extra.', alias: ALIAS[x.slug], checked: w.checked || words.checked };
  }
  const issues = {}; for (const i of cfg.issues) issues[i.no] = [i.main, ...i.more];
  const open = {}, subjects = {}; // which projects a reply is about when it names none: read from the subject of our email
  for (let k = 1; k <= cfg.issues.length * 2; k++) { const o = openIssue(cfg, k); if (!o) continue; open[k] = o.slugs;
    subjects[(S.subject.replace('{theme}', o.is.theme.en + (o.part === 2 ? ', part two' : ''))).toLowerCase()] = o.slugs; }
  return { checked: cfg.checked, issues, open, subjects, p };
}
function write() { const f = path.join(ROOT, 'tools/news/out/answers.json'); fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, JSON.stringify(answers(), null, 1) + '\n'); return f; }
module.exports = { answers, write };
if (require.main === module) { write(); const a = answers(); console.log(`${Object.keys(a.p).length} projects ready to answer`); }
