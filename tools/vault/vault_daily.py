#!/usr/bin/env python3
# Listings Vault engine (The Undertaker). Runs on the Hostinger server by cron. Python 3.6, standard library only.
#   python3 vault_daily.py run [--dry]   polite owner and client emails (vacancy countdown, check-ins, thanks, follow-ups)
#   python3 vault_daily.py intake [--dry] owner email replies with property details -> vault entries
#   python3 vault_daily.py summary [--dry] morning summary to the owner of the business
#   python3 vault_daily.py backup         dated copy of the database + CSV, keeps 30 days
#   python3 vault_daily.py mail           copy owner inbox replies into the vault, send replies typed in the vault, refresh Recent communication (cron every 5 min)
#   python3 vault_daily.py news N [--send] [--max=50]  off-plan films, issue N: shows how many confirmed people would get it; only --send sends
#   python3 vault_daily.py subs           how many people are on each list (numbers only)
#   python3 vault_daily.py snapshot       one JSON line (listings, owners, client needs) for the owner's private Claude artifact; no emails or tokens
# Tone rule: every message is polite, humble and warm. No pressure, no warnings, one clear next step, stop link always.
import csv, datetime as dt, html, json, os, re, secrets, shutil, sqlite3, sys, time, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stop_rule

HOME = os.environ.get('VAULT_HOME', '/home/u613347052')
VD = os.path.join(HOME, 'dpn_private', 'vault')
DB = os.path.join(VD, 'vault.sqlite')
SCHEMA = os.environ.get('VAULT_SCHEMA', os.path.join(HOME, 'domains', 'dubaipropertynest.com', 'public_html', 'vault', 'schema.sql'))
SH = os.path.join(HOME, 'dpn_private', '_Shared')
SITE = 'https://dubaipropertynest.com'
WA_NO = '+971 56 587 9150'
DAILY_CAP = 40           # vault emails per day, all kinds together
DRY = '--dry' in sys.argv
NOW = dt.datetime.utcnow()

SIGN = ("\n\nWarm regards,\nDubai Property Nest\nWhatsApp " + WA_NO + "\ndubaipropertynest.com")


def con():
    os.makedirs(VD, mode=0o700, exist_ok=True)
    c = sqlite3.connect(DB, timeout=30)
    c.row_factory = sqlite3.Row
    if os.path.exists(SCHEMA):
        c.executescript(open(SCHEMA).read())
    have = [r[1] for r in c.execute('PRAGMA table_info(subs)')]      # columns added Dec 2026 (off-plan films); same step as vault/lib.php
    for col, kind in (('name', "TEXT DEFAULT ''"), ('lang', "TEXT DEFAULT 'en'"), ('want', "TEXT DEFAULT ''"), ('last_issue', 'INTEGER DEFAULT 0')):
        if have and col not in have:
            try: c.execute('ALTER TABLE subs ADD COLUMN %s %s' % (col, kind))
            except sqlite3.OperationalError as e:
                if 'duplicate column' not in str(e): raise
    return c


def ts(s):
    return dt.datetime.strptime(s[:19], '%Y-%m-%d %H:%M:%S') if s else None


def days_since(s):
    t = ts(s)
    return (NOW - t).days if t else 10 ** 6


def now():
    return NOW.strftime('%Y-%m-%d %H:%M:%S')


def first(name):
    n = (name or '').strip().split(' ')[0]
    return n[:1].upper() + n[1:] if n else 'there'


def title(l):
    b = l['beds'] or ''
    b = 'studio ' if b.lower() == 'studio' else (b + ' bedroom ' if b else '')
    t = (l['type'] or 'property').lower()
    where = l['tower'] or l['community']
    return (b + t + (' in ' + where if where else '') + (' (unit ' + l['unit'] + ')' if l['unit'] else '')).strip()


def missing(l, o=None):
    m = []
    if not l['type']: m.append('the property type')
    if not l['goal']: m.append('whether you would like to sell or rent it out')
    if not (l['community'] or l['tower']): m.append('the building or community')
    if l['segment'] == 'Residential' and not l['beds']: m.append('the number of bedrooms')
    if l['segment'] != 'Residential' and not l['size']: m.append('the size in sq ft')
    if not l['price']: m.append('your asking price')
    if l['goal'] == 'Rent out' and not l['vacant_on']: m.append('when it will be vacant')
    return m


def link(token, action):
    return SITE + '/api/r.php?t=' + token + '&a=' + action


def taps(l):
    lines = ["Still available: " + link(l['token'], 'available')]
    if l['goal'] == 'Rent out':
        lines.append("Rented: " + link(l['token'], 'rented'))
    else:
        lines.append("Sold: " + link(l['token'], 'sold'))
    lines.append("Price changed: " + link(l['token'], 'price'))
    return "\n".join(lines)


def stop(token):
    return "\n\nIf you prefer not to receive these emails, you can stop them here: " + link(token, 'stop')


# ---------------- sending ----------------
_sender = None


def send(to, subject, body):
    """Send one plain-text email from agent@dubaipropertynest.com through the same route as the outreach scripts."""
    global _sender
    if DRY:
        print('DRY to=%s subject=%s\n%s\n---' % (to, subject, body))
        return 'dry'
    if _sender is None:
        sys.path.insert(0, os.path.join(SH, '_tools'))
        import vault_mail  # thin adapter next to the outreach tools, reuses their key file
        _sender = vault_mail.send
    return str(_sender(to, subject, body))


def sent_today(c):
    return c.execute("SELECT COUNT(*) FROM outbox WHERE at>=? AND status NOT IN ('dry','skip')", (NOW.strftime('%Y-%m-%d 00:00:00'),)).fetchone()[0]


def suppressed():
    s = set()
    p = os.path.join(SH, 'suppression_list.csv')
    if os.path.exists(p):
        for r in csv.reader(open(p, encoding='utf-8', errors='ignore')):
            for v in r:
                if '@' in v: s.add(v.strip().lower())
    return s


def stop_owner(c, email):
    """This person asked for no more email: on the shared stop list (outreach, Vault, newsletter) and off in the Vault."""
    if DRY: return
    email = email.strip().lower(); p = os.path.join(SH, 'suppression_list.csv')
    if email not in suppressed():
        old = open(p, encoding='utf-8', errors='ignore').read() if os.path.exists(p) else ''
        lead = 'email_or_mobile,date_added,reason\n' if not old else '' if old.endswith('\n') else '\n'
        with open(p, 'a', encoding='utf-8') as f: f.write('%s%s,%s,stop reply\n' % (lead, email, NOW.strftime('%Y-%m-%d')))
    c.execute("UPDATE owners SET unsub=1, updated=? WHERE lower(email)=? AND unsub=0", (now(), email))


def deliver(c, kind, to, subject, body, listing=None, owner=None, req=None, what=''):
    st = send(to, subject, body)
    c.execute("INSERT INTO outbox(kind,to_addr,listing_id,owner_id,req_id,at,status,subject) VALUES(?,?,?,?,?,?,?,?)",
              (kind, to, listing, owner, req, now(), st, subject))
    if listing and not DRY:
        c.execute("UPDATE listings SET last_sent_at=?, last_sent_what=? WHERE id=?", (now(), what or kind, listing))
    if req and not DRY:
        c.execute("UPDATE reqs SET last_sent_at=? WHERE id=?", (now(), req))
    c.execute("INSERT INTO events(listing_id,owner_id,req_id,at,kind,detail) VALUES(?,?,?,?,?,?)",
              (listing, owner, req, now(), 'email_sent', (what or kind) + ' (' + st + ')'))
    c.commit()
    return st


