"""Replies to the off-plan films email, on a throw-away database with invented readers. Nothing real is read and nothing is sent.
   python3 tools/vault/tests/test_news_replies.py"""
import json, os, sqlite3, sys, types, unittest
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'vault'))
import news_replies as R
A = R.load(os.path.join(ROOT, 'tools', 'news', 'out'))
NOW = '2027-01-10 08:00:00'
OLD = "\n\nOn Sat, 9 Jan 2027 at 10:00, Dubai Property Nest <agent@dubaipropertynest.com> wrote:\n> Hi Sara, your film of the week is Palm Central Private Residences.\n> Unsubscribe or pause: https://dubaipropertynest.com/subscribe/?u=%s\n> WhatsApp +971 56 587 9150\n"

STOP = ['STOP', 'Stop', 'stop.', ' STOP\r\nSent from my iPhone', 'Please stop', 'pls stop', 'Stop please!', 'stop emailing me', 'Stop sending me these', 'please stop these emails', 'Unsubscribe', 'unsubscribe me', 'Unsuscribe', 'unsub',
        'Remove me', 'remove my email from your list', 'Take me off this list', 'please delete my data', 'opt out', 'Cancel my subscription', 'Do not email me again', "Don\u2019t send me again and will block you", "don't send me emails", 'dont send any more',
        'No more emails please', "I don't want to receive this newsletter", 'I do not want these emails', 'I no longer wish to receive your emails', 'Leave me alone', 'This is spam', 'stop spamming me', 'spam', 'Not interested', 'Not interested, thanks.', 'No thanks',
        'I am not interested', 'Désabonner', 'Je veux me désinscrire', "Ne m'envoyez plus de mails", 'Arrêtez svp', 'إلغاء الاشتراك', 'الرجاء عدم الإرسال', 'لا ترسل لي', 'توقف', '退订', '请不要再发了', '取消订阅', 'Отпишите меня', 'Не присылайте мне письма', 'стоп',
        'band karo yeh emails', 'mat bhejo', 'I said stop!!', "Hi, I asked before. Don't contact me.", 'Kindly stop.', 'never email me again', 'Do not write to me anymore', "don't send"]
KEEP = ['How far is the nearest metro stop?', 'Is there a bus stop near it?', 'Please send me the price', "Don't stop, I like these films", 'Can I stop by the office on Monday?', 'Your email was in my spam folder, please send the payment plan', "Not interested in Oceanz, what about Palm Central?",
        "Don't send me 3 beds, only 1 bed", "I don't want a studio, I want a 2 bed", 'Do not call me, WhatsApp only: +44 7700 900123', 'Yes', 'Interested', 'What is the price?', 'Is the area non stop busy?', 'I want to invest 2 million. Which one is best?', 'Do not send it by post, email the brochure',
        'Can we do a one-stop visit to three projects?', "I don't want to miss this one, call me", 'Please take my number 0501234567', "Don't contact me by phone, email is better"]
ASK = [('What is the starting price?', ['price']), ('How much is the down payment and the installments?', ['price', 'plan']), ('Is there a post handover plan?', ['plan']), ('When is handover?', ['handover']), ('Where is it exactly, how far from the airport?', ['place']),
       ('Can I visit the site this week?', ['view']), ('Call me tomorrow', ['view']), ('Do you have a 2 bed?', ['homes']), ('Send me the brochure and floor plans', ['homes']), ('Interested', []), ('How do I pay?', ['plan']), ('Quel est le prix ?', ['price']), ('كم السعر؟', ['price']), ('付款方式是什么', ['plan']), ('Какая цена и рассрочка?', ['price', 'plan']),
       ('sea view apartment please', []), ('Nice film, thank you', [])]


def db():
    c = sqlite3.connect(':memory:'); c.row_factory = sqlite3.Row
    with open(os.path.join(ROOT, 'vault', 'schema.sql'), encoding='utf-8') as f: c.executescript(f.read())
    return c


