"""
The compatibility read people actually want: the two of them, told like gossip
from a friend who happens to know both charts.

engine/compat.py does the measuring — themes, contacts, the composite, house
overlays, what the sky is doing to the pair right now — and that stays as the
full breakdown underneath. This turns it into something fun to read: a one-line
verdict, the dynamic, who texts first, how they fight, what they give each
other, a date idea. Every line carries a "because" naming placements from one
or both charts, and the grounding check drops any line that invents one.

It reads a friendship as a friendship and a coworker as a coworker: the
relationship kind is in the facts, and the prompt switches register on it.
"""
import json
import os
import re

from engine import compat, grounding, models, partial, readgate
from engine import interpret as I

MODEL = models.READING

SECTIONS = [
    ("chemistry", "The chemistry"),
    ("talk", "How you talk (and text)"),
    ("fights", "How you fight"),
    ("give", "What you give each other"),
    ("hard", "Where it gets hard"),
    ("long_game", "The long game"),
    ("date", "Your perfect date"),
]
PLATONIC_TITLES = {"chemistry": "The spark", "date": "Best thing to do together",
                   "long_game": "Where this goes"}

_ITEM = {"type": "object", "properties": {"text": {"type": "string"},
                                           "because": {"type": "string"}},
         "required": ["text", "because"], "additionalProperties": False}
SCHEMA = {
    "type": "object",
    "properties": {"headline": {"type": "string"}, "dynamic": {"type": "string"},
                   **{k: _ITEM for k, _t in SECTIONS},
                   "green_flags": {"type": "array", "items": _ITEM},
                   "watch_outs": {"type": "array", "items": _ITEM}},
    "required": ["headline", "dynamic", *[k for k, _t in SECTIONS], "green_flags", "watch_outs"],
    "additionalProperties": False,
}

PROMPT = """You write the compatibility read in My Sign, an astrology app for
women 18–34. She has added {name} and wants to know what the two of them are
like together. Make it fun — the read she sends to the group chat — and make it
specific enough that it could only be about these two charts.

Voice: a perceptive, funny friend who knows both of them. Concrete behaviour
("you'll send a voice note, {name} will reply with a thumbs-up and mean it
warmly"), not abstractions. Address her as "you" and {name} by name. Short
sentences. Warm, a little cheeky. No therapy-speak, no "the universe", no emoji.

Fields:
- headline: the two of you in one line, under 12 words.
- dynamic: two or three sentences on what this pairing is mostly about.
- chemistry, talk, fights, give, hard, long_game, date: one to three sentences
  each. "date" is one specific idea that suits both charts.
- green_flags, watch_outs: three each, one short sentence each.
- every "because" names the placements behind the line, with whose they are:
  "your Venus in Aries, {name}'s Mars in Leo", "composite Sun in Taurus".

The relationship kind is in the facts. If it is not romantic, keep everything
platonic: "chemistry" is the spark between friends or colleagues, "date" is the
best thing to do together, and never imply romance.

Rules, no exceptions:
- Use ONLY the facts below. Every planet, sign, house and aspect you mention must
  be in them, and must belong to the person you say it belongs to.
- If a fact depends on a birth time or there is a CAVEAT, don't present it as certain.
- Never tell her to leave, stay, or end anything. Describe the dynamic; don't
  grade the person. A middling score is an ordinary pair.

FACTS
{facts}"""


def _voice_block(*files):
    import pathlib
    d = pathlib.Path(__file__).parent.parent / "prompts"
    text = "\n\n".join((d / f).read_text() for f in files or ("voice.md",))
    return text.replace("{", "{{").replace("}", "}}")

