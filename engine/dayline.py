"""
The line of the day, written for one person (copy arm v3, engine/experiment.py).

The library in engine/lines_v3.py is good, but it is the same few hundred
sentences for everyone: a line is chosen by which planet touches which point,
and nothing else about her reaches it. This writes the line from her actual
placements, today's strongest real transit, and how she said yesterday went,
in the voice of prompts/voice.md. That is what our competitors can't do: their
snippets are shared by everyone with the same transit.

The reason ("why") is never the model's. It stays the code's sentence from
engine/lines.py, so the receipt under the line, the push title and the share
card are always true. The line itself is checked before anyone sees it:
- every planet, sign and house it names is in her facts (engine/grounding.py);
- no predictions of events, no health, death or pregnancy, no Sun-sign
  stereotypes, no emoji, no question;
- not one she has seen in the last 60 days;
- length fits a lock screen and the widget.
Anything that fails, or a slow or missing model, falls back to the library.
"""
import json
import os
import pathlib
import re
import time

from engine import grounding, models
from engine import interpret as I

MODEL = models.DAYLINE
MAX_CHARS = 110
TIMEOUT_S = 6.0
_VOICE = pathlib.Path(__file__).parent.parent / "prompts" / "voice.md"

_LIST = {"type": "array", "items": {"type": "string"}}
SCHEMA = {
    "type": "object",
    "properties": {"line": {"type": "string"}, "yes": _LIST, "no": _LIST},
    "required": ["line", "yes", "no"],
    "additionalProperties": False,
}
ITEM_MAX = 32          # "Yes today / Not today" items: a few words each
# Two retries for the slips a note can fix. Safety and grounding failures are
# never retried: a model that reached for "sick" or an invented placement once
# is not asked to try its luck again.
RETRIES = 2
# No new try once this much time has gone: the library line is waiting.
RETRY_BUDGET_S = 6.0
FIX_NOTE = {
    "too long": "That line is {n} characters. Rewrite it in {max_chars} or fewer "
                "(about 14 words): keep the picture and the one thing to do, cut the rest. "
                "Same JSON.",
    "no ending": "End the line with a full stop. Same JSON.",
    "format": "No question marks, quotation marks, hashtags or emoji. Same JSON.",
    "ai reversal": "Drop the \"not X, Y\" shape; say the one thing plainly. Same JSON.",
    "invented day": "No end date was given, so don't name a weekday: use today or "
                    "tonight. Same JSON.",
    "gendered": "Don't assume anyone's gender: use them or they. Same JSON.",
    "sky first": "Start with them, not the sky: the app already shows the transit "
                 "under the line. Same JSON.",
}
FIXABLE = frozenset(FIX_NOTE)

PROMPT = """Write today's line for one person: the first sentence they read when
they open My Sign, and the body of their morning notification.

{voice}

What the line must do:
- One or two short sentences, {max_chars} characters at most in total
  (about 16 words). Count them. Shorter is better; a lock screen cuts the rest.
- Second person. About them and today, not about the sky.
- Built from THEIR placements below, never a Sun sign alone. Take the picture
  from them: Mercury is how they talk and decide, Venus what they want and how
  they spend, Mars how they push, the Moon what they need, houses the part of
  life. Two people with the same transit must get different lines.
- One concrete picture from their life: a room, a draft, a plan, a person, a
  purchase, a shift, a route, a deadline. Not a text message unless their chart
  points at talk (Mercury, Gemini, the 3rd house).
- You may name one of THEIR placements from the facts ("your Scorpio Moon").
  Never open with today's sky ("Mars is..."): the app prints that reason
  right under the line, so spend the characters on them.
- Never assume anyone's gender: "them", never "him", "her", "he" or "she".
- Call out a habit they'll recognise, then turn it into one thing to do or not
  do today. A little rude the way a close friend is rude; never about their
  body or worth.
- Name a day or an end date only if "Lasts until" is in the facts. Otherwise
  "today" or "tonight" is the limit; never invent a weekday.
- {mood_rule}
- No question marks, no emoji, no hashtags, no quotation marks.
- Never a degree.
- Never predict an event, an outcome, health, illness, death, pregnancy,
  money results or a breakup. Never say something will "go fine".
- Don't reuse the idea of any of their recent lines.
- Never the "you're not X, you're Y" reversal, never flowery or decorative
  prose, never a metaphor that needs decoding. Readers spot AI writing.

Today's tone: {tone_name}. {tone_note}

FACTS
{facts}

THEIR RECENT LINES (don't repeat these ideas)
{recent}

Also write two short lists for today, three items each: "yes" (things to lean
into) and "no" (things to skip). One to four words each, concrete and a bit
unexpected, the kind of item someone screenshots: an object, a place, an
action. Make them up for this person from their placements; never use stock
items like coffee, all caps or a long walk. Tie them to the same transit and
placements. No planets in the items, no
health or medical advice, nothing about money decisions.

Return JSON: {{"line": "...", "yes": ["...", "...", "..."], "no": ["...", "...", "..."]}}"""