def sub(c, email, name='Sara', status='confirmed', tops='offplan', code=None, issue=1):
    c.execute("INSERT INTO subs(email,name,topics,status,token,requested_at,confirmed_at,last_issue) VALUES(?,?,?,?,?,?,?,?)", (email, name, tops, status, code or ('code-' + email.split('@')[0]).ljust(24, 'x'), '2027-01-01 08:00:00', '2027-01-01 09:00:00' if status != 'pending' else None, issue))


def box(*mails):
    m = types.SimpleNamespace()
    m.is_auto = lambda b: 'out of office' in b.lower()
    def inbox_all(pages, skip, only, also):
        for i, (fa, nm, subj, body) in enumerate(mails):
            if str(i) in skip or not (fa in only or also(subj)): continue
            yield str(i), fa, nm, subj, '2027-01-09T1%d:00:00Z' % i, body
    m.inbox_all = inbox_all
    return m


class Words(unittest.TestCase):
    def test_stop(self): self.assertEqual([t for t in STOP if not R.is_stop(R.fresh(t))], [])
    def test_not_stop(self): self.assertEqual([t for t in KEEP if R.is_stop(R.fresh(t))], [])
    def test_our_quoted_unsubscribe_line_is_never_theirs(self):
        q = OLD % 'abc'
        for t in ('What is the price?', 'Yes'): self.assertEqual(R.fresh(t + q), t)
        for head in ('\n-----Original Message-----\nFrom: Dubai Property Nest\n', '\nFrom: Dubai Property Nest <agent@dubaipropertynest.com>\nSent: Saturday\n', '\nLe sam. 9 janv. 2027 à 10:00, Dubai Property Nest <agent@dubaipropertynest.com> a écrit :\n', '\nOn Sat, 9 Jan 2027 at 10:00, Dubai Property Nest\n<agent@dubaipropertynest.com> wrote:\n', '\n________________________________\n', '\n2027年1月9日 10:00，Dubai Property Nest <agent@dubaipropertynest.com> 写道：\n'):
            r = R.fresh('Price please' + head + 'Unsubscribe or pause: https://dubaipropertynest.com/subscribe/?u=x'); self.assertEqual(r, 'Price please', head)
        self.assertEqual(R.fresh(q.strip() + '\n\nWhere is it?'), 'Where is it?')            # answered under our email
        self.assertFalse(R.is_stop(R.fresh('Thanks' + q)))
    def test_asks(self):
        for t, k in ASK: self.assertEqual(R.asks(t)[0], k, t)
        self.assertEqual(R.asks('Can I get a golden visa with it, and is there a discount?')[1], ['Visa', 'Discount'])
    def test_projects(self):
        f = lambda t: R.find_projects(t, A)
        self.assertEqual(f('price of Palm Central and Six Senses?'), ['palm-central-private-residences', 'six-senses-residences'])
        self.assertEqual(f('Azizi Venice or Azizi Milan'), ['azizi-venice', 'azizi-milan']); self.assertEqual(f('greenz not greencrest'), ['greenz-by-danube', 'greencrest']); self.assertEqual(f('hello'), [])
        for s, x in A['p'].items(): self.assertIn(s, f('Tell me about ' + x['n']), s)
    def test_phone(self):
        for t, w in (('+971 50 123 4567', ('971501234567', '')), ('my number is 0501234567', ('971501234567', '')), ('00971501234567', ('971501234567', '')), ('+9710501234567', ('971501234567', '')), ('+44 7700 900123', ('447700900123', '')), ('call +1 (202) 555-0143', ('12025550143', '')),
                     ('+971 56 587 9150', ('', '')), ('98765 43210', ('', '98765 43210')), ('budget 2,500,000', ('', '')), ('unit 1204, 2027', ('', '')), ('٠٥٠١٢٣٤٥٦٧', ('971501234567', ''))): self.assertEqual(R.phone(t), w, t)
    def test_money(self):
        for t, w in (('my budget is 1.5M', 1500000), ('budget AED 2,000,000', 2000000), ('up to 900k', 900000), ('I have 2 million', 2000000), ('under 3 bed', 0), ('price?', 0)): self.assertEqual(R.money(t), w, t)


