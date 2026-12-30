"""
The personality read: who she is, said the way a sharp friend would say it.

This is the part people screenshot. It reads like a person who knows her —
short, a little cheeky, specific — not like a table of placements. But every
line still comes from her actual chart, and each one carries a "because" naming
the placement behind it. That is the difference from apps that write the same
paragraph for every Scorpio: two people with the same Sun get different reads,
because their Moon, rising, Venus and Mars are different, and we say which.

One model call writes it from computed facts, as structured JSON. The grounding
check (engine/grounding.py) runs on every line; a line that names a placement
she doesn't have is dropped, not shown. Without a model — demo mode, or a
failed call — the authored fallback builds the same shape from the corpus.
"""
import json
import os

from engine import classical, corpus, glossary, grounding, models, partial, personal, readgate
from engine import interpret as I

MODEL = models.READING

SECTIONS = [
    ("superpower", "Your superpower"),
    ("toxic_trait", "Your toxic trait"),
    ("in_love", "In love"),
    ("when_mad", "When you're mad"),
    ("at_work", "At work"),
    ("misread", "What people get wrong about you"),
    ("needs", "What you actually need"),
]

_ITEM = {"type": "object", "properties": {"text": {"type": "string"},
                                           "because": {"type": "string"}},
         "required": ["text", "because"], "additionalProperties": False}

SCHEMA = {
    "type": "object",
    "properties": {
        "tagline": {"type": "string"},
        "vibe": {"type": "string"},
        **{k: _ITEM for k, _t in SECTIONS},
        "green_flags": {"type": "array", "items": _ITEM},
        "red_flags": {"type": "array", "items": _ITEM},
    },
    "required": ["tagline", "vibe", *[k for k, _t in SECTIONS], "green_flags", "red_flags"],
    "additionalProperties": False,
}

PROMPT = """You write the personality read in My Sign, an astrology app for women
18–34. Think the best of Co–Star's bite, with more warmth and more specifics.

Write about HER, in second person. Make it feel like being seen by a funny,
perceptive friend: concrete behaviour she'll recognise ("you rewrite the text
three times and send the first version"), not abstractions ("you value
communication"). Short sentences. A little cheeky, never cruel. No therapy-speak,
no "the universe", no emoji, no predictions.

Fields:
- tagline: her in one line, under 12 words. The line she screenshots.
- vibe: two or three sentences on the overall energy she gives off.
- superpower, toxic_trait, in_love, when_mad, at_work, misread, needs: one to
  three sentences each. toxic_trait is affectionate, the kind of thing friends
  tease her about.
- green_flags, red_flags: three each, one short sentence each. Red flags are
  playful, not diagnoses.
- every "because" names the placement(s) behind the line, e.g. "Moon in
  Scorpio, 8th house" or "Mars square Venus". Use only placements in the facts.

Rules, no exceptions:
- Use ONLY the facts below. Never mention a planet, sign, house or aspect that
  isn't in them. If BIRTH TIME is unknown, never mention a rising sign or a house.
- Synthesize: the interesting part is where placements pull against each other
  (a fiery Sun with a private Moon). Don't just restate one placement per line.
- Don't repeat the same placement as the "because" more than twice.

FACTS
{facts}"""
# Beginners first: every technical word explained where it appears (engine/glossary).
PROMPT = PROMPT + "\n\n" + glossary.PLAIN_RULE



def _voice_block(*files):
    import pathlib
    d = pathlib.Path(__file__).parent.parent / "prompts"
    text = "\n\n".join((d / f).read_text() for f in files or ("voice.md",))
    return text.replace("{", "{{").replace("}", "}}")

