# Replies to the off-plan films email. Lives next to vault_daily.py, which calls sync() in the mail command and board() in the snapshot.
#   - reads the mailbox only, never answers and never sends anything
#   - only people on the newsletter list are read: by their address, or by their personal code in the quoted email when they write from another address
#   - "stop" in any wording takes the person off the list at once, with no answer drafted
#   - everyone else gets one row on the owner's private board with an answer he can copy
# Python 3.6, standard library only.
import csv, datetime as dt, json, os, re

DAYS = 14          # a reply stays on the board this long
MINE = '+971 56 587 9150'
OWN9 = ('565879150', '526866137')   # our own numbers never become a reader's number

# ---------------- the new part of an email ----------------
QUOTE = re.compile(r"""^\s*(?:>|_{8,}|-{2,}\s*(?:original|forwarded|reply|message)|On\b.{5,200}\bwrote:|Le\b.{5,200}\ba écrit\s*:|(?:From|De|От|من|发件人)\s*[:：].*$
  |.{0,120}(?:<[^>]*@[^>]*>).{0,40}:\s*$|\d{4}年.{3,120}写道[:：]|\d{1,2}.{5,120}(?:пишет|писал|كتب)[^\n]{0,60}:)""", re.I | re.X)
SIGN = re.compile(r"^\s*(?:--\s*$|sent from (?:my|outlook|yahoo|mail)|get outlook for|envoyé de mon|отправлено с)", re.I)
OURS = re.compile(r"dubaipropertynest\.com/subscribe/|you signed up for our off-plan films|your film of the week is", re.I)


def fresh(body):
    """Only what the reader typed. Our own email is quoted under most replies and holds the word Unsubscribe and our number, so it must never be read as theirs."""
    lines = (body or '').replace('\r', '').replace('\u200f', '').replace('\u200e', '').split('\n')
    def cut(ls):
        out = []
        for i, l in enumerate(ls):
            two = l + ' ' + (ls[i + 1] if i + 1 < len(ls) else '')
            if QUOTE.match(l) or (re.match(r'\s*(On|Le)\b', l) and QUOTE.match(two)) or SIGN.match(l) or OURS.search(l): break
            out.append(l)
        return '\n'.join(out).strip()
    top = cut(lines)
    if top: return top[:2000]
    below = [l for l in lines if not re.match(r'\s*>', l)]        # answered under the quoted email
    while below and (not below[0].strip() or QUOTE.match(below[0]) or re.search(r'wrote:\s*$', below[0])): below.pop(0)
    return cut(below)[:2000]


def plain(t):
    """Lower case, straight quotes, western digits, single spaces."""
    t = (t or '').translate({0x2019: "'", 0x2018: "'", 0xb4: "'", 0x60: "'", 0xa0: ' '})
    t = t.translate({ord(a) + i: str(i) for a in '\u0660\u06f0' for i in range(10)})
    return re.sub(r'\s+', ' ', t).strip().lower()


# ---------------- stop, in any wording ----------------
NOT_STOP = re.compile(r"\b(?:metro|bus|tram|train|taxi|pit|full|non|one|next|nearest|closest)[ -]?stops?\b|\b(?:don'?t|do not|never|won'?t|please don'?t) stop\b|\bstop(?:s|ped|ping)? (?:by|over|at|in|for)\b"
                      r"|\b(?:in|to|from|the|my|your) (?:my |the |our )?(?:spam|junk)(?: (?:folder|box|mail))?\b|\bspam (?:folder|box)\b", re.I)
