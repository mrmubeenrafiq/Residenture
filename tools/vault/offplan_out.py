# Off-plan films by email to everyone in the outreach data whose address passed the email check (the owner's order of 31 Dec 2026).
#   python3 offplan_out.py plan                  how many people are waiting, sends nothing
#   python3 offplan_out.py test me@example.com   one copy to that address, nothing is logged as sent
#   python3 offplan_out.py send                  today's share (200), once a day after the listings email. When an email has reached everybody, the next one starts the same day.
#   python3 offplan_out.py topup                 a second run later the same day: sends what is missing, then writes to the owner if the day is still short
# Text: tools/news/out/NN-open (node tools/news/build_issue.js N --open). It never says that they signed up, and it stops by a reply.
# Pause: write a reason in "paused" in _logs/offplan_state.json. Python 3.6, standard library only.
import csv, datetime as dt, html, json, os, re, sqlite3, sys, time

H = os.path.dirname(os.path.abspath(__file__))
PER_DAY, DAY_CAP, GAP_HOURS, FILM_DAYS = 200, 500, 24, 7      # DAY_CAP counts every outreach email of the day, listings and off-plan together
FIELDS = ['at', 'email', 'issue', 'status']


def rows(p):
    if not os.path.exists(p): return []
    with open(p, newline='', encoding='utf-8', errors='ignore') as f: return list(csv.DictReader(f))


def good(r): return str(r.get('status', '')).startswith('2')


def greeting(name, conflict=False):
    """'Hi Sara,' only for a clean first name, otherwise 'Hello,'."""
    n = re.sub(r'\s+', ' ', name or '').strip()
    if conflict or not 1 < len(n) <= 30 or not all(c.isalpha() or c in " '\u2019-" for c in n): return 'Hello,'
    return 'Hi %s,' % (n.title() if n.isupper() or n.islower() else n)


def people(pool, blocked, had, last, now, gap=GAP_HOURS, films=None):
    """Checked addresses only, longest silence first. Out: blocked, already had this issue, any email from us in the last day, or a films email in the last week."""
    week = (now - dt.timedelta(days=FILM_DAYS)).strftime('%Y-%m-%dT%H:%M:%S')
    cut = (now - dt.timedelta(hours=gap)).strftime('%Y-%m-%dT%H:%M:%S')
    seen, out = set(), []
    for r in pool:
        e = str(r.get('email') or '').strip().lower()
        if str(r.get('result')) != 'Safe to Send' or not re.match(r'[^@\s,]+@[^@\s,]+\.[a-z]{2,}$', e): continue
        if e in seen or e in blocked or e in had or last.get(e, '') > cut or gap and (films or {}).get(e, '') > week: continue
        seen.add(e)
        person = str(r.get('type')).lower() == 'person'
        out.append({'email': e, 'hi': greeting(r.get('first_name') if person else '', str(r.get('name_conflict') or '').lower() == 'yes'), 'last': last.get(e, '')})
    out.sort(key=lambda x: x['last'])
    return out


def share(sent_today, all_today, bounced, sent, complaints):
    """(how many today, reason to stop). Stops itself on complaints or on 5% bounces."""
    if complaints: return 0, '%d complaint(s)' % complaints
    if sent >= 50 and bounced / float(sent) >= 0.05: return 0, 'bounce rate %.1f%%' % (100.0 * bounced / sent)
    return max(0, min(PER_DAY - sent_today, DAY_CAP - all_today)), ''


def ready(meta, today):
    age = (today - dt.datetime.strptime(meta['checked'], '%Y-%m-%d').date()).days
    return 'prices are %d days old, check and build the issue again' % age if age > 2 else '' if meta.get('address') else 'no postal address'