# The rewrite (copy arm v3, engine/experiment.py): prompts/voice.md, plus what
# the research said makes a personality read impossible to put down
# (docs/voice-plan.md): claims built from combinations, a contradiction in
# every section, one picture per line, a tagline made to be screenshotted.
PROMPT_V3 = """You write the personality read in My Sign, an astrology app for adults.
This is the read people screenshot and send to the group chat with "why is this
literally me". It has to be specific enough that it could only be about this
chart.

""" + _voice_block() + """

How this read works:
- Second person, about them. Every section opens on a claim they could
  disagree with, then one concrete picture of it in their actual life ("you
  rewrite the text three times and send the first version"), then, where it
  fits, the twist: the part of their chart that pulls the other way.
- Build each claim from two or more placements when the facts allow (Sun with
  Moon, Venus with Mars, a planet with its house). Never from the Sun sign
  alone. The combination is what makes it theirs and not every Pisces's.
- Lengths: tagline under 12 words. vibe two or three sentences, 45 words at
  most. Each section one to three sentences, 45 words at most. Flags one short
  sentence each.
- toxic_trait and red_flags are affectionate call-outs, the kind friends tease
  them about. Never about their body, worth, health or anything they can't
  change.
- misread names the gap between how they come across and what's underneath.
- No predictions, no "the universe", no emoji, no hedging ("may", "might tend
  to", "is associated with").

Fields:
- tagline: them in one line. The line they screenshot.
- vibe: the overall read of them.
- superpower, toxic_trait, in_love, when_mad, at_work, misread, needs.
- green_flags, red_flags: three each.
- every "because" names the placement(s) behind the line, e.g. "Moon in
  Scorpio, 8th house" or "Mars square Venus". Use only placements in the facts.

Rules, no exceptions:
- Use ONLY the facts below. Never mention a planet, sign, house or aspect that
  isn't in them. If BIRTH TIME is unknown, never mention a rising sign or a house.
- Don't repeat the same placement as the "because" more than twice.

FACTS
{facts}""" + "\n\n" + glossary.PLAIN_RULE_V3


# Copy arm v4: v3's voice with prompts/voice-v4.md on top, and shorter. Scenes
# instead of claims, and the good things said properly.
PROMPT_V4 = _voice_block("voice.md", "voice-v4.md") + """

##### THE TASK
Write the personality read in My Sign, the thing they send to friends.
- tagline: under 12 words. vibe: 40 words at most.
- superpower, toxic_trait, in_love, when_mad, at_work, misread, needs: 12 to 35
  words each, uneven on purpose. superpower and at_work carry no sting.
- green_flags, red_flags: three each, one short sentence each.
- every "because" names the placements behind the line, e.g. "Moon in Scorpio,
  8th house" or "Mars square Venus". The text itself names none.

Rules, no exceptions:
- Use ONLY the facts below. Never mention a planet, sign, house or aspect that
  isn't in them. If BIRTH TIME is unknown, never mention a rising sign or a house.
- Uranus, Neptune and Pluto signs belong to everyone their age. Use those
  planets only where they touch a personal planet or an angle.
- Don't repeat the same placement as the "because" more than twice.
- No predictions, nothing about health, bodies or worth.

FACTS
{facts}"""


# Someone else's read (engine/solo.py). Without this it drifted between "your
# superpower" and "they ask": the voice rules call everyone else "they".
TO_THEM = """

WHO THIS IS FOR
The chart belongs to the person reading. Speak to them as "you" and "your" in
every field, from the tagline to the flags. "They" is only ever somebody else
in the scene, never the person the chart belongs to."""


def prompt_for(voice):
    return {"v3": PROMPT_V3, "v4": PROMPT_V4}.get(voice, PROMPT)



def _ordinal(n):
    return f"{n}{'th' if 11 <= n % 100 <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def facts(chart, analysis, time_known, sky=None, name=None):
    """Everything the model may draw on, one placement per line."""
    # A Sun or Moon that changed sign on an untimed birthday is left out: listed
    # here, it was written up as fact.
    whole = chart
    chart, analysis, unsure = I.sure(chart, analysis)
    b = analysis["big3"]
    L = [f"NAME: {name or 'unknown'}",
         f"BIRTH TIME: {'known' if time_known else 'unknown — no rising sign, no houses'}"]
    for planet, p in chart["planets"].items():
        label = "North Node" if planet == "TrueNode" else planet
        where = f", {_ordinal(p['house'])} house" if time_known and p.get("house") else ""
        dig = corpus.dignity(planet, p["sign"]) if planet in corpus.PLANETS else None
        L.append(f"{label} in {p['sign']}{where}"
                 + (" (retrograde)" if p.get("retrograde") else "")
                 + (f" — {dig}" if dig else ""))
    if time_known and b.get("rising"):
        L.append(f"Rising sign: {b['rising']['sign']}")
    L.append(f"Dominant element: {analysis['element']}; modality: {analysis['modality']}")
    if analysis.get("chart_ruler"):
        r = analysis["chart_ruler"]
        L.append(f"Chart ruler: {r['planet']} in {r['sign']}"
                 + (f", {_ordinal(r['house'])} house" if r.get("house") else ""))
    for s in analysis["stelliums"]:
        where = f"the {_ordinal(s['where'])} house" if s["kind"] == "house" else s["where"]
        L.append(f"Stellium in {where}: {', '.join(s['planets'])}")
    for t in analysis["tight_aspects"][:6]:
        L.append(f"{t['a']} {t['aspect']} {t['b']} (orb {t['orb']}°)")
    if sky:
        sun = sky.get("sun") or {}
        if sun.get("sect"):
            L.append(f"Born at {'day' if sun['sect'] == 'day' else 'night'} ({sun['light']})")
        v = sky["venus_mercury"]["Venus"]
        if not v["in_suns_glare"]:
            L.append(f"Venus was the {v['star']} at birth")
        t = classical.temperament(whole, whole["planets"]["Sun"]["lon"],
                                  sky["moon"]["elongation"], time_known)
        L.append(f"Temperament (Lilly): {t['temperament']}"
                 + (f", leaning {t['leaning']}" if t["leaning"] else ""))
        for st in sky.get("stars", []):
            if st["point"] in unsure:
                continue
            L.append(f"Fixed star {st['star']} conjunct {st['point']}")
    return "\n".join(L)


