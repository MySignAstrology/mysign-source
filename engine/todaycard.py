"""
The Today card in copy arm v4 (engine/experiment.py): a line, a short read of
the person behind it, and the next date worth waiting for.

Three things are the code's and never the model's: the reason under the line
(engine/lines.py), when today's transit lets go, and the next date, both from
engine/ahead.py. The model is told the date and writes what follows it, and the
code puts the two together, so a card can't show a date that isn't in the sky.

What it may say about the future is the point of this arm, and the limit of it:
the date is astronomy, the theme is a reading, and the event belongs to the
reader. `check_next` holds that line. It drops anything that promises a person,
money, a job or a meeting, or says what somebody else will do.

The line is the whole notification, so it is short and there are four drafts of
it. The model names the strongest, and the first one that passes the gate
(engine/dayline.check, and `check_line` here) is the day's line, starting from
that one. If none passes there is no card and the library line stands. If only the read or the next date fails,
the card goes out without that part: the line is complete on its own.
"""
import json
import os
import pathlib
import re
import time

from engine import ahead, dayline, grounding, models

MODEL = models.TODAY
TIMEOUT_S = 12.0
RETRY_BUDGET_S = 7.0        # no second try once this much time has gone
READ_MIN, READ_MAX = 80, 420
NEXT_MAX = 150
LINE_AIM, LINE_MAX = 60, 70     # what the model is told, and what is let through
DRAFTS = 4
_RULES = pathlib.Path(__file__).parent.parent / "prompts" / "today-v4.md"

_S = {"type": "string"}
SCHEMA = {"type": "object",
          "properties": {"drafts": {"type": "array", "items": _S}, "best": _S, "read": _S, "next": _S},
          "required": ["drafts", "best", "read", "next"], "additionalProperties": False}

# What kind of line it is, dealt by the day for the same reason as SHAPES. The
# five are what people were seen sharing: accused, let off, dared, seen, puzzled.
HOOKS = (
    "a call-out: the thing they do and hope nobody has noticed, said to their face, fondly.",
    "a let-off: catch them overdoing something for other people, and make it so funny they put it down. "
    "Show the act; never open with \"You can\", \"Stop\" or \"You’re allowed\".",
    "a dare: one small brave thing with people in it. Never a chore.",
    "a compliment hidden in one exact thing they did, so exact it is slightly uncomfortable.",
    "odd: an oddly specific true thing about them, said with a straight face. Clear, never a riddle.",
)
# The register, from the lines blind readers liked best. Never sent as written:
# read_card drops a copy.
EXAMPLES = (
    "You’ve won this argument alone eleven times.",
    "You asked for advice. You wanted applause.",
    "You said just a quick hello forty minutes ago.",
    "You had every reason to turn bitter. You got funny.",
    "You were going to quit until someone agreed with you.",
    "You made everyone comfortable and sat on the bad chair.",
    "You’ve asked four people. You liked the second answer.",
    "Stop rescuing people who are on a salary.",
)
KIND_HOOK = "kind: one small good thing they did that nobody thanked them for. No teasing, nothing to do."

# Readers noticed the same shape by the third morning, so the shape is dealt by
# the day, never left to the model.
SHAPES = (
    "Catch them mid-scene: open the read on what they are doing while someone else talks.",
    "Tell them something good about themselves and leave it there, with no sting and no price.",
    "Open the read on one short thing they say out loud, in quotation marks, and mean. Then what it does to the room.",
    "Tell it from the other person's side: what that person sees, and what they miss.",
    "Name the thing they want and haven't told anyone. Plain and a little tender. No joke.",
    "Funny and blunt: a habit of theirs, described exactly, by someone who loves them for it.",
    "Two things they want at once, and the moment where both show up.",
)
# Who else is in it. Five against seven shapes: the pair comes round every 35 days.
SCENES = ("a friend", "someone they like or love", "somebody at work", "their family",
          "someone they have only just met")