# The rewrite (copy arm v3): the relationship read leads with how the two of
# them actually behave together, the format people forward (docs/voice-plan.md).
PROMPT_V3 = """You write the compatibility read in My Sign, an astrology app for
adults. They have added {name} and want to know what the two of them are like
together. This is the read they send to {name}, or to the group chat. It has to
be specific enough that it could only be about these two charts.

""" + _voice_block() + """

How this read works:
- Address them as "you" and {name} by name. Never assume genders or
  pronouns for {name}: use the name.
- headline: how the two of you actually behave together, in one line under 12
  words, a picture, not a grade ("you plan the trip, {name} books it at 2am").
- dynamic: two or three sentences, 50 words at most, naming the main pull and
  the main friction.
- chemistry, talk, fights, give, hard, long_game, date: one to three sentences
  each, 45 words at most. Each opens on a concrete behavior, then the reason.
  "date" is one specific idea that suits both charts.
- green_flags, watch_outs: three each, one short sentence each.
- every "because" names the placements behind the line, with whose they are:
  "your Venus in Aries, {name}'s Mars in Leo", "composite Sun in Taurus".

The relationship kind is in the facts. If it is not romantic, keep everything
platonic: "chemistry" is the spark between friends or colleagues, "date" is
the best thing to do together, and never imply romance.

Rules, no exceptions:
- Use ONLY the facts below. Every planet, sign, house and aspect you mention
  must be in them, and must belong to the person you say it belongs to.
- If a fact depends on a birth time or there is a CAVEAT, don't present it as
  certain.
- Never tell them to leave, stay, or end anything. Describe the dynamic; don't
  grade the person. A middling score is an ordinary pair.

FACTS
{facts}"""


# Copy arm v4: v3's voice with prompts/voice-v4.md on top. Written to be fair to
# both of them, because the other person reads it too.
PROMPT_V4 = _voice_block("voice.md", "voice-v4.md") + """

##### THE TASK
Write the compatibility read in My Sign for the reader ("you") about {name}
(always {name} or "they": you don't know their gender).
- headline: under 12 words, about the pair, funny because true, something either
  of them would send to the other.
- dynamic: 40 words at most: what each switches on in the other.
- chemistry, talk, fights, give, hard, long_game, date: 12 to 35 words each,
  uneven on purpose. fights: the actual argument, who says what. give: the
  kindest true thing about each of them, one they would screenshot. date: one
  specific plan that suits both.
- green_flags, watch_outs: three each, one short sentence each.
- every "because" names the placements behind the line and whose each one is:
  "your Venus in Aries, {name}'s Mars in Leo".
- Fair to both: {name} will read this. Never make one of them the problem.

The relationship kind is in the facts. If it is not romantic, keep everything
platonic: "chemistry" is the spark between friends or colleagues, "date" is the
best thing to do together, and never imply romance.

Rules, no exceptions:
- Use ONLY the facts below. Every planet, sign, house and aspect must be in them
  and belong to the person you say it belongs to.
- WHO DOES WHAT matters. Where a fact says who acts and who feels it, keep it
  that way round: never hand one person the other's part.
- A fact marked "shared by most people their age" is background. Never build a
  section or the headline on it.
- If a fact depends on a birth time or there is a CAVEAT, don't present it as
  certain.
- No score, no grade, no verdict on whether they should be together, and never
  tell anyone to leave, stay or end anything.
- Never predict a breakup, a wedding, a baby or what {name} will do.

FACTS
{facts}"""


def prompt_for(voice):
    return {"v3": PROMPT_V3, "v4": PROMPT_V4}.get(voice, PROMPT)



def _person_lines(owner, chart, time_known):
    L, unsure = [], I.unsure_signs(chart, time_known)
    for planet in ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn"):
        p = chart["planets"].get(planet)
        if p and planet not in unsure:
            L.append(f"{owner} {planet} in {p['sign']}")
    if time_known:
        L.append(f"{owner} rising sign {chart['angles']['Ascendant']['sign']}")
    return L


