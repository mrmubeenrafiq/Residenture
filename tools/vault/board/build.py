#!/usr/bin/env python3
"""Listings Vault board build v4 = v3 + newsletter replies strip.
   python3 build.py SNAPSHOT_FILE OUT.html [TEMPLATE]
Same as v2 (Buyer Match strip when matches.json and vault_addon.html sit next to this file).
New: when wa_checks.json sits next to this file, each number shows what the WhatsApp look-up found:
   yes = WhatsApp button | no = "Not on WhatsApp" + Call | bad = "Phone needed" (wrong digits)
   not in the file yet = "WhatsApp not checked yet" + Call (on the buyer strip the button stays)
wa_checks.json: {"971500000000": {"wa": "yes", "on": "2026-12-30"}, ...}  PRIVATE, holds phone numbers.
New in v4: when news_addon.html sits next to this file and the snapshot has "news", the newsletter replies strip goes on top.
A missing or broken news_addon.html, matches.json or wa_checks.json never stops the page (it is simply left out)."""
import json, os, re, sys

WA_OLD = 'return d.length>7&&!OWN9.includes(d.slice(-9))?`<a class="wa"'
WA_NEW = ('if(window.WAC&&d.length>7&&!OWN9.includes(d.slice(-9))&&WAC[d]!=="yes")'
          'return WAC[d]==="bad"?`<span class="pn">Phone needed</span>`:'
          '`<span class="pn">${WAC[d]==="no"?"Not on WhatsApp":"WhatsApp not checked yet"}</span>'
          '<a class="wa em" href="tel:+${d}">Call</a>`;' + WA_OLD)
BM_OLD = """if(w)h+='<a class="w" href="https://wa.me/'"""
BM_NEW = ("""const wk=w&&window.WAC?WAC[w]:'';if(wk==='no')h+='<span class="bpn">Not on WhatsApp</span>';"""
          """else if(wk==='bad')h+='<span class="bpn">WhatsApp: Phone needed</span>';else """ + BM_OLD)
TG_OLD = 'if(!w&&c.tg)'
TG_NEW = "if((!w||wk==='no'||wk==='bad')&&c.tg)"


def add_wa_labels(t, checks):
    """Return (html, note). Leaves the page exactly as it was when a hook is not found."""
    ok = {re.sub(r'\D', '', k): c['wa'] for k, c in checks.items()
          if isinstance(c, dict) and c.get('wa') in ('yes', 'no', 'bad')}
    if not ok:
        return t, 'wa labels skipped: no results in file'
    if t.count(WA_OLD) != 1 or t.count('<body>') != 1:
        return t, 'wa labels skipped: button code changed'
    t = t.replace('<body>', '<body><script>window.WAC=' + json.dumps(ok, separators=(',', ':')) + '</script>', 1)
    t = t.replace(WA_OLD, WA_NEW, 1)
    if t.count(BM_OLD) == 1 and t.count(TG_OLD) == 1:
        t = t.replace(BM_OLD, BM_NEW, 1).replace(TG_OLD, TG_NEW, 1)
    n = list(ok.values())
    return t, 'wa labels: %d yes, %d no, %d wrong' % (n.count('yes'), n.count('no'), n.count('bad'))


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    raw = open(sys.argv[1], encoding='utf-8').read()
    line = next((l for l in raw.splitlines() if l.startswith('VAULTJSON ')), None)
    if not line:
        sys.exit('no VAULTJSON line in snapshot')
    d = json.loads(line[len('VAULTJSON '):])
    for k in ('at', 'owners', 'listings', 'reqs'):
        if k not in d: sys.exit('snapshot missing ' + k)
    blob = json.dumps(d, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    tpl = sys.argv[3] if len(sys.argv) > 3 else 'template.html'
    t = open(os.path.join(here, tpl), encoding='utf-8').read()
    note = 'no buyer-match strip'
    mb = None
    try:
        m = json.load(open(os.path.join(here, 'matches.json'), encoding='utf-8'))
        addon = open(os.path.join(here, 'vault_addon.html'), encoding='utf-8').read()
        anchor = '<div class="bsw" id="bsw"></div>'
        if anchor in t:
            mb = json.dumps(m, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
            t = t.replace(anchor, addon + anchor, 1)
            note = '%d buyer matches' % sum(1 for r in m.get('requests', []) if r.get('status') == 'match')
    except (OSError, ValueError) as e:
        note = 'buyer-match skipped: %s' % type(e).__name__
    # newsletter replies: the data comes with the snapshot, the look is in news_addon.html
    nb, nnote = None, 'no newsletter strip'
    try:
        news = d.get('news')
        if news and isinstance(news.get('rows'), list):
            naddon = open(os.path.join(here, 'news_addon.html'), encoding='utf-8').read()
            anchor = '<div class="bsw" id="bsw"></div>'
            if anchor in t:
                nb = json.dumps(news, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
                t = t.replace(anchor, naddon + anchor, 1)
                nnote = '%d newsletter replies' % len(news['rows'])
    except (OSError, ValueError, AttributeError, TypeError) as e:
        nnote = 'newsletter strip skipped: %s' % type(e).__name__
    # labels go in before the data, so nothing inside the data can be mistaken for page code
    try:
        checks = json.load(open(os.path.join(here, 'wa_checks.json'), encoding='utf-8'))
        t, wnote = add_wa_labels(t, checks)
    except (OSError, ValueError, AttributeError, TypeError) as e:
        wnote = 'wa labels skipped: %s' % type(e).__name__
    parts = t.split('__DATA__')
    # one pass, so a mark inside somebody's text is never read as ours
    fill = {k: v for k, v in (('__MATCHES__', mb), ('__NEWS__', nb)) if v is not None}
    if fill:
        parts = [re.sub('|'.join(fill), lambda m: fill[m.group(0)], p) for p in parts]
    open(sys.argv[2], 'w', encoding='utf-8').write(blob.join(parts))
    print('built', len(d['listings']), 'listings', len(d['reqs']), 'needs', len(d['owners']), 'owners, at', d['at'], '|', note, '|', wnote, '|', nnote)


if __name__ == '__main__':
    main()
