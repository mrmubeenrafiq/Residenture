#!/usr/bin/env python3
# DPN mailbox labels (IMAP keywords) and one-glance owner summaries. Python 3.6, standard library only.
# Lives next to dpn_daily.py on the server. Reuses its mail route (same trick as vault_mail.py); never prints a key, address or mail text.
#   python3 mail_labels.py probe          one reversible test on the newest inbox message (add a test keyword, read it back, remove it)
#   python3 mail_labels.py label [--dry]  put community, tower, bedroom, campaign and status keywords on inbox and sent mail, write summaries
# Never deletes, moves or sends mail. It only adds or removes keywords of its own (see managed()). Colours: mail_labels.json.
import csv, datetime as dt, json, os, re, sqlite3, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stop_rule
HOME = os.environ.get('VAULT_HOME', '/home/u613347052')
DB = os.path.join(HOME, 'dpn_private', 'vault', 'vault.sqlite')
SH = os.path.join(HOME, 'dpn_private', '_Shared')
CAP = 150          # keyword changes per run; the rest follows on the next run
BUDGET = 200       # seconds of mailbox changes per run
DRY = '--dry' in sys.argv

try:
    CFG = json.load(open(os.path.join(HERE, 'mail_labels.json')))
except Exception:
    CFG = {'communities': {}, 'status': {}}
CODES = {v['code'].lower(): (k, v) for k, v in CFG.get('communities', {}).items()}
STATUS = {k.lower(): v for k, v in CFG.get('status', {}).items()}
AUTO_RE = r'out of office|automatic reply|auto-?reply|autoreply|away from|vacation'


def slug(t):
    return re.sub(r'[^a-z0-9]+', '-', (t or '').lower()).strip('-')


def community_code(name):
    n = (name or '').strip().lower()
    for code, (full, _v) in CODES.items():
        if n == full.lower() or n == code: return code
    return slug(n)[:6] if n else ''


def beds_label(b):
    b = str(b or '').strip().lower()
    if not b: return ''
    if b.startswith('0') or 'studio' in b: return 'studio'
    m = re.match(r'(\d)', b)
    return m.group(1) + 'br' if m else ''


def campaign_label(campaign, sent_at):
    """'BB_owner_v3_WA' sent 2026-12-03 -> 'bb-2026-12' so a repeat campaign in 2027-03 stays apart. '' when unknown."""
    code = re.split(r'[^A-Za-z]', (campaign or '').strip())[0].lower()
    m = re.match(r'(\d{4})-(\d{2})', sent_at or '')
    return '%s-%s-%s' % (code, m.group(1), m.group(2)) if code and m else ''


def labels_for(listings, campaigns):
    """listings: dicts with community, tower, beds. campaigns: [(campaign, sent_at)]. Returns the sorted keyword set."""
    out = set()
    for l in listings:
        cc = community_code(l.get('community'))
        if not cc: continue
        out.add(cc)
        if l.get('tower'): out.add('%s_%s' % (cc, slug(l['tower'])))
        b = beds_label(l.get('beds'))
        if b: out.add('%s_%s' % (cc, b))
    for camp, at in campaigns:
        k = campaign_label(camp, at)
        if k: out.add(k)
    return sorted(out)


def managed(k):
    k = k.lower()
    if k in STATUS: return True
    return any(k == c or k.startswith(c + '_') or k.startswith(c + '-') for c in CODES)


def intent_of(text):
    t = (text or '').lower()
    if stop_rule.is_stop('', text) or re.search(r'not interested|unsubscribe|remove me|stop (emailing|sending)|do not contact', t): return 'asked us to stop'
    if re.search(r'\b(sold|already rented|rented out|no longer available|not available)\b', t): return 'unit no longer available'
    if re.search(r'call me|phone me|give me a call|please call|whatsapp me|\bcall\b', t): return 'asks for a call'
    if re.search(r'\baed\b|price|asking|\b\d{3,}(,\d{3})+\b', t): return 'talks about price'
    if re.search(r'interested|yes|please|send|details', t): return 'interested'
    return 'replied'