PROMPT = """{rules}

THE TASK
Write today's card in My Sign for one person:
- "drafts": {drafts} different versions of today's line. The line is their whole
  morning notification, and the thing they screenshot and send to a friend. Each
  is {max_chars} characters at most, about 10 words: one sentence, or two very
  short ones, ending in a full stop. It drops the thing that is most true of
  them today because of the transit, and stops. It never explains itself, gives
  a reason or adds advice: the read does that.
  Catch one small, slightly embarrassing thing they did or always do: something
  a camera could film. Not a trait ("you make people feel at ease"), the act that
  gives the trait away. Then stop. A second sentence is only for the turn. It has
  to be clear in two seconds to someone half awake who knows nothing else: no
  riddle, no "it", "them", "here" or "in there" that isn't obvious, no slogan, no
  general praise, nothing about being good with strangers. It never tells them to
  give in, keep quiet, forgive or test someone.
  It is safe to read on the worst day of someone's year. The four are about four different acts. The register, from lines people liked (never
  reuse one, or its idea):
{examples}
  No planet, sign, house or aspect words. No question marks and no quotation
  marks. Don't start with "Today". Anyone nearby can read a lock screen, so
  never hint at how yesterday went or at anything they wrote. Never about looks,
  weight, worth, money or being unloved, and never a warning.
  Today's line is {hook}
- "best": the one draft you would send, copied exactly. Pick the one a
  friend would answer with "that is so you": clear at once, exact, and funny or
  kind. If you have to think about what a draft means, it isn't the one.
- "read": 45 to 65 words, the way a friend talks. It is what the line meant. Two thirds is about them and
  the people around them. Then one plain sentence of reason, naming the planet
  and what of theirs it is touching, without the words trine, square, sextile,
  opposite, conjunct, natal or transit, and without house numbers.{lifts}
- "next": {next_rule}

How to build it today: {shape} The other person in the read is {scene};
the line doesn't have to mention them. American spelling and words throughout.
Nearly every card falls into "people see you calm, and inside you feel something
else". That idea is used up. Find what else is true of this chart.
{mood_rule}

FACTS
{facts}

THEIR RECENT LINES (don't repeat these ideas or their shape)
{recent}"""

NEXT_RULE = """the end of a sentence that begins "Around {date}, ". Write only what
  comes after those words, 8 to 22 words, starting in lower case and ending in a
  full stop. It is about {theme} Say what THEY stop doing, start wanting or no
  longer have patience for, with nerve, as if you already know. No other date,
  no planet, no advice. Never a person, money, a job or a meeting that arrives,
  and never what someone else will do."""

# What each slow planet does when it arrives (docs/copy-experiment.md).
MOVER = {"Jupiter": "more of something, and too much of it if they let it",
         "Saturn": "the end of an excuse, and being taken seriously",
         "Uranus": "a sudden no, a new taste, the plan nobody saw coming",
         "Neptune": "a crush on an idea, and the edges going soft",
         "Pluto": "the thing they can no longer un-know"}
POINT = {"Sun": "who they are", "Moon": "what they need", "Mercury": "what they say",
         "Venus": "what they love and how they want to be wanted", "Mars": "their nerve and temper",
         "Ascendant": "how people meet them", "Midheaven": "what they are known for",
         "Saturn": "growing into their own authority, which comes round once in about 29 years"}

FEEL = {"conjunction": "It lands head-on.", "trine": "It comes naturally, so be glad about it.",
        "square": "It comes with friction, so don't make it sound easy.",
        "opposition": "It pulls them two ways, so don't make it sound easy."}
NAMES = {"Ascendant": "rising sign"}

_MONTH = "|".join(ahead.MONTHS)
_DATE = re.compile(rf"\b(?:(?:early|mid|late)[ -])?(?:{_MONTH})\b(?:\s+\d{{1,2}}(?:st|nd|rd|th)?\b)?"
                   rf"|\b\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?(?:{_MONTH})\b")
# "may" the verb and "march" the verb are lower case, so the match is cased.
_ASPECT = re.compile(r"\b(trine|sextile|square[sd]?|squaring|oppos\w+|conjunct\w*|natal|transit\w*|"
                     r"\d+(?:st|nd|rd|th) house)\b", re.I)
_PROMISE = re.compile(
    r"\b(money|cash|salary|pay ?rise|raise|promotion|promoted|hired|job offer|offer|windfall|lottery|"
    r"rich|proposal|proposes?|engaged|wedding|married|soulmate|the one|pregnan\w*|"
    r"come[s]? back|returns? to you|new (?:love|partner|relationship|job|person)|"
    r"you(?:['’]ll| will)? (?:meet|win|inherit|land|receive|fall in love|find (?:love|someone)))\b", re.I)
_OTHERS = re.compile(
    r"\b(they|someone|somebody|everyone|people|your (?:ex|boss|partner|crush|friends?|family|mother|father))"
    r"(?:\s+(?!you\b\s+(?:stop|start|say|want))[\w’']+){0,3}?(?:['’]ll|\s+will|\s+(?:is|are) going to|\s+finally)\b"
    r"|\b(?:calls?|texts?|writes?|messages?) you\b", re.I)
# A line with no read beside it has nothing to soften it.
_CRUEL = re.compile(
    r"\b(ugly|fat|skinny|weight|loser|pathetic|worthless|useless|unlov\w+|hopeless|stupid|crazy|insane|"
    r"(?:no ?body|no one) (?:\w+ )?(?:likes?|loves?|wants?|cares?)|(?:hates?|sick of|tired of) you)\b", re.I)