def had(c, kind, listing=None, req=None, owner=None):
    q = "SELECT at FROM outbox WHERE kind=? AND status NOT IN ('dry','skip') AND " + (
        "listing_id=?" if listing else "req_id=?" if req else "owner_id=?") + " ORDER BY at DESC LIMIT 1"
    r = c.execute(q, (kind, listing or req or owner)).fetchone()
    return r[0] if r else None


# ---------------- message texts ----------------
def msg_welcome(o, l):
    m = missing(l)
    ask = ("\n\nSo that we can present it well, may we kindly ask for " + ', '.join(m[:-1]) + (' and ' if len(m) > 1 else '') + m[-1] +
           "? A short reply to this email is perfect.") if m else ''
    return ("Thank you for trusting us with your %s" % title(l),
            "Dear %s,\n\nThank you so much for sharing your %s with Dubai Property Nest. It is now safely with us, and we will start sharing it with our clients."
            "%s\n\nWhenever anything changes, one tap is enough:\n%s%s%s" % (first(o['name']), title(l), ask, taps(l), SIGN, stop(o['token'])))


def msg_vacancy(o, l, days):
    when = dt.datetime.strptime(l['vacant_on'], '%Y-%m-%d').strftime('%-d %B')
    return ("Your %s, vacant from %s" % (title(l), when),
            "Dear %s,\n\nI hope you are doing well. Your %s will be vacant from %s, in about %d days. We would be glad to start finding the right tenant for you now, "
            "so that it stays empty for as short a time as possible.\n\nCould you kindly let us know with one tap:\n%s%s%s"
            % (first(o['name']), title(l), when, max(days, 0), taps(l), SIGN, stop(o['token'])))


def msg_checkin(o, l):
    return ("A quick hello about your %s" % title(l),
            "Dear %s,\n\nI hope all is well with you. We continue to receive enquiries in %s, and I wanted to kindly check that your %s is still available "
            "and that the details are still right.\n\nOne tap is enough:\n%s\n\nIf you would like a short note on recent prices in the area, simply reply and we will happily send it.%s%s"
            % (first(o['name']), l['community'] or l['tower'] or 'your area', title(l), taps(l), SIGN, stop(o['token'])))


def msg_lease(o, l):
    return ("Your %s, before the lease renews" % title(l),
            "Dear %s,\n\nI hope you are well. The lease on your %s ends in about three months. If you would like us to help with renewal pricing or with finding the next tenant, "
            "we would be very glad to support you again.\n\nOne tap is enough:\n%s%s%s" % (first(o['name']), title(l), taps(l), SIGN, stop(o['token'])))


def msg_other(o, ls):
    names = ', '.join(title(l) for l in ls[:2])
    return ("Thank you, and a small question",
            "Dear %s,\n\nThank you again for trusting us with your %s. We are working on it, and we are glad to have you with us.\n\n"
            "We receive enquiries from clients looking across many parts of Dubai, for homes, offices and investment property. If you or your family ever have another "
            "property you would like us to look after, for sale or for rent, we would be honoured to help. A short reply with the building and type is all we need.%s%s"
            % (first(o['name']), names, SIGN, stop(o['token'])))


def msg_req_thanks(r):
    return ("Thank you for reaching Dubai Property Nest",
            "Dear %s,\n\nThank you for sharing what you are looking for. We have noted your request, and our team will contact you on WhatsApp shortly with suitable options.%s%s"
            % (first(r['name']), SIGN, stop(r['token'])))


INTERIORS = 'website interiors'      # reqs.source of the DPN Interiors form (kind 'interiors' in api/vault.php)


def msg_interiors_thanks(r):
    return ("Thank you for your interior design enquiry",
            "Dear %s,\n\nThank you for your interior design enquiry. So that our partner design studio can understand your home before they contact you, "
            "kindly reply with a few details:\n\n1. The rooms or work you need\n2. The area and size of your home\n3. Your budget\n4. When you would like to start\n\n"
            "If you have a floor plan or photos, please send them too. You can also answer on WhatsApp %s. We share your details with the studio only for this enquiry.%s%s"
            % (first(r['name']), WA_NO, SIGN, stop(r['token'])))


def msg_req_fu(r, n):
    lead = "I hope your search is going well." if n == 1 else "I hope you are well, and I wanted to kindly check in once more."
    return ("Your property search",
            "Dear %s,\n\n%s We are still keeping your request in mind. If anything has changed in your plans, budget or areas, a short reply helps us find the right options for you.%s%s"
            % (first(r['name']), lead, SIGN, stop(r['token'])))