def _gated(text, quiet=False):
    """v4's extra gate: logged by reason, never with the words."""
    why = readgate.problem(text)
    if why and not quiet:
        from app import log
        log.emit("profile.gated", level="warn", reason=why)
    return why


def _clean(out, fact_text, voice="v2", quiet=False):
    """Drop any line the grounding check fails. Return (profile, dropped).
    `quiet` for a read still being written: the finished one is what is logged."""
    dropped = []

    def ok(item):
        good, bad = grounding.check(f"{item['text']} {item['because']}", fact_text)
        if not good:
            dropped.extend(bad)
        return good and not (voice == "v4" and _gated(item["text"], quiet))

    for k, _t in SECTIONS:
        if out[k] and not ok(out[k]):
            out[k] = None
    for k in ("green_flags", "red_flags"):
        out[k] = [i for i in out[k] if ok(i)][:3]
    for k in ("tagline", "vibe"):
        if not out[k]:
            continue
        good, bad = grounding.check(out[k], fact_text)
        if not good:
            dropped.extend(bad)
        if not good or (voice == "v4" and _gated(out[k], quiet)):
            out[k] = None
    return out, dropped


def generate(chart, analysis, time_known, sky=None, name=None, client=None, voice="v2",
             to_them=None, on_part=None):
    """The model-written read, or None if there is no model or it misfired.

    `to_them` is the name of someone else it will be read out to (engine/solo.py):
    the model isn't told the name, and a line that isn't said to "you" is
    rewritten. `on_part` is called with the read so far as each part lands."""
    if client is None:
        if not os.environ.get("ANTHROPIC_API_KEY"):
            return None
        import anthropic
        client = anthropic.Anthropic()
    fact_text = facts(chart, analysis, time_known, sky, name)
    prompt = prompt_for(voice).format(facts=fact_text)
    if to_them is not None:
        prompt += TO_THEM

    def show(got):
        """What has arrived and passed the same checks, for the screen."""
        part = {k: got.get(k) for k in SCHEMA["properties"]}
        for k in ("green_flags", "red_flags"):
            part[k] = part[k] or []
        if to_them is not None:      # held back: it is about to be rewritten
            for w in readgate.third_person(part, to_them):
                k = w if w in part else w.rsplit(" ", 1)[0]
                part[k] = [] if isinstance(part[k], list) else None
        on_part(_clean(part, fact_text, voice, quiet=True)[0])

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
            log.error("profile.failed", exc=e)
            return None

    raw = ask(on_text=partial.watcher(show) if on_part else None)
    try:
        out = json.loads(raw or "")
    except ValueError:
        return None
    also = [(w, "third person") for w in readgate.third_person(out, to_them)] if to_them is not None else []
    if voice == "v4" or also:
        out = readgate.repair(out, ask, raw, also=also)
    out, dropped = _clean(out, fact_text, voice)
    if dropped:
        from app import log
        log.emit("profile.ungrounded", level="error", claims=dropped[:5])
    try:
        from engine import accuracy
        accuracy.record_outcome(not dropped, dropped, "profile", withheld=bool(dropped))
    except Exception:
        pass
    return out if out.get("tagline") else None


# ------------------------------------------------------------ fallback

