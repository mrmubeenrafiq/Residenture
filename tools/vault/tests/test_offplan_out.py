# python3 tools/vault/tests/test_offplan_out.py   (no server, no email)
import datetime as dt, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import offplan_out as O

NOW = dt.datetime(2026, 12, 31, 14, 0)
row = lambda e, **k: dict({'email': e, 'first_name': 'SARA', 'type': 'person', 'name_conflict': '', 'result': 'Safe to Send'}, **k)


class T(unittest.TestCase):
    def test_who(self):
        pool = [row('new@x.com'), row('Old@x.com'), row('stop@x.com'), row('had@x.com'), row('today@x.com'), row('risky@x.com', result='Risky'), row('new@x.com'), row('broken')]
        got = O.people(pool, {'stop@x.com'}, {'had@x.com'}, {'old@x.com': '2026-12-20T10:00:00', 'today@x.com': '2026-12-31T11:05:00'}, NOW)
        self.assertEqual([p['email'] for p in got], ['new@x.com', 'old@x.com'])
        self.assertEqual(len(O.people([row('t@x.com')], set(), set(), {'t@x.com': '2026-12-30T13:59:00'}, NOW)), 1)
    def test_greeting(self):
        for n, w in (('SARA', 'Hi Sara,'), ('Li', 'Hi Li,'), ('', 'Hello,'), ('M', 'Hello,'), ('Unit 5', 'Hello,'), (None, 'Hello,')): self.assertEqual(O.greeting(n), w)
        self.assertEqual(O.greeting('Sara', True), 'Hello,')
        self.assertEqual(O.people([row('c@x.com', type='company')], set(), set(), {}, NOW)[0]['hi'], 'Hello,')
    def test_share(self):
        self.assertEqual(O.share(0, 0, 0, 0, 0), (200, '')); self.assertEqual(O.share(150, 150, 0, 150, 0), (50, '')); self.assertEqual(O.share(0, 400, 0, 0, 0), (100, ''))
        self.assertEqual(O.share(200, 200, 0, 200, 0)[0], 0); self.assertEqual(O.share(0, 600, 0, 0, 0)[0], 0)
        self.assertTrue(O.share(0, 0, 10, 200, 0)[1]); self.assertTrue(O.share(0, 0, 0, 10, 1)[1]); self.assertFalse(O.share(0, 0, 3, 200, 0)[1])
    def test_ready(self):
        m = {'checked': '2026-12-31', 'address': 'x'}
        self.assertEqual(O.ready(m, dt.date(2027, 1, 2)), ''); self.assertTrue(O.ready(m, dt.date(2027, 1, 3))); self.assertTrue(O.ready({'checked': '2026-12-31'}, dt.date(2026, 12, 31)))
    def test_too_fast_waits_and_tries_the_same_person_again(self):
        import csv, tempfile
        log = os.path.join(tempfile.mkdtemp(), 'log.csv'); tried, waits = [], []
        class E(Exception): code = 429
        class D:
            st = {'issue': 1}; n = {'now': lambda: NOW}
            def __init__(s): s.log = log
            def text(s): return ({'checked': '2026-12-31', 'address': 'x'}, '', '')
            def read_replies(s): pass
            def reasons(s): return {}
            def facts(s): return [{'email': 'a@x.com', 'hi': 'Hello,'}, {'email': 'b@x.com', 'hi': 'Hello,'}], 2, '', 0
            def mail(s, to, hi, t):
                tried.append(to)
                if tried == ['a@x.com']: raise E()
                return 204
        real, O.Desk, nap, O.time.sleep = O.Desk, D, O.time.sleep, waits.append
        try: O.main(['send'])
        finally: O.Desk, O.time.sleep = real, nap
        self.assertEqual(tried, ['a@x.com', 'a@x.com', 'b@x.com']); self.assertIn(30, waits)
        with open(log) as f: self.assertEqual([r['status'] for r in csv.DictReader(f)], ['204', '204'])


if __name__ == '__main__': unittest.main()