# ---------------- run ----------------
def run():
    fix_phones()
    c = con()
    sup = suppressed()
    budget = DAILY_CAP - sent_today(c)
    owner_hours = (5 <= NOW.hour < 15) or bool(os.environ.get('VAULT_ANYHOUR'))  # 9 AM to 7 PM Dubai
    out = []

    def ok_to(addr):
        return addr and addr.lower() not in sup

    # 1. Client needs: thank you at once, then two light follow-ups (day 7, day 30).
    for r in c.execute("SELECT * FROM reqs WHERE status='open' AND unsub=0 AND email<>''").fetchall():
        if budget <= 0: break
        if not ok_to(r['email']): continue
        if not had(c, 'req_thanks', req=r['id']) and days_since(r['created']) <= 3:
            s, b = (msg_interiors_thanks if r['source'] == INTERIORS else msg_req_thanks)(r); out.append(deliver(c, 'req_thanks', r['email'], s, b, req=r['id'])); budget -= 1; continue
        if not owner_hours: continue
        if r['source'] == INTERIORS: continue   # the 7 and 30 day notes are about a property search; interior clients are asked by hand, never automatically
        age = days_since(r['created'])
        for n, d in ((1, 7), (2, 30)):
            if r['followups'] < n and age >= d and not r['hot']:
                s, b = msg_req_fu(r, n); out.append(deliver(c, 'req_fu', r['email'], s, b, req=r['id']))
                if not DRY: c.execute("UPDATE reqs SET followups=? WHERE id=?", (n, r['id'])); c.commit()
                budget -= 1; break

    if not owner_hours:
        print('outside owner email hours, sent', len(out)); return

    rows = c.execute("SELECT l.*, o.name oname, o.email oemail, o.token otoken, o.unsub ounsub FROM listings l JOIN owners o ON o.id=l.owner_id "
                     "WHERE o.unsub=0 AND o.email<>'' ORDER BY l.id").fetchall()
    for l in rows:
        if budget <= 0: break
        o = {'name': l['oname'], 'email': l['oemail'], 'token': l['otoken']}
        if not ok_to(o['email']): continue
        lid = l['id']
        # 2. Welcome / thank-you (asks politely for missing details). Not for owners we already talk to from outreach.
        if not had(c, 'welcome', listing=lid) and days_since(l['created']) <= 5 and not (l['source'] or '').startswith('outreach'):
            s, b = msg_welcome(o, l); out.append(deliver(c, 'welcome', o['email'], s, b, listing=lid, owner=l['owner_id'], what='Thank you note')); budget -= 1; continue
        if l['status'] not in ('available', 'unconfirmed', 'rented'): continue
        # 3. Vacancy countdown 45 / 20 / 7 days.
        if l['status'] != 'rented' and l['goal'] == 'Rent out' and re.match(r'^\d{4}-\d\d-\d\d$', l['vacant_on'] or ''):
            left = (dt.datetime.strptime(l['vacant_on'], '%Y-%m-%d') - NOW).days + 1
            stage = next((s for s in (7, 20, 45) if left <= s), None)
            if stage and left >= -3 and not had(c, 'vac%d' % stage, listing=lid):
                s, b = msg_vacancy(o, l, left); out.append(deliver(c, 'vac%d' % stage, o['email'], s, b, listing=lid, owner=l['owner_id'], what='Vacancy note, %d days left' % max(left, 0)))
                budget -= 1; continue
        # 4. Lease end, 90 days before: the same owner comes back to us every year.
        if l['status'] == 'rented':
            if re.match(r'^\d{4}-\d\d-\d\d$', l['lease_end'] or ''):
                left = (dt.datetime.strptime(l['lease_end'], '%Y-%m-%d') - NOW).days
                if 0 <= left <= 90 and days_since(had(c, 'lease', listing=lid)) > 200:
                    s, b = msg_lease(o, l); out.append(deliver(c, 'lease', o['email'], s, b, listing=lid, owner=l['owner_id'], what='Lease renewal note')); budget -= 1
            continue
        # 5. Every ~75 days: "still available?" check-in. Two silent check-ins in a row -> unconfirmed (red dot, call).
        quiet = min(days_since(l['last_sent_at']), days_since(l['last_reply_at']), days_since(l['created']))
        if quiet >= 75:
            last_ci = had(c, 'checkin', listing=lid)
            if last_ci and (not l['last_reply_at'] or l['last_reply_at'] < last_ci) and not DRY:
                sil = l['silences'] + 1
                c.execute("UPDATE listings SET silences=?, status=CASE WHEN ?>=2 THEN 'unconfirmed' ELSE status END WHERE id=?", (sil, sil, lid)); c.commit()
            s, b = msg_checkin(o, l); out.append(deliver(c, 'checkin', o['email'], s, b, listing=lid, owner=l['owner_id'], what='Check-in')); budget -= 1

    # 6. "Other properties", rare and gentle: 3 weeks after the first listing, then at most every 5 months, 3 times in total.
    for o in c.execute("SELECT * FROM owners WHERE unsub=0 AND email<>'' AND other_asked_n<3").fetchall():
        if budget <= 0: break
        if not ok_to(o['email']) or days_since(o['created']) < 21 or days_since(o['other_asked_at']) < 150: continue
        if days_since(had(c, 'welcome', owner=o['id']) or had(c, 'checkin', owner=o['id'])) < 7: continue
        ls = c.execute("SELECT * FROM listings WHERE owner_id=? AND status NOT IN ('withdrawn')", (o['id'],)).fetchall()
        if not ls: continue
        s, b = msg_other(o, ls); out.append(deliver(c, 'other', o['email'], s, b, owner=o['id']))
        if not DRY: c.execute("UPDATE owners SET other_asked_at=?, other_asked_n=other_asked_n+1 WHERE id=?", (now(), o['id'])); c.commit()
        budget -= 1
    print('vault run done, emails', len(out), 'statuses', sorted(set(out)))


# ---------------- intake: owner replies with property details ----------------
TYPES = [('penthouse', 'Penthouse'), ('villa', 'Villa'), ('townhouse', 'Townhouse'), ('warehouse', 'Warehouse'), ('office', 'Office'), ('shop', 'Shop or retail'),
         ('hotel', 'Hotel apartment'), ('plot', 'Plot'), ('land', 'Plot'), ('studio', 'Apartment'), ('apartment', 'Apartment'), ('flat', 'Apartment')]
NEG = re.compile(r"\b(unsubscribe|remove me|stop (emailing|sending)|not interested|no thanks|do not contact|don't contact)\b", re.I)


def parse(text):
    """Pull what we can from a free-text owner email. Anything not found stays empty and shows as 'missing'."""
    t = ' '.join(text.split())
    low = t.lower()
    d = {}
    for k, v in TYPES:
        if re.search(r'\b' + k, low): d['type'] = v; break
    if re.search(r'\bstudio\b', low): d['beds'] = 'Studio'
    m = re.search(r'\b([1-7])\s*(?:br|bhk|bed|beds|bedroom|bedrooms)\b', low)
    if m: d['beds'] = m.group(1)
    if re.search(r'\b(rent|lease|tenant)', low): d['goal'] = 'Rent out'
    if re.search(r'\b(sell|sale|selling|buyer)', low): d['goal'] = 'Sell'
    m = re.search(r'(?:aed|dhs|dirhams?)\s*([\d.,]+\s*(?:m|k|million)?)|([\d.,]+\s*(?:m|k|million)?)\s*(?:aed|dhs|dirhams?)', low)
    if m:
        v = (m.group(1) or m.group(2)).replace(',', '').strip()
        mult = 1000000 if re.search(r'(m|million)$', v) else 1000 if v.endswith('k') else 1
        try: d['price'] = str(int(float(re.sub(r'[a-z ]', '', v)) * mult))
        except ValueError: pass
    if 'price' not in d:   # no currency word: "asking 1.2m", "rent 140k", "price 95,000"
        m = re.search(r'(?:price|asking|rent|for|budget|at)\s*(?:is|of|:)?\s*([\d.,]+\s*(?:m|k|million)\b|\d{1,3}(?:,\d{3})+)', low)
        if m:
            v = m.group(1).replace(',', '').strip()
            mult = 1000000 if re.search(r'(m|million)$', v) else 1000 if v.endswith('k') else 1
            try: d['price'] = str(int(float(re.sub(r'[a-z ]', '', v)) * mult))
            except ValueError: pass
    m = re.search(r'\b(20\d\d)-(\d\d)-(\d\d)\b', t) or re.search(r'\b(\d{1,2})[/.](\d{1,2})[/.](20\d\d)\b', t)
    if m:
        g = m.groups()
        d['vacant_on'] = '%s-%s-%s' % g if len(g[0]) == 4 else '%s-%02d-%02d' % (g[2], int(g[1]), int(g[0]))
    m = re.search(r'\b([\d,]{3,6})\s*(?:sq\.?\s*ft|sqft|square feet)', low)
    if m: d['size'] = m.group(1).replace(',', '')
    units = re.findall(r'\b(?:unit|apt|apartment|flat|no\.?)\s*#?\s*(\d{3,5})\b', low)
    d['units'] = list(dict.fromkeys(units))
    phones = re.findall(r'(\+?\d[\d \-]{8,16}\d)', t)
    # skip our own business numbers (the quoted outreach mail repeats them) so they never become an owner's phone
    d['phone'] = next((p for p in phones if len(re.sub(r'\D', '', p)) >= 9 and not own_number(p)), '')
    return d