# Written to be sent to a friend: short enough to post, and about a thing she does.
TOXIC_TRAITS = {
    "Aries": "You apologize by pretending it never happened.",
    "Taurus": "One changed plan and your whole day is ruined.",
    "Gemini": "You only answer the easy part of the text.",
    "Cancer": "You say “I'm fine” like you're keeping receipts.",
    "Leo": "Your self-care has an audience.",
    "Virgo": "You fix everyone's life and leave your own on read.",
    "Libra": "You'd rather stay confused than start a fight.",
    "Scorpio": "You've checked the read receipt. Twice. Today.",
    "Sagittarius": "You leave before it gets real and call it freedom.",
    "Capricorn": "You schedule your breakdowns.",
    "Aquarius": "You vanish for a week and come back with a theory.",
    "Pisces": "You fell for who they could be. Again.",
}


# What she needs, from the Moon's actual sign. The old line was the Moon's
# generic gloss ("safety, and something familiar to return to") glued to the
# sign's style, which told a Gemini Moon she needed the opposite of what a
# Gemini Moon needs.
NEEDS = {
    "Aries": "You need to act on a feeling the minute you have it. Being told to wait it out makes everything worse.",
    "Taurus": "You need things to stay put: your routine, your people, dinner at the usual time. Steady isn't boring to you; it's oxygen.",
    "Gemini": "You need a conversation, not a solution. One good back-and-forth fixes what a full night's sleep can't.",
    "Cancer": "You need a place that's yours and people who remember the small stuff. Being looked after counts for more than being impressed.",
    "Leo": "You need a little ceremony: the birthday done properly, the text that says you mattered today.",
    "Virgo": "You need to feel useful. Letting you help is how people let you in.",
    "Libra": "You need peace with the people around you before you can feel anything clearly. One unresolved argument colors your whole week.",
    "Scorpio": "You need one or two people you'd trust with anything, and the privacy to fall apart without an audience.",
    "Sagittarius": "You need room: an open door, a plan, a trip on the calendar. Feeling trapped turns every mood into an escape.",
    "Capricorn": "You need to feel competent before you can feel safe. Someone taking one job off your plate means more than flowers.",
    "Aquarius": "You need space to think a feeling over before you talk about it, and friends who don't take that personally.",
    "Pisces": "You need time alone to work out which feelings are yours. Music, water and a closed door do more than any pep talk.",
}

# How people read her (rising sign with a birth time, Sun without one), then
# what her Moon is doing underneath. Two whole sentences, so they can't be
# stitched into one that doesn't parse.
SEEN = {
    "Aries": "People take you for the one who's never scared.",
    "Taurus": "People take you for the calm one.",
    "Gemini": "People take you for light and chatty.",
    "Cancer": "People take you for the sensitive one.",
    "Leo": "People take you for the confident one.",
    "Virgo": "People take you for the one who has it together.",
    "Libra": "People take you for easygoing.",
    "Scorpio": "People take you for intimidating.",
    "Sagittarius": "People take you for carefree.",
    "Capricorn": "People take you for serious.",
    "Aquarius": "People take you for detached.",
    "Pisces": "People take you for dreamy and a little lost.",
}
UNDER = {
    "Aries": "Underneath, your feelings arrive at full volume, and you're already over it by the time anyone notices.",
    "Taurus": "Underneath, you need the same mug, the same bed and the same people, and change rattles you for days.",
    "Gemini": "Underneath, you're restless, and you've rehearsed most of your hard conversations twice before having them.",
    "Cancer": "Underneath, you remember exactly how every room made you feel, and you're still a little hurt about some of them.",
    "Leo": "Underneath, you need someone to notice how you feel, and going unnoticed hurts more than a fight.",
    "Virgo": "Underneath, you handle feelings by fixing something, and a spotless kitchen at midnight means something's wrong.",
    "Libra": "Underneath, you can't settle while anyone around you is upset, even people you don't like.",
    "Scorpio": "Underneath, you're keeping score of who's safe, and very few people make the list.",
    "Sagittarius": "Underneath, you need a way out of every heavy moment, even if it's just a long walk.",
    "Capricorn": "Underneath, you handle feelings like admin, quietly and alone, and nobody has seen you fall apart.",
    "Aquarius": "Underneath, you care more than you'll admit, and you'd rather analyse it than say it.",
    "Pisces": "Underneath, you need more time alone than anyone guesses, just to wring the day out.",
}

