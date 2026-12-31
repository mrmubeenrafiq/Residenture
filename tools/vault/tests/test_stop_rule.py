"""Who counts as asking us to stop, and what the Vault then does. Throw-away database, nothing real is read or sent.
   python3 tools/vault/tests/test_stop_rule.py"""
import os, sys, tempfile, types, unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
TMP = tempfile.mkdtemp()
os.environ.update(VAULT_HOME=TMP, VAULT_SCHEMA=os.path.join(ROOT, 'vault', 'schema.sql'))
SH = os.path.join(TMP, 'dpn_private', '_Shared')
os.makedirs(SH); os.makedirs(os.path.join(TMP, 'dpn_private', 'vault'))
SUP = os.path.join(SH, 'suppression_list.csv')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'vault'))
import stop_rule as S
argv, sys.argv = sys.argv, ['vault_daily.py']
import vault_daily as V
sys.argv = argv

OURS = "\n\nOn Mon, 15 Dec 2026 at 09:41, Ali Mubeen <agent@dubaipropertynest.com>\nwrote:\n\n> Dear Sam,\n> Reply STOP and we won't email again."
STOP = ['STOP', 'stop', 'Stop.', '"STOP"', 'Stop please', 'Please stop', 'Hi Ali, stop', 'Dear Ali,\nplease stop', 'Reply STOP', 'STOP\n\nSent from my iPhone',
        'stop sending me this', 'I asked you to stop emailing', 'Kindly stop these emails', 'Unsubscribe', 'please unsubscribe me', 'opt out', 'Remove me from your list',
        'Take me off your list', 'take my name off this list', 'delete my email', "Don't send me emails", 'Don\u2019t send again', 'dont write to me', 'Do not email me', 'never contact me again',
        'please do not ever message me', "I don't want to receive these", 'I do not want any more emails', 'no more emails please', 'I will block you', "I'll block this address", 'leave me alone',
        'توقف', 'أوقفوا الرسائل', 'من فضلك توقف', 'لا ترسل لي رسائل', 'لا تراسلني', 'إلغاء الاشتراك', 'لا أريد استلام رسائل', 'الرجاء عدم الإرسال',
        'یہ ای میل بند کریں', 'emails band karo', 'mat bhejo', 'Arrêtez', 'désabonnez-moi', "ne m'envoyez plus de mails", 'Отпишите меня', 'не пишите мне', '退订', '请不要再发邮件']
GO = ['Yes', 'Yes please send the note', 'W.app only, no calls', 'Can you send me list of my 4 properties', 'I will stop by your office tomorrow', 'Stop by any time', "I don't send documents by email, call me",
      'The unit is in Block C, close to block B', "Don't message me on WhatsApp, email is better", "I don't want any offers below 2 million", 'No further updates from my side, price is 1.4M', 'It is near the metro stop',
      'I want to take my unit off the market in March', 'How much is the rent?', 'نعم أرسل التفاصيل', 'يوجد موقف سيارة واحد', 'السعر ١٫٢ مليون', 'Oui, envoyez les détails', 'Да, пришлите', '好的，请发给我', '']


class Rule(unittest.TestCase):
    def test_stop(self):
        for t in STOP:
            for body in (t, t + OURS, t.replace('\n', '\r\n') + '\r\n\r\nFrom: Ali Mubeen\r\nSent: Monday\r\n' + OURS):
                self.assertTrue(S.is_stop('Re: a short market note', body), t)

    def test_not_stop(self):
        for t in GO:
            for body in (t, t + OURS, t + "\n\nWarm regards,\nAli Mubeen\n\nReply STOP and we won't email again."):
                self.assertFalse(S.is_stop('Re: a short market note', body), t)

    def test_subject(self):
        self.assertTrue(S.is_stop('STOP', '')); self.assertTrue(S.is_stop('Unsubscribe', ''))
        self.assertFalse(S.is_stop('Re: Stop paying too much', 'Yes'))


class Vault(unittest.TestCase):
    def setUp(self):
        open(SUP, 'w').write('email_or_mobile,date_added,reason\nold@example.com,2026-12-01,negative reply')      # no line break at the end
        c = V.con(); c.execute('DELETE FROM owners'); c.execute('DELETE FROM mail')
        for e in ('a@example.com', 'b@example.com'): c.execute("INSERT INTO owners(name,email,token) VALUES('X',?,?)", (e, e))
        c.commit(); c.close()
        m = types.ModuleType('vault_mail'); m.AUTO = r'automatic reply'
        m.is_auto = lambda b: False
        m.inbox_all = lambda *a: [('1', 'a@example.com', 'X', 'Re: note', '2026-12-31T08:00:00', 'STOP' + OURS), ('2', 'b@example.com', 'X', 'Re: note', '2026-12-31T08:00:00', 'Yes please' + OURS)]
        m.inbox_replies = lambda **k: [('7', 'new@example.com', 'X', 'Stop'), ('8', 'letter@example.com', 'X', 'Hot deals. ' * 60 + 'unsubscribe here')]
        sys.modules['vault_mail'] = m

    def state(self):
        c = V.con(); u = {r['email']: r['unsub'] for r in c.execute('SELECT email,unsub FROM owners')}; c.close(); return u, V.suppressed()

    def test_mail_cycle(self):
        c = V.con(); V.sync_mail(c); V.sync_mail(c); c.close()
        self.assertEqual(self.state(), ({'a@example.com': 1, 'b@example.com': 0}, {'old@example.com', 'a@example.com'}))
        self.assertEqual(open(SUP).read().count('a@example.com'), 1)

    def test_intake(self):
        V.intake()
        self.assertEqual(self.state()[1], {'old@example.com', 'new@example.com'})       # a person who says stop, not a newsletter


if __name__ == '__main__': unittest.main()