TONE_NOTE = {
    "flow": "Something comes easily today; push them to use it on purpose.",
    "tense": "Something rubs today; name the friction and the smart move.",
    "fuse": "Something is loud in them today; tell them where to point it.",
}

_BANNED = re.compile(
    r"\b(die|dies|died|dying|death|dead|kill|illness|ill|sick|disease|cancerous|tumou?r|hospital|"
    r"pregnan\w*|miscarr\w*|accident|injur\w*|suicid\w*|diagnos\w*|"
    r"will happen|guarantee\w*|destined|fated|go fine|universe|manifest\w*|divine|journey|"
    r"vibes?|energy)\b", re.I)
_SUN_SIGN_TRAIT = re.compile(
    r"\b(as an?|you're an?|you are an?|typical|classic)\s+(Aries|Taurus|Gemini|Cancer|Leo|Virgo|"
    r"Libra|Scorpio|Sagittarius|Capricorn|Aquarius|Pisces)\b", re.I)
# The reversal readers name as the giveaway of AI writing.
_AI_TELL = re.compile(r"\b(you['’]re|it['’]s|this is|that['’]s) not (just )?\w[^.,;]*[,;.—-]+\s*(you['’]re|it['’]s|this is|that['’]s)\b", re.I)
_DAY = re.compile(r"\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", re.I)
_GENDER = re.compile(r"\b(he|she|him|his|her|hers)\b", re.I)
_SKY_FIRST = re.compile(r"^(the )?(sun|moon|mercury|venus|mars|jupiter|saturn|uranus|neptune|pluto|chiron)\b", re.I)
_EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")


def _ordinal(n):
    return f"{n}{'th' if 11 <= n % 100 <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def facts(natal, headlines, why, name=None, checkin=None, ends=None):
    """Everything the line may draw on, one fact per line."""
    L = []
    if name:
        L.append(f"NAME: {name} (don't use it in the line)")
    time_known = bool(natal.get("time_known", True)) if isinstance(natal, dict) else True
    unsure = I.unsure_signs(natal, time_known) if isinstance(natal, dict) else {}
    for planet in ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn"):
        if planet in unsure:
            continue            # it changed sign that day: naming one would be a guess
        p = (natal.get("planets") or {}).get(planet) if natal else None
        if not p:
            continue
        where = f", {_ordinal(p['house'])} house" if time_known and p.get("house") else ""
        rx = " (retrograde at birth)" if p.get("retrograde") else ""
        L.append(f"Their {planet} in {p['sign']}{where}{rx}")
    asc = ((natal or {}).get("angles") or {}).get("Ascendant")
    if time_known and asc:
        L.append(f"Their rising sign: {asc['sign']}")
    for h in headlines[:2]:
        L.append(f"Today: {h['transit']} {h['aspect']} their {h['natal']}")
    if why:
        L.append(f"Why, in plain words: {why}")
    if ends:
        L.append(f"Lasts until: {ends}")
    if checkin and checkin.get("mood"):
        words = ", ".join(checkin.get("feelings") or checkin.get("words") or [])
        L.append(f"Yesterday's check-in: {checkin['mood']}/10" + (f" ({words})" if words else ""))
    return "\n".join(L)


_TRANSIT_VERB = r"(is )?(squar\w*|oppos\w*|conjunct\w*|trin\w*|sextil\w*|push\w*|press\w*|pok\w*|hit\w*|on)\b"


def _owns_transit(t, fact_text):
    """"Your Mars is squaring your Moon" when the Mars is today's, not theirs:
    the line hands them a planet the sky is moving."""
    for planet in re.findall(r"^Today: (\w+) ", fact_text, re.M):
        if re.match(rf"your {planet}('s)? {_TRANSIT_VERB}", t, re.I):
            return True
    return False