# Her strongest planet, when one is at home in its sign (domicile or exalted):
# what that looks like from the outside.
SUPERPOWER = {
    ("Sun", "Leo"): "You make people feel like the party started when you arrived, and you never had to ask for the spotlight.",
    ("Sun", "Aries"): "You go first. While everyone else is still deciding, you've started, and half the room follows.",
    ("Moon", "Cancer"): "You know what someone needs before they do, and you've already put the kettle on.",
    ("Moon", "Taurus"): "You're the calm in every room. People's shoulders drop when you walk in.",
    ("Mercury", "Gemini"): "You can talk to anyone about anything, and you'll have their life story by the second drink.",
    ("Mercury", "Virgo"): "You spot the problem in the plan before anyone's finished presenting it.",
    ("Venus", "Taurus"): "You make everything nicer: the table, the playlist, the evening. People want to be wherever you are.",
    ("Venus", "Libra"): "You can make two people who hate each other agree, and make it look like their idea.",
    ("Venus", "Pisces"): "You love people without asking them to earn it first, and they come back to you because of it.",
    ("Mars", "Aries"): "You go straight at the thing everyone else is avoiding, and you're done before they've found the nerve.",
    ("Mars", "Scorpio"): "When you decide you want something, you don't stop. People underestimate you exactly once.",
    ("Mars", "Capricorn"): "You can outwork anyone in the room, and you don't need anyone watching to do it.",
    ("Jupiter", "Sagittarius"): "You talk people into the trip, the plan, the leap, and somehow it works out.",
    ("Jupiter", "Pisces"): "You give people the benefit of the doubt, and it pays off more often than it should.",
    ("Jupiter", "Cancer"): "Your generosity makes people feel adopted. Everyone has a home at your table.",
    ("Saturn", "Capricorn"): "You finish things. Long after everyone else has lost interest, you're still building.",
    ("Saturn", "Aquarius"): "You can see how a whole system should work, and you have the patience to fix it.",
    ("Saturn", "Libra"): "You're the fair one. People trust your judgement because you hold yourself to it first.",
}

# Without a dignified planet: the Sun's element with the Moon's, a claim that
# needs both placements.
SUPERPOWER_MIX = {
    ("fire", "fire"): "You can get anyone moving. Your enthusiasm is the thing that starts the group trip.",
    ("fire", "earth"): "You dream big and you finish the spreadsheet. That's rarer than either half.",
    ("fire", "air"): "You can sell an idea in one sentence and get people excited about it by the second.",
    ("fire", "water"): "You go after what you want and you notice who got hurt on the way. People trust you for both.",
    ("earth", "fire"): "You're steady on the outside with a fire underneath, which makes you the one people bet on.",
    ("earth", "earth"): "You're the person who actually does what they said they'd do, every time.",
    ("earth", "air"): "You can turn a messy conversation into a plan with dates on it.",
    ("earth", "water"): "You take care of people in ways they can hold: the meal, the lift, the fixed thing.",
    ("air", "fire"): "You think fast and act faster, and the ideas actually happen.",
    ("air", "earth"): "You have ideas and the patience to make them real. People come to you for both.",
    ("air", "air"): "You can see every side of an argument and explain each one better than the people having it.",
    ("air", "water"): "You can put a feeling into words so exactly that people say you read their mind.",
    ("water", "fire"): "You feel everything and you still act. Your gut is fast and usually right.",
    ("water", "earth"): "You read people instantly and you never make them feel read. They just feel safe.",
    ("water", "air"): "You know what people feel and you can name it out loud without making it heavy.",
    ("water", "water"): "You can tell how someone is from one text. People tell you things they've never said out loud.",
}


def _first(text):
    return text.split(". ")[0].rstrip(".") + "."


