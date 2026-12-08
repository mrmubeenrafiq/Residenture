import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import mail_labels as M


class T(unittest.TestCase):
    def test_campaign_label_separates_rounds(self):
        self.assertEqual(M.campaign_label('BB_owner_v3_WA', '2026-12-03'), 'bb-2026-12')
        self.assertEqual(M.campaign_label('BB-multi-unit', '2027-03-02 10:00'), 'bb-2027-03')
        self.assertEqual(M.campaign_label('', '2026-12-03'), '')
        self.assertEqual(M.campaign_label('BB_x', 'oops'), '')

    def test_labels_for(self):
        L = [{'community': 'Business Bay', 'tower': 'Aykon City Tower B', 'beds': '2'}, {'community': 'Business Bay', 'tower': '', 'beds': 'Studio'}]
        self.assertEqual(M.labels_for(L, [('BB_owner_v3_WA', '2026-12-03')]),
                         ['bb', 'bb-2026-12', 'bb_2br', 'bb_aykon-city-tower-b', 'bb_studio'])
        self.assertEqual(M.labels_for([], []), [])

    def test_status(self):
        self.assertEqual(M.status_of('2026-12-07 09:00:00', '', False), 'needs-reply')
        self.assertEqual(M.status_of('2026-12-07 09:00:00', '2026-12-07 10:00:00', False), 'answered')
        self.assertEqual(M.status_of('2026-12-07 09:00:00', '2026-12-06 10:00:00', False), 'needs-reply')
        self.assertEqual(M.status_of('2026-12-07 09:00:00', '', True), 'auto-reply')
        self.assertEqual(M.status_of('', '2026-12-06 10:00:00', False), '')

    def test_managed_never_touches_foreign_keywords(self):
        self.assertTrue(M.managed('bb_2br')); self.assertTrue(M.managed('needs-reply'))
        self.assertFalse(M.managed('$forwarded')); self.assertFalse(M.managed('\\Seen')); self.assertFalse(M.managed('newsletter'))

    def test_intent(self):
        self.assertEqual(M.intent_of('Please call me now'), 'asks for a call')
        self.assertEqual(M.intent_of('Not interested, remove me'), 'asked us to stop')
        self.assertEqual(M.intent_of('it is already rented out'), 'unit no longer available')
        self.assertEqual(M.intent_of('asking AED 1,400,000'), 'talks about price')

    def test_summary(self):
        s = M.summary_of([{'community': 'Business Bay', 'tower': 'Aykon City Tower B', 'beds': '2'}], ['bb', 'bb-2026-12'], '2026-12-07 09:00:00', 'asks for a call', 'needs-reply')
        self.assertEqual(s, '1 unit in Aykon City Tower B, 2BR · campaign BB-2026-12 · replied 2026-12-07: asks for a call · needs a reply')


if __name__ == '__main__': unittest.main()