class Drafts(unittest.TestCase):
    def test_every_project_every_question(self):
        for s, x in A['p'].items():
            self.assertEqual(sum(int(__import__('re').search(r': (\d+)%', q).group(1)) for q in x['steps']), 100, s)
            for k in ([], ['price'], ['plan'], ['handover'], ['place'], ['view'], ['homes'], ['price', 'plan', 'handover', 'place']):
                for tel in (True, False):
                    d = R.draft('Sara', [s], k, [], A, None, tel)
                    self.assertIn(x['n'], d); self.assertIn(x['url'], d); self.assertTrue(d.startswith('Hi Sara,')); self.assertTrue(d.endswith('Dubai Property Nest'))
                    self.assertNotRegex(d, r'(?i)reelly|bayut|property finder|sources?:|checked|None|undefined|\u2014|\u2013|happy to|guarantee')
                    if 'price' in k or not k: self.assertIn(R.aed(x['from']), d)
                    self.assertEqual('send me your WhatsApp number' in d, not tel); self.assertIn(R.MINE, d)
                    self.assertEqual('video call' in d, k == ['view'])
    def test_size_not_there(self): self.assertIn('no 3 bed home in this project', R.draft('', ['oceanz'], ['homes'], [], A, 3)); self.assertNotIn('There is no', R.draft('', ['oceanz'], ['homes'], [], A, 1))
    def test_general_interest_gives_everything(self):
        d = R.draft('Mei', ['palm-central-private-residences'], [], [], A)
        for w in ('Price: ', 'Homes: ', 'Payment plan', 'Handover: ', 'Location: ', 'Film and details: '): self.assertIn(w, d)
    def test_metro(self):
        self.assertIn('about 16 minutes from Life Pharmacy metro station', R.draft('', ['palm-central-private-residences'], ['handover', 'place'], [], A, metro=True))
        self.assertIn('I will check the exact distance', R.draft('', ['six-senses-residences'], ['place'], [], A, metro=True))
        for s, x in A['p'].items(): self.assertEqual(x['metro'], 'metro station' in x['loc'] and 'minutes' in x['loc'], s)      # a distance we have, or an honest "I will check"
    def test_developer_date_wins(self): self.assertIn('expected in 2029', R.draft('', ['six-senses-residences'], ['handover'], [], A))
    def test_number_without_whatsapp(self):
        d = R.draft('Daniel', ['six-senses-residences'], ['view'], [], A, None, False, False, '+447700900123')
        self.assertIn('could not reach you on WhatsApp on +447700900123', d); self.assertIn('number that works on WhatsApp', d); self.assertIn(R.MINE, d)
    def test_hard_question(self): self.assertIn('come back to you', R.draft('', ['oceanz'], [], ['Mortgage'], A))