# Outreach list spellings -> the names owners and buyers use (same fixes as the outreach templates).
TFIX = {'aykon city-tower a': 'Aykon City Tower A', 'aykon city-tower b': 'Aykon City Tower B', 'aykon city (2) -tower c': 'Aykon City Tower C',
        'atria ra': 'The Atria', 'atria sa': 'The Atria', 'ag tower': 'AG Tower', 'mag 318': 'MAG 318', 'dt1': 'DT1', 'xl tower': 'XL Tower',
        'court': 'The Court Tower', 'prive by damac (a)': 'Prive by Damac', 'prive by damac (b)': 'Prive by Damac',
        'churchill tower 2-residential': 'Churchill Residency', 'millennium binghatti residences business bay': 'Millennium Binghatti Residences',
        'kempinski residences business bay': 'Kempinski Residences', 'u-bora tower 1': 'U-Bora Tower'}


def tower_name(t):
    t = (t or '').strip()
    return TFIX.get(t.lower(), t)


def unit_no(u, tower):
    """'Aykon City-Tower B 1701' -> '1701' (the list repeats the building name before other units)."""
    u = (u or '').strip()
    if tower and u.lower().startswith(tower.strip().lower()): u = u[len(tower.strip()):].strip(' -')
    m = re.search(r'([A-Za-z]?\d{2,5}[A-Za-z]?)$', u)
    return m.group(1) if m else u


def beds_of(rooms):
    r = str(rooms or '').strip().lower()
    if not r: return ''
    if r.startswith('0') or 'studio' in r: return 'Studio'
    m = re.match(r'(\d)', r)
    return m.group(1) if m else ''


def pool_row(email):
    p = os.path.join(SH, 'pool_safe_to_send.csv')
    if not os.path.exists(p): return None
    for r in csv.DictReader(open(p, encoding='utf-8', errors='ignore')):
        if (r.get('email') or '').strip().lower() == email: return r
    return None


OWN9 = ('565879150', '526866137')   # our business WhatsApp numbers (last 9 digits): never an owner's phone


def own_number(p):
    return re.sub(r'\D', '', p or '')[-9:] in OWN9


def clean_mobile(v):
    """Digits of a number from the outreach list. A spreadsheet can save it as 971501234567.0: drop that .0 first, or it turns into an extra 0."""
    return re.sub(r'\D', '', re.sub(r'\.0+$', '', (v or '').strip()))


def fix_phones():
    """Owners wrongly saved with our own number get the outreach list's mobile for their email, else a blank (shown as Phone needed).
    Owners saved with the extra 0 of a spreadsheet's .0 get that 0 taken off; a number the owner typed is never touched."""
    c = con(); n = z = 0
    for o in c.execute("SELECT id,email,phone,source FROM owners").fetchall():
        own = own_number(o['phone'])
        long_ae = o['source'] == 'outreach-reply' and re.match(r'9715\d{8}0$', o['phone'] or '')
        if not own and not (o['phone'] or '').endswith('0'): continue
        pr = pool_row((o['email'] or '').strip().lower()) if o['email'] else None
        raw = (pr or {}).get('mobile', '') or ''
        if own:
            mob = clean_mobile(raw); n += 1
            if own_number(mob): mob = ''
        elif raw and re.sub(r'\D', '', raw) == o['phone'] and clean_mobile(raw) != o['phone']:
            mob = clean_mobile(raw); z += 1
        elif long_ae:
            mob = o['phone'][:-1]; z += 1
        else: continue
        if not DRY: c.execute("UPDATE owners SET phone=?, updated=? WHERE id=?", (mob, now(), o['id']))
    if (n or z) and not DRY: c.commit()
    if n: print('fixed owner phones that were our own number:', n)
    if z: print('fixed owner phones with an extra 0 at the end:', z)


def add_owner_listing(c, name, email, phone, src, L):
    if own_number(phone): phone = ''
    o = c.execute("SELECT * FROM owners WHERE (email<>'' AND email=?) OR (phone<>'' AND phone=?)", (email or '-', re.sub(r'\D', '', phone) or '-')).fetchone()
    if o:
        oid = o['id']
        c.execute("UPDATE owners SET phone=CASE WHEN phone='' THEN ? ELSE phone END, name=CASE WHEN name='' THEN ? ELSE name END, updated=? WHERE id=?",
                  (re.sub(r'\D', '', phone), name, now(), oid))
    else:
        oid = c.execute("INSERT INTO owners(name,email,phone,source,created,updated,token) VALUES(?,?,?,?,?,?,?)",
                        (name, email, re.sub(r'\D', '', phone), src, now(), now(), secrets.token_urlsafe(18))).lastrowid
    seg = 'Industrial' if L.get('type') == 'Warehouse' else 'Commercial' if L.get('type') in ('Office', 'Shop or retail', 'Hotel apartment') else 'Land' if L.get('type') == 'Plot' else 'Residential'
    ex = c.execute("SELECT id FROM listings WHERE owner_id=? AND lower(tower)=lower(?) AND lower(unit)=lower(?)", (oid, L.get('tower', ''), L.get('unit', ''))).fetchone()
    if ex:
        for k in ('type', 'beds', 'goal', 'price', 'size', 'vacant_on'):
            if L.get(k): c.execute("UPDATE listings SET %s=? WHERE id=? AND (%s IS NULL OR %s='')" % (k, k, k), (L[k], ex['id']))
        c.execute("UPDATE listings SET last_reply_at=?, last_reply_what=?, updated=? WHERE id=?", (now(), 'Email reply', now(), ex['id']))
        lid = ex['id']
    else:
        lid = c.execute("INSERT INTO listings(owner_id,goal,type,segment,community,tower,unit,beds,size,price,vacant_on,notes,status,source,created,updated,last_reply_at,last_reply_what,token) "
                  "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,'available',?,?,?,?,?,?)",
                  (oid, L.get('goal', ''), L.get('type', ''), seg, L.get('community', ''), L.get('tower', ''), L.get('unit', ''), L.get('beds', ''),
                   L.get('size') or None, L.get('price') or None, L.get('vacant_on', ''), L.get('notes', ''), src, now(), now(), now(), 'Email reply', secrets.token_urlsafe(18))).lastrowid
        if L.get('price'): c.execute("INSERT INTO prices(listing_id,at,price) VALUES(?,?,?)", (lid, now(), L['price']))
    c.execute("INSERT INTO events(listing_id,owner_id,at,kind,detail) VALUES(?,?,?,?,?)", (lid, oid, now(), 'email_in', L.get('notes', '')[:1500]))
    return lid


