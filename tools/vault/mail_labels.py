#!/usr/bin/env python3
# DPN mailbox labels (IMAP keywords) engine. Python 3.6, standard library only. Lives next to dpn_daily.py on the server.
#   python3 mail_labels.py probe      one reversible test on the newest inbox message: add a test keyword, read flags, remove it. Prints no addresses or text.
# Reuses the mail route of dpn_daily.py (same trick as vault_mail.py); never prints any key.
import json, os, urllib.request, urllib.parse, sys

_H = os.path.dirname(os.path.abspath(__file__))
_ns = {'__file__': os.path.join(_H, 'dpn_daily.py'), '__name__': 'dpn_setup'}
_src = open(os.path.join(_H, 'dpn_daily.py')).read()
exec(compile(_src[:_src.index('\ndef inbox')], 'dpn_daily_setup', 'exec'), _ns)
_B, _HD = _ns['B'], _ns['HD']


def call(method, path, body=None):
    h = dict(_HD)
    d = None
    if body is not None:
        d = json.dumps(body).encode()
        h['Content-Type'] = 'application/json'
    try:
        r = urllib.request.urlopen(urllib.request.Request(_B + path, data=d, method=method, headers=h), timeout=30)
        raw = r.read().decode('utf-8', 'ignore')
        return r.status, (json.loads(raw) if raw.strip().startswith(('{', '[')) else raw)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'ignore')[:300]


def flags_of(m):
    for k in ('flags', 'keywords', 'labels'):
        if k in m: return m[k]
    return None


def probe():
    st, d = call('GET', '/folders/INBOX/messages?perPage=1&sort=-uid')
    items = d.get('data', d) if isinstance(d, dict) else d
    if isinstance(items, dict): items = items.get('items', items.get('messages', []))
    m = items[0]
    uid = m.get('uid')
    print('list', st, 'keys', sorted(m.keys()), 'flags', flags_of(m))
    p = '/folders/INBOX/messages/%s' % uid
    for label, body in (('add', {'addFlags': ['DPNTest']}), ('remove', {'removeFlags': ['DPNTest']})):
        st, r = call('PATCH', p, body)
        shown = flags_of(r.get('data', r)) if isinstance(r, dict) else r
        print(label, st, 'flags now', shown)
    st, d = call('GET', '/folders/INBOX/messages?perPage=1&sort=-uid')
    items = d.get('data', d) if isinstance(d, dict) else d
    if isinstance(items, dict): items = items.get('items', items.get('messages', []))
    print('after', st, 'flags', flags_of(items[0]))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'probe': probe()