STOP = re.compile(r"""\A\W*(?:please\s+|pls\s+|kindly\s+)?stop\b | \bstop(?:\s+(?:it|this|these|that|the|your|all|any|sending|emailing|e-?mailing|mailing|contacting|messaging|texting|writing|spamming|e-?mails?|mails?|newsletters?|please|pls|now|immediately)\b|\W*\Z)
 | \bun-?su?b?sc?r?i?b\w* | \bunsub\b | \bopt(?:ing)?[ -]?(?:me )?out\b
 | \b(?:remove|delete|erase|take|drop)\s+(?:me|my\s+(?:e-?mail|mail|address|name|data|details|contact|info|information)|us)\b
 | \bcancel\s+(?:my\s+|the\s+|this\s+)?(?:subscription|newsletter|e-?mails?)\b
 | \b(?:don'?t|do\s+not|dont|never|no\s+need\s+to|not)\s+(?:e-?mail|mail|write|message|contact|bother|disturb|spam)\b(?!(?:\s+(?:me|us))?\s+(?:by|on|via)\s+(?:the\s+)?(?:phone|call|whatsapp))
 | \b(?:don'?t|do\s+not|dont|never|not)\s+send\s*(?:me\s*|us\s*|to\s+me\s*)?(?:again|any\s?more|more\s+(?:e-?mail|mail|message|newsletter)|any(?:thing)?\b|e-?mails?|mails?|newsletters?|messages?|these|this|such|\W*\Z)
 | \bno\s+more\s+(?:of\s+)?(?:these\s+|this\s+|your\s+)?(?:e-?mails?|mails?|newsletters?|messages?)
 | \b(?:don'?t|do\s+not|dont|not|no\s+longer)\s+(?:want|wish|like|need|care)\w*\s+(?:to\s+(?:receive|get|hear|be\s+(?:contacted|e-?mailed))|(?:any|these|this|your|such|more)\s+(?:\w+\s+){0,2}(?:e-?mails?|mails?|newsletters?|messages?))
 | \bleave\s+me\s+alone\b | \b(?:will|going\s+to|gonna|i'?ll)\s+(?:block|report)\b | \b(?:this\s+is|it'?s|such|your|you)\s+spam\w* | \bspamm(?:ing|er) | \Aspam\W*\Z
 | \bd[ée]sabonn | \bd[ée]sinscri | \bne\s+(?:plus\s+)?(?:m'?|me\s+|nous\s+)?(?:envoy|[ée]criv|contact) | \barr[êe]te[zr]?\b | \bplus\s+(?:de|recevoir)\s+(?:vos\s+)?(?:mails?|e-?mails?|messages?)
 | عدم\s*(?:الإرسال|الارسال|المراسلة|التواصل) | لا\s+(?:ترسل|تراسل|تتواصل|أريد|اريد) | (?:إلغاء|الغاء|ألغ|الغ[وي])\s*(?:الاشتراك|اشتراك) | (?:أوقف|اوقف|توقف) | (?:احذف|ازل|أزل)
 | 退订 | 取消订阅 | (?:不要|别|请勿)再?(?:发|联系|给我) | 停止发 | отпи[сш] | не\s+(?:присылай|пишит|отправляй|беспокой) | прекратите | \bстоп\b | \bхватит\b
 | \b(?:band|bund)\s+kar | \bmat\s+(?:bhej|karo|karen) | \bna\s+bhej | مت\s+بھیج | نہ\s+بھیج | بند\s+کر | मत\s+भेज | बंद\s+कर""", re.I | re.X)
SOFT = re.compile(r"\bnot interested\b|\bno,? thank(?:s| you)\b|\bno longer (?:interested|looking)\b|\bpas int[ée]ress|لست مهتم|غير مهتم|不感兴趣|не интерес|\bnahi chahiye\b", re.I)
MORE = re.compile(r"\?|؟|？|\bbut\b|\bonly\b|\binstead\b|\bother\b|\bsend (?:me )?(?:the|more|price|details|info)|\bhow\b|\bwhat\b", re.I)


def is_stop(text):
    t = plain(text)
    if STOP.search(NOT_STOP.sub(' ', t)): return True
    return bool(SOFT.search(t)) and not MORE.search(t)        # "not interested in Oceanz, what about Palm Central?" is a question, not a stop


