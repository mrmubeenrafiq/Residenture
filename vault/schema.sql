CREATE TABLE IF NOT EXISTS owners(id INTEGER PRIMARY KEY, name TEXT DEFAULT '', email TEXT DEFAULT '', phone TEXT DEFAULT '',
  source TEXT DEFAULT '', notes TEXT DEFAULT '', created TEXT, updated TEXT, token TEXT UNIQUE, unsub INTEGER DEFAULT 0,
  other_asked_at TEXT, other_asked_n INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS listings(id INTEGER PRIMARY KEY, owner_id INTEGER REFERENCES owners(id), goal TEXT DEFAULT '',
  type TEXT DEFAULT '', sub TEXT DEFAULT '', segment TEXT DEFAULT 'Residential', community TEXT DEFAULT '', tower TEXT DEFAULT '',
  unit TEXT DEFAULT '', beds TEXT DEFAULT '', view TEXT DEFAULT '', size INTEGER, price INTEGER, vacant_on TEXT DEFAULT '',
  lease_end TEXT DEFAULT '', notes TEXT DEFAULT '', status TEXT DEFAULT 'available', source TEXT DEFAULT '', created TEXT, updated TEXT,
  last_sent_at TEXT, last_sent_what TEXT DEFAULT '', last_reply_at TEXT, last_reply_what TEXT DEFAULT '', silences INTEGER DEFAULT 0,
  token TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS prices(id INTEGER PRIMARY KEY, listing_id INTEGER, at TEXT, price INTEGER);
CREATE TABLE IF NOT EXISTS reqs(id INTEGER PRIMARY KEY, name TEXT DEFAULT '', email TEXT DEFAULT '', phone TEXT DEFAULT '',
  intent TEXT DEFAULT '', type TEXT DEFAULT '', beds TEXT DEFAULT '', community TEXT DEFAULT '', budget TEXT DEFAULT '',
  move_in TEXT DEFAULT '', nationality TEXT DEFAULT '', source TEXT DEFAULT '', details TEXT DEFAULT '', status TEXT DEFAULT 'open',
  hot INTEGER DEFAULT 0, created TEXT, updated TEXT, last_sent_at TEXT, followups INTEGER DEFAULT 0, token TEXT UNIQUE, unsub INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, listing_id INTEGER, owner_id INTEGER, req_id INTEGER, at TEXT, kind TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS outbox(id INTEGER PRIMARY KEY, kind TEXT, to_addr TEXT, listing_id INTEGER, owner_id INTEGER, req_id INTEGER,
  at TEXT, status TEXT, subject TEXT);
CREATE TABLE IF NOT EXISTS hits(ip TEXT, at INTEGER);
CREATE INDEX IF NOT EXISTS i_l_owner ON listings(owner_id);
CREATE INDEX IF NOT EXISTS i_e_l ON events(listing_id);
CREATE INDEX IF NOT EXISTS i_o_kind ON outbox(kind, listing_id);
CREATE TABLE IF NOT EXISTS mail(id INTEGER PRIMARY KEY, uid TEXT UNIQUE, owner_id INTEGER, at TEXT, dir TEXT, addr TEXT, subject TEXT, body TEXT);
CREATE INDEX IF NOT EXISTS i_m_o ON mail(owner_id);
CREATE TABLE IF NOT EXISTS mailq(id INTEGER PRIMARY KEY, owner_id INTEGER, to_addr TEXT, subject TEXT, body TEXT, at TEXT, status TEXT DEFAULT 'queued', sent_at TEXT);
CREATE TABLE IF NOT EXISTS comm(owner_id INTEGER, at TEXT, who TEXT, t TEXT);
CREATE INDEX IF NOT EXISTS i_c_o ON comm(owner_id);
CREATE TABLE IF NOT EXISTS subs(id INTEGER PRIMARY KEY, email TEXT UNIQUE, name TEXT DEFAULT '', owner_id INTEGER, tower TEXT DEFAULT '',
  topics TEXT DEFAULT 'tower', status TEXT DEFAULT 'pending', token TEXT UNIQUE, consent_text TEXT DEFAULT '', consent_ip TEXT DEFAULT '',
  consent_ua TEXT DEFAULT '', source TEXT DEFAULT '', requested_at TEXT, confirmed_at TEXT, confirm_ip TEXT DEFAULT '', changed_at TEXT,
  confirm_sent_at TEXT, reminder_sent_at TEXT, last_note_at TEXT, paused_until TEXT, valuation TEXT DEFAULT '', valuation_at TEXT,
  lang TEXT DEFAULT 'en', want TEXT DEFAULT '', last_issue INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS subs_log(id INTEGER PRIMARY KEY, sub_id INTEGER, at TEXT, what TEXT);
CREATE INDEX IF NOT EXISTS i_sl_s ON subs_log(sub_id);
CREATE TABLE IF NOT EXISTS mlabel(owner_id INTEGER PRIMARY KEY, labels TEXT, summary TEXT, at TEXT);
