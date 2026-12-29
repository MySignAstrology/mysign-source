"""
What people ask about. Topics, never questions, and never people.

Each typed or spoken message is matched here, on our own server, against the
word lists below. All that is kept is one more on that week's total for each
topic it touches. The message, who sent it, and when are not stored with it,
and the topic is never logged or sent to the analytics lake, where it could sit
beside an event that has an account ID.

With few people using the app a total can still point at someone, so:
  * totals are by week, and a week is only shown once it is over (a number that
    ticks up while one person is chatting says what they asked);
  * a topic with fewer than FLOOR messages is not shown, only that it exists;
  * nothing about health, crisis, religion or sex has a topic. Those messages
    count as "other", and any message the safety check didn't call green
    isn't counted at all.

Questions the app wrote and she only tapped are counted apart, or the totals
would mostly describe our own suggestions.
"""
import datetime as dt
import re

from engine import store

SET, WEEKS, FLOOR = "_study", 12, 5
TTL_DAYS = 400

LABELS = {
    "love": "Love and dating",
    "match": "Compatibility",
    "person": "A particular person",
    "family": "Family and friends",
    "work": "Work and study",
    "money": "Money",
    "timing": "What's coming, and when",
    "self": "Themselves",
    "chart": "Their chart and the sky",
    "other": "Everything else",
}

# English and Spanish, the two languages the app answers in. Whole words.
_WORDS = {
    "love": r"love|loves|loved|dating|date (?:him|her|them|someone)|crush|relationships?|boyfriend|girlfriend|"
            r"partner|husband|wife|marry|marriage|married|soul ?mates?|my ex|exes|break ?up|broke up|single|romance|"
            r"romantic|situationship|"
            r"amor|enamorad[oa]|novi[oa]|pareja|espos[oa]|marido|casarme|matrimonio|mi ex|solter[oa]|cita|relaci[oó]n(?:es)?",
    "match": r"compatible|compatibility|good match|match for me|get along|clash|fighting|right for me|work out between|"
             r"good together|good for me|"
             r"compatibles|compatibilidad|nos llevamos|peleamos|buena pareja",
    "person": r"he|him|his|she|her|hers|he's|she's|él|ella",
    "family": r"mom|mum|mother|dad|father|parents?|sisters?|brothers?|siblings?|daughter|my son|kids?|family|friends?|"
              r"best ?friend|roommate|"
              r"mam[aá]|madre|pap[aá]|padres?|herman[oa]s?|hij[oa]s?|familia|amig[oa]s?",
    "work": r"at work|my work|job|jobs|career|boss|coworkers?|colleagues?|promotion|interview|business|quit|fired|school|college|"
            r"university|exams?|studying|degree|"
            r"trabajo|carrera|jef[ea]|ascenso|entrevista|negocio|escuela|universidad|ex[aá]men(?:es)?|estudi(?:ar|os)",
    "money": r"money|rich|wealth|wealthy|debts?|salary|savings?|afford|finances|financial|rent|"
             r"dinero|ric[oa]|deudas?|sueldo|salario|ahorros?|finanzas",
    "timing": r"when will|when is|when does|when should|will i|today|tonight|tomorrow|this week|next week|this month|"
              r"next month|this year|next year|20[23]\d|future|"
              r"cu[aá]ndo|hoy|esta noche|ma[nñ]ana|esta semana|pr[oó]xim[oa]|este mes|este a[nñ]o|futuro",
    "self": r"why am i|why do i|why can'?t i|who am i|am i|about me|about myself|my personality|my strengths?|"
            r"my weakness(?:es)?|my purpose|"
            r"por qu[eé] soy|por qu[eé] (?:siempre )?me|qui[eé]n soy|sobre m[ií]|mi personalidad|mi prop[oó]sito",
    "chart": r"my (?:birth )?chart|sun|moon|rising|ascendant|midheaven|mercury|venus|mars|jupiter|saturn|uranus|neptune|"
             r"pluto|chiron|north node|\d+(?:st|nd|rd|th) house|retrograde|transits?|eclipses?|horoscope|zodiac|placements?|"
             r"aries|taurus|gemini|leo|virgo|libra|scorpio|sagittarius|capricorn|aquarius|pisces|"
             r"mi carta|sol|luna|ascendente|mercurio|marte|j[uú]piter|saturno|urano|neptuno|plut[oó]n|retr[oó]grad[oa]|"
             r"hor[oó]scopo|signo",
}
_RE = {k: re.compile(rf"(?<!\w)(?:{v})(?!\w)", re.I) for k, v in _WORDS.items()}


def of(text, names=()):
    """The topics a message touches, in LABELS order; ["other"] if none."""
    text = (text or "").replace("\u2019", "'")
    hit = {k for k, r in _RE.items() if r.search(text)}
    low = text.casefold()
    # Someone she has saved, by name. The name is only compared, never kept.
    if any(len(n) > 1 and re.search(rf"(?<!\w){re.escape(n.casefold())}(?!\w)", low)
           for n in names if isinstance(n, str)):
        hit.add("person")
    return [k for k in LABELS if k in hit] or ["other"]


def _week(day):
    y, w, _ = day.isocalendar()
    return f"topics-{y}-W{w:02d}"


def count(text, names=(), suggested=False, day=None):
    """Add one message to this week's totals. Takes no user id on purpose."""
    day = day or dt.datetime.now(dt.timezone.utc).date()
    ttl = int(dt.datetime.now().timestamp()) + TTL_DAYS * 86400
    if suggested:
        store.incr(SET, _week(day), "suggested", ttl=ttl)
        return
    store.incr(SET, _week(day), "messages", ttl=ttl)
    for t in of(text, names):
        store.incr(SET, _week(day), t, ttl=ttl)


def report(today=None):
    """The last WEEKS finished weeks, added up."""
    today = today or dt.datetime.now(dt.timezone.utc).date()
    monday = today - dt.timedelta(days=today.weekday())
    tot = {}
    for i in range(1, WEEKS + 1):
        for k, n in store.counters(SET, _week(monday - dt.timedelta(weeks=i))).items():
            tot[k] = tot.get(k, 0) + n
    n = tot.get("messages", 0)
    enough = n >= FLOOR
    rows = [{"topic": k, "label": label, "messages": tot[k], "share": round(tot[k] / n, 3)}
            for k, label in LABELS.items() if enough and tot.get(k, 0) >= FLOOR]
    return {"weeks": WEEKS, "to": (monday - dt.timedelta(days=1)).isoformat(), "floor": FLOOR,
            "messages": n if enough else None,
            "suggested": tot.get("suggested", 0) if tot.get("suggested", 0) >= FLOOR else None,
            "topics": sorted(rows, key=lambda r: -r["messages"]),
            "hidden": sum(1 for k in LABELS if 0 < tot.get(k, 0) < FLOOR)}
