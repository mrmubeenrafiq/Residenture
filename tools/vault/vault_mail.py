# Listings Vault mail adapter. Lives next to dpn_daily.py on the server and reuses its mail route
# (same way reply_send.py does): runs only the setup part of dpn_daily.py, never prints any key.
import os, re

_H = os.path.dirname(os.path.abspath(__file__))
_ns = {'__file__': os.path.join(_H, 'dpn_daily.py'), '__name__': 'dpn_setup'}
_src = open(os.path.join(_H, 'dpn_daily.py')).read()
exec(compile(_src[:_src.index('\ndef inbox')], 'dpn_daily_setup', 'exec'), _ns)
_api, _send, _AUTO = _ns['api'], _ns['send'], _ns['AUTO']
AUTO = _AUTO


def send(to, subject, body):
    """Plain-text email from agent@dubaipropertynest.com. Returns the HTTP status (2xx = sent)."""
    return _send(to, subject, body)


def send_html(to, subject, text, html):
    """Designed email with its plain-text twin, for people who signed up for the off-plan films. Same route, brand name as sender."""
    return _api('/send', {'to': [to], 'subject': subject, 'text': text, 'html': html, 'displayName': 'Dubai Property Nest'})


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


def inbox_all(pages=3, skip=(), only=None, also=None):
    """Yields (uid, from_address, from_name, subject, date, plain_body) for up to pages*100 newest inbox messages.
    Bodies are fetched only for senders in `only` (a set of lowercase addresses) and uids not in skip. Our own mail and bounces are left out.
    `also` is a test on the subject that lets other senders in too (a newsletter reader writing from a second address)."""
    for pg in range(1, pages + 1):
        d = _api('/folders/INBOX/messages?perPage=100&sort=-uid&page=%d' % pg)
        items = d.get('data', d)
        if isinstance(items, dict): items = items.get('items', items.get('messages', []))
        if not items: break
        for m in items:
            uid = str(m.get('uid'))
            f = m.get('from') or {}
            fa = (f.get('address', '') if isinstance(f, dict) else str(f)).lower()
            nm = f.get('name', '') if isinstance(f, dict) else ''
            if uid in skip or not fa or fa.endswith('@dubaipropertynest.com'): continue
            if only is not None and fa not in only and not (also and also(str(m.get('subject', '')))): continue
            t = _api('/folders/INBOX/messages/%s/text' % uid)
            t = t.get('data', t)
            yield uid, fa, nm, str(m.get('subject', '')), str(m.get('date') or m.get('receivedAt') or ''), str(t.get('plain') or t.get('text') or '')