# ---------------- what they ask ----------------
KINDS = [
    ('price', 'Price', r"\bprices?\b|\bpricing\b|\bcosts?\b|\bhow much\b|\bstarting from\b|\brates?\b|\bbudget\b|\bprix\b|\bcombien\b|سعر|أسعار|اسعار|بكم|كم ثمن|قیمت|价格|多少钱|цен[аыу]|стои(?:т|мость)|\bqeemat\b|\bkitne\b"),
    ('plan', 'Payment plan', r"\bpayment\b|\binstal+ments?\b|\bdown ?payment\b|\bbooking amount\b|\bfirst payment\b|\bpost[ -]?handover\b|\bpay(?:ing)? (?:monthly|later|after|in)\b|\bhow (?:do|can|would|should|to) (?:i |we |you )?pay\b|\bemi\b|\bpaiement\b|\b[ée]ch[ée]ancier\b|خطة (?:ال)?دفع|(?:ال)?أقساط|(?:ال)?اقساط|دفعة|付款|首付|分期|рассрочк|оплат|взнос|\bqist"),
    ('handover', 'Handover', r"\bhand[ -]?over\b|\bcompletion\b|\bcompleted?\b|\bwhen (?:is|will|would) (?:it|this|the \w+) (?:be )?(?:ready|finish\w*|done|deliver\w*)\b|\bready to move\b|\bmove in\b|\bdeliver(?:y|ed)\b|\bkeys\b|\blivraison\b|تسليم|استلام|交房|交付|сдач|ключ"),
    ('place', 'Location', r"\blocat(?:ion|ed)\b|\bwhere\b|\bhow far\b|\bdistance\b|\bnear(?:by|est)?\b|\bmetro\b|\bairport\b|\bschools?\b|\bmap\b|\barea\b|\bo[uù] (?:est|se)\b|\bemplacement\b|موقع|أين|اين|قريب|位置|在哪|地铁|где|расположен|метро|\bkahan\b"),
    ('view', 'Viewing or call', r"\bview(?:ing)\b|\bvisit\b|\bsee (?:it|the (?:project|property|unit|apartment|site|show))\b|\bshow ?(?:room|home|flat|apartment)\b|\bcall (?:me|you|back)\b|\bgive me a call\b|\b(?:a|phone|video|zoom) call\b|\bmeet(?:ing)?\b|\bspeak\b|\btalk\b|\bappointment\b|\bcontact me\b|\bwhats ?app me\b|\breach me\b|\bvisite[r]?\b|\bappele[rz]\b|\brendez|زيارة|معاينة|اتصل|موعد|看房|参观|电话|联系我|посмотр|показ|позвон|встреч"),
    ('homes', 'Home sizes', r"\b(?:[1-7]|one|two|three|four|five|six) ?-?(?:br|bhk|beds?|bedrooms?)\b|\bstudios?\b|\bfloor ?plans?\b|\blayouts?\b|\bsizes?\b|\bsq ?(?:ft|feet|m)\b|\bvillas?\b|\btownhouses?\b|\bpenthouses?\b|\bavailab(?:le|ility)\b|\bbrochure\b|غرف|مساحة|مخطط|户型|面积|планировк|площад"),
]
KINDS = [(k, l, re.compile(r, re.I)) for k, l, r in KINDS]
# Questions the ready facts do not answer: the owner reads these himself first.
HARD = [('Visa', r"\bvisas?\b|\bresidency\b|\bgolden\b"), ('Mortgage', r"\bmortgages?\b|\bloans?\b|\bfinanc(?:e|ing)\b|\bbank\b"), ('Rental return', r"\broi\b|\byields?\b|\brental\b|\brent (?:it|out)\b|\bappreciat|\bresale\b|\bresell\b"),
        ('Discount', r"\bdiscounts?\b|\bnegotiab|\bbest (?:price|offer)\b|\boffers?\b|\bwaiver\b"), ('Fees', r"\bfees?\b|\bservice charges?\b|\bcommissions?\b|\btax(?:es)?\b"), ('Buying rules', r"\bforeign(?:er|ers)?\b|\bfreehold\b|\bnon[ -]?residents?\b|\bescrow\b|\blegal\b|\bsafe\b|\bcontract\b")]
HARD = [(l, re.compile(r, re.I)) for l, r in HARD]
NUM = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6}


def asks(text):
    t = plain(text)
    k = [a for a, _, r in KINDS if r.search(t)]
    h = [l for l, r in HARD if r.search(t)]
    if 'plan' in k and 'handover' in k and re.search(r'\bpost[ -]?handover\b', t) and not re.search(r"\bhand[ -]?over\b", re.sub(r'\bpost[ -]?handover\b', '', t)): k.remove('handover')
    return k, h


def find_projects(text, A):
    """Projects named in the text, in the order they are named."""
    t = ' ' + re.sub(r"[^\w& ]+", ' ', plain(text)) + ' '
    hit = {}
    for s, x in A['p'].items():
        for a in x['alias'] + [plain(x['n'])]:
            i = t.find(' ' + re.sub(r"[^\w& ]+", ' ', a).strip() + ' ')
            if i >= 0: hit[s] = min(i, hit.get(s, i))
    return sorted(hit, key=hit.get)


def bed_count(text):
    m = re.search(r"\b([1-7]|one|two|three|four|five|six) ?-?(?:br|bhk|beds?|bedrooms?)\b", plain(text))
    if m: return NUM.get(m.group(1)) or int(m.group(1))
    return 0 if re.search(r'\bstudios?\b', plain(text)) else None


def bed_range(homes):
    """'1 to 5 bed apartments' -> {1..5}; empty when the page gives no numbers."""
    h = homes.lower(); n = [int(x) for x in re.findall(r'\d+', h.split('bed')[0])] if 'bed' in h else []
    if 'studio' in h: n.append(0)
    return set(range(min(n), max(n) + 1)) if n else set()


def money(text):
    """A budget the reader gives, in AED, or 0."""
    t = plain(text).replace(',', '')
    m = re.search(r"\b(?:budget|up to|max(?:imum)?|around|under|below|have)\b[^\d\n]{0,25}(?:aed|dhs?)?\s*(\d+(?:\.\d+)?)\s*(m|mn|mil|million|k)?\b(?! ?(?:bed|br|bhk|payment|%|month|year|min))", t)
    if not m: return 0
    v = float(m.group(1)) * {'k': 1e3}.get(m.group(2) or '', 1e6 if m.group(2) else 1)
    return int(v) if v >= 100000 else 0