_FEAR = re.compile(r"\b(beware|careful|warning|watch out|danger\w*|brace yourself|something bad|regret (?:it|this)|"
                   r"before it['’]?s too late)\b", re.I)
_SOFT = re.compile(r"\b(easier|louder|lighter|softer|gentler)\b", re.I)

FIX = {"too long": "\"{part}\" is too long. Keep it under {max} characters: cut, don't squeeze.",
       "too short": "\"{part}\" is too short. Give it one recognisable moment.",
       "no ending": "End \"{part}\" with a full stop.",
       "format": "No question marks, hashtags or emoji in \"{part}\", and no quotation marks in the line.",
       "ai reversal": "Drop the \"not X, Y\" shape in \"{part}\"; say the one thing plainly.",
       "gendered": "Nobody in \"{part}\" has a gender: they, them, their.",
       "sky first": "Start \"{part}\" with them, not the sky.",
       "jargon": "Say \"{part}\" without aspect words or house numbers.",
       "date": "The only dates \"{part}\" may name are the ones in the facts, and \"next\" names none.",
       "invented day": "Don't name a weekday in \"{part}\".",
       "soft": "\"{part}\" is soothing. Say what they do, not that things get easier or louder."}


def _dates_ok(text, fact_text):
    return all(m.group(0) in fact_text for m in _DATE.finditer(text))


def _common(t, fact_text):
    if dayline._EMOJI.search(t) or "#" in t or "?" in t:
        return "format"
    if t[-1] not in ".!”\"":
        return "no ending"
    if dayline._BANNED.search(t):
        return "banned word"
    if dayline._SUN_SIGN_TRAIT.search(t):
        return "sun-sign stereotype"
    if dayline._AI_TELL.search(t):
        return "ai reversal"
    if dayline._GENDER.search(t):
        return "gendered"
    if dayline._DAY.search(t):
        return "invented day"
    return ""


def check_line(text, fact_text, recent=()):
    """Why this can't be the day's line, or ""."""
    t = (text or "").strip()
    if len(t) > LINE_MAX:
        return "too long"
    ok, reason = dayline.check(t, fact_text, recent)
    if not ok:
        return reason
    if _CRUEL.search(t):
        return "cruel"
    if _FEAR.search(t):
        return "fear"
    if _ASPECT.search(t) or grounding.mentions(t)["planets"]:
        return "jargon"
    return "" if _dates_ok(t, fact_text) else "date"


def check_read(text, fact_text):
    """Why this read can't be shown, or ""."""
    t = (text or "").strip()
    if len(t) < READ_MIN:
        return "too short"
    if len(t) > READ_MAX:
        return "too long"
    bad = _common(t.replace("?”", "”").replace('?"', '"'), fact_text)   # they may ask, aloud
    if bad:
        return bad
    if _ASPECT.search(t):
        return "jargon"
    if not _dates_ok(t, fact_text):
        return "date"
    if not grounding.check(t, fact_text)[0]:
        return "ungrounded"
    return "sky first" if dayline._SKY_FIRST.search(t) else ""


def check_next(text, fact_text):
    """Why this can't follow the date, or "". The event stays theirs."""
    t = (text or "").strip()
    if len(t) < 15:
        return "too short"
    if len(t) > NEXT_MAX:
        return "too long"
    if _PROMISE.search(t) or _OTHERS.search(t):
        return "promise"
    bad = _common(t, fact_text)
    if bad:
        return bad
    if _DATE.search(t):
        return "date"
    if _ASPECT.search(t) or grounding.mentions(t)["planets"] or grounding.mentions(t)["signs"]:
        return "jargon"
    return "soft" if _SOFT.search(t) else ""


def _client():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    try:
        import anthropic
        return anthropic.Anthropic(timeout=TIMEOUT_S, max_retries=0)
    except Exception:
        return None


