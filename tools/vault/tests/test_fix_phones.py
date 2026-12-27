import os, sqlite3, sys, tempfile, unittest
H = tempfile.mkdtemp()
os.environ['VAULT_HOME'] = H
os.environ['VAULT_SCHEMA'] = H + '/none.sql'
os.makedirs(H + '/dpn_private/vault'); os.makedirs(H + '/dpn_private/_Shared')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import vault_daily as V

# made-up numbers only
OWNERS = [(1, 'a@x.com', '9715011111110', 'outreach-reply'),    # .0 in the list
          (2, 'b@x.com', '43699111111110', 'outreach-reply'),   # .0 in the list, not a UAE number
          (3, 'c@x.com', '971501111110', 'outreach-reply'),     # right length, really ends in 0
          (4, 'd@x.com', '9715022222220', 'outreach-reply'),    # not in the list any more
          (5, 'e@x.com', '9715033333330', 'website'),           # typed by the person: leave it
          (6, 'f@x.com', '971565879150', 'outreach-reply'),     # our own number, list has the mobile
          (7, 'g@x.com', '', 'outreach-reply')]
LIST = 'email,mobile\na@x.com,971501111111.0\nb@x.com,4369911111111.0\nc@x.com,971501111110\nf@x.com,971504444444.0\n'
WANT = {1: '971501111111', 2: '4369911111111', 3: '971501111110', 4: '971502222222', 5: '9715033333330', 6: '971504444444', 7: ''}


class T(unittest.TestCase):
    def test_fix(self):
        db = H + '/dpn_private/vault/vault.sqlite'
        c = sqlite3.connect(db)
        c.execute('CREATE TABLE owners(id INTEGER PRIMARY KEY, email TEXT, phone TEXT, source TEXT, updated TEXT)')
        c.executemany('INSERT INTO owners(id,email,phone,source) VALUES(?,?,?,?)', OWNERS); c.commit(); c.close()
        open(H + '/dpn_private/_Shared/pool_safe_to_send.csv', 'w').write(LIST)
        for _ in range(2):      # a second run must change nothing more
            V.fix_phones()
            self.assertEqual(dict(sqlite3.connect(db).execute('SELECT id,phone FROM owners')), WANT)

    def test_clean_mobile(self):
        self.assertEqual(V.clean_mobile('+971 50 111 1110'), '971501111110')
        self.assertEqual(V.clean_mobile('971501111111.0'), '971501111111')
        self.assertEqual(V.clean_mobile(None), '')


if __name__ == '__main__': unittest.main()