def intake():
    """Reads owner replies already logged by the inbox script, adds each property to the vault once.
    Building and unit come from our outreach list when the email itself does not say."""
    c = con()
    done_p = os.path.join(VD, 'intake_done.json')
    done = set(json.load(open(done_p))) if os.path.exists(done_p) else set()
    sup = suppressed()
    sys.path.insert(0, os.path.join(SH, '_tools'))
    import vault_mail, news_replies as films
    n = 0
    for uid, frm, name, body in vault_mail.inbox_replies(since_days=60, skip=done):
        key = str(uid)
        if key in done: continue
        email = (frm or '').strip().lower()
        if stop_rule.is_stop('', body) and (stop_rule.is_short(body) or pool_row(email)): stop_owner(c, email); done.add(key); continue
        if email in sup or NEG.search(body or '') or vault_mail.is_auto(body or ''):
            done.add(key); continue
        if films.ours_to_answer(c, key):      # an answer to the films email is a buyer, not a property
            done.add(key); continue
        pr = pool_row(email)
        if not pr and c.execute("SELECT 1 FROM reqs WHERE lower(email)=? AND source=?", (email, INTERIORS)).fetchone():
            done.add(key); continue           # an interior client describing their home, not an owner offering it
        d = parse(body or '')
        if not pr and not (d.get('type') and (d.get('units') or d.get('beds')) and d.get('price')):
            done.add(key); continue           # not an owner we wrote to, and no clear property: the Reply Desk handles it
        towers = []
        if pr:
            towers.append((pr.get('main_building', ''), pr.get('main_unit', ''), pr.get('rooms', '')))
            ob = [x.strip() for x in (pr.get('other_buildings') or '').split(';')]
            ou = [x.strip() for x in (pr.get('other_units') or '').split(';')]
            for i, u in enumerate(ou):
                if u:
                    b_ = ob[i] if i < len(ob) and ob[i] else pr.get('main_building', '')
                    towers.append((b_, unit_no(u, b_), ''))
        for u in d.get('units', []):
            if not any(u == t[1] for t in towers): towers.append((towers[0][0] if towers else '', u, ''))
        if not towers: towers = [('', '', '')]
        note = re.sub(r'\s+', ' ', body or '')[:600]
        for tw, un, rooms in towers:
            L = dict(d); L['tower'] = tower_name(tw); L['unit'] = unit_no(un, tw); L['notes'] = 'From email: ' + note
            if rooms and not L.get('beds'): L['beds'] = beds_of(rooms)
            if tw and not L.get('type'): L['type'] = 'Apartment'
            L['community'] = (pr or {}).get('community', '') or ('Business Bay' if pr else '')  # outreach pool is the Business Bay list
            if not DRY: add_owner_listing(c, (pr or {}).get('full_name', '') or (pr or {}).get('names', '') or name or '', email, d.get('phone') or clean_mobile((pr or {}).get('mobile', '')), 'outreach-reply', L)
            n += 1
        done.add(key)
    if not DRY:
        c.commit(); json.dump(sorted(done), open(done_p, 'w'))
    print('intake done, listings added or updated:', n)


def reset_intake():
    """Rebuilds the entries that came from owner email replies (keeps website listings, notes made on other entries)."""
    c = con()
    ids = [r[0] for r in c.execute("SELECT id FROM listings WHERE source='outreach-reply'")]
    for i in ids:
        c.execute("DELETE FROM prices WHERE listing_id=?", (i,))
        c.execute("DELETE FROM events WHERE listing_id=?", (i,))
    c.execute("DELETE FROM listings WHERE source='outreach-reply'")
    c.execute("DELETE FROM owners WHERE source='outreach-reply' AND id NOT IN (SELECT owner_id FROM listings)")
    c.commit()
    p_ = os.path.join(VD, 'intake_done.json')
    if os.path.exists(p_): os.remove(p_)
    print('reset: removed', len(ids), 'email entries')
    intake()
    for r in c.execute("SELECT l.id, l.type, l.beds, l.tower, l.unit, l.price FROM listings l WHERE source='outreach-reply'"):
        print(tuple(r))


# ---------------- morning summary ----------------
def summary():
    c = con()
    cfgp = os.path.join(VD, 'summary_to.txt')
    to = open(cfgp).read().strip() if os.path.exists(cfgp) else ''
    L = c.execute("SELECT l.*, o.name oname, o.phone ophone FROM listings l LEFT JOIN owners o ON o.id=l.owner_id").fetchall()
    R = c.execute("SELECT * FROM reqs WHERE status='open'").fetchall()
    new = [l for l in L if days_since(l['created']) <= 1]
    vac = [l for l in L if re.match(r'^\d{4}-', l['vacant_on'] or '') and 0 <= (dt.datetime.strptime(l['vacant_on'], '%Y-%m-%d') - NOW).days <= 45 and l['status'] == 'available']
    call = [l for l in L if l['status'] == 'unconfirmed' or (l['status'] == 'available' and min(days_since(l['last_reply_at']), days_since(l['created'])) >= 90)]
    miss = [l for l in L if missing(l) and l['status'] == 'available']
    newr = [r for r in R if days_since(r['created']) <= 1]
    replies = c.execute("SELECT COUNT(*) FROM events WHERE kind='reply' AND at>=?", ((NOW - dt.timedelta(days=1)).strftime('%Y-%m-%d %H:%M:%S'),)).fetchone()[0]
    sent = c.execute("SELECT COUNT(*) FROM outbox WHERE at>=? AND status NOT IN ('dry','skip')", ((NOW - dt.timedelta(days=1)).strftime('%Y-%m-%d %H:%M:%S'),)).fetchone()[0]

    def ln(l):
        return '- %s%s' % (title(l), (' · AED {:,}'.format(l['price']) if l['price'] else ''))
    b = ["Good morning,", "", "Your Listings Vault today:",
         "%d listings · %d client needs open" % (len(L), len(R)),
         "New in the last day: %d listings, %d client needs" % (len(new), len(newr)),
         "Owner one-tap replies: %d · Vault emails sent: %d" % (replies, sent), ""]
    if call: b += ["Please call today (%d):" % len(call)] + [ln(l) for l in call[:10]] + [""]
    if vac: b += ["Vacant within 45 days (%d):" % len(vac)] + [ln(l) for l in vac[:10]] + [""]
    if miss: b += ["Details still missing (%d), our emails are asking politely." % len(miss), ""]
    b += ["Open the vault: " + SITE + "/vault/", "", "The Undertaker, Listings Vault"]
    if not to:
        print('\n'.join(b)); return
    send(to, 'Your vault this morning: %d to call, %d vacating soon' % (len(call), len(vac)), '\n'.join(b))
    print('summary sent')


def backup():
    bd = os.path.join(VD, 'backups'); os.makedirs(bd, exist_ok=True)
    day = NOW.strftime('%Y-%m-%d')
    src = sqlite3.connect(DB); dst = sqlite3.connect(os.path.join(bd, 'vault-%s.sqlite' % day))
    with dst: src.backup(dst)
    dst.close()
    c = con()
    with open(os.path.join(bd, 'listings-%s.csv' % day), 'w', newline='') as f:
        w = csv.writer(f); cur = c.execute("SELECT * FROM listings"); w.writerow([d[0] for d in cur.description]); w.writerows(cur.fetchall())
    keep = sorted(os.listdir(bd))
    for old in [x for x in keep if x < 'vault-' + (NOW - dt.timedelta(days=30)).strftime('%Y-%m-%d')] + \
               [x for x in keep if x.startswith('listings-') and x < 'listings-' + (NOW - dt.timedelta(days=30)).strftime('%Y-%m-%d')]:
        os.remove(os.path.join(bd, old))
    print('backup ok', day)


# One-time corrections: an entry saved as a buyer need that was really an owner offering a property.
# Keyed by need id and its email, so a wrong id never moves anyone else. Safe to run every hour: a moved need is skipped.
REQ_TO_LISTING = {1: ('mr.mubeenrafiq1@gmail.com', 'Sell')}   # land page test, form started on "Buy land" (no "Sell my land" option yet)