class Desk:
    """The server side: logs, stop list, mailbox."""
    def __init__(self):
        sys.path.insert(0, H)
        import vault_mail
        self.vm, self.n = vault_mail, vault_mail._ns
        L = self.n['L']; self.L = L
        self.log, self.statef = os.path.join(L, 'offplan_log.csv'), os.path.join(L, 'offplan_state.json')
        self.vault = os.path.join(self.n['S'], '..', 'vault', 'vault.sqlite')
        self.news = os.path.expanduser('~/domains/dubaipropertynest.com/public_html/tools/news/out')
        self.st = {'issue': 1, 'paused': '', 'last_uid': 0}
        if os.path.exists(self.statef): self.st.update(json.load(open(self.statef)))

    def save(self):
        with open(self.statef, 'w') as f: json.dump(self.st, f, indent=1)

    def mine(self): return [r for r in rows(self.log) if good(r)]

    def reasons(self): return {r['email_or_mobile'].lower(): r['reason'] for r in rows(self.n['SUPP'])}

    def says_stop(self, sub, body):
        """The same stop words as the Morning Board, in every language it knows."""
        import news_replies as R
        t = R.fresh(body)
        return R.is_stop(t) or (not t and R.is_stop(re.sub(r'^\s*(?:re|fwd?)\s*:', '', sub, flags=re.I)))

    def read_replies(self):
        """Bounces, stops and complaints to this campaign go on the shared stop list before anything is sent."""
        ours = {r['email'] for r in self.mine()}
        d = self.n['api']('/folders/INBOX/messages?perPage=100&sort=-uid'); items = d.get('data', d)
        if isinstance(items, dict): items = items.get('items', items.get('messages', []))
        top = max([int(m['uid']) for m in items] or [0])
        if ours:
            for m in items:
                if int(m['uid']) <= self.st['last_uid']: continue
                f = m.get('from') or {}; fa = (f.get('address', '') if isinstance(f, dict) else str(f)).lower()
                sub = str(m.get('subject', '')); robot = re.search(r'mailer-daemon|postmaster', fa)
                if not robot and fa not in ours: continue
                t = self.n['api']('/folders/INBOX/messages/%s/text' % m['uid']); t = t.get('data', t); body = str(t.get('plain') or t.get('text') or json.dumps(t))
                k = self.n['classify'](fa, sub, body)
                if k == 'bounce':
                    for e in {x.lower() for x in re.findall(r'[\w.+-]+@[\w-]+\.[\w.-]+', body)} & ours: self.n['add_supp'](e, 'bounce (offplan)')
                elif k != 'complaint' and self.says_stop(sub, body): self.n['add_supp'](fa, 'stop reply (offplan)')
                elif k in ('negative', 'complaint'): self.n['add_supp'](fa, k + ' reply (offplan)')
        self.st['last_uid'] = max(self.st['last_uid'], top); self.save()

    def alert(self, what):
        """One email to the owner (vault/summary_to.txt), at most once a day for the same problem."""
        today, told = self.n['now']().strftime('%Y-%m-%d'), self.st.setdefault('told', {}); key = re.sub(r'\d+', '', what)[:60]
        print('ALERT', what)
        if told.get(key) == today: return
        p = os.path.join(self.n['S'], '..', 'vault', 'summary_to.txt'); to = open(p).read().strip() if os.path.exists(p) else ''
        if to:
            try: self.vm.send(to, 'Off-plan emails need a look: ' + what[:80], 'Hello,\n\nThe daily off-plan emails: ' + what + '.\n\nClaude checks this every morning too. Nothing else has stopped.\n\nDubai Property Nest')
            except Exception as e: print('alert not sent', type(e).__name__); return
        told[key] = today; self.save()

    def facts(self, no=None):
        why, now = self.reasons(), self.n['now'](); today = now.strftime('%Y-%m-%d')
        mine = self.mine(); last, day = {}, 0
        for r, at in [(r, r['sent_at']) for r in rows(self.n['SENTLOG'])] + [(r, r['at']) for r in rows(os.path.join(self.L, 'followup_log.csv'))] + [(r, r['at']) for r in mine]:
            if not good(r): continue
            e, at = r['email'].lower(), at.replace(' ', 'T'); last[e] = max(last.get(e, ''), at); day += at[:10] == today
        blocked = set(why)
        c = sqlite3.connect('file:%s?mode=ro' % self.vault, uri=True)
        blocked |= {r[0] for r in c.execute("SELECT lower(email) FROM owners WHERE unsub=1 AND email IS NOT NULL")}
        blocked |= {r[0] for r in c.execute("SELECT lower(email) FROM subs")}          # people who signed up get the normal issue, or asked to stop
        for e, at in c.execute("SELECT lower(to_addr), MAX(at) FROM outbox GROUP BY 1").fetchall():      # Vault emails, UTC
            if e and at: last[e] = max(last.get(e, ''), (dt.datetime.strptime(at[:19].replace('T', ' '), '%Y-%m-%d %H:%M:%S') + dt.timedelta(hours=4)).strftime('%Y-%m-%dT%H:%M:%S'))
        c.close()
        ours = {r['email'] for r in mine}; no = str(no or self.st['issue']); had = {r['email'] for r in mine if r['issue'] == no}; films = {}
        for r in mine: films[r['email']] = max(films.get(r['email'], ''), r['at'])
        pool = rows(os.path.join(self.n['S'], 'pool_safe_to_send.csv'))
        P = people(pool, blocked, had, last, now, films=films); self.left = len(people(pool, blocked, had, last, now, 0))      # left: everybody still to reach, also those who heard from us today
        n, stop = share(sum(r['at'][:10] == today for r in mine), day, sum('bounce' in why.get(e, '') for e in ours), len(ours), sum('complaint' in why.get(e, '') for e in ours))
        return P, n, self.st['paused'] or stop, day

    def text(self, no=None):
        d = os.path.join(self.news, '%02d-open' % (no or self.st['issue']))
        rd = lambda f: open(os.path.join(d, f), encoding='utf-8').read()
        return json.loads(rd('meta.json')), rd('en.html'), rd('en.txt')

    def emails(self):
        """How many two-project emails there are, until every project was shown."""
        with open(os.path.join(self.news, 'answers.json'), encoding='utf-8') as f: return len(json.load(f)['open'])

    def mail(self, to, hi, T):
        meta, h, t = T
        return self.vm.send_html(to, meta['subject']['en'], t.replace('{{HI}}', hi), h.replace('{{HI}}', html.escape(hi)))


