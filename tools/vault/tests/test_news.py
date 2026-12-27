"""Sign-up for the off-plan films, from the form to the email, on a throw-away database. Nothing real is read and nothing is sent.
   python3 tools/vault/tests/test_news.py      (the page part needs php; without it that part is skipped)"""
import contextlib, io, json, os, re, shutil, socket, sqlite3, subprocess, sys, tempfile, time, types, unittest, urllib.parse, urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
TMP = tempfile.mkdtemp()
os.environ.update(VAULT_HOME=TMP, HOME=TMP, VAULT_SCHEMA=os.path.join(ROOT, 'vault', 'schema.sql'), NEWS_DIR=os.path.join(TMP, 'out'))
VD, SH = os.path.join(TMP, 'dpn_private', 'vault'), os.path.join(TMP, 'dpn_private', '_Shared')
os.makedirs(VD); os.makedirs(os.path.join(SH, '_tools'))
MAIL = []
fake = types.ModuleType('vault_mail')
fake.send = lambda to, s, b: MAIL.append((to, s, b, '')) or 200
fake.send_html = lambda to, s, b, h: MAIL.append((to, s, b, h)) or 200
sys.modules['vault_mail'] = fake
sys.path.insert(0, os.path.join(ROOT, 'tools', 'vault'))
argv, sys.argv = sys.argv, ['vault_daily.py']
import vault_daily as V
sys.argv = argv
DBF = os.path.join(VD, 'vault.sqlite')


def old_database():
    """The live database as it is today: without the three new columns."""
    s = open(os.environ['VAULT_SCHEMA']).read()
    new = ",\n  lang TEXT DEFAULT 'en', want TEXT DEFAULT '', last_issue INTEGER DEFAULT 0);"
    assert new in s
    c = sqlite3.connect(DBF); c.executescript(s.replace(new, ');'))
    c.execute("INSERT INTO subs(email,tower,topics,status,token,requested_at,confirmed_at) VALUES('old@example.com','Test Tower','tower','confirmed','oldtokenoldtokenoldtok','2026-12-01 08:00:00','2026-12-01 09:00:00')")
    c.commit(); c.close()


def one(email):
    c = V.con(); r = c.execute('SELECT * FROM subs WHERE email=?', (email,)).fetchone(); c.close(); return r


def subs():
    MAIL.clear(); c = V.con(); V.send_subs(c); c.commit(); c.close(); return list(MAIL)


def issue(n, checked=None, address='Test address'):
    d = os.path.join(TMP, 'out', '%02d' % n); os.makedirs(d, exist_ok=True)
    json.dump({'checked': checked or V.NOW.strftime('%Y-%m-%d'), 'address': address, 'subject': {'en': 'Films', 'ar': 'AR films'}, 'hi': {'en': ['Hi {name},', 'Hello,'], 'ar': ['مرحباً {name}،', 'مرحباً،']}}, open(os.path.join(d, 'meta.json'), 'w'))
    for l in ('en', 'ar'):
        for e in ('html', 'txt'): open(os.path.join(d, l + '.' + e), 'w').write('{{HI}} ' + l + ' {{UNSUB}}')


def news(n, really=True, most=50):
    MAIL.clear(); out = io.StringIO()
    with contextlib.redirect_stdout(out): V.news(n, really, most)
    return list(MAIL), out.getvalue()


def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