def req_to_listing(c, r, goal):
    """Copy a need into the listings table as the owner's property; the need stays, marked 'moved', so nothing is lost."""
    d = dict(re.findall(r'(?m)^\s*([A-Za-z]+):\s*(.*?)\s*$', r['details'] or ''))
    typ = d.get('lt') or d.get('pt') or d.get('ct') or d.get('ot') or r['type'] or ''
    seg = 'Land' if re.search(r'land|plot', typ + ' ' + d.get('i', ''), re.I) else 'Commercial' if re.search(r'office|shop|retail|warehouse|hotel|commercial', typ, re.I) else 'Residential'
    size = re.sub(r'\D', '', d.get('sz', '')) or None
    em, ph = (r['email'] or '').lower(), re.sub(r'\D', '', (d.get('wc', '') + d.get('w', '')) if d.get('w') else (r['phone'] or ''))
    o = c.execute("SELECT id FROM owners WHERE (email<>'' AND email=?) OR (phone<>'' AND phone=?)", (em or '-', ph or '-')).fetchone()
    oid = o['id'] if o else c.execute("INSERT INTO owners(name,email,phone,source,created,updated,token) VALUES(?,?,?,?,?,?,?)",
                                      (r['name'] or '', em, ph, r['source'] or '', now(), now(), secrets.token_urlsafe(18))).lastrowid
    lid = c.execute("INSERT INTO listings(owner_id,goal,type,sub,segment,community,beds,size,notes,status,source,created,updated,token) "
                    "VALUES(?,?,?,?,?,?,?,?,?,'available',?,?,?,?)",
                    (oid, goal, typ, typ if seg == 'Land' else '', seg, d.get('c') or d.get('ar') or r['community'] or '', d.get('bd') or r['beds'] or '',
                     size, 'Form: Moved from need: #%d' % r['id'], r['source'] or '', r['created'] or now(), now(), secrets.token_urlsafe(18))).lastrowid
    if r['last_sent_at']:  # already thanked as a need: no second thank-you as an owner
        c.execute("INSERT INTO outbox(kind,to_addr,listing_id,owner_id,at,status,subject) VALUES('welcome',?,?,?,?,'covered','Thanked as a need')", (em, lid, oid, now()))
        c.execute("UPDATE listings SET last_sent_at=?, last_sent_what='Thank you note' WHERE id=?", (r['last_sent_at'], lid))
    c.execute("UPDATE reqs SET status='moved', updated=? WHERE id=?", (now(), r['id']))
    c.execute("INSERT INTO events(listing_id,req_id,at,kind,detail) VALUES(?,?,?,?,?)", (lid, r['id'], now(), 'moved', 'need #%d is an owner offer' % r['id']))
    return lid


def apply_fixes(c):
    for rid, (email, goal) in REQ_TO_LISTING.items():
        r = c.execute("SELECT * FROM reqs WHERE id=? AND lower(email)=? AND status<>'moved'", (rid, email)).fetchone()
        if r: req_to_listing(c, r, goal)
    c.commit()


_LOGS = {}
_LOGLAB = (('emailed_log.csv', 'Outreach email sent'), ('followup_log.csv', 'Follow-up email sent'), ('replies_log.csv', 'Auto reply sent'), ('desk_replies.csv', 'Reply Desk answered'))


def log_rows(email):
    """(at, line) for one address from the outreach logs. Dates in these logs are Dubai time; shown as written."""
    email = (email or '').strip().lower()
    if not email: return []
    if not _LOGS:
        for fn, lab in _LOGLAB:
            p = os.path.join(SH, '_logs', fn)
            if not os.path.exists(p): continue
            rd = csv.reader(open(p, encoding='utf-8', errors='ignore'))
            head = [h.strip().lower() for h in next(rd, [])]
            ie = next((i for i, h in enumerate(head) if h in ('email', 'to', 'to_addr', 'address')), None)
            ia = next((i for i, h in enumerate(head) if h in ('sent_at', 'at', 'date', 'time', 'timestamp')), 0)
            ic = next((i for i, h in enumerate(head) if h in ('campaign', 'template', 'kind', 'tpl', 'step')), None)
            if ie is None: continue
            for r in rd:
                if len(r) <= ie: continue
                e = r[ie].strip().lower()
                if '@' not in e: continue
                at = r[ia][:19] if len(r) > ia else ''
                if not re.match(r'\d{4}-\d\d-\d\d', at): continue
                if len(at) == 10: at += ' 00:00:00'
                _LOGS.setdefault(e, []).append((at.replace('T', ' '), lab + (' (' + r[ic] + ')' if ic is not None and len(r) > ic and r[ic] else '')))
    return _LOGS.get(email, [])[-4:]


def rebuild_comm(c):
    c.execute("DELETE FROM comm")
    for o in c.execute("SELECT id,email FROM owners").fetchall():
        for x in comm_lines(c, o['id'], o['email']):
            c.execute("INSERT INTO comm(owner_id,at,who,t) VALUES(?,?,?,?)", (o['id'], x['at'], x['who'], x['t']))
    c.commit()


def sync_mail(c):
    """Copy owners' real inbox replies into the vault (read-only mirror) so they can be read before replying."""
    owners = {r['email'].lower(): r['id'] for r in c.execute("SELECT id,email FROM owners WHERE email<>''")}
    if not owners: return 0
    sys.path.insert(0, os.path.join(SH, '_tools'))
    import vault_mail
    have = {r[0] for r in c.execute("SELECT uid FROM mail")}
    n = 0
    for uid, fa, nm, sub, date, body in vault_mail.inbox_all(3, have, set(owners)):
        when = now()
        m = re.search(r'\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}', date)
        if m: when = m.group(0).replace('T', ' ')
        if stop_rule.is_stop(sub, body) and not re.search(vault_mail.AUTO, sub, re.I): stop_owner(c, fa)
        body = re.split(r'\n\s*On .{5,80}wrote:|\n>', body)[0].strip()[:4000]
        c.execute("INSERT OR IGNORE INTO mail(uid,owner_id,at,dir,addr,subject,body) VALUES(?,?,?,?,?,?,?)", (uid, owners[fa], when, 'in', fa, sub[:200], body))
        n += 1
    c.commit()
    return n


def send_queue(c):
    """Send replies typed in the vault (mailq) from agent@dubaipropertynest.com. One tap = one email, no daily cap."""
    sup = suppressed(); n = 0
    for q in c.execute("SELECT * FROM mailq WHERE status='queued' ORDER BY id").fetchall():
        o = c.execute("SELECT unsub FROM owners WHERE id=?", (q['owner_id'],)).fetchone()
        if q['to_addr'].lower() in sup or (o and o['unsub']):
            c.execute("UPDATE mailq SET status='skipped' WHERE id=?", (q['id'],)); continue
        st = send(q['to_addr'], q['subject'], q['body'])
        c.execute("UPDATE mailq SET status=?, sent_at=? WHERE id=?", ('sent' if st.startswith('2') else 'error ' + st, now(), q['id']))
        c.execute("INSERT INTO events(owner_id,at,kind,detail) VALUES(?,?,?,?)", (q['owner_id'], now(), 'email_sent', 'Your reply: ' + q['subject'][:80] + ' (' + st + ')'))
        n += 1
    c.commit()
    return n


def news_texts():
    with open(os.path.join(os.path.dirname(SCHEMA), 'news_texts.json'), encoding='utf-8') as f:
        return json.load(f)


def topics(v):
    return [t.strip() for t in (v or '').split(',') if t.strip()]