def check(text, fact_text, recent=()):
    """(ok, reason). The gate every generated line passes before she sees it."""
    t = (text or "").strip()
    if not t:
        return False, "empty"
    if len(t) > MAX_CHARS:
        return False, "too long"
    if "?" in t or _EMOJI.search(t) or "#" in t or '"' in t or "“" in t:
        return False, "format"
    if t[-1] not in ".!":
        return False, "no ending"
    if _BANNED.search(t):
        return False, "banned word"
    if _SUN_SIGN_TRAIT.search(t):
        return False, "sun-sign stereotype"
    if _AI_TELL.search(t):
        return False, "ai reversal"
    day = _DAY.search(t)
    if day and day.group(1).lower() not in fact_text.lower():
        return False, "invented day"
    if _GENDER.search(t):
        return False, "gendered"
    ok, _bad = grounding.check(t, fact_text)
    if not ok:
        return False, "ungrounded"
    if _SKY_FIRST.search(t) or _owns_transit(t, fact_text):
        return False, "sky first"
    low = t.lower()
    if any(low == (r or "").strip().lower() for r in recent):
        return False, "repeat"
    return True, ""


def clean_items(items):
    """The list items that pass: short, plain, safe. Never raises."""
    out = []
    for it in items or []:
        t = str(it or "").strip().rstrip(".").replace("'", "\u2019")
        if (not t or len(t) > ITEM_MAX or _BANNED.search(t) or _EMOJI.search(t) or "?" in t
                or grounding.mentions(t)["planets"] or len(out) >= 3):
            continue
        out.append(t[0].lower() + t[1:] if not t[:2].isupper() else t)
    return out


def _mood_rule(checkin):
    m = (checkin or {}).get("mood")
    if m and int(m) <= 4:
        return ("Yesterday was hard for them. Be gentle today: no teasing, no "
                "call-out, just one kind, specific thing to do.")
    return "Teasing is welcome if it lands as affection."


def _voice():
    try:
        return _VOICE.read_text()
    except OSError:
        return ""


def _ask(client, messages):
    """(parsed JSON, raw text). Thinking is off: this is a 110-character line,
    and with thinking on the small model spent the whole token budget thinking
    and returned no text at all (eval 2026-12-04: 0 of 20 lines)."""
    r = client.messages.create(
        model=MODEL, max_tokens=400, thinking=models.no_thinking(MODEL),
        output_config={"format": {"type": "json_schema", "schema": SCHEMA}},
        messages=messages)
    raw = next((b.text for b in r.content if b.type == "text"), "")
    return json.loads(raw), raw


def generate(natal, headlines, why, tone, *, name=None, checkin=None, recent=(), ends=None,
             client=None):
    """{"text", "yes", "no"} written for her, or None. Never raises."""
    if client is None:
        if not os.environ.get("ANTHROPIC_API_KEY"):
            return None
        try:
            import anthropic
            client = anthropic.Anthropic(timeout=TIMEOUT_S, max_retries=0)
        except Exception:
            return None
    fact_text = facts(natal, headlines, why, name, checkin, ends)
    prompt = PROMPT.format(
        voice=_voice(), max_chars=MAX_CHARS, mood_rule=_mood_rule(checkin),
        tone_name=tone, tone_note=TONE_NOTE.get(tone, ""), facts=fact_text,
        recent="\n".join(f"- {r}" for r in list(recent)[:12]) or "- none yet")
    messages = [{"role": "user", "content": prompt}]
    started = time.monotonic()
    for attempt in range(1 + RETRIES):
        try:
            data, raw = _ask(client, messages)
        except Exception as e:
            from app import log
            log.emit("dayline.failed", level="warn", error=type(e).__name__)
            return None
        line = (data.get("line") or "").strip().replace("'", "’")
        ok, reason = check(line, fact_text, recent)
        if (ok or reason not in FIXABLE or attempt == RETRIES
                or time.monotonic() - started > RETRY_BUDGET_S):
            break
        # One more go, told exactly what was wrong. Cheaper than the library
        # line it would otherwise fall back to, and the gate still decides.
        messages = messages + [{"role": "assistant", "content": raw},
                               {"role": "user", "content": FIX_NOTE[reason].format(
                                   n=len(line), max_chars=MAX_CHARS)}]
    if not ok:
        from app import log
        log.emit("dayline.rejected", level="warn", reason=reason)
        return None
    yes, no = clean_items(data.get("yes")), clean_items(data.get("no"))
    out = {"text": line}
    if len(yes) >= 2 and len(no) >= 2:      # a list of one reads as a glitch
        out["yes"], out["no"] = yes, no
    return out
