import os, sqlite3, sys, tempfile, unittest
H = tempfile.mkdtemp()
os.environ['VAULT_HOME'] = H
os.makedirs(H + '/dpn_private/vault'); os.makedirs(H + '/dpn_private/_Shared/_logs')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import mail_labels as M

c = sqlite3.connect(H + '/dpn_private/vault/vault.sqlite')
c.executescript("""CREATE TABLE owners(id INTEGER PRIMARY KEY, email TEXT); CREATE TABLE listings(id INTEGER PRIMARY KEY, owner_id INT, community TEXT, tower TEXT, beds TEXT, status TEXT);
CREATE TABLE mail(id INTEGER PRIMARY KEY, owner_id INT, at TEXT, subject TEXT, body TEXT);
INSERT INTO owners VALUES(1,'a@x.com'); INSERT INTO listings VALUES(1,1,'Business Bay','Aykon City Tower B','2','available');
INSERT INTO mail VALUES(1,1,'2026-12-07 09:00:00','Re: hello','please call me');""")
c.commit(); c.close()
open(H + '/dpn_private/_Shared/_logs/emailed_log.csv', 'w').write('sent_at,email,first_name,units,status,campaign\n2026-12-03 08:41:00,a@x.com,A,1,200,BB_owner_v3_WA\n')

PATCHES = []
def fake(method, path, body=None):
    if method == 'PATCH': PATCHES.append((path, body)); return 200, {}
    if 'INBOX.Sent' in path:
        return 200, {'data': [{'uid': 5, 'to': [{'address': 'a@x.com'}], 'date': '2026-12-03T04:41:00Z', 'subject': 'Hi', 'flags': []}]} if 'page=1' in path else {'data': []}
    return 200, {'data': [{'uid': 9, 'from': {'address': 'A@x.com'}, 'date': '2026-12-07T09:00:00Z', 'subject': 'Re: Hi', 'flags': ['bb_old', '$forwarded']}]} if 'page=1' in path else {'data': []}


class T(unittest.TestCase):
    def test_run(self):
        M.call = fake
        M.label()
        by = {p.split('/')[2] + p.split('/')[-1]: b for p, b in PATCHES}
        inbox = by['INBOX9']
        self.assertEqual(sorted(inbox['addFlags']), ['bb', 'bb-2026-12', 'bb_2br', 'bb_aykon-city-tower-b', 'needs-reply'])
        self.assertEqual(inbox['removeFlags'], ['bb_old'])           # foreign keyword $forwarded untouched
        self.assertNotIn('needs-reply', by['INBOX.Sent5']['addFlags'])
        row = sqlite3.connect(H + '/dpn_private/vault/vault.sqlite').execute('SELECT summary FROM mlabel').fetchone()[0]
        self.assertIn('asks for a call', row); self.assertIn('needs a reply', row)


if __name__ == '__main__': unittest.main()


class Slow(unittest.TestCase):
    def test_failures_stop_the_run_but_summaries_still_written(self):
        def bad(method, path, body=None):
            if method == 'PATCH': return 0, 'timed out'
            return fake(method, path, body)
        M.call = bad
        M.label()   # must not raise
        n = sqlite3.connect(H + '/dpn_private/vault/vault.sqlite').execute('SELECT count(*) FROM mlabel').fetchone()[0]
        self.assertEqual(n, 1)