def phone(text):
    """(digits with country code, '') or ('', number as written when the country code is missing)."""
    odd = ''
    for p in re.findall(r"(?:\+|00)?\(?\d[\d \-().]{6,18}\d", plain(text).replace(',', 'x')):
        d = re.sub(r'\D', '', p); plus = p.strip().startswith(('+', '00'))
        if p.strip().startswith('00'): d = d[2:]
        if d[-9:] in OWN9: continue
        if re.match(r'9710?5\d{8}$', d): return re.sub(r'^9710', '971', d), ''
        if re.match(r'05\d{8}$', d): return '971' + d[1:], ''
        if plus and 9 <= len(d) <= 15 and d[0] != '0': return d, ''
        if 9 <= len(d) <= 12 and not odd and not re.match(r'20\d\d', d): odd = p.strip()
    return '', odd


# ---------------- the answer ----------------
aed = lambda n: 'AED ' + format(int(n), ',')


def part(kind, x, priced=False):
    if kind == 'price': return 'Price: homes start from %s.%s' % (aed(x['from']), ' ' + x['note'] if x['note'] else '')
    if kind == 'homes': return 'Homes: ' + x['homes'] + '.'
    if kind == 'plan': return '\n'.join(['Payment plan, worked out on the starting price%s:' % ('' if priced else ' of ' + aed(x['from']))] + ['- ' + s for s in x['steps']] + ([x['alt']] if x['alt'] else []) + [x['fee']])
    if kind == 'handover': return ('Handover: expected ' + (x['handover'] if x['handover'][:1] == 'Q' else 'in ' + x['handover']) + '.' + (' ' + x['built'] if x['built'] else '')) if x['handover'] else 'Handover: the developer has not published the date yet. I will send it to you as soon as it is out.'
    if kind == 'place': return 'Location: ' + x['loc']


METRO = re.compile(r"\bmetro\b|\bmétro\b|مترو|地铁|метро", re.I)


def draft(name, projects, kinds, hard, A, beds=None, has_phone=False, metro=False, tried=''):
    """The ready answer in the owner's voice, from the figures on our own off-plan pages.
    metro: they asked about the metro. tried: the number they gave that has no WhatsApp, for the email that asks for a working one."""
    P = [A['p'][s] for s in projects[:3]]
    names = ' and '.join([', '.join(x['n'] for x in P[:-1]), P[-1]['n']]) if len(P) > 1 else P[0]['n']
    out = ['Hi ' + name + ',' if name else 'Hello,']
    if not kinds and hard:
        out += ['Thank you for your question about ' + names + '. I want to give you an exact answer, so I will check it and come back to you.']
    else:
        out += ['Thank you for your message about ' + names + '.']
    if 'view' in kinds: out.append('It will be my pleasure to explain everything to you on a video call. Which day and time suits you? If you prefer, we can also speak by phone or meet in Dubai.')
    show = [k for k in ('price', 'homes', 'plan', 'handover', 'place') if k in kinds]
    if not kinds and not hard or kinds == ['view']: show = ['price', 'homes', 'handover'] if len(P) > 1 or kinds == ['view'] else ['price', 'homes', 'plan', 'handover', 'place']
    if 'price' in show and 'homes' not in show and len(P) == 1: show.insert(1, 'homes')
    none = beds is not None and len(P) == 1 and bed_range(P[0]['homes']) and beds not in bed_range(P[0]['homes'])
    for x in P:
        if len(P) > 1: out.append(x['n'])
        if not kinds and not hard and len(P) == 1: out.append(x['why'])
        out += [part(k, x, 'price' in show) for k in show]
        if metro and not x['metro']: out.append('Metro: I will check the exact distance to the nearest station and send it to you.')
        if none:
            out.append('There is no %s in this project. I can show you others in Dubai that have one, if you wish.' % ('studio' if beds == 0 else '%d bed home' % beds))
        out.append('Film and details: ' + x['url'])
    if kinds and hard: out.append('For your question on ' + ' and '.join(h[0].lower() + h[1:] for h in hard) + ', I will check it and send you an exact answer.')
    if 'view' in kinds or none: pass
    elif 'homes' in kinds or 'price' in kinds or not kinds and not hard: out.append('Which home size suits you? I will send you what is open now, with the floor plans.')
    elif 'plan' in kinds: out.append('Tell me the home size you like and I will send you the plan for that exact home.')
    why = 'so I can confirm the time of our call with you' if 'view' in kinds else 'so I can send you the floor plans and answer you faster'
    if tried: out.append('I could not reach you on WhatsApp on ' + tried + '. Please send me a number that works on WhatsApp, with the country code, ' + why + '. You can also message me on my WhatsApp: ' + MINE + '.')
    elif not has_phone: out.append('Please send me your WhatsApp number, with the country code, ' + why + '. You can also message me on my WhatsApp: ' + MINE + '.')
    else: out.append('My WhatsApp is ' + MINE + '. Message me there at any time.')
    out.append('Mubeen Rafiq\nDubai Property Nest')
    return '\n\n'.join(out)