def brief(natal, headlines, why, day, *, name=None, checkin=None, recent=(), uid=""):
    """(prompt, fact text, the next date or None) for one person and one day."""
    low = bool((checkin or {}).get("mood")) and int(checkin["mood"]) <= 4
    known = natal.get("time_known", True)
    ends = ahead.ends(headlines[0], natal, day) if headlines else None
    until = ahead.say(ends, known) if ends and ends > day else None
    # A hard yesterday gets a kind card, not a countdown.
    nxt = None if low else ahead.pick(natal, day, headlines)
    facts = dayline.facts(natal, headlines, why, name, checkin, until)
    lifts = (f"\n  End that sentence, or follow it, with when it lifts: {until}." if until else
             "\n  Don't say when it ends.")
    if nxt:
        nxt = {**nxt, "when": ahead.say(nxt["date"], known)}
        theme = f"{POINT[nxt['natal']]}: {MOVER[nxt['transit']]}. {FEEL[nxt['aspect']]}"
        rule = NEXT_RULE.format(date=nxt["when"], theme=theme)
    else:
        rule = "an empty string."
    shape = ("Kind and plain. One small true thing about them, and nothing to fix." if low else
             SHAPES[(day.toordinal() + sum(map(ord, uid or ""))) % len(SHAPES)])
    n = day.toordinal() + sum(map(ord, uid or ""))
    # Five hooks and five scenes: the extra step stops them moving in pairs.
    hook = KIND_HOOK if low else HOOKS[(n + n // 5) % len(HOOKS)]
    prompt = PROMPT.format(
        rules=_RULES.read_text().strip(), max_chars=LINE_AIM, drafts=DRAFTS,
        examples="\n".join(f"  - {e}" for e in EXAMPLES), hook=hook, lifts=lifts,
        next_rule=rule, shape=shape, scene=SCENES[n % len(SCENES)], mood_rule=dayline._mood_rule(checkin), facts=facts,
        recent="\n".join(f"- {r}" for r in list(recent)[:12]) or "- none yet")
    return prompt, facts, nxt


def read_card(data, fact_text, nxt, recent=()):
    """(card or None, [(part, reason)]) from what the model returned."""
    def clean(v):
        return str(v or "").strip().replace("'", "’")
    got = {k: clean(data.get(k)) for k in ("read", "next")}
    bad, line, why_not = [], None, []
    for t in [clean(data.get("best")), *map(clean, data.get("drafts") or [])]:
        reason = check_line(t, fact_text, (*recent, *EXAMPLES))
        if not reason:
            line = t
            break
        why_not.append(reason)
    if line is None:
        # One that a note can't fix (a frightening or invented one) speaks for all.
        bad.append(("line", next((r for r in why_not if r not in FIX), why_not[0])))
    reason = check_read(got["read"], fact_text)
    if reason:
        bad.append(("read", reason))
    if nxt:
        reason = check_next(got["next"], fact_text)
        if reason:
            bad.append(("next", reason))
    failed = {part for part, _r in bad}
    if "line" in failed:
        return None, bad
    out = {"text": line}
    if "read" not in failed:
        out["read"] = got["read"]
    if nxt and "next" not in failed:
        body = got["next"][0].lower() + got["next"][1:] if not re.match(r"I\b", got["next"]) else got["next"]
        out["next"] = {"when": f"Around {nxt['when']}", "text": body, "date": nxt["date"].isoformat(),
                       "why": f"{nxt['transit']} reaches your {NAMES.get(nxt['natal'], nxt['natal'])}"}
    return out, bad


def generate(natal, headlines, why, day, *, name=None, checkin=None, recent=(), uid="", client=None):
    """The card, or None for the library line. Never raises."""
    from app import log
    client = client or _client()
    if client is None:
        return None
    best, bad = None, []
    try:
        prompt, facts, nxt = brief(natal, headlines, why, day, name=name, checkin=checkin,
                                   recent=recent, uid=uid)
        messages = [{"role": "user", "content": prompt}]
        started = time.monotonic()
        for _try in range(2):
            r = client.messages.create(
                model=MODEL, max_tokens=700, thinking=models.no_thinking(MODEL),
                output_config={"format": {"type": "json_schema", "schema": SCHEMA}}, messages=messages)
            raw = next((b.text for b in r.content if b.type == "text"), "")
            card, bad = read_card(json.loads(raw), facts, nxt, recent)
            if card and (best is None or len(card) > len(best)):
                best = card
            # As in engine/dayline.py: a safety or grounding failure is never
            # sent back for another try, only the slips a note can fix.
            if not bad or any(why_ not in FIX for _p, why_ in bad) \
                    or time.monotonic() - started > RETRY_BUDGET_S:
                break
            notes = [FIX[why_].format(part="best\" and every one of \"drafts" if p == "line" else p,
                                      max={"line": LINE_AIM, "read": READ_MAX}.get(p, NEXT_MAX))
                     for p, why_ in bad]
            messages = messages + [{"role": "assistant", "content": raw},
                                   {"role": "user", "content": " ".join(notes) + " Same JSON."}]
    except Exception as e:
        # The status tells a bad request (ours to fix) from a busy model.
        log.emit("todaycard.failed", level="warn", error=type(e).__name__,
                 status=getattr(e, "status_code", None))
        return best
    if bad:
        log.emit("todaycard.trimmed" if best else "todaycard.rejected", level="warn",
                 reasons=[f"{p}:{w}" for p, w in bad])
    return best
