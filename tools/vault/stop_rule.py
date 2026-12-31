# One rule for "stop emailing me", used by dpn_daily.py (outreach), vault_daily.py (Vault) and mail_labels.py. Python 3.6, standard library only.
# Our emails say "Reply STOP", so a reply of only that word must count, and so must a stop in the sender's own words or language.
import re

# Where the sender's own words end and our quoted email begins (it says "Reply STOP" itself, so it must never be read).
QUOTE = re.compile(r"\n\s*On [^\n]{5,200}(?:\n[^\n]{0,120})?wrote:|\n\s*>|\n\s*_{10,}|\n\s*-+ ?Original Message|\n\s*\*?(?:From|De|От|من|发件人)\s?[::]|\n[^\n]{0,120}كتب[^\n]{0,80}:|\n\s*Reply STOP and\b", re.I)

_NO = r"(?<!\bi )(?<!\bwe )\b(?:do not|don't|dont|never|not to)\b (?:ever |please |again )*"
_MAIL = r"(?:e-?mails?|mails?|messages?|newsletters?|marketing)"
RULE = re.compile("|".join((
    # the word stop at the start, with or without a greeting or a please; "stop by" is a visit
    r"^\W*(?:(?:hi|hello|hey|dear)\b[^,.!\n]{0,30}[,.!\n]\W*)?(?:(?:please|pls|plz|kindly|just|ok|okay|no|i said|reply)\W+)*stop(?:ped)?\b(?! (?:by|over)\b)",
    r"\bstop (?:e-?mailing|mailing|sending|contacting|messaging|writing|texting|spamming|bothering|disturbing|this|that|it)\b|\bstop (?:the |these |those |all |your |any |such |me )+" + _MAIL + r"\b",
    r"\bunsubscribe|\bopt(?:ing)?[ -]?(?:me )?out\b|\btake (?:me|my (?:name|e-?mail|address|number)(?: address)?) off\b",
    r"\b(?:remove|delete|erase) (?:me|us|my (?:e-?mail|mail|name|address|number|contact|details|data|info))\b",
    _NO + r"(?:send|write|mail|e-?mail|message|contact|disturb|bother|spam)\b(?![^.\n]{0,30}\b(?:whatsapp|phone|calls?)\b)",   # "don't message me on WhatsApp" is about the channel
    r"\b(?:do not|don't|dont|no longer) (?:want|wish|need|like) (?:to (?:receive|get|hear|be (?:contacted|e-?mailed))|(?:any |more |your |these |such |further )*" + _MAIL + r")\b",
    r"\bno (?:more|further) " + _MAIL + r"\b",
    r"\b(?:will|'ll|going to|gonna|have to) block\b|\bblock(?:ing|ed) you\b|\bleave me alone\b",
    # Arabic, Urdu, Roman Urdu
    r"^\W*(?:من فضلك|رجاء|لو سمحت|الرجاء)?\W*(?:توقف|توقفوا|اوقف|اوقفوا|وقف|وقفوا|ستوب|قف)\b", r"\b(?:توقف|توقفوا|التوقف) عن\b", r"\b(?:اوقف|اوقفوا|ايقاف) (?:ارسال|الارسال|الرسائل|هذه)",
    r"\bلا (?:ترسل|تراسل|تتواصل|تبعث)", r"\bعدم (?:ارسال|الارسال|التواصل|المراسله|المراسلة)", r"\bلا (?:اريد|ارغب)[^\n]{0,25}(?:رسائل|رساله|رسالة|ايميل|استلام|تلقي)", r"الغاء (?:ال)?اشتراك", r"\b(?:احذف|احذفوا|ازل|ازيلوا)(?:ني|وني)?\b[^\n]{0,20}(?:بريدي|ايميلي|اسمي|رقمي|القائمه|القائمة)",
    r"بند کر|(?:مت|نہ) (?:بھیج|کریں|لکھ)", r"\b(?:email|mail|message|msg|yeh|ye|isko)s? (?:\w+ )?(?:band|bund) kar|\b(?:mat|na) (?:bhej|karo|karen|karein)",
    # French, Russian, Chinese (the website's other languages)
    r"^\W*(?:arr[eê]tez|стоп)\b|\barr[eê]tez (?:de|ces|les|vos)\b|d[eé]sabonn|d[eé]sinscri|\bne (?:plus )?m'(?:envoyez|[eé]crivez|contactez)|\bne plus (?:m'|me |recevoir)",
    r"отпишите|отписать|\bне (?:пишите|присылайте|отправляйте|беспокойте)|прекратите", r"退订|取消订阅|停止发|不要再|别再发|请勿|^\W*停止",
)), re.I)


def plain(t):
    """Straight apostrophes (phones type curly ones), Arabic alef without hamza and without vowel marks."""
    t = re.sub("[\u2018\u2019\u02bc\u00b4`]", "'", t or '')
    t = re.sub("[\u064b-\u0652\u0640\u200b-\u200f\u202a-\u202e\ufeff]", '', t)
    return re.sub('[أإآ]', 'ا', t).replace('\xa0', ' ')


def own_text(body):
    """Only what the sender typed, without our quoted email."""
    return QUOTE.split('\n' + plain(body).replace('\r\n', '\n').replace('\r', '\n'), 1)[0].strip()


def is_stop(subject, body):
    """True when the sender asks for no more email. The subject counts only when the sender wrote it (not a Re: of ours)."""
    if RULE.search(re.sub(r'[ \t]+', ' ', own_text(body))): return True
    s = plain(subject).strip()
    return bool(re.match(r'\W*(?:stop|unsubscribe|remove me|opt.?out)\W*$', s, re.I))


def is_short(body):
    """A reply of a few lines. Used for senders we never wrote to: a long newsletter with an unsubscribe line is not a person asking us to stop."""
    return len(own_text(body)) < 400