# ---------------- mailbox to database, database to board ----------------
SQL = """CREATE TABLE IF NOT EXISTS news_replies(uid TEXT PRIMARY KEY, sub_id INTEGER, at TEXT, addr TEXT DEFAULT '', name TEXT DEFAULT '', subject TEXT DEFAULT '', body TEXT DEFAULT '', stop INTEGER DEFAULT 0)"""


def topics(v): return [t.strip() for t in (v or '').split(',') if t.strip()]


def reached(log):
    """Everyone the off-plan email went to without a sign-up: {address: first sent at, UTC}. The log is in Dubai time."""
    out = {}
    if not os.path.exists(log): return out
    with open(log, newline='', encoding='utf-8', errors='ignore') as f:
        for r in csv.DictReader(f):
            if not str(r.get('status')).startswith('2'): continue
            at = (dt.datetime.strptime(r['at'][:19].replace('T', ' '), '%Y-%m-%d %H:%M:%S') - dt.timedelta(hours=4)).strftime('%Y-%m-%d %H:%M:%S')
            e = r['email'].lower(); out[e] = min(out.get(e, at), at)
    return out


def sync(c, vault_mail, now, sent=None):
    """New replies to the films email go into news_replies: from readers, and from people in `sent` (see reached), kept with sub_id 0.
    Returns (new replies, readers taken off the list)."""
    c.execute(SQL)
    subs = {}
    for s in c.execute("SELECT * FROM subs WHERE status IN ('pending','confirmed','paused','unsub')").fetchall():
        if 'offplan' in topics(s['topics']) or 'offplan' in topics(s['want']): subs[s['email'].lower()] = s
    sent = sent or {}
    if not subs and not sent: return 0, 0
    code = {s['token']: s for s in subs.values() if s['token']}
    seen = {r[0] for r in c.execute("SELECT uid FROM news_replies")}
    ours = re.compile(r'^\s*(?:re|r|aw|sv|رد|回复|ответ|на)\s*[:：].*(?:film|фильм|影片|أفلام|payment plan)', re.I)
    n = left = 0
    for uid, fa, nm, sub, date, body in vault_mail.inbox_all(1, seen, set(subs), lambda subject: bool(ours.match(subject))):
        s = subs.get(fa)
        if s is None:
            m = re.search(r'subscribe/\?u=([\w-]{16,})', body); s = code.get(m.group(1)) if m else None
            if s is None and fa not in sent: continue
        m = re.search(r'\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}', date); at = m.group(0).replace('T', ' ') if m else now
        if at < ((s['requested_at'] or '') if s else sent[fa]): continue                      # older than the sign-up: not about the newsletter
        text = fresh(body); st = is_stop(text) or is_stop(re.sub(r'^\s*(?:re|fwd?)\s*:', '', sub, flags=re.I)) and not text
        if not st and (vault_mail.is_auto(text) or not text): text = ''  # out of office, or an empty reply: kept as seen, never shown
        c.execute("INSERT OR IGNORE INTO news_replies(uid,sub_id,at,addr,name,subject,body,stop) VALUES(?,?,?,?,?,?,?,?)", (uid, s['id'] if s else 0, at, fa, nm[:80], sub[:200], text, int(bool(st))))
        n += 1
        if st and s and s['status'] != 'unsub':
            again = c.execute("SELECT status,confirmed_at FROM subs WHERE id=?", (s['id'],)).fetchone()
            if again['status'] != 'unsub' and not (again['confirmed_at'] and again['confirmed_at'] > at):   # they did not sign up again after writing stop
                c.execute("UPDATE subs SET status='unsub', want='', changed_at=? WHERE id=?", (now, s['id']))
                c.execute("INSERT INTO subs_log(sub_id,at,what) VALUES(?,?,?)", (s['id'], now, 'unsubscribed (replied stop)')); left += 1
    c.commit()
    return n, left


def first_name(v):
    v = re.sub(r'\s+', ' ', v or '').strip().split(' ')[0]
    return v[:1].upper() + v[1:] if re.match(r"^[^\W\d_][^\d_@.]{0,24}$", v) else ''