def today_sent(d):
    t = d.n['now']().strftime('%Y-%m-%d'); return sum(r['at'][:10] == t for r in d.mine())


def one(d, no, send):
    """Sends today's share of email `no`. Returns (sent, still free today, people still to reach, reason to stop)."""
    try: T = d.text(no)
    except (OSError, ValueError): return 0, 0, None, 'email %d is not built yet' % no
    P, n, stop, day = d.facts(no); stop = stop or ready(T[0], d.n['now']().date())
    print('OFFPLAN issue', no, 'prices', T[0]['checked'], 'waiting', len(P), 'today', min(n, len(P)), 'outreach emails today', day, 'STOPPED: ' + stop if stop else '')
    if stop or not send: return 0, n, d.left, stop
    new, k, bad = not os.path.exists(d.log), 0, 0
    with open(d.log, 'a', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        if new: w.writerow(FIELDS)
        for i, p in enumerate(P[:n]):
            if i % 25 == 0: gone = set(d.reasons())            # a stop that arrives during the run counts
            if p['email'] in gone: continue
            for wait in (30, 60, 0):                                # 429 = too fast: nothing was sent, wait and try the same person again
                try: st = d.mail(p['email'], p['hi'], T)
                except Exception as e: st = 'ERR %s' % (getattr(e, 'code', '') or type(e).__name__)
                if st != 'ERR 429' or not wait: break
                time.sleep(wait)
            bad = 0 if str(st).startswith('2') else bad + 1
            w.writerow([d.n['now']().isoformat(timespec='seconds'), p['email'], no, st]); f.flush(); k += str(st).startswith('2')
            if bad >= 5: stop = '5 errors in a row, ' + str(st); print('STOPPED:', stop); break
            time.sleep(6)                                          # the mail server takes about 12 a minute
    print('SENT', k, 'LEFT', d.left - k)
    return k, n - k, d.left - k, stop


def main(a):
    d = Desk()
    if a[0] == 'test':
        print('TEST', d.mail(a[1], 'Hello,', d.text())); return
    go = a[0] in ('send', 'topup')
    if go:
        lock = open(d.log + '.lock', 'w')
        import fcntl
        try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: print('already running'); return
        d.read_replies()
    no, LAST = d.st['issue'], d.emails(); k, free, left, stop = one(d, no, go)
    if not go: return
    if left == 0 and not stop and no < LAST:                        # everybody had this one: from now on the next email
        d.st['issue'] = no + 1; d.save(); print('NEXT issue', no + 1)
    if free > 0 and not stop and no < LAST:                          # room left today: start the next email for the others
        k2, free, left2, stop = one(d, no + 1, True); k += k2
    elif left == 0 and no >= LAST: stop = 'all %d emails have reached everybody, new projects are needed' % LAST
    day = today_sent(d)
    if not stop and a[0] == 'topup' and day < PER_DAY: stop = 'only %d of %d went out today' % (day, PER_DAY)
    if stop: d.alert(stop)
    print('DAY', day)


if __name__ == '__main__': main(sys.argv[1:] or ['plan'])