def confirm_mail(s, waiting, conf, remind):
    """Subject and body of the confirm email or its one reminder, for the list(s) the person asked for."""
    if 'offplan' in waiting:
        T = news_texts(); x = T.get(s['lang'] or 'en', T['en'])
        return (x['r_sub'], x['r_body'].replace('{link}', conf)) if remind else (x['m_sub'], x['m_body'].replace('{link}', conf))
    tw = s['tower'] or 'your tower'
    if remind:
        return ('Your ' + tw + ' notes, whenever you are ready',
                "Dear friend,\n\nA gentle note in case the first email slipped past. When it suits you, one tap confirms your monthly note on " + tw + ":\n" + conf +
                "\n\nNo reply is needed, and we will not write about this again." + SIGN)
    return ('One tap to confirm your ' + tw + ' notes',
            "Dear friend,\n\nThank you for asking for our short monthly note on " + tw + ". Please tap the link below so we know it is really you. It keeps your inbox safe.\n\n"
            "Yes, send me the notes: " + conf + "\n\nNothing starts until you tap it, and the link stays open for 7 days. Did you not ask for this? Please simply ignore this email and nothing will be sent."
            + SIGN)


def send_subs(c):
    """Double opt-in for both lists (tower notes, off-plan films): one confirm email per request, one soft reminder after 48 h, expire after 7 days.
    A confirmed person who asks for the other list too waits in the "want" column until the tap; what they already get goes on.
    Never mails a suppressed or unsubscribed address. Plain text, one tap, no pressure."""
    sup = suppressed(); n = 0
    for s in c.execute("SELECT * FROM subs WHERE status='pending' OR (status='confirmed' AND COALESCE(want,'')<>'') ORDER BY id").fetchall():
        em = s['email'].lower(); extra = s['status'] == 'confirmed'
        waiting = topics(s['want'] if extra else s['topics'])
        o = c.execute("SELECT unsub FROM owners WHERE lower(email)=?", (em,)).fetchone()
        age = days_since(s['requested_at'])
        if em in sup or (o and o['unsub']):
            c.execute("UPDATE subs SET status='blocked', want='', changed_at=? WHERE id=?", (now(), s['id'])); continue
        if age is not None and age >= 7:
            if extra: c.execute("UPDATE subs SET want='', changed_at=? WHERE id=?", (now(), s['id']))
            else: c.execute("UPDATE subs SET status='expired', changed_at=? WHERE id=?", (now(), s['id']))
            c.execute("INSERT INTO subs_log(sub_id,at,what) VALUES(?,?,?)", (s['id'], now(), 'expired unconfirmed')); continue
        conf = SITE + '/subscribe/?c=' + s['token']
        if not s['confirm_sent_at']:
            what, col, remind = 'confirm email', 'confirm_sent_at', False
        elif not s['reminder_sent_at'] and age is not None and age >= 2:
            what, col, remind = 'reminder email', 'reminder_sent_at', True
        else:
            continue
        subj, body = confirm_mail(s, waiting, conf, remind)
        st = send(s['email'], subj, body)
        if not DRY:
            c.execute("UPDATE subs SET %s=? WHERE id=?" % col, (now(), s['id']))
            c.execute("INSERT INTO subs_log(sub_id,at,what) VALUES(?,?,?)", (s['id'], now(), what + ' (' + st + ')'))
            c.execute("INSERT INTO outbox(kind,to_addr,at,status,subject) VALUES(?,?,?,?,?)", ('subs', s['email'], now(), st, what))
        n += 1
    c.commit()
    return n


def list_counts(c):
    """People per list, numbers only: {'films': confirmed, 'tower': confirmed, 'waiting': not confirmed yet, 'left': unsubscribed}."""
    n = {'films': 0, 'tower': 0, 'waiting': 0, 'left': 0}
    for r in c.execute("SELECT status,topics FROM subs"):
        t = topics(r['topics'])
        if r['status'] in ('confirmed', 'paused'):
            n['films'] += 'offplan' in t; n['tower'] += 'tower' in t
        elif r['status'] == 'pending': n['waiting'] += 1
        elif r['status'] == 'unsub': n['left'] += 1
    return n


# ---------------- off-plan films, issue N ----------------
NEWS_DIR = os.environ.get('NEWS_DIR', os.path.join(os.path.dirname(os.path.dirname(SCHEMA)), 'tools', 'news', 'out'))


def news_people(c, issue):
    """Only people who confirmed the off-plan films themselves, are not paused, and have not had this issue. Never the outreach data."""
    sup = suppressed(); today = NOW.strftime('%Y-%m-%d')
    out = []
    for s in c.execute("SELECT * FROM subs WHERE confirmed_at IS NOT NULL AND (status='confirmed' OR (status='paused' AND paused_until<=?)) AND COALESCE(last_issue,0)<? ORDER BY id", (today, issue)).fetchall():
        em = s['email'].lower()
        o = c.execute("SELECT unsub FROM owners WHERE lower(email)=?", (em,)).fetchone()
        if 'offplan' in topics(s['topics']) and em not in sup and not (o and o['unsub']): out.append(s)
    return out


def hello(pair, name):
    """Greeting line: 'Hi Sara,' or, without a usable first name, 'Hello,'. Letters, spaces, hyphen and apostrophe only."""
    nm = re.sub(r'\s+', ' ', name or '').strip()
    ok = 0 < len(nm) <= 40 and all(ch.isalpha() or ch in " '\u2019-" or unicodedata.category(ch)[0] == 'M' for ch in nm)
    return pair[0].replace('{name}', nm) if ok else pair[1]


def news(issue, really=False, most=50):
    """Off by default: without --send it only says how many people are waiting for this issue.
    Stops when the prices in the issue are older than 2 days or when the postal address is missing."""
    d = os.path.join(NEWS_DIR, '%02d' % issue)
    with open(os.path.join(d, 'meta.json'), encoding='utf-8') as f: meta = json.load(f)
    c = con(); P = news_people(c, issue)
    age = (NOW.date() - dt.datetime.strptime(meta['checked'], '%Y-%m-%d').date()).days
    print('issue', issue, 'prices checked', meta['checked'], 'people waiting', len(P))
    stop = 'prices are %d days old, check and build the issue again' % age if age > 2 else '' if meta.get('address') else 'no postal address in tools/news/issues.json'
    if stop: print('NOT READY:', stop)
    if stop or not really: return 0
    sys.path.insert(0, os.path.join(SH, '_tools'))
    import vault_mail
    files, n = {}, 0
    for s in P[:most]:
        l = s['lang'] if s['lang'] in meta['subject'] else 'en'
        if l not in files:
            files[l] = [open(os.path.join(d, l + e), encoding='utf-8').read() for e in ('.html', '.txt')]
        u = SITE + '/subscribe/?u=' + s['token']
        # Marked before sending: if the run breaks, a person may miss one issue but never gets it twice.
        c.execute("UPDATE subs SET last_issue=?, last_note_at=? WHERE id=?", (issue, now(), s['id'])); c.commit()
        hi = hello(meta['hi'][l], s['name'])
        fill = lambda t, g: t.replace('{{HI}}', g).replace('{{UNSUB}}', u)
        try: st = str(vault_mail.send_html(s['email'], meta['subject'][l], fill(files[l][1], hi), fill(files[l][0], html.escape(hi))))
        except Exception as e: st = 'error ' + type(e).__name__
        c.execute("INSERT INTO outbox(kind,to_addr,at,status,subject) VALUES(?,?,?,?,?)", ('news', s['email'], now(), st, 'Off-plan films %d' % issue))
        c.execute("INSERT INTO subs_log(sub_id,at,what) VALUES(?,?,?)", (s['id'], now(), 'off-plan films issue %d (%s)' % (issue, st))); c.commit()
        n += st.startswith('2')
    print('sent', n, 'left', max(0, len(P) - most))
    return n


