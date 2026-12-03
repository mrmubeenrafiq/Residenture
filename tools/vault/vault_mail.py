# Listings Vault mail adapter. Lives next to dpn_daily.py on the server and reuses its mail route
# (same way reply_send.py does): runs only the setup part of dpn_daily.py, never prints any key.
import os, re

_H = os.path.dirname(os.path.abspath(__file__))
_ns = {'__file__': os.path.join(_H, 'dpn_daily.py'), '__name__': 'dpn_setup'}
_src = open(os.path.join(_H, 'dpn_daily.py')).read()
exec(compile(_src[:_src.index('\ndef inbox')], 'dpn_daily_setup', 'exec'), _ns)
_api, _send, _AUTO = _ns['api'], _ns['send'], _ns['AUTO']


def send(to, subject, body):
    """Plain-text email from agent@dubaipropertynest.com. Returns the HTTP status (2xx = sent)."""
    return _send(to, subject, body)


def is_auto(body):
    return bool(re.search(_AUTO, (body or '')[:400], re.I))


def inbox_replies(since_days=60, skip=()):
    """Yields (uid, from_address, from_name, plain_body) for the latest 100 inbox messages, newest first.
    Bounces and our own mail are left out. Bodies are fetched only for uids not in skip."""
    d = _api('/folders/INBOX/messages?perPage=100&sort=-uid')
    items = d.get('data', d)
    if isinstance(items, dict): items = items.get('items', items.get('messages', []))
    for m in items:
        uid = str(m.get('uid'))
        if uid in skip: continue
        f = m.get('from') or {}
        fa = (f.get('address', '') if isinstance(f, dict) else str(f)).lower()
        nm = f.get('name', '') if isinstance(f, dict) else ''
        if not fa or fa.endswith('@dubaipropertynest.com') or re.search(r'mailer-daemon|postmaster|no-?reply', fa): continue
        if re.search(_AUTO, str(m.get('subject', '')), re.I): continue      # out-of-office and other auto replies
        t = _api('/folders/INBOX/messages/%s/text' % uid)
        t = t.get('data', t)
        body = str(t.get('plain') or t.get('text') or '')
        body = re.split(r'\n\s*On .{5,80}wrote:|\n>', body)[0]   # only the new part, not our quoted email
        yield uid, fa, nm, body