def status_of(inbound, outbound, auto_in):
    """inbound/outbound: newest message times ('' if none). Returns the status keyword for the newest inbound message."""
    if auto_in: return 'auto-reply'
    if inbound and (not outbound or inbound > outbound): return 'needs-reply'
    if inbound: return 'answered'
    return ''


def summary_of(listings, labels, last_in, intent, status):
    n = len(listings)
    bits = []
    if n:
        l = listings[0]
        where = l.get('tower') or l.get('community') or ''
        b = beds_label(l.get('beds'))
        bits.append('%d unit%s%s%s' % (n, '' if n == 1 else 's', ' in ' + where if where else '', ', ' + b.upper().replace('STUDIO', 'Studio') if b else ''))
    camp = [x for x in labels if re.search(r'-\d{4}-\d{2}$', x)]
    if camp: bits.append('campaign ' + ', '.join(c.upper() for c in camp))
    if last_in: bits.append('replied %s: %s' % (last_in[:10], intent))
    if status == 'needs-reply': bits.append('needs a reply')
    elif status == 'answered': bits.append('answered')
    return ' · '.join(bits)


# ---------- server side (needs dpn_daily.py next to this file) ----------
_SRV = {}


def _server():
    if _SRV: return _SRV
    import urllib.request, urllib.error
    ns = {'__file__': os.path.join(HERE, 'dpn_daily.py'), '__name__': 'dpn_setup'}
    src = open(os.path.join(HERE, 'dpn_daily.py')).read()
    exec(compile(src[:src.index('\ndef inbox')], 'dpn_daily_setup', 'exec'), ns)
    _SRV.update(B=ns['B'], HD=ns['HD'], rq=urllib.request, er=urllib.error)
    return _SRV


def call(method, path, body=None):
    s = _server()
    h = dict(s['HD']); d = None
    if body is not None:
        d = json.dumps(body).encode(); h['Content-Type'] = 'application/json'
    try:
        r = s['rq'].urlopen(s['rq'].Request(s['B'] + path, data=d, method=method, headers=h), timeout=60)
        raw = r.read().decode('utf-8', 'ignore')
        return r.status, (json.loads(raw) if raw.strip().startswith(('{', '[')) else raw)
    except s['er'].HTTPError as e:
        return e.code, e.read().decode('utf-8', 'ignore')[:200]
    except Exception as e:   # timeout or dropped connection: report it, never crash the run
        return 0, str(e)[:120]


def items_of(d):
    d = d.get('data', d) if isinstance(d, dict) else d
    if isinstance(d, dict): d = d.get('items', d.get('messages', []))
    return d if isinstance(d, list) else []


def flags_of(m):
    return [str(f) for f in (m.get('flags') or [])]


def addr_of(x):
    if isinstance(x, list): x = x[0] if x else ''
    if isinstance(x, dict): x = x.get('address', '')
    return str(x or '').strip().lower()


def folder_msgs(folder, pages=3):
    out = []
    for pg in range(1, pages + 1):
        st, d = call('GET', '/folders/%s/messages?perPage=100&sort=-uid&page=%d' % (folder, pg))
        it = items_of(d)
        if st != 200 or not it: break
        out += it
    return out


def probe():
    st, d = call('GET', '/folders/INBOX/messages?perPage=1&sort=-uid')
    m = items_of(d)[0]
    p = '/folders/INBOX/messages/%s' % m.get('uid')
    print('list', st, 'flags', flags_of(m))
    for lab, body in (('add', {'addFlags': ['DPNTest']}), ('remove', {'removeFlags': ['DPNTest']})):
        st, r = call('PATCH', p, body)
        print(lab, st, 'flags now', flags_of(r.get('data', r)) if isinstance(r, dict) else r)