def about(m, A):
    """The projects a reply is about when it names none: the ones in the email they answered, known by its subject."""
    t = plain(m['subject'])
    return find_projects(t, A) or next((s for k, s in A.get('subjects', {}).items() if k in t), None) or A['issues'].get(str(m['last_issue'] or 1), A['issues']['1'])[:1]


def board(c, A, now):
    """The strip on the owner's private Morning Board: one row per reader, newest first. People who asked to stop are only counted, never listed."""
    c.execute(SQL)
    since = (dt.datetime.strptime(now[:19], '%Y-%m-%d %H:%M:%S') - dt.timedelta(days=DAYS)).strftime('%Y-%m-%d %H:%M:%S')
    by = {}
    for r in c.execute("SELECT r.*, s.name sname, s.status, s.last_issue, s.email FROM news_replies r LEFT JOIN subs s ON s.id=r.sub_id WHERE r.at>=? ORDER BY r.at DESC", (since,)).fetchall():
        by.setdefault((r['sub_id'], r['addr']), []).append(r)
    c.execute(ASQL); told = {r[0]: r[1] for r in c.execute("SELECT addr, MAX(at) FROM news_answers WHERE status LIKE '2%' AND kind<>'reminder' GROUP BY addr")}
    rows, stopped = [], len({r[0] for r in c.execute("SELECT CASE sub_id WHEN 0 THEN addr ELSE sub_id END FROM news_replies WHERE stop=1 AND at>=?", (since,))})
    gone = {r[0] for r in c.execute("SELECT id FROM subs WHERE status NOT IN ('confirmed','paused')")}
    for (sid, addr), ms in by.items():
        if sid in gone or (not sid and any(m['stop'] for m in ms)): continue
        ms = [m for m in ms if m['body'] and not m['stop']]
        if not ms: continue
        day = (dt.datetime.strptime(ms[0]['at'][:19], '%Y-%m-%d %H:%M:%S') - dt.timedelta(days=2)).strftime('%Y-%m-%d %H:%M:%S')
        text = '\n'.join(m['body'] for m in ms if m['at'] >= day)        # two emails in two days are one question
        k, h = asks(text); P = find_projects(text, A); named = bool(P)
        if not P: P = about(ms[0], A)
        tel = odd = ''
        for m in ms:
            t, o = phone(m['body']); tel, odd = tel or t, odd or o
        if not tel:                                                      # the number they gave us themselves on a website form
            q = c.execute("SELECT phone FROM reqs WHERE lower(email)=? AND COALESCE(phone,'')<>'' ORDER BY id DESC LIMIT 1", (addr,)).fetchone()
            tel = phone('+' + re.sub(r'\D', '', q['phone']))[0] if q and len(re.sub(r'\D', '', q['phone'])) > 10 else ''
        name = first_name(ms[0]['sname'] if addr == (ms[0]['email'] or '').lower() else '') or first_name(ms[0]['name'])
        beds, cash = bed_count(text), money(text)
        labels = [l for a, l, _ in KINDS if a in k] + h or ['General interest']
        note, metro = [], bool(METRO.search(text))
        if metro and [s for s in P[:3] if not A['p'][s]['metro']]: note.append('Read first: the metro distance is not confirmed yet')
        if h: note.append('Read first: ' + ', '.join(h).lower() + ' needs your own answer')
        elif not k and re.search(r'[?؟？]', text): note.append('Read first: the question is not one of the usual ones')
        if SOFT.search(plain(text)): note.append('Read first: they may not be interested')
        if cash: note.append('Budget ' + aed(cash) + (', below the starting price' if cash < A['p'][P[0]]['from'] else ''))
        if odd and not tel: note.append('They wrote ' + odd + ', no country code')
        if re.search(r'[\u0400-\u04ff\u0600-\u06ff\u4e00-\u9fff]', text): note.append('Not written in English')
        if SELLER.search(plain(text)): note.append('Read first: they may have a property to sell or rent out')
        if PRIVACY.search(plain(text)): note.append('Read first: they ask where we got their address, or they are upset')
        if addr in told: note.append('Answered by email on ' + local(told[addr]) + ('' if tel else ', asked for their WhatsApp'))
        rows.append({'at': ms[0]['at'], 'name': name or 'Reader', 'project': [A['p'][s]['n'] for s in P[:3]], 'named': named, 'asks': labels, 'said': re.sub(r'\s+', ' ', ms[0]['body'])[:240],
                     'phone': tel, 'email': addr, 'subject': 'Re: ' + re.sub(r'^\s*(?:re\s*:\s*)+', '', ms[0]['subject'], flags=re.I), 'note': note, 'draft': draft(name, P, k, h, A, beds, bool(tel), metro),
                     'draft_email': draft(name, P, k, h, A, beds, False, metro, '+' + tel) if tel else ''})
    readers = sum('offplan' in topics(r['topics']) for r in c.execute("SELECT topics FROM subs WHERE status IN ('confirmed','paused')"))
    last = c.execute("SELECT subject, SUM(status LIKE '2%') n, MAX(at) at FROM outbox WHERE kind='news' GROUP BY subject ORDER BY MAX(at) DESC LIMIT 1").fetchone()
    return {'rows': rows, 'stopped': stopped, 'readers': readers, 'prices': A['checked'],
            'sent': {'issue': int(re.sub(r'\D', '', last['subject']) or 0), 'n': last['n'], 'at': last['at']} if last else None}