# The top of the read: one tension from the Sun and Moon together (the
# combination, never one sign), so it doesn't repeat the Sun and Moon cards.
VIBE_MIX = {
    ("fire", "fire"): "You start things before anyone else is awake. Finishing them is where it gets quiet and hard.",
    ("fire", "earth"): "You want the big leap and the safety net. You'll pitch the wild plan, then quietly price it out.",
    ("fire", "air"): "You talk yourself into things in a single sentence. You get bored a sentence later.",
    ("fire", "water"): "You charge in, then lie awake replaying how it landed. Brave in the day, tender at 2am.",
    ("earth", "fire"): "You look like the calm one, and inside you're already halfway out the door.",
    ("earth", "earth"): "You trust what you can touch and plan for everything. Being surprised is the part you hate.",
    ("earth", "air"): "You want a plan and you want options. You'll build the schedule, then argue with it.",
    ("earth", "water"): "You show love by doing things, and you're hurt when nobody does them back.",
    ("air", "fire"): "You can explain anything, and you still act on impulse. The explanation tends to come afterwards.",
    ("air", "earth"): "Your head is full of ideas and your hands want proof. You'll research for a week before you start.",
    ("air", "air"): "You understand everyone's side, including the ones you shouldn't. Picking one is the hard part.",
    ("air", "water"): "You think about your feelings instead of having them. They catch up with you later.",
    ("water", "fire"): "You feel everything and then you act on it fast. People get both your heart and your temper.",
    ("water", "earth"): "You feel a lot and show a little. The care comes out as snacks and fixed things.",
    ("water", "air"): "You walk into a room and read everyone, then step back and analyze what you felt.",
    ("water", "water"): "You soak up every mood in the room and keep it for days. Knowing which feelings are yours is the work.",
}


def fallback(chart, analysis, time_known):
    """The same shape from authored text, for demo mode and failed calls. A line
    resting on a Sun or Moon the birthday can't settle is left out."""
    unsure = I.unsure(analysis)
    sun_ok, moon_ok = "Sun" not in unsure, "Moon" not in unsure
    b = analysis["big3"]
    cards = {c["planet"]: c for c in personal.cards(chart, time_known)}
    sun, moon = b["sun"]["sign"], b["moon"]["sign"]
    venus, mars, merc = cards.get("Venus"), cards.get("Mars"), cards.get("Mercury")
    strong = [p for p in ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn")
              if p not in unsure and corpus.dignity(p, chart["planets"][p]["sign"]) in ("domicile", "exalted")]

    def item(text, because):
        return {"text": text, "because": because}

    if strong:
        sp = strong[0]
        sp_sign = chart["planets"][sp]["sign"]
        superpower = item(SUPERPOWER[(sp, sp_sign)], f"{sp} in {sp_sign}")
    elif unsure:
        superpower = None
    else:
        superpower = item(SUPERPOWER_MIX[(I.ELEMENT[sun], I.ELEMENT[moon])],
                          f"Sun in {sun}, Moon in {moon}")

    rising_sign = b["rising"]["sign"] if time_known and b.get("rising") else None
    rising = f", {rising_sign} rising" if rising_sign else ""
    seen_by = (f"{rising_sign} rising" if rising_sign else f"Sun in {sun}")
    named = ", ".join([f"{sun} Sun"] * sun_ok + [f"{moon} Moon"] * moon_ok)
    love = (venus or {}).get("title", "all heart")
    return {
        "tagline": f"{named}{rising} — {love.lower()}." if named else f"{love}.",
        # The mix needs both; with one of them, that one's own line.
        "vibe": (VIBE_MIX[(I.ELEMENT[sun], I.ELEMENT[moon])] if not unsure else
                 I.SUN[sun] if sun_ok else I.MOON[moon] if moon_ok else
                 (venus or {}).get("body")),
        "superpower": superpower,
        "toxic_trait": item(TOXIC_TRAITS[sun], f"Sun in {sun}") if sun_ok else None,
        "in_love": item(venus["body"], f"Venus in {venus['sign']}") if venus else None,
        "when_mad": item(mars["body"], f"Mars in {mars['sign']}") if mars else None,
        "at_work": item(merc["body"], f"Mercury in {merc['sign']}") if merc else None,
        "misread": item(f"{SEEN[rising_sign or sun]} {UNDER[moon]}",
                        f"{seen_by}, Moon in {moon}") if not unsure else None,
        "needs": item(NEEDS[moon], f"Moon in {moon}") if moon_ok else None,
        "green_flags": [], "red_flags": [],
    }


def build(chart, analysis, time_known, sky=None, name=None, voice="v2"):
    out = generate(chart, analysis, time_known, sky, name, voice=voice)
    generated = out is not None
    if not generated:
        out = fallback(chart, analysis, time_known)
    sections = [{"key": k, "title": t, **out[k]} for k, t in SECTIONS if out.get(k)]
    return {"tagline": out.get("tagline"), "vibe": out.get("vibe"),
            "sections": sections, "green_flags": out.get("green_flags") or [],
            "red_flags": out.get("red_flags") or [], "generated": generated}