@unittest.skipUnless(shutil.which('php'), 'php is not installed here')
class Flow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        old_database()
        p = free_port(); cls.base = 'http://127.0.0.1:%d/subscribe/' % p
        cls.php = subprocess.Popen(['php', '-d', 'display_errors=1', '-S', '127.0.0.1:%d' % p, '-t', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        cls.web = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for _ in range(50):
            try: cls.web.open(cls.base); break
            except OSError: time.sleep(.1)

    @classmethod
    def tearDownClass(cls): cls.php.terminate(); cls.php.wait()

    def setUp(self):
        c = V.con(); c.execute('DELETE FROM hits'); c.commit(); c.close()
        MAIL.clear()

    def page(self, q='', data=None, ref=None):
        r = urllib.request.Request(self.base + q, urllib.parse.urlencode(data).encode() if data is not None else None, {'Referer': ref} if ref else {})
        t = self.web.open(r).read().decode(); self.assertNotRegex(t, r'(Warning|Notice|Fatal error|Deprecated)</b>'); return t

    def ask(self, email, ref=None, **more):
        return self.page('', dict({'a': 'subscribe', 'list': 'offplan', 'offplan': '1', 'p': 'greenz', 'email': email}, **more), ref)

    def join(self, email, **more):
        self.ask(email, **more); subs(); self.page('?c=' + one(email)['token'], {}); return one(email)

    def test_01_old_database_gets_the_new_columns_and_keeps_its_people(self):
        s = one('old@example.com'); self.assertEqual((s['status'], s['topics'], s['lang'], s['want'], s['last_issue']), ('confirmed', 'tower', 'en', '', 0))

    def test_02_nothing_starts_before_the_tap(self):
        self.assertIn('email', self.ask('a@example.com').lower()); s = one('a@example.com')
        self.assertEqual((s['status'], s['topics'], s['source']), ('pending', 'offplan', 'off-plan page: greenz')); self.assertTrue(s['consent_text'].strip())
        issue(1); self.assertNotIn('a@example.com', [m[0] for m in news(1, False)[0]])
        m = subs(); self.assertEqual([x[0] for x in m], ['a@example.com']); self.assertIn('/subscribe/?c=' + s['token'], m[0][2]); self.assertEqual(subs(), [])
        self.assertIn('<form', self.page('?c=' + s['token'])); self.assertEqual(one('a@example.com')['status'], 'pending')     # opening the link is not enough (link scanners)
        self.page('?c=' + s['token'], {}); self.assertEqual(one('a@example.com')['status'], 'confirmed')

    def test_03_language_follows_the_page_the_box_was_on(self):
        self.ask('ar@example.com', ref='https://dubaipropertynest.com/ar/greenz/'); self.assertEqual(one('ar@example.com')['lang'], 'ar')
        T = V.news_texts(); self.assertEqual([x[1] for x in subs() if x[0] == 'ar@example.com'], [T['ar']['m_sub']])
        self.assertIn('dir="rtl"', self.page('?c=' + one('ar@example.com')['token']))
        self.ask('x@example.com', ref='https://evil.example/ar/'); self.assertEqual(one('x@example.com')['lang'], 'en')
        for l in ('fr', 'ar', 'zh', 'ru'): self.assertIn(T[l]['h1'].replace("'", '&#039;'), self.page('?list=offplan&lang=' + l))

    def test_04_owner_keeps_the_tower_note_and_the_films_wait_for_a_tap(self):
        self.ask('old@example.com'); s = one('old@example.com'); self.assertEqual((s['status'], s['topics'], s['want']), ('confirmed', 'tower', 'offplan'))
        self.assertEqual([x[0] for x in subs() if x[0] == 'old@example.com'], ['old@example.com'])
        self.page('?c=' + s['token'], {}); s = one('old@example.com'); self.assertEqual((s['status'], s['topics'], s['want']), ('confirmed', 'tower,offplan', ''))
        self.page('?u=' + s['token'], {'a': 'stopf'}); self.assertEqual((one('old@example.com')['status'], one('old@example.com')['topics']), ('confirmed', 'tower'))

    def test_05_stop_pause_and_one_click(self):
        a, b, d = self.join('s1@example.com'), self.join('s2@example.com'), self.join('s3@example.com')
        self.page('?u=' + a['token'], {'a': 'stop'}); self.page('?u=' + b['token'], {'List-Unsubscribe': 'One-Click'}); self.page('?u=' + d['token'], {'a': 'pause'})
        self.assertEqual([one('s%d@example.com' % i)['status'] for i in (1, 2, 3)], ['unsub', 'unsub', 'paused'])
        issue(2); self.assertFalse({'s1@example.com', 's2@example.com', 's3@example.com'} & {m[0] for m in news(2)[0]})

    def test_06_robots_wrong_addresses_and_empty_choice_write_nothing(self):
        self.ask('bot@example.com', hp='x'); self.ask('not-an-address'); self.page('', {'a': 'subscribe', 'list': 'offplan', 'email': 'none@example.com'})
        self.assertEqual([one(e) for e in ('bot@example.com', 'not-an-address', 'none@example.com')], [None] * 3)

    def test_07_blocked_people_get_no_email_at_all(self):
        open(os.path.join(SH, 'suppression_list.csv'), 'w').write('blocked@example.com\n')
        c = V.con(); c.execute("INSERT INTO subs(email,topics,status,token,requested_at) VALUES('blocked@example.com','offplan','pending','bbbbbbbbbbbbbbbbbbbbbbbb',?)", (V.now(),)); c.commit(); c.close()
        self.assertNotIn('blocked@example.com', [m[0] for m in subs()]); self.assertEqual(one('blocked@example.com')['status'], 'blocked')

    def test_08_an_issue_goes_once_to_confirmed_people_only(self):
        en, ar = self.join('n1@example.com'), self.join('n2@example.com', lang='ar'); self.ask('n3@example.com')
        c = V.con(); c.execute("INSERT INTO owners(name,email,source,token) VALUES('Owner','owner@example.com','outreach','ooooooooooooooooooooooo')"); c.commit(); c.close()
        issue(5); m, out = news(5, False); self.assertEqual(m, []); self.assertIn('people waiting', out)                       # off by default
        m, _ = news(5); to = {x[0]: x for x in m}; self.assertIn('n1@example.com', to); self.assertIn('n2@example.com', to)
        self.assertFalse({'n3@example.com', 'owner@example.com', 'old@example.com', 'blocked@example.com'} & set(to))           # not confirmed, outreach owner, tower only, suppressed
        self.assertEqual(to['n2@example.com'][1], 'AR films'); self.assertIn('/subscribe/?u=' + en['token'], to['n1@example.com'][3]); self.assertNotIn('{{', to['n1@example.com'][2])
        self.assertEqual(news(5)[0], [])                                                                                      # never the same issue twice
        issue(6); self.assertEqual(len(news(6, True, 1)[0]), 1)                                                                # the cap holds

    def test_09_old_prices_or_no_address_stop_the_issue(self):
        self.join('z@example.com')
        issue(7, checked='2026-01-01'); m, out = news(7); self.assertEqual(m, []); self.assertIn('NOT READY', out)
        issue(8, address=''); m, out = news(8); self.assertEqual(m, []); self.assertIn('postal address', out)

    def test_10_counts_hold_numbers_only(self):
        c = V.con(); n = V.list_counts(c); c.close(); self.assertEqual(set(n), {'films', 'tower', 'waiting', 'left'}); self.assertTrue(all(isinstance(v, int) for v in n.values()))

    def test_11_first_name_is_optional_and_only_a_name(self):
        for i, (typed, kept) in enumerate([('  Sara ', 'Sara'), ("Jean-Luc O'Neil", "Jean-Luc O'Neil"), ('سارة', 'سارة'), ('李娜', '李娜'), ('Анна', 'Анна'), ('', ''), ('Win 500', ''), ('visit www.evil.example', ''), ('evil.com', ''), ('<b>x</b>', ''), ('{{UNSUB}}', ''), ('a' * 41, '')]):
            self.setUp(); self.ask('nm%d@example.com' % i, name=typed); self.assertEqual(one('nm%d@example.com' % i)['name'], kept, typed)

    def test_12_greeting_uses_the_name_and_reads_well_without_one(self):
        self.join('g1@example.com', name="Zoë O'Neil"); self.join('g2@example.com'); self.join('g3@example.com', name='سارة', lang='ar')
        issue(9); to = {x[0]: x for x in news(9)[0]}
        self.assertTrue(to['g1@example.com'][2].startswith("Hi Zoë O'Neil, en")); self.assertTrue(to['g1@example.com'][3].startswith('Hi Zoë O&#x27;Neil, en'))
        self.assertTrue(to['g2@example.com'][2].startswith('Hello, en')); self.assertTrue(to['g3@example.com'][2].startswith('مرحباً سارة، ar')); self.assertNotIn('{', to['g1@example.com'][3])
        self.assertEqual(V.hello(['Hi {name},', 'Hello,'], '{{UNSUB}} http://x'), 'Hello,')

    def test_13_nobody_can_rename_a_confirmed_person(self):
        self.join('keep@example.com', name='Sara'); self.ask('keep@example.com', name='Rude Word'); self.assertEqual(one('keep@example.com')['name'], 'Sara')
        subs(); self.assertNotIn('Sara', ''.join(m[2] for m in MAIL))


class Texts(unittest.TestCase):
    def test_same_texts_in_every_language_and_no_long_dash(self):
        for f in ('vault/news_texts.json', 'tools/news/strings.json'):
            T = json.load(open(os.path.join(ROOT, f), encoding='utf-8')); self.assertEqual(set(T), {'en', 'fr', 'ar', 'zh', 'ru'})
            for l in T: self.assertEqual(set(T[l]), set(T['en']), f + ' ' + l); self.assertNotIn(chr(0x2014), json.dumps(T[l], ensure_ascii=False))


if __name__ == '__main__':
    try: unittest.main(verbosity=2, warnings='ignore')
    finally: shutil.rmtree(TMP, ignore_errors=True)