def label():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS mlabel(owner_id INTEGER PRIMARY KEY, labels TEXT, summary TEXT, at TEXT)")
    own = {}
    for o in c.execute("SELECT id,email FROM owners WHERE email<>''"):
        own[o['email'].lower()] = o['id']
    lst = {}
    for l in c.execute("SELECT owner_id,community,tower,beds FROM listings WHERE status<>'removed'"):
        lst.setdefault(l['owner_id'], []).append(dict(l))
    camps = {}
    p = os.path.join(SH, '_logs', 'emailed_log.csv')
    if os.path.exists(p):
        for r in csv.DictReader(open(p, encoding='utf-8', errors='ignore')):
            if str(r.get('status', '')).startswith('2'):
                camps.setdefault((r.get('email') or '').strip().lower(), set()).add((r.get('campaign', ''), (r.get('sent_at') or '')[:10]))
    inbox, sent = folder_msgs('INBOX'), folder_msgs('INBOX.Sent')
    newest = {}   # address -> [newest inbound, newest outbound]
    for m in inbox:
        a = addr_of(m.get('from'))
        if a: newest.setdefault(a, ['', ''])[0] = max(newest.get(a, ['', ''])[0], str(m.get('date', ''))[:19])
    for m in sent:
        a = addr_of(m.get('to'))
        if a: newest.setdefault(a, ['', ''])[1] = max(newest.get(a, ['', ''])[1], str(m.get('date', ''))[:19])
    todo, per = [], {}
    for folder, msgs, side in (('INBOX', inbox, 'from'), ('INBOX.Sent', sent, 'to')):
        for m in msgs:
            a = addr_of(m.get(side))
            if not a or a.endswith('@dubaipropertynest.com'): continue
            oid = own.get(a)
            lab = set(labels_for(lst.get(oid, []), camps.get(a, [])))
            if not lab and a not in camps: continue
            ni, no = newest.get(a, ['', ''])
            if folder == 'INBOX':
                auto = bool(re.search(AUTO_RE, str(m.get('subject', '')), re.I))
                is_new = str(m.get('date', ''))[:19] == ni
                if auto: lab.add('auto-reply')
                elif is_new: lab.add(status_of(ni, no, False))
                elif ni and no and str(m.get('date', ''))[:19] < no: lab.add('answered')
            lab.discard('')
            per[a] = lab
            have = set(k.lower() for k in flags_of(m))
            add = sorted(lab - have)
            rm = sorted(k for k in have if managed(k) and k not in lab)
            if add or rm: todo.append((folder, m.get('uid'), add, rm))
    done = 0
    t0, bad = time.time(), 0
    for folder, uid, add, rm in todo[:CAP]:
        if not DRY:
            if bad >= 4 or time.time() - t0 > BUDGET: break      # mailbox is slow or unhappy: stop, the next run continues
            body = {}
            if add: body['addFlags'] = add
            if rm: body['removeFlags'] = rm
            st, _r = call('PATCH', '/folders/%s/messages/%s' % (folder, uid), body)
            if st != 200:
                bad += 1
                continue
            bad = 0
            time.sleep(0.15)
        done += 1
    n = 0
    for a, oid in own.items():
        labs = sorted(per.get(a, []) or labels_for(lst.get(oid, []), camps.get(a, [])))
        ni, no = newest.get(a, ['', ''])
        row = c.execute("SELECT subject,body FROM mail WHERE owner_id=? ORDER BY at DESC LIMIT 1", (oid,)).fetchone()
        intent = intent_of((row['subject'] + ' ' + row['body']) if row else '')
        st = status_of(ni, no, False)
        text = summary_of(lst.get(oid, []), labs, ni, intent, st)
        if not DRY:
            c.execute("INSERT OR REPLACE INTO mlabel(owner_id,labels,summary,at) VALUES(?,?,?,?)",
                      (oid, json.dumps(labs), text, dt.datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')))
        n += 1
    c.commit()
    print('messages', len(inbox) + len(sent), 'to change', len(todo), 'changed', done, 'owners summarised', n, 'dry' if DRY else '')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'probe': probe()
    elif cmd == 'label': label()