# Slowest last. In a contact the slower planet's owner is the one doing it and
# the faster one's owner feels it: their Saturn on your Sun is them steadying
# you. The reads got this backwards when they were left to work it out.
_PACE = ("Moon", "Mercury", "Venus", "Sun", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto")
_SCORE_TALK = re.compile(r"\s[^.]*\bscores? \d+[^.]*\.")
_GENERATION = {"Uranus", "Neptune", "Pluto"}
_BACKGROUND = _GENERATION | {"Jupiter", "Saturn", "North Node", "TrueNode", "Chiron"}


def _contact_v4(c, name):
    """One contact as a fact with its direction, or None when both ends are
    slow and it says nothing about these two that isn't true of their year."""
    a, b = c["yours"], c["theirs"]
    if a in _BACKGROUND and b in _BACKGROUND:
        return None
    line = f"    {c['text']} ({c['orb']}°, {c['certainty']}): {c['meaning']}"
    if a in _PACE and b in _PACE and max(_PACE.index(a), _PACE.index(b)) >= _PACE.index("Mars") and a != b:
        mine_acts = _PACE.index(a) > _PACE.index(b)
        line += (f" Here you act and {name} feels it." if mine_acts
                 else f" Here {name} acts and you feel it.")
    if {a, b} & _GENERATION:
        line += " (shared by most people their age)"
    return line


def _facts_v4(report, name):
    """compat.facts_for_model without the score and its band, which a read
    repeats as a verdict, and with each contact's direction spelled out."""
    L = [f"PERSON: {name} ({report['score']['kind']})", "THEMES (strongest first):"]
    for t in report["themes"][:7]:
        lines = [x for x in (_contact_v4(c, name) for c in t["contacts"][:3]) if x]
        if lines:
            L += [f"  {t['title']}, {t['tone'] or 'mixed'}"] + lines
    skip = ("PERSON:", "SCORE:", "DIMENSIONS:", "THEMES", "  ")
    rest = compat.facts_for_model(report, name).splitlines()
    kept = [x for x in rest if not x.startswith(skip) or x.startswith("  Moon in")]
    return "\n".join(L + [_SCORE_TALK.sub("", x) for x in kept])


def facts(report, name, mine, theirs, my_time_known, their_time_known, voice="v2"):
    """The measured report plus both people's own placements, one per line."""
    L = [_facts_v4(report, name) if voice == "v4" else compat.facts_for_model(report, name)]
    L += ["HER PLACEMENTS:"] + _person_lines("your", mine, my_time_known)
    L += [f"{name.upper()}'S PLACEMENTS:"] + _person_lines(f"{name}'s", theirs, their_time_known)
    return "\n".join(L)


def _gated(text, quiet=False):
    """v4's extra gate: logged by reason, never with the words."""
    why = readgate.problem(text, pair=True)
    if why and not quiet:
        from app import log
        log.emit("compat_fun.gated", level="warn", reason=why)
    return why


def _clean(out, fact_text, voice="v2", quiet=False):
    dropped = []

    def ok(text):
        good, bad = grounding.check(text, fact_text)
        if not good:
            dropped.extend(bad)
        return good and not (voice == "v4" and _gated(text, quiet))

    for k, _t in SECTIONS:
        if out[k] and not ok(f"{out[k]['text']} {out[k]['because']}"):
            out[k] = None
    for k in ("green_flags", "watch_outs"):
        out[k] = [i for i in out[k] if ok(f"{i['text']} {i['because']}")][:3]
    for k in ("headline", "dynamic"):
        if out[k] and not ok(out[k]):
            out[k] = None
    return out, dropped


# She writes in Spanish: the read is for her, so it is in Spanish. Planet and
# sign names stay English in the JSON grounding check, so only the prose moves.
LANG_NOTE = {"es": "\n\nWrite every field in Spanish (Latin American, tú). Keep it natural, not translated."}


def generate(report, name, mine, theirs, my_time_known, their_time_known, client=None,
             lang="en", voice="v2", on_part=None):
    """The written pair read, or None. `on_part` is called with the read so far,
    in the same shape, as each part of it lands and passes the checks."""
    if client is None:
        if not os.environ.get("ANTHROPIC_API_KEY"):
            return None
        import anthropic
        client = anthropic.Anthropic()
    fact_text = facts(report, name, mine, theirs, my_time_known, their_time_known, voice)
    prompt = (prompt_for(voice).format(name=name, facts=fact_text)
              + LANG_NOTE.get(lang, ""))

    def show(got):
        part = {k: got.get(k) for k in SCHEMA["properties"]}
        for k in ("green_flags", "watch_outs"):
            part[k] = part[k] or []
        on_part(shape(_clean(part, fact_text, voice, quiet=True)[0], report))

    def ask(more=(), on_text=None):
        """The model's JSON text, or None for anything but a clean finish."""
        try:
            return partial.text(
                client, on_text, model=MODEL, max_tokens=16000,
                thinking={"type": "adaptive"},
                output_config={"effort": "medium",
                               "format": {"type": "json_schema", "schema": SCHEMA}},
                messages=[{"role": "user", "content": prompt}, *more])
        except Exception as e:
            from app import log
            log.error("compat_fun.failed", exc=e)
            return None

    raw = ask(on_text=partial.watcher(show) if on_part else None)
    try:
        out = json.loads(raw or "")
    except ValueError:
        return None
    if voice == "v4":
        out = readgate.repair(out, ask, raw, pair=True)
    out, dropped = _clean(out, fact_text, voice)
    if dropped:
        from app import log
        log.emit("compat_fun.ungrounded", level="error", claims=dropped[:5])
    try:
        from engine import accuracy
        accuracy.record_outcome(not dropped, dropped, "compatibility", withheld=bool(dropped))
    except Exception:
        pass
    return shape(out, report) if out.get("headline") else None


def shape(out, report):
    platonic = report["score"]["kind"] != "romantic"
    sections = []
    for k, title in SECTIONS:
        if out.get(k):
            sections.append({"key": k, "title": PLATONIC_TITLES.get(k, title) if platonic else title,
                             **out[k]})
    return {"headline": out.get("headline"), "dynamic": out.get("dynamic"),
            "sections": sections, "green_flags": out.get("green_flags") or [],
            "watch_outs": out.get("watch_outs") or []}


# v4's fallback headline: what the two of you do, by the strongest theme. The
# older one opened on the band ("Effortful: this one is mostly about…"), a grade
# on somebody's relationship before a word about it.
HEADLINE = {
    "fate": "You two keep ending up in each other's plans.",
    "healing": "You find each other's sore spots, and you're careful with them.",
    "intensity": "Small talk doesn't survive you two.",
    "commitment": "One of you brings the plan, and you both keep it.",
    "excitement": "Neither of you knows how the evening ends.",
    "idealism": "You each see the best version of the other.",
    "growth": "You talk each other into bigger things.",
    "attraction": "One of you walks in and the other sits up.",
    "affection": "You're kinder to each other than you let on.",
    "emotional": "You can tell how the other one is from the doorway.",
    "communication": "You two could argue about a menu and enjoy it.",
    "identity": "You get each other faster than most people do.",
}
HEADLINE_CHARGED = {
    "fate": "You pull each other off course, and neither of you minds much.",
    "commitment": "One of you is ready and one of you is checking the small print.",
    "excitement": "One of you wants a plan. The other is the reason it changed.",
    "attraction": "You two can flirt and argue in the same sentence.",
    "affection": "You both mean it kindly, in two different languages.",
    "emotional": "One of you needs to talk now. The other needs an hour.",
    "communication": "You finish each other's sentences, wrongly, with confidence.",
    "identity": "Two strong opinions, one table.",
}


def fallback(report, name, voice="v2"):
    """Demo mode: the same shape from the measured report's own wording."""
    sc, themes = report["score"], report["themes"]
    top = themes[0] if themes else None
    comp = report["composite"]
    out = {
        "headline": f"{sc['band'].capitalize()}: this one is mostly about {top['title'].lower()}." if top
                    else f"{sc['band'].capitalize()}.",
        "dynamic": (f"Together you read like {'an' if comp['signs']['Sun'][0] in 'AEIOU' else 'a'} "
                    f"{comp['signs']['Sun']} — {comp['sun'][0].lower()}{comp['sun'][1:]}"),
        "green_flags": [], "watch_outs": [],
    }
    if voice == "v4":
        t = next((t for t in themes if t["contacts"]), None)
        out["headline"] = ((HEADLINE_CHARGED.get(t["key"]) if t.get("tone") == "charged" else None)
                           or HEADLINE.get(t["key"])) if t else "You two are still working each other out."
    # Sorted by each contact's own aspect, not its theme's tone: a "flowing"
    # theme can still lead with an opposition, and "One of you can come across
    # as critical" must never be listed as a green flag.
    HARD = {"square", "opposition"}
    by_tone = {"flowing": [], "charged": []}
    for t in themes:
        if t["contacts"]:
            c = t["contacts"][0]
            item = {"text": c["meaning"][0].upper() + c["meaning"][1:], "because": c["text"]}
            hard = c.get("aspect") in HARD or (c.get("aspect") not in {"trine", "sextile"}
                                               and t.get("tone") == "charged")
            by_tone["charged" if hard else "flowing"].append(item)
    out["give"] = by_tone["flowing"][0] if by_tone["flowing"] else None
    out["hard"] = by_tone["charged"][0] if by_tone["charged"] else None
    out["long_game"] = {"text": comp["sun"], "because": f"composite Sun in {comp['signs']['Sun']}"}
    for k, _t in SECTIONS:
        out.setdefault(k, None)
    out["green_flags"] = by_tone["flowing"][1:4]
    out["watch_outs"] = by_tone["charged"][1:4]
    return shape(out, report)