# ---------------- the automatic answer (the owner's order of 31 Dec 2026) ----------------
ASQL = """CREATE TABLE IF NOT EXISTS news_answers(id INTEGER PRIMARY KEY, uid TEXT, addr TEXT, at TEXT, kind TEXT, status TEXT)"""
PER_RUN, PER_DAY, PER_PERSON_DAY, PER_PERSON = 10, 60, 2, 6      # brakes: two mail robots can never talk to each other for long
WAIT_MIN, FRESH_DAYS, PRICE_DAYS = 10, 3, 14                      # a person often sends two emails in a row; older mail is the owner's; older prices are not sent
REMIND = (3, 10)                                                   # days after our last answer, only while we have no WhatsApp number
SELLER = re.compile(r"\b(?:sell(?:ing)?|rent(?:ing)? out|list(?:ing)?|lease) (?:my|our|a|an|the|this)\b(?! home in| project)|\bmy (?:\w+ ){0,2}(?:apartment|flat|unit|villa|townhouse|office|property|properties|plot|land|tenant)\b|\bi(?:'m| am)? (?:the )?(?:owner|landlord)\b|\bfor sale\b", re.I)
PRIVACY = re.compile(r"\b(?:where|how|who)\b[^?.]{0,40}\b(?:get|got|find|found|obtain\w*|have|gave)\b[^?.]{0,20}\bmy\s+(?:\w+ )?(?:e-?mail|address|contact|details|data|number|name|info\w*)\b|\bgdpr\b|\bprivacy\b|\bdata protection\b|\blawyer\b|\bpolice\b|\bscam\w*\b|\bfraud\w*\b|\bwho (?:are|is) (?:you|this)\b|\bcomplain\w*\b", re.I)
T = lambda s: dt.datetime.strptime(s[:19].replace('T', ' '), '%Y-%m-%d %H:%M:%S')
local = lambda s: (T(s) + dt.timedelta(hours=4)).strftime('%-d %b, %H:%M')


def _known_phone(c, ms, addr):
    for m in ms:
        t = phone(m['body'])[0]
        if t: return t
    q = c.execute("SELECT phone FROM reqs WHERE lower(email)=? AND COALESCE(phone,'')<>'' ORDER BY id DESC LIMIT 1", (addr,)).fetchone()
    return phone('+' + re.sub(r'\D', '', q['phone']))[0] if q and len(re.sub(r'\D', '', q['phone'])) > 10 else ''


def reply_text(name, new, P, A, first, tel, now, own=False):
    """The email for the messages in `new` (text). Only facts from our own pages; what we do not know is promised, never guessed."""
    hello, end = 'Hi ' + name + ',' if name else 'Hello,', 'Mubeen Rafiq\nDubai Property Nest'
    k, h = asks(new); ask = '' if tel else 'Please send me your WhatsApp number, with the country code, so I can answer you faster. '
    mine = ask + 'You can also message me on my WhatsApp: ' + MINE + '.' if ask else 'My WhatsApp is ' + MINE + '. Message me there at any time.'
    if own: return '\n\n'.join([hello, 'Thank you for telling me about your property. I will read your details and answer you myself.', mine, end])
    if not k and not h and not first:                       # we already sent the facts: a short, human line is enough
        if phone(new)[0]: return '\n\n'.join([hello, 'Thank you, I have your WhatsApp number. I will message you there.', mine, end])
        if not re.search(r'[?؟？]', new): return '\n\n'.join([hello, 'Thank you for your message. I have read it and I will come back to you.', mine, end])
    if not k and not h and re.search(r'[?؟？]', new): h = ['Your question']
    old = [s for s in P if not A['p'][s].get('checked') or (T(now) - dt.datetime.strptime(A['p'][s]['checked'], '%Y-%m-%d')).days > PRICE_DAYS]
    if old and ('price' in k or 'plan' in k or not k): k, h = [x for x in k if x == 'view'], ['The latest price']      # never send a price we did not check lately
    return draft(name, P, k, h, A, bed_count(new), bool(tel), bool(METRO.search(new)))


