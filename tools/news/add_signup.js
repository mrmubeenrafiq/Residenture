// Puts the off-plan films sign-up box on EVERY off-plan page at once: the off-plan list and project pages (index.html draws them)
// and all stand-alone project pages. The words and the look live only here. Safe to run again; run it after adding a new project page:
//   node tools/news/add_signup.js
// Translations: i18n/src/{fr,ar,zh,ru}.json ("site"). The box posts to /subscribe/, which picks the language from the page it was sent from.
const fs = require('fs'), path = require('path');
const ROOT = process.env.DPN_ROOT || path.resolve(__dirname, '../..');

const CSS = `.nws{padding-top:40px;padding-bottom:40px}.nwb{border-inline-start:4px solid #D4A017;padding-inline-start:20px;max-width:640px}.nwb .nwl{font:600 11px/1.4 Montserrat,Arial,sans-serif;letter-spacing:.2em;text-transform:uppercase;color:#4A4A4A;margin:0}.nwb h2{margin:8px 0 10px;font:700 clamp(21px,2.4vw,26px)/1.25 Montserrat,Arial,sans-serif;color:#223777;letter-spacing:0}.nwb p{color:#4A4A4A;margin:0}.nwb label{display:block;font:600 13px/1.4 Montserrat,Arial,sans-serif;color:#223777;margin:18px 0 6px}.nwr{display:flex;flex-wrap:wrap;gap:0 10px;align-items:flex-end}.nwf{flex:1 1 200px;min-width:0}.nwr input{box-sizing:border-box;width:100%;font:500 16px Montserrat,Arial,sans-serif;color:#1A1A1A;background:#fff;border:1px solid #C9CFDF;border-radius:2px;padding:13px 12px}.nwr button{flex:0 0 auto;margin-top:12px;font:600 15px Montserrat,Arial,sans-serif;color:#fff;background:#223777;border:0;border-radius:2px;padding:14px 22px;cursor:pointer}.nwb .nws2{font-size:12px;line-height:1.5;margin-top:10px}.nwh{position:absolute;left:-9999px;height:0;overflow:hidden}@media(max-width:520px){.nwr button{flex:1 1 100%}}`;
const box = slug => `<div class="nwb"><p class="nwl">Off-plan films by email</p><h2>Three projects a week, each with its film</h2><p>The first payment and the full payment plan for each, step by step. No sales calls.</p><form method="post" action="/subscribe/"><input type="hidden" name="a" value="subscribe"><input type="hidden" name="list" value="offplan"><input type="hidden" name="offplan" value="1"><input type="hidden" name="p" value="${slug}"><div class="nwh"><input name="hp" tabindex="-1" autocomplete="off" aria-hidden="true"></div><div class="nwr"><div class="nwf"><label for="nw-n">First name (optional)</label><input id="nw-n" name="name" maxlength="40" autocomplete="given-name"></div><div class="nwf"><label for="nw-e">Your email</label><input id="nw-e" type="email" name="email" required maxlength="120" autocomplete="email" placeholder="you@email.com" dir="ltr"></div><button type="submit">Send me the films</button></div></form><p class="nws2">At most one email a week from Dubai Property Nest. You confirm by email first, and every email has a one-tap unsubscribe.</p></div>`;

const adPages = () => fs.readdirSync(ROOT, { withFileTypes: true }).filter(d => d.isDirectory()).map(d => d.name)
  .filter(d => { const f = path.join(ROOT, d, 'index.html'); return fs.existsSync(f) && /<form class="form" id="lead"/.test(fs.readFileSync(f, 'utf8')); });

function inAdPage(html, slug) {
  html = html.replace(/<!--films-->[\s\S]*?<!--\/films-->\n*/g, '');
  const at = html.indexOf('<section class="cta">');
  if (at < 0) throw new Error('No <section class="cta"> on ' + slug);
  return html.slice(0, at) + `<!--films--><style>${CSS}</style><section class="nws" id="films"><div class="wrap">${box(slug)}</div></section><!--/films-->\n\n` + html.slice(at);
}
function inIndex(html) {
  html = html.replace(/\/\*films\*\/[\s\S]*?\/\*\/films\*\/\n?/, '');
  if (html.split('offForm()').length !== 3) throw new Error('index.html: expected offForm() on the project pages and on the lists, found ' + (html.split('offForm()').length - 1));
  // the page build adds its own tags after this style, so an existing one is changed where it stands
  const css = `<style id="nwcss">${CSS}</style>`, old = /<style id="nwcss">[\s\S]*?<\/style>/;
  html = old.test(html) ? html.replace(old, () => css) : html.replace('</head>', () => css + '</head>');
  const fn = '/*films*/const filmBox=s=>`<section class="nws" id="films">' + box('${s}') + '</section>`;/*/films*/\n';
  html = html.replace('const offForm=()=>', () => fn + 'const offForm=()=>');
  // project page: its own name goes with the sign-up; list pages: "off-plan"
  let n = 0; return html.replace(/\+offForm\(\)(?:\+filmBox\([^;]*?\))?;/g, () => ++n === 1 ? '+offForm()+filmBox(lslug(pj.n));' : "+offForm()+filmBox('off-plan');");
}
module.exports = { CSS, box, adPages, inAdPage, inIndex };
if (require.main === module) {
  const put = (f, fn) => { const a = fs.readFileSync(f, 'utf8'), b = fn(a); if (a !== b) fs.writeFileSync(f, b); };
  put(path.join(ROOT, 'index.html'), inIndex);
  const ads = adPages(); for (const s of ads) put(path.join(ROOT, s, 'index.html'), h => inAdPage(h, s));
  console.log(`Sign-up box on the off-plan list, every project page and ${ads.length} stand-alone pages`);
}