class Flow(unittest.TestCase):
    def test_replies_to_board(self):
        c = db()
        for e, n in (('sara@example.com', 'Sara'), ('omar@example.com', 'Omar'), ('li@example.com', ''), ('stop@example.com', 'Nora'), ('two@example.com', 'Adam'), ('away@example.com', 'Eve')): sub(c, e, n)
        sub(c, 'tower@example.com', 'Tom', tops='tower'); sub(c, 'wait@example.com', 'Wai', status='pending')
        c.execute("INSERT INTO reqs(name,email,phone,created,status) VALUES('Li','li@example.com','+44 7700 900123','2026-12-01','open')")
        mails = [('sara@example.com', 'Sara K', 'Re: Homes by the water: films and full payment plans', 'What is the price of Six Senses? My WhatsApp is +971 50 123 4567' + OLD % 'x'), ('omar@example.com', '', 'Re: films', 'When is handover?' + OLD % 'x'), ('li@example.com', 'Li Wei', 'Re: films', 'Interested'),
                 ('stop@example.com', '', 'Re: films', 'STOP' + OLD % 'x'), ('second@example.org', 'Adam', 'Re: Homes by the water: films and full payment plans', 'stop' + '\n> https://dubaipropertynest.com/subscribe/?u=' + 'code-two'.ljust(24, 'x')), ('away@example.com', '', 'Re: films', 'I am out of office until Monday'),
                 ('tower@example.com', '', 'Hi', 'price?'), ('wait@example.com', '', 'Re: films', 'please stop'), ('stranger@example.net', '', 'Re: films and full payment plans', 'price?')]
        self.assertEqual(R.sync(c, box(*mails), NOW), (7, 3)); self.assertEqual(R.sync(c, box(*mails), NOW), (0, 0))
        st = {r['email'].split('@')[0]: r['status'] for r in c.execute('SELECT * FROM subs')}
        self.assertEqual([k for k, v in st.items() if v == 'unsub'], ['stop', 'two', 'wait'])
        b = R.board(c, A, NOW); rows = {r['name']: r for r in b['rows']}
        self.assertEqual(set(rows), {'Sara', 'Omar', 'Li'}); self.assertEqual((b['stopped'], b['readers']), (3, 4))
        self.assertEqual(rows['Sara']['project'], ['Six Senses Residences']); self.assertEqual(rows['Sara']['phone'], '971501234567'); self.assertEqual(rows['Omar']['phone'], ''); self.assertEqual(rows['Omar']['project'], ['Palm Central Private Residences'])
        self.assertIn('+971501234567', rows['Sara']['draft_email']); self.assertEqual(rows['Omar']['draft_email'], '')
        self.assertEqual(rows['Li']['phone'], '447700900123'); self.assertNotIn('stop@example.com', json.dumps(b)); self.assertNotIn('Nora', json.dumps(b)); self.assertNotIn('code-', json.dumps(b))
    def test_no_readers_means_no_look_in_the_mailbox(self):
        m = types.SimpleNamespace(inbox_all=lambda *a: self.fail('mailbox opened')); self.assertEqual(R.sync(db(), m, NOW), (0, 0))
    def test_people_who_never_signed_up(self):
        import tempfile
        f = tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False); f.write('at,email,issue,status\n2027-01-09T12:00:00,own@example.com,1,200\n2027-01-09T12:00:00,no@example.com,1,204\n2027-01-09T12:00:00,err@example.com,1,ERR 500\n'); f.close()
        sent = R.reached(f.name); os.unlink(f.name); self.assertEqual(sent, {'own@example.com': '2027-01-09 08:00:00', 'no@example.com': '2027-01-09 08:00:00'}); self.assertEqual(R.reached('/nope'), {})
        s1 = 'Re: Homes by the water: films and full payment plans'; c = db()
        mails = [('own@example.com', 'Own Er', s1, 'What is the price of Shahrukhz? WhatsApp +971 50 123 4567'), ('no@example.com', '', s1, 'please stop'), ('own@example.com', '', 'Re: Your unit in Business Bay', 'I want to sell'), ('err@example.com', '', s1, 'price?')]
        self.assertEqual(R.sync(c, box(*mails), NOW, sent), (2, 0)); b = R.board(c, A, NOW)
        self.assertEqual([(r['name'], r['phone'], r['project']) for r in b['rows']], [('Own', '971501234567', ['Shahrukhz Residences'])]); self.assertEqual(b['stopped'], 1); self.assertTrue(b['rows'][0]['draft'])
    def test_signed_up_again_after_stop(self):
        c = db(); sub(c, 'a@example.com'); c.execute("UPDATE subs SET confirmed_at='2027-01-09 20:00:00'")
        R.sync(c, box(('a@example.com', '', 'Re: films', 'stop')), NOW); self.assertEqual(c.execute('SELECT status FROM subs').fetchone()[0], 'confirmed')
    def test_old_replies_leave_the_board(self):
        c = db(); sub(c, 'a@example.com'); R.sync(c, box(('a@example.com', '', 'Re: films', 'price?')), NOW)
        self.assertEqual(len(R.board(c, A, NOW)['rows']), 1); self.assertEqual(R.board(c, A, '2027-02-10 08:00:00')['rows'], [])



