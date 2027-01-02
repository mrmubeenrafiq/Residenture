"""Interior design enquiries stay apart from property needs, and nobody is chased automatically. Throw-away database, nothing real is read or sent.
   python3 tools/vault/tests/test_interiors_leads.py   (needs php for the form test)"""
import datetime as dt, json, os, shutil, socket, subprocess, sys, tempfile, time, types, unittest, urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
TMP = tempfile.mkdtemp()
os.environ.update(VAULT_HOME=TMP, HOME=TMP, VAULT_SCHEMA=os.path.join(ROOT, 'vault', 'schema.sql'), VAULT_ANYHOUR='1')
os.makedirs(os.path.join(TMP, 'dpn_private', '_Shared', '_logs')); os.makedirs(os.path.join(TMP, 'dpn_private', 'vault'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'vault'))
argv, sys.argv = sys.argv, ['vault_daily.py']
import vault_daily as V
sys.argv = argv


def need(source, email, days):
    c = V.con(); at = (V.NOW - dt.timedelta(days=days)).strftime('%Y-%m-%d %H:%M:%S')
    c.execute("INSERT INTO reqs(name,email,source,created,updated,token) VALUES('Sara Test',?,?,?,?,?)", (email, source, at, at, email)); c.commit()


class Interiors(unittest.TestCase):
    def setUp(self):
        self.sent = []
        V.send = lambda to, subject, body: self.sent.append((to, subject, body)) or 'ok'
        c = V.con()
        for t in ('reqs', 'outbox', 'listings', 'owners'): c.execute('DELETE FROM ' + t)
        c.commit()

    def test_first_note_asks_about_the_home(self):
        need('website interiors', 'in@x.com', 0); need('website olead', 'off@x.com', 0); V.run()
        got = {to: (s, b) for to, s, b in self.sent}
        self.assertEqual(got['in@x.com'][0], 'Thank you for your interior design enquiry')
        for w in ('Dear Sara', 'budget', 'floor plan', 'only for this enquiry', 'a=stop'): self.assertIn(w, got['in@x.com'][1])
        self.assertEqual(got['off@x.com'][0], 'Thank you for reaching Dubai Property Nest')

    def test_no_automatic_chasing(self):
        for d in (7, 30, 45): need('website interiors', 'in%d@x.com' % d, d)
        need('website olead', 'off@x.com', 7); V.run()
        self.assertEqual([to for to, _, _ in self.sent], ['off@x.com'])

    def test_a_reply_about_their_home_is_not_a_listing(self):
        body = 'It is a villa, 5 bedroom, unit 1203, budget AED 300,000'
        need('website interiors', 'in@x.com', 0)
        fake = types.ModuleType('vault_mail'); fake.is_auto = lambda b: False
        fake.inbox_replies = lambda since_days=60, skip=(): [('1', 'in@x.com', 'Sara', body), ('2', 'owner@x.com', 'Omar', body)]
        films = types.ModuleType('news_replies'); films.ours_to_answer = lambda c, k: False
        old = {k: sys.modules.get(k) for k in ('vault_mail', 'news_replies')}
        sys.modules.update(vault_mail=fake, news_replies=films)
        try: V.intake()
        finally:
            for k, m in old.items():
                if m: sys.modules[k] = m
                else: sys.modules.pop(k, None)
        self.assertEqual([r['email'] for r in V.con().execute('SELECT email FROM owners')], ['owner@x.com'])

    @unittest.skipUnless(shutil.which('php'), 'php not installed')
    def test_form_keeps_both_enquiries(self):
        with socket.socket() as s: s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]
        p = subprocess.Popen(['php', '-S', '127.0.0.1:%d' % port, '-t', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        def post(kind, **a):
            q = urllib.request.Request('http://127.0.0.1:%d/api/vault.php' % port, json.dumps({'kind': kind, 'a': dict(a, Name='Sara Test')}).encode(), {'Content-Type': 'application/json'})
            return json.load(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(q))
        try:
            for _ in range(50):
                try: socket.create_connection(('127.0.0.1', port), 0.2).close(); break
                except OSError: time.sleep(0.1)
            m = {'WhatsApp or mobile': '+971500000001'}
            post('olead', **m, **{'Property type': 'Apartment'})
            post('interiors', **m, **{'I am looking for': 'Kitchen', 'Area or community': 'Al Furjan'})
            post('interiors', **m, **{'I am looking for': 'Full home interior', 'Area or community': 'Al Furjan'})
            post('olead', **m, **{'Property type': 'Villa'})
            post('interiors', **{'WhatsApp or mobile': '+971500000002', 'I am looking for': 'Commercial fit-out', 'Property type': 'Commercial space', 'Area or community': 'Business Bay'})
        finally: p.terminate(); p.wait()
        rows = [(r['source'], r['intent'], r['type'], r['community'], r['phone']) for r in V.con().execute('SELECT * FROM reqs ORDER BY id')]
        self.assertEqual(rows, [('website olead', '', 'Villa', '', '971500000001'), ('website interiors', 'Full home interior', '', 'Al Furjan', '971500000001'),
                                ('website interiors', 'Commercial fit-out', 'Commercial space', 'Business Bay', '971500000002')])


if __name__ == '__main__':
    unittest.main()
