// Builds real, crawlable pages from index.html (same design, same data).
// Run after ANY change to index.html:  node tools/build_pages.js
// It renders every route in a headless browser, then writes
//   /<path>/index.html  for each route, the prerendered home into index.html,
//   and a fresh sitemap.xml, then the language copies (tools/build_languages.js). A GitHub Action runs it on every push to main.
const fs = require('fs'), path = require('path'), http = require('http');
const chromium = process.env.DPN_BROWSER ? require(process.env.DPN_BROWSER) : require('playwright').chromium;
const { buildLanguages } = require('./build_languages');
const noSources = require('./test_no_sources').check; // the build stops if a page says where our data came from

const ROOT = path.resolve(__dirname, '..');
const SITE = 'https://dubaipropertynest.com';
const SECTION = { communities: 'Communities', 'off-plan': 'Off-plan', properties: 'Properties', residential: 'Residential',
  commercial: 'Commercial', land: 'Land', 'prime-collection': 'Prime Collection', about: 'About', 'dpn-interiors': 'DPN Interiors', 'list-your-property': 'List your property', in: null };
const esc = s => String(s).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');

function serve() {
  const types = { '.html': 'text/html', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.jpg': 'image/jpeg', '.png': 'image/png', '.mp4': 'video/mp4', '.ico': 'image/x-icon' };
  return new Promise(res => {
    const s = http.createServer((q, r) => {
      let p = decodeURIComponent(q.url.split('?')[0]);
      if (p.endsWith('/')) p += 'index.html';
      const f = path.join(ROOT, p);
      if (!f.startsWith(ROOT) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
      r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' });
      fs.createReadStream(f).pipe(r);
    }).listen(0, '127.0.0.1', () => res(s));
  });
}

(async () => {
  noSources();
  const src = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8')
    .replace(/<!--pre-->[\s\S]*?<!--\/pre-->/, '<!--pre--><!--/pre-->');
  if (!src.includes('<!--pre--><!--/pre-->')) throw new Error('index.html is missing the <!--pre--><!--/pre--> marker inside #v');
  fs.writeFileSync(path.join(ROOT, 'index.html'), src); // render from a clean template

  const server = await serve(), base = `http://127.0.0.1:${server.address().port}`;
  const browser = await chromium.launch(), page = await browser.newPage();
  await page.addInitScript(() => { window.DPN_BUILD = 1; }); // no language switch and no converted prices while building
  const errors = []; page.on('pageerror', e => errors.push(e.message));
  await page.goto(`${base}/index.html`); await page.waitForTimeout(300);
  const RP = await page.evaluate(() => RP);

  const today = new Date().toISOString().slice(0, 10), urls = [];
  for (const [k, p] of Object.entries(RP)) {
    await page.goto(`${base}/index.html#/${k}`); await page.waitForTimeout(150);
    const r = await page.evaluate(() => ({ html: document.getElementById('v').innerHTML, title: document.title,
      desc: document.querySelector('meta[name=description]').content, h1: (document.querySelector('#v h1') || {}).textContent || '' }));
    if (!r.html.trim()) throw new Error('Empty render for route ' + k);
    const url = SITE + p, home = p === '/';
    const segs = p.split('/').filter(Boolean), crumbs = [{ n: 'Home', u: SITE + '/' }];
    segs.forEach((s, i) => { const u = SITE + '/' + segs.slice(0, i + 1).join('/') + '/'; const last = i === segs.length - 1;
      const n = last ? (r.h1.trim() || r.title.split(' | ')[0]) : SECTION[s]; if (n) crumbs.push({ n, u }); });
    const bc = { '@context': 'https://schema.org', '@type': 'BreadcrumbList', itemListElement: crumbs.map((c, i) => ({ '@type': 'ListItem', position: i + 1, name: c.n, item: c.u })) };
    let out = src.replace('<!--pre--><!--/pre-->', `<!--pre-->${r.html}<!--/pre-->`)
      .replace(/<title>[\s\S]*?<\/title>/, `<title>${esc(r.title)}</title>`)
      .replace(/<meta name="description" content="[^"]*">/, `<meta name="description" content="${esc(r.desc)}">`)
      .replace(/<link rel="canonical" href="[^"]*">/, `<link rel="canonical" href="${url}">`)
      .replace(/<meta property="og:url" content="[^"]*">/, `<meta property="og:url" content="${url}">`)
      .replace(/<meta property="og:title" content="[^"]*">/, `<meta property="og:title" content="${esc(r.title)}">`)
      .replace(/<meta property="og:description" content="[^"]*">/, `<meta property="og:description" content="${esc(r.desc)}">`);
    if (!home) {
      out = out.replace('</title>', `</title>\n<script>window.__R='#/${k}'</script>`)
        .replace(/<div id="home-hero">[\s\S]*?<\/div><\/div>/, '<div id="home-hero" style="display:none"></div>')
        .replace('</head>', `<script type="application/ld+json">${JSON.stringify(bc)}</script>\n</head>`);
    }
    const file = home ? path.join(ROOT, 'index.html') : path.join(ROOT, p, 'index.html');
    fs.mkdirSync(path.dirname(file), { recursive: true }); fs.writeFileSync(file, out);
    urls.push(url);
  }
  server.close();
  if (errors.length) throw new Error('Page errors: ' + errors.join('; '));
  fs.writeFileSync(path.join(ROOT, 'sitemap.xml'), '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    urls.map(u => `  <url><loc>${u}</loc><lastmod>${today}</lastmod></url>`).join('\n') + '\n</urlset>\n');
  console.log(`Built ${urls.length} pages and sitemap.xml`);
  await buildLanguages(browser); // French, Arabic, Chinese and Russian copies, language button, currency display
  await browser.close();
  require('./news/build_answers').write(); // ready answers to newsletter replies, with today's website prices
  noSources(true);
})().catch(e => { console.error(e); process.exit(1); });
