# python3 tools/vault/tests/test_offplan_out.py   (no server, no email)
import datetime as dt, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import offplan_out as O

NOW = dt.datetime(2026, 12, 31, 14, 0)
row = lambda e, **k: dict({'email': e, 'first_name': 'SARA', 'type': 'person', 'name_conflict': '', 'result': 'Safe to Send'}, **k)


class T(unittest.TestCase):
    desk = None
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
    def test_a_films_email_at_most_once_a_week(self):
        f = {'t@x.com': '2026-12-26T12:40:00'}; self.assertEqual(O.people([row('t@x.com')], set(), set(), f, NOW, films=f), [])
        self.assertEqual(len(O.people([row('t@x.com')], set(), set(), f, NOW, 0, films=f)), 1); f = {'t@x.com': '2026-12-24T12:40:00'}; self.assertEqual(len(O.people([row('t@x.com')], set(), set(), f, NOW, films=f)), 1)

    def play(self, cmd, waiting, built=(1, 2), fail=(), per=3, stop='', emails=13, issue=1):
        """A small day: waiting = {issue: [addresses]}; returns the fake desk after the run."""
        import csv, tempfile
        class E(Exception): code = 429
        class D:
            st = {'issue': issue}; n = {'now': lambda: NOW}; left = 0
            def __init__(s): s.log = os.path.join(tempfile.mkdtemp(), 'log.csv'); s.tried, s.alerts = [], []; T.desk = s
            def emails(s): return emails
            def text(s, no=None):
                if no not in built: raise OSError()
                return ({'checked': '2026-12-31', 'address': 'x'}, '', '')
            def read_replies(s): pass
            def reasons(s): return {}
            def save(s): pass
            def alert(s, w): s.alerts.append(w)
            def mine(s): return [r for r in O.rows(s.log) if O.good(r)]
            def facts(s, no):
                got = {(r['email'], r['issue']) for r in s.mine()}; P = [e for e in waiting.get(no, []) if (e, str(no)) not in got]; s.left = len(P)
                return [{'email': e, 'hi': 'Hello,'} for e in P], per - len(s.mine()), stop, 0
            def mail(s, to, hi, t):
                s.tried.append(to)
                if len(s.tried) in fail: raise E()
                return 204
        self.waits = []; real, O.Desk, nap, O.time.sleep, per0, O.PER_DAY = O.Desk, D, O.time.sleep, self.waits.append, O.PER_DAY, per
        try: O.main([cmd])
        finally: O.Desk, O.time.sleep, O.PER_DAY = real, nap, per0
        return T.desk
    def test_too_fast_waits_and_tries_the_same_person_again(self):
        d = self.play('send', {1: ['a@x.com', 'b@x.com', 'c@x.com']}, fail=(1,), per=2)
        self.assertEqual(d.tried, ['a@x.com', 'a@x.com', 'b@x.com']); self.assertIn(30, self.waits); self.assertEqual([r['status'] for r in O.rows(d.log)], ['204', '204']); self.assertEqual(d.st['issue'], 1); self.assertEqual(d.alerts, [])
    def test_next_email_starts_the_same_day(self):
        d = self.play('send', {1: ['a@x.com'], 2: ['b@x.com', 'c@x.com', 'd@x.com']}); self.assertEqual([(r['email'], r['issue']) for r in O.rows(d.log)], [('a@x.com', '1'), ('b@x.com', '2'), ('c@x.com', '2')])
        self.assertEqual(d.st['issue'], 2); self.assertEqual(d.alerts, [])
    def test_the_owner_hears_when_it_cannot_go_on(self):
        self.assertIn('not built', self.play('send', {1: ['a@x.com']}, built=(1,)).alerts[0])
        self.assertEqual(self.play('send', {1: ['a@x.com']}, stop='2 complaint(s)').alerts, ['2 complaint(s)'])
        self.assertIn('only 1 of 3', self.play('topup', {1: ['a@x.com'], 2: []}).alerts[0]); self.assertEqual(self.play('topup', {1: list('abc')}).alerts, [])
        d = self.play('send', {13: ['a@x.com']}, built=(13,), issue=13); self.assertIn('all 13', d.alerts[0]); self.assertEqual(d.st['issue'], 13)
        self.assertEqual(self.play('plan', {1: ['a@x.com']}).tried, [])


if __name__ == '__main__': unittest.main()