def answer(c, A, now, send, blocked=(), veto=None, desk=(), nap=None):
    """Answers every new reply by email once, asks for a WhatsApp number while we have none, and reminds twice. Returns how many went out.
    blocked: stop list. veto(addr, subject, body): the outreach rules see a stop or a complaint. desk: message ids the Reply Desk answered already.
    Left for the owner, with a note on the board: people who are upset, ask where their address is from, or may not be interested."""
    c.execute(SQL); c.execute(ASQL)
    day = lambda n: (T(now) - dt.timedelta(days=n)).strftime('%Y-%m-%d %H:%M:%S')
    log = {}
    for r in c.execute("SELECT * FROM news_answers ORDER BY id").fetchall(): log.setdefault(r['addr'], []).append(r)
    total, sent = sum(r['at'] >= day(1) for v in log.values() for r in v), 0
    by = {}
    for r in c.execute("SELECT r.*, s.name sname, s.status, s.last_issue, s.email FROM news_replies r LEFT JOIN subs s ON s.id=r.sub_id WHERE r.at>=? ORDER BY r.at DESC", (day(DAYS + 7),)).fetchall(): by.setdefault(r['addr'], []).append(r)
    for addr, ms in by.items():
        if sent >= PER_RUN or total + sent >= PER_DAY: break
        L = log.get(addr, []); ok = [r for r in L if r['status'][:1] == '2']
        if addr in blocked or any(m['stop'] for m in ms) or any(m['sub_id'] and m['status'] not in ('confirmed', 'paused') for m in ms): continue
        ms = [m for m in ms if m['body']]
        if not ms or len(L) >= PER_PERSON or sum(r['at'] >= day(1) for r in L) >= PER_PERSON_DAY: continue
        done = {u for r in L for u in r['uid'].split(' ')} | {str(u) for u in desk}
        new = [m for m in ms if m['uid'] not in done and m['at'] >= day(FRESH_DAYS)]
        everything = plain('\n'.join(m['body'] for m in ms))
        if SOFT.search(everything) or PRIVACY.search(everything) or veto and any(veto(addr, m['subject'], m['body']) for m in ms): continue
        name = first_name(ms[0]['sname'] if addr == (ms[0]['email'] or '').lower() else '') or first_name(ms[0]['name'])
        tel, subject = _known_phone(c, ms, addr), 'Re: ' + re.sub(r'^\s*(?:re\s*:\s*)+', '', ms[0]['subject'], flags=re.I)
        if new:
            if T(new[0]['at']) > T(now) - dt.timedelta(minutes=WAIT_MIN): continue
            text = '\n'.join(m['body'] for m in new)
            P = find_projects(text, A) or next((p for p in (find_projects(m['body'], A) for m in ms) if p), None) or about(ms[0], A)
            kind, uid, body = 'answer', ' '.join(m['uid'] for m in new), reply_text(name, text, P[:3], A, not ok, tel, now, bool(SELLER.search(plain(text))))
        else:
            n = sum(r['kind'] == 'reminder' for r in ok)
            if tel or not ok or n >= len(REMIND) or SELLER.search(everything) or ok[0]['at'] > day(REMIND[n]) or ok[-1]['at'] > day(2): continue
            kind, uid = 'reminder', ''
            body = '\n\n'.join(['Hi ' + name + ',' if name else 'Hello,', 'I would like to send you the floor plans and the homes that are open now. Which WhatsApp number can I use? Please include the country code.',
                                 'You can also message me on my WhatsApp: ' + MINE + '.', 'If you do not want any more emails from us, reply STOP.', 'Mubeen Rafiq\nDubai Property Nest'])
        # written down before it is sent: if anything breaks in between, nobody gets the same answer twice
        i = c.execute("INSERT INTO news_answers(uid,addr,at,kind,status) VALUES(?,?,?,?,'sending')", (uid, addr, now, kind)).lastrowid; c.commit()
        try: st = str(send(addr, subject, body))
        except Exception as e: st = 'ERR %s' % (getattr(e, 'code', '') or type(e).__name__)
        if st == 'ERR 429': c.execute("DELETE FROM news_answers WHERE id=?", (i,)); c.commit(); break      # too fast, nothing went out: the next run tries again
        c.execute("UPDATE news_answers SET status=? WHERE id=?", (st, i)); c.commit(); sent += st[:1] == '2'
        if nap: nap(6)
    return sent


def ours_to_answer(c, uid):
    """True when this message is an answer to the films email and not an owner offering a property, so it must not become a listing."""
    try: r = c.execute("SELECT body FROM news_replies WHERE uid=?", (str(uid),)).fetchone()
    except Exception: return False
    return bool(r) and not SELLER.search(plain(r['body'] or ''))


def load(news_dir):
    with open(os.path.join(news_dir, 'answers.json'), encoding='utf-8') as f: return json.load(f)