def news_cmd():
    a = [x for x in sys.argv[2:] if x.isdigit()]
    if not a: sys.exit('Which issue? python3 vault_daily.py news 1')
    most = next((int(x[6:]) for x in sys.argv if x.startswith('--max=') and x[6:].isdigit()), 50)
    news(int(a[0]), '--send' in sys.argv and not DRY, most)


def news_replies(c):
    """Replies from newsletter readers (read only). A fault here never stops the rest of the mail command."""
    try:
        sys.path.insert(0, os.path.join(SH, '_tools'))
        import news_replies as R, vault_mail
        return R.sync(c, vault_mail, now(), R.reached(os.path.join(SH, '_logs', 'offplan_log.csv')))
    except Exception as e:
        c.rollback(); print('newsletter replies skipped:', type(e).__name__)
        return 0, 0


def news_answer(c):
    """Answers new replies to the films email by itself. Off switch: a file named answers_off in the logs folder. A fault here never stops the rest."""
    try:
        import news_replies as R, vault_mail
        L = os.path.join(SH, '_logs')
        if DRY or os.path.exists(os.path.join(L, 'answers_off')): return 0
        desk = [r.get('uid') for r in csv.DictReader(open(os.path.join(L, 'desk_replies.csv'), encoding='utf-8', errors='ignore'))] if os.path.exists(os.path.join(L, 'desk_replies.csv')) else []
        veto = lambda a, s, b: vault_mail._ns['classify'](a, s, b) != 'engaged'
        return R.answer(c, R.load(NEWS_DIR), now(), vault_mail.send, suppressed(), veto, desk, time.sleep)
    except Exception as e:
        c.rollback(); print('automatic answers skipped:', type(e).__name__, str(e)[:120])
        return 0


def news_board(c):
    """The newsletter strip for the owner's private board, or None when it cannot be made."""
    try:
        import news_replies as R
        return R.board(c, R.load(NEWS_DIR), now())
    except Exception as e:
        print('newsletter strip skipped:', type(e).__name__)
        return None


def mail_cmd():
    c = con()
    ns = sync_mail(c)
    nr, left = news_replies(c)          # before anything is sent, so a stop counts at once
    nq = send_queue(c)
    nsub = send_subs(c)
    na = news_answer(c)
    rebuild_comm(c)
    print('synced', ns, 'sent', nq, 'answered', na, 'subs', nsub, 'replies', nr, 'stopped', left, 'lists', json.dumps(list_counts(c), sort_keys=True))


def _clip(t, n=110):
    t = re.sub(r'\s+', ' ', t or '').strip()
    return t if len(t) <= n else t[:n - 1].rstrip() + '...'


def comm_lines(c, oid, email):
    """Recent communication with one owner, newest first, one line each: {at, who, t}."""
    out = []
    for m in c.execute("SELECT at,subject,body FROM mail WHERE owner_id=? ORDER BY at DESC LIMIT 8", (oid,)):
        out.append({'at': m['at'], 'who': 'Owner', 't': _clip((m['subject'] + ': ' if m['subject'] else '') + m['body'])})
    for e in c.execute("SELECT at,kind,detail FROM events WHERE owner_id=? AND kind IN ('email_sent','email_in','call','whatsapp','note') ORDER BY at DESC LIMIT 12", (oid,)):
        who = 'Owner' if e['kind'] == 'email_in' else 'We'
        lab = {'email_sent': 'Email sent', 'email_in': 'Owner replied', 'call': 'Call note', 'whatsapp': 'WhatsApp note', 'note': 'Note'}[e['kind']]
        out.append({'at': e['at'], 'who': who, 't': _clip(lab + ': ' + (e['detail'] or ''))})
    for at, what in log_rows(email):
        out.append({'at': at, 'who': 'We', 't': what})
    out.sort(key=lambda x: x['at'], reverse=True)
    return out[:6]


def snapshot():
    """Print one line 'VAULTJSON {...}' read by the cloud task that refreshes the owner's private artifact.
    Leaves out tokens and listing notes; keeps names, emails and phones so the owner can reach people from his private page."""
    fix_phones()
    c = con()
    apply_fixes(c)
    rebuild_comm(c)
    pick = lambda rows, keys: [{k: r[k] for k in keys} for r in rows]
    O = pick(c.execute("SELECT * FROM owners WHERE unsub=0").fetchall(), ['id', 'name', 'email', 'phone', 'source', 'created'])
    try:   # mailbox labels and one-line summary written by mail_labels.py (absent until it has run once)
        ML = {r['owner_id']: r for r in c.execute("SELECT owner_id,labels,summary FROM mlabel")}
        for o in O:
            m = ML.get(o['id'])
            o['labels'] = json.loads(m['labels']) if m and m['labels'] else []
            o['sum'] = m['summary'] if m else ''
    except sqlite3.Error:
        pass
    L = pick(c.execute("SELECT * FROM listings ORDER BY id").fetchall(),
             ['id', 'owner_id', 'goal', 'type', 'sub', 'segment', 'community', 'tower', 'unit', 'beds', 'view', 'size', 'price',
              'vacant_on', 'lease_end', 'status', 'source', 'created', 'updated', 'last_sent_at', 'last_sent_what',
              'last_reply_at', 'last_reply_what'])
    for l, r in zip(L, c.execute("SELECT notes FROM listings ORDER BY id").fetchall()):  # only the "Vacant: ..." and "Form: ..." note lines, never call notes
        lines = (r['notes'] or '').splitlines()
        l['vac'] = next((x[8:].strip() for x in lines if x.startswith('Vacant: ')), '')
        l['form'] = [x[6:].strip() for x in lines if x.startswith('Form: ')]
    R = pick(c.execute("SELECT * FROM reqs WHERE unsub=0 AND status<>'moved'").fetchall(),
             ['id', 'name', 'email', 'phone', 'intent', 'type', 'beds', 'community', 'budget', 'move_in', 'nationality', 'source', 'status',
              'hot', 'created', 'last_sent_at', 'followups', 'details'])  # details = the form answers, for the master table
    since = (NOW - dt.timedelta(days=7)).strftime('%Y-%m-%d %H:%M:%S')
    E = pick(c.execute("SELECT listing_id, req_id, at, kind FROM events WHERE at>=? ORDER BY at DESC LIMIT 40", (since,)).fetchall(),
             ['listing_id', 'req_id', 'at', 'kind'])
    CM = {}
    for r in c.execute("SELECT owner_id,at,who,t FROM comm ORDER BY at DESC"):
        CM.setdefault(str(r['owner_id']), []).append({'at': r['at'], 'who': r['who'], 't': r['t']})
    print('VAULTJSON ' + json.dumps({'at': now(), 'owners': O, 'listings': L, 'reqs': R, 'events': E, 'comm': CM, 'news': news_board(c)}, separators=(',', ':'), ensure_ascii=False))


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'run'
    {'run': run, 'intake': intake, 'summary': summary, 'backup': backup, 'reset-intake': reset_intake, 'snapshot': snapshot, 'mail': mail_cmd, 'news': news_cmd, 'subs': lambda: print(json.dumps(list_counts(con()), sort_keys=True))}[cmd]()