class Answer(unittest.TestCase):
    """The automatic answer. A person who got the films email at 08:00 on 9 January writes back."""
    S1, S2 = 'Re: Homes by the water: films and full payment plans', 'Re: Homes by the water, part two: films and full payment plans'
    def run_(self, *mails, **k):
        c = k.pop('c', None) or db(); sent = {m[0]: '2027-01-09 08:00:00' for m in mails}; R.sync(c, box(*mails), NOW, sent); out = []
        def send(to, sub, body): out.append((to, sub, body)); return k.get('status', 200)
        self.n = R.answer(c, k.get('A', A), k.get('now', '2027-01-09 21:00:00'), send, k.get('blocked', ()), k.get('veto'), k.get('desk', ())); self.c = c; return out
    def test_answers_once_and_asks_for_whatsapp(self):
        m = ('sara@x.com', 'Sara K', self.S1, 'What is the price of Shahrukhz?'); out = self.run_(m)
        self.assertEqual(len(out), 1); to, s, b = out[0]; self.assertEqual((to, s), ('sara@x.com', self.S1)); self.assertTrue(b.startswith('Hi Sara,')); self.assertIn(R.aed(A['p']['shahrukhz-residences']['from']), b); self.assertIn('send me your WhatsApp number', b); self.assertIn(R.MINE, b)
        self.assertEqual(self.run_(m, c=self.c), []); r = R.board(self.c, A, '2027-01-09 21:05:00')['rows'][0]; self.assertIn('Answered by email on 10 Jan, 01:00, asked for their WhatsApp', r['note'])
    def test_number_given(self):
        b = self.run_(('a@x.com', '', self.S1, 'Payment plan please, my WhatsApp is +971 50 123 4567'))[0][2]; self.assertNotIn('send me your WhatsApp', b); self.assertIn(R.MINE, b); self.assertIn('Payment plan', b)
    def test_the_email_they_answered_names_the_projects(self):
        b = self.run_(('a@x.com', '', self.S1, 'Interested'))[0][2]; self.assertIn('Palm Central', b); self.assertIn('Shahrukhz', b)
        b = self.run_(('a@x.com', '', self.S2, 'Interested'))[0][2]; self.assertIn('Chelsea', b); self.assertNotIn('Palm Central', b)
    def test_who_gets_no_automatic_answer(self):
        for t in ('Please stop', 'Not interested, what else?', 'Where did you get my email address?', 'How did you find my contact details', 'This is a scam', 'I will call the police', 'I am out of office until Monday'): self.assertEqual(self.run_(('a@x.com', '', self.S1, t)), [], t)
        m = ('a@x.com', '', self.S1, 'Price?'); self.assertEqual(self.run_(m, blocked={'a@x.com'}), []); self.assertEqual(self.run_(m, veto=lambda a, s, b: True), []); self.assertEqual(self.run_(m, desk=['0']), [])
        self.assertEqual(self.run_(m, now='2027-01-09 10:05:00'), []); self.assertEqual(self.run_(m, now='2027-01-13 10:05:00'), [])      # still writing, or too old
        c = db(); sub(c, 'gone@x.com', status='unsub'); self.assertEqual(self.run_(('gone@x.com', '', self.S1, 'price?'), c=c), [])
    def test_never_guesses(self):
        b = self.run_(('a@x.com', '', self.S1, 'Is the building pet friendly?'))[0][2]; self.assertIn('check it and come back to you', b); self.assertNotIn('AED', b)
        b = self.run_(('a@x.com', '', self.S1, 'I want to sell my apartment in Marina'))[0][2]; self.assertIn('about your property', b); self.assertNotIn('AED', b)
        self.assertTrue(R.ours_to_answer(self.run_(('a@x.com', '', self.S1, 'price?')) and self.c, '0')); self.run_(('a@x.com', '', self.S1, 'I want to sell my apartment')); self.assertFalse(R.ours_to_answer(self.c, '0')); self.assertFalse(R.ours_to_answer(self.c, '99'))
    def test_no_old_prices(self):
        O = json.loads(json.dumps(A)); O['p']['oceanz']['checked'] = '2026-12-01'; b = self.run_(('a@x.com', '', self.S1, 'Price of Oceanz?'), A=O)[0][2]; self.assertNotIn('AED', b); self.assertIn('come back to you', b)
    def test_second_message_is_short(self):
        m = [('a@x.com', 'Al', self.S1, 'Price?')]; self.run_(*m, now='2027-01-09 10:30:00'); m.append(('a@x.com', 'Al', self.S1, '+971 50 123 4567'))
        b = self.run_(*m, c=self.c, now='2027-01-09 11:30:00')[0][2]; self.assertIn('I have your WhatsApp number', b); self.assertNotIn('AED', b)
        m.append(('a@x.com', 'Al', self.S1, 'And handover?')); self.assertEqual(self.run_(*m, c=self.c, now='2027-01-09 12:30:00'), [])      # two a day at most
    def test_reminders(self):
        m = ('a@x.com', 'Al', self.S1, 'Price?'); self.run_(m); c = self.c; go = lambda d: self.run_(m, c=c, now='2027-01-%s 21:30:00' % d)
        self.assertEqual(go('11'), []); b = go('12'); self.assertIn('Which WhatsApp number', b[0][2]); self.assertIn('reply STOP', b[0][2]); self.assertEqual(go('15'), []); self.assertEqual(len(go('19')), 1); self.assertEqual(go('25'), [])
        self.run_(('b@x.com', '', self.S1, 'Price? +971 50 123 4567')); self.assertEqual(self.run_(('b@x.com', '', self.S1, 'Price? +971 50 123 4567'), c=self.c, now='2027-01-13 21:30:00'), [])
    def test_brakes(self):
        out = self.run_(*[('p%d@x.com' % i, '', self.S1, 'Price?') for i in range(9)] * 1, now='2027-01-09 23:30:00'); self.assertEqual(len(out), 9)
        real, R.PER_DAY = R.PER_DAY, 2
        try: self.assertEqual(len(self.run_(*[('p%d@x.com' % i, '', self.S1, 'Price?') for i in range(5)], now='2027-01-09 23:30:00')), 2)
        finally: R.PER_DAY = real
    def test_too_fast_is_tried_again_and_an_error_is_not_repeated(self):
        class E(Exception): code = 429
        def bad(*a): raise E()
        c = db(); m = ('a@x.com', '', self.S1, 'Price?'); R.sync(c, box(m), NOW, {'a@x.com': '2027-01-09 08:00:00'}); self.assertEqual(R.answer(c, A, '2027-01-09 21:00:00', bad), 0); self.assertEqual(len(self.run_(m, c=c)), 1)
        self.run_(m, status='ERR'); self.assertEqual(self.run_(m, c=self.c), [])
    def test_words(self):
        for t in ('Price?', 'Interested', 'Is it safe?', 'Metro nearby?', 'My number is +971 50 123 4567', 'Call me'):
            b = self.run_(('a@x.com', 'Sara', self.S1, t))[0][2]; self.assertNotRegex(b, r'(?i)reelly|bayut|property finder|checked|None|undefined|\u2014|\u2013|guarantee|{', t); self.assertIn(R.MINE, b); self.assertTrue(b.endswith('Dubai Property Nest'))

if __name__ == '__main__': unittest.main()
