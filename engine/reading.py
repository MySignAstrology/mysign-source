"""
The reading someone sees the moment their chart exists.

Handing over your birth time is the biggest ask in onboarding and until now it
bought you a chat box. This is the payoff: what the chart actually says, before
anyone types a question.

Every claim traces to `interpret.analyze` — same rule as everywhere else. With
an API key the model writes the opening paragraph over those facts; without one
the corpus text stands on its own, which is why the corpus has to be readable
rather than a pile of keywords.
"""

from engine import birthsky, classical, corpus, glossary, models, personal, profile
from engine import interpret as I

# What each planet is like in her, as something she does — so a strength or a
# strain reads as a sentence about her rather than a rule about dignity.
GIFT = {"Sun": "taking up room", "Moon": "calming yourself down",
        "Mercury": "saying exactly what you mean", "Venus": "being loved",
        "Mars": "going after what you want", "Jupiter": "hope",
        "Saturn": "discipline"}

# The same planets as a picture, at home in their sign (STRONG) or working
# against it (STRAINED). Every sentence fits every sign in that column.
STRONG = {
    "Sun": "You don't need a room's permission to be yourself in it, and people quietly follow your lead.",
    "Moon": "A bad day doesn't knock you over for long; you know exactly what puts you back together.",
    "Mercury": "You find the exact word while everyone else is still circling it.",
    "Venus": "People feel chosen around you, and you can tell good from almost-good in seconds.",
    "Mars": "When you want something you move first, without having to psych yourself up.",
    "Jupiter": "You assume the door will open, and it does often enough that people call you lucky.",
    "Saturn": "You can do the dull, repeated thing for years, which is why what you build holds.",
}
STRAINED = {
    "Sun": "You check the room before you take up space in it, and shrink a little to fit.",
    "Moon": "You handle your feelings like a job or a secret, so nobody sees you need anything.",
    "Mercury": "What you mean and what comes out are two different drafts, and you notice after you hit send.",
    "Venus": "You test, rush or audit the people who want you before you let it feel good.",
    "Mars": "Your anger takes the long way round: swallowed, delayed, or delivered in a tone.",
    "Jupiter": "You read the small print on good news and wait for the catch.",
    "Saturn": "Rules and slow progress feel personal, and the long middle of anything is where you stall.",
}

# Three or more planets in one house: a claim about that part of her life.
HOUSE_LOADED = {
    1: ("You can't do anything quietly",
        "Your moods, plans and opinions reach your face before you've decided to share them. "
        "People react to you before you've said a word, and you've stopped being surprised."),
    2: ("Money is never just money to you",
        "What you earn, own and keep is how you measure whether you're safe. "
        "You know your balance closer than you'd admit, and losing something you chose stings for months."),
    3: ("Your head is a group chat that never mutes",
        "You think by talking, texting and noticing. A day without one good conversation feels wasted, "
        "and you've drafted replies to people who haven't messaged yet."),
    4: ("The real you only comes out at home",
        "You're one person in public and another behind your own front door. "
        "Family, where you grew up and the room you sleep in shape you more than you let on."),
    5: ("You need something to show off, or you wilt",
        "You need something to make, flirt with or play at, and someone watching. "
        "A week with no fun in it feels like a personal failing."),
    6: ("You run your life on lists",
        "You feel most like yourself with a routine and a job to do, "
        "and you fix other people's problems before your own. The to-do list is half comfort, half cage."),
    7: ("You find out who you are through one other person",
        "A partner, a best friend, the person across the table: most of your life happens in a pair. "
        "Alone, you feel like you're working with half the information."),
    8: ("You want the version people don't post",
        "The secret, the real bank balance, the thing they only say at 2am: that's the closeness you want. "
        "Small talk bores you, and you guard your own hidden things closely."),
    9: ("Half of you is already somewhere else",
        "You need a bigger frame than the week in front of you: a trip, a teacher, a theory about everything. "
        "Ordinary weeks make you restless, and you plan escapes you don't always take."),
    10: ("You'd rather be known for something than be comfortable",
         "Your title, your record, what people would say about you: it matters more than you admit. "
         "Work isn't just a job to you; it's a verdict."),
    11: ("Your friends are the whole point",
         "Your friends are your family, and your plans are about the future, not the weekend. "
         "You keep the group chat alive, and you feel it when a group moves on without you."),
    12: ("Most of you happens where nobody can see it",
         "You need time alone the way other people need sleep, and most of what you feel never makes it out loud. "
         "People meet maybe a third of you."),
}

# Three or more planets in one sign: the placement, not the Sun sign, so it
# can speak with confidence.
SIGN_LOADED = {
    "Aries": ("You start before you're ready",
              "You go first, decide fast and get bored once it's running. "
              "Slow replies and long meetings feel like a personal insult."),
    "Taurus": ("You won't be rushed, by anyone",
               "You decide slowly, then you don't move. You know the exact texture and price of what you like, "
               "and a changed plan costs you the afternoon."),
    "Gemini": ("You're three conversations at once",
               "You run on talk, tabs and new information, and you change your mind mid-sentence. "
               "Being bored is the one thing you can't sit through."),
    "Cancer": ("You keep everything, including the hurt",
               "You make a home wherever you are and keep your people close, and the old texts too. "
               "A slight from years ago still has a date attached."),
    "Leo": ("If nobody saw it, it didn't count",
            "You do things big and warm and you want someone watching. "
            "Being overlooked hurts you more than being criticised."),
    "Virgo": ("You see the mistake first",
              "The typo, the crooked frame, the wrong word: you catch it. "
              "It makes you useful, and it keeps you up reworking things that were already fine."),
    "Libra": ("You decide by checking with someone",
              "You weigh every side and read the room before you choose. "
              "You'll keep the peace at your own expense and call it being fair."),
    "Scorpio": ("You're all in or all out",
                "There's no casual setting. You want the real story, you keep your own close, "
                "and you remember exactly who let you down."),
    "Sagittarius": ("You need an exit in every room",
                    "You chase the bigger point: the trip, the idea, the honest answer. "
                    "You get restless the moment life gets small, and you say the blunt thing first."),
    "Capricorn": ("You're always building something",
                  "You think in years, not weekends. You work while other people rest, "
                  "and you don't trust anything that comes easily."),
    "Aquarius": ("You're in the group, not of it",
                 "You see the pattern everyone else is inside, and you say so. "
                 "People find you warm in a crowd and hard to reach one-on-one."),
    "Pisces": ("You soak up every room you're in",
               "Other people's moods move into you without asking. You feel, imagine and forgive more than most, "
               "and you lose track of which feelings were yours."),
}

# Where the chart ruler sits: the part of life she goes back to when
# something is unresolved.
RULER_ROUTE = {
    1: ("Your answer to most problems is a new you",
        "When something's off, you fix it by changing yourself: the haircut, the new routine, the fresh start."),
    2: ("You calm down by securing something",
        "When something feels unresolved, you check your money, your things, your worth. "
        "Feeling safe in what you have lets the rest of you relax."),
    3: ("You talk your way to every answer",
        "When something feels unresolved, you text someone, write it down, or say it out loud until it makes sense. "
        "Silence leaves things open for you."),
    4: ("Everything comes back to home",
        "When something feels unresolved, you go home: to family, to your own room, to how things used to be. "
        "Where you come from steers more than you say."),
    5: ("Fun is how you recover",
        "When life goes flat you need play: a crush, a project, something that's yours to show. "
        "It isn't a treat for you; it's how you get your footing back."),
    6: ("You fix your life one routine at a time",
        "When something feels unresolved, you clean, list, schedule and work. "
        "The daily grind is where you get your footing back."),
    7: ("Your life runs through one other person",
        "When something feels unresolved, you work it out with someone: a partner, a best friend. "
        "You find out what you think by hearing yourself say it to them."),
    8: ("You go to the bottom of things",
        "When something feels unresolved, you dig: the real reason, the money, the secret. "
        "You'd rather know the hard thing than live with a nice story."),
    9: ("You need a bigger reason for everything",
        "When something feels unresolved, you zoom out: a trip, a book, a theory, a teacher. "
        "You can carry almost anything once it means something."),
    10: ("You measure yourself by what you've built",
         "When something feels unresolved, you go back to work. "
         "Being good at something in public is how you know you're okay."),
    11: ("Your friends are where you go to think",
         "When something feels unresolved, you take it to the group, or to a plan for the future. "
         "Being part of something bigger steadies you."),
    12: ("You sort your life out alone",
         "When something feels unresolved, you disappear for a bit: a walk, a long shower, a day offline. "
         "What you work out alone is what sticks."),
}

# A planet retrograde at birth. The personal ones lead, because the slow ones
# are retrograde for months at a time and say more about a year than a person.
RETRO_STANDOUT = {
    "Mercury": ("You edit before you speak",
                "You'd rather say it right than say it first. The voice note you delete, the reply you sit on "
                "overnight: what comes out of you has usually been revised twice."),
    "Venus": ("You take the long way to wanting something",
              "You don't trust a crush until it has survived a few weeks of you overthinking it. "
              "What you end up wanting is really yours, because you checked it twice."),
    "Mars": ("Your anger runs on a delay",
             "You don't fight in the moment. You go quiet, replay it, and come back days later "
             "with the perfect argument and nobody left to make it to."),
    "Jupiter": ("You believe in things privately first",
                "You don't take anyone's word for what matters. Your faith, your luck and your big plans "
                "get tested alone before you share them."),
    "Saturn": ("You set your own rules",
               "Outside authority never quite convinces you. You build your own standards, quietly, "
               "and you're harder on yourself than any boss has been."),
    "Uranus": ("You rebel quietly",
               "You don't need a scene to break the pattern. You change things on the inside first, "
               "and people notice only after it's done."),
    "Neptune": ("You keep your daydreams to yourself",
                "Your imagination is a private room. You daydream in detail and share almost none of it, "
                "which keeps it safe and keeps people guessing."),
    "Pluto": ("You change where nobody can see",
              "The big shifts in you happen privately and slowly. "
              "By the time anyone notices, you've been someone new for months."),
    "Chiron": ("You heal on your own schedule",
               "You work through old hurts privately and at your own pace, "
               "and you bristle when someone tries to hurry it."),
}

# A personal planet on an angle of the chart: the part of her people meet first.
ANGULAR = {
    "Sun": ("You don't blend in",
            "People clock who you are fast. It's hard for you to fade into a room, even on days you'd like to."),
    "Moon": ("Your face gives you away",
             "Your moods are visible from across the room. People know how you feel before you've decided to tell them."),
    "Mercury": ("People hear you before they see you",
                "How you talk is the first thing people notice: the speed, the words, the opinions."),
    "Venus": ("You're easier to like than to know",
              "People notice your charm first, and it opens doors you didn't knock on."),
    "Mars": ("You come on stronger than you mean to",
             "You read as more intense than you feel. People notice your drive before they hear your reasons."),
}


MODEL = models.READING

OPENING = """Write the opening of someone's natal chart reading.

Two short paragraphs, second person, no greeting and no preamble. Name the
mechanism — the placement — and say what it means for how they actually move
through a day. Specific over flattering. No predictions, no "the universe", no
emoji, and never tell them what will happen.

You are given computed facts. Use them; invent nothing.

{facts}"""
# Beginners first: every technical word explained where it appears (engine/glossary).
OPENING = OPENING + "\n\n" + glossary.PLAIN_RULE



def _ordinal(n):
    return f"{n}{'th' if 11 <= n % 100 <= 13 else {1:'st', 2:'nd', 3:'rd'}.get(n % 10, 'th')}"


def _facts(a, name=None):
    b = a["big3"]
    lines = [
        f"Name: {name or 'unknown'}",
        f"Sun in {b['sun']['sign']}, {_ordinal(b['sun']['house'])} house",
        f"Moon in {b['moon']['sign']}, {_ordinal(b['moon']['house'])} house",
        f"{b['rising']['sign']} rising",
        f"Dominant element: {a['element']}   Dominant modality: {a['modality']}",
    ]
    if a["chart_ruler"]:
        r = a["chart_ruler"]
        lines.append(f"Chart ruler: {r['planet']} in {r['sign']}, "
                     f"{_ordinal(r['house'])} house")
    for s in a["stelliums"]:
        where = (f"the {_ordinal(s['where'])} house" if s["kind"] == "house"
                 else s["where"])
        lines.append(f"Stellium in {where}: {', '.join(s['planets'])}")
    if a["retrogrades"]:
        lines.append(f"Retrograde at birth: {', '.join(a['retrogrades'])}")
    for t in a["tight_aspects"][:3]:
        lines.append(f"{t['a']} {t['aspect']} {t['b']}, orb {t['orb']}°")
    return "\n".join(lines)


def _fallback_opening(a):
    # Only reached when the profile has no opening of its own.
    if I.unsure(a):
        return I.ELEMENT_NOTE[a["element"]]
    b = a["big3"]
    rising = f" {I.RISING[b['rising']['sign']]}" if b["rising"] else ""
    return (f"{I.SUN[b['sun']['sign']]}{rising}\n\n"
            f"{I.MOON[b['moon']['sign']]}")


# Openers drawn from the chart, because "ask me anything" is the hardest prompt
# in the world to answer. Each one is gated on a placement actually being there,
# so nobody is offered a question about a house they have nothing in.
def _starters(a):
    gone = I.unsure(a)
    b, out = a["big3"], []
    houses = {s["where"] for s in a["stelliums"] if s["kind"] == "house"}
    sun_h, moon_h = b["sun"]["house"], b["moon"]["house"]

    if 12 in houses or moon_h == 12:
        out.append("Why do I need so much time on my own?")
    if "Mercury" in a["retrogrades"]:
        out.append("Why do I always overexplain myself?")
    if 7 in houses or moon_h == 7:
        out.append("Why do I lose myself in relationships?")
    if 2 in houses:
        out.append("Why am I so weird about money?")
    if 10 in houses or sun_h == 10:
        out.append("Why does work feel like my whole identity?")
    # Not the Ascendant–Midheaven square: at many latitudes the house system
    # puts those two near 90° for everyone, so it is geometry, not a tension of
    # hers. And in plain words — "TrueNode" is our internal name.
    angles = {"Ascendant", "Midheaven"}
    sq = next((t for t in a["tight_aspects"] if t["aspect"] == "square"
               and not gone & {t["a"], t["b"]}
               and not {t["a"], t["b"]} <= angles), None)
    if sq:
        name = {"TrueNode": "North Node"}
        out.append(f"What is the tension between my {name.get(sq['a'], sq['a'])} and "
                   f"my {name.get(sq['b'], sq['b'])} actually about?")
    if a["modality"] == "fixed":
        out.append("Why is it so hard for me to let something go?")
    if a["modality"] == "cardinal":
        out.append("Why do I start more than I finish?")
    if a["element"] == "water":
        out.append("How do I tell my feelings apart from everyone else's?")

    out.append("What should I know about today?")
    return out[:4]


def _either(label, signs, text):
    """The card for a Sun or Moon that changed sign on an untimed birthday: both
    signs and both lines, in the order of the day, and neither one picked."""
    first, last = signs[0], signs[-1]
    what = {"Sun": "What you're built around", "Moon": "How you handle feelings"}[label]
    return {"label": label, "value": f"{first} or {last}", "sub": "not certain", "unsure": True,
            "body": f"Earlier that day it was in {first}: {text[first]} "
                    f"Later it had moved into {last}: {text[last]}",
            "note": f"{what}. The {label} changed sign on your birthday, so only your birth "
                    "time can say which one is yours."}


def starters(chart, time_known=True, birth_ymd=None, rulerships=None):
    """Her chart's own first questions, without the rest of the reading.

    The same list build() returns, from the same analysis, but no model call
    and no birth sky: a few milliseconds. Today shows these on a brand-new
    account, which used to wait for the model to write her whole reading first.
    """
    return _starters(I.analyze(chart, time_known=time_known, birth_ymd=birth_ymd,
                               rulerships=rulerships))


def build(chart, name=None, want_prose=True, time_known=True, birth_ymd=None,
          rulerships=None, birth_ut=None, tz=None, voice="v2"):
    a = I.analyze(chart, time_known=time_known, birth_ymd=birth_ymd,
                  rulerships=rulerships)
    b, unsure = a["big3"], I.unsure(a)
    sky = None
    if birth_ut:
        try:
            sky = birthsky.compute(birth_ut, chart, time_known, tz)
            for k in sky["eclipses"]:
                sky["eclipses"][k].pop("jd", None)
        except Exception as e:
            # Extra material: never worth failing the reading over.
            from app import log
            log.error("reading.birthsky.failed", exc=e)

    sun_h, moon_h = b["sun"]["house"], b["moon"]["house"]
    cards = [
        _either("Sun", a["sun_signs"], I.SUN) if "Sun" in unsure else
        {"label": "Sun", "value": b["sun"]["sign"],
         "sub": f"{_ordinal(sun_h)} house" if sun_h else "",
         "body": I.SUN[b["sun"]["sign"]],
         "note": (f"What you're built around. It shows up most in {I.HOUSE[sun_h]}."
                  if sun_h else "What you're built around.")},
        _either("Moon", a["moon_signs"], I.MOON) if "Moon" in unsure else
        {"label": "Moon", "value": b["moon"]["sign"],
         "sub": f"{_ordinal(moon_h)} house" if moon_h else "",
         "body": I.MOON[b["moon"]["sign"]],
         "note": (f"How you handle feelings. It shows up most in {I.HOUSE[moon_h]}."
                  if moon_h else "How you handle feelings.")},
    ]
    if b["rising"]:
        cards.append({"label": "Rising", "value": b["rising"]["sign"], "sub": "1st house",
                      "body": I.RISING[b["rising"]["sign"]],
                      "note": "What people meet before they meet you."})
    else:
        # Not "approximate" — unknowable. The ascendant moves through all twelve
        # signs in a day, so a guess here would be a fabrication wearing a
        # confident font.
        cards.append({
            "label": "Rising", "value": "Unknown", "sub": "needs a birth time",
            "body": "The rising sign changes roughly every two hours — eight "
                    "different ones across a single day. Without your birth time "
                    "I would be making it up, so I would rather not.",
            "note": "Add your birth time in Settings and this fills in, along "
                    "with every house placement.",
            "missing": True,
        })

    standout = []
    for s in a["stelliums"]:
        n = len(s["planets"])
        if s["kind"] == "house":
            where = f"the {_ordinal(s['where'])} house"
            if s.get("also_sign"):
                where += f", all in {s['also_sign']}"
            title, body = HOUSE_LOADED[s["where"]]
        else:
            where = s["where"]
            title, body = SIGN_LOADED[s["where"]]
        standout.append({
            "kind": "stellium_house" if s["kind"] == "house" else "stellium",
            "title": title,
            "body": body,
            "because": f"{n} planets in {where}: {', '.join(s['planets'])}.",
        })
    if a["chart_ruler"]:
        r = a["chart_ruler"]
        title, body = RULER_ROUTE[r["house"]]
        standout.append({
            "kind": "ruler",
            "title": title,
            "body": body,
            "because": f"Your chart ruler, {r['planet']}, is in {r['sign']} in your "
                       f"{_ordinal(r['house'])} house.",
        })
    if a["retrogrades"]:
        rl = a["retrogrades"]
        lead = next((p for p in ("Mercury", "Venus", "Mars") if p in rl),
                    next((p for p in rl if p in RETRO_STANDOUT), None))
        title, body = RETRO_STANDOUT.get(lead) or (
            "You work things out privately first",
            "You think it through alone before you say or show it, and you revise before you share.")
        standout.append({
            "kind": "retrograde",
            "title": title,
            "body": body,
            "because": f"{', '.join(rl[:-1]) + ' and ' + rl[-1] if len(rl) > 1 else rl[0]} "
                       f"{'were' if len(rl) > 1 else 'was'} retrograde when you were born.",
        })
    if a["angular"]:
        title, body = ANGULAR[a["angular"][0]]
        standout.append({
            "kind": "angular",
            "title": title,
            "body": body,
            "because": f"{', '.join(a['angular'])} sit on an angle of your chart, where "
                       f"it meets the world.",
        })

    if not time_known:
        standout.append({
            "kind": "unknown_time",
            "title": "What I can't tell you yet",
            "body": "Without a birth time I can't know your " +
                    ", ".join(a["unknown"][:-1]) + ", or " + a["unknown"][-1] +
                    ". The planets barely move in a day, so their signs and links still hold. "
                    "The Moon moves fast and houses change every couple of hours, so I've left "
                    "out the Moon's links to other planets, and every house, rather than guess.",
        })

    # Essential dignity — the first thing a practitioner checks, and absent
    # until now. A planet in domicile or exaltation works with the grain; one in
    # detriment or fall does the same job against it.
    dignities = []
    for name in ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn"):
        pl = chart["planets"].get(name)
        if not pl:
            continue
        # Dignity is a claim about the sign. With the Moon's sign a coin flip
        # it would be "Moon in Capricorn — working uphill" about a Moon that
        # may be in Sagittarius.
        if name in unsure:
            continue
        d = corpus.dignity(name, pl["sign"])
        if d:
            dignities.append({"planet": name, "sign": pl["sign"], "dignity": d,
                              "note": corpus.DIGNITY_NOTE[d]})
    dignity_items = []
    if dignities:
        strong = [d for d in dignities if d["dignity"] in ("domicile", "exalted")]
        strained = [d for d in dignities if d["dignity"] in ("detriment", "fall")]
        def _and(xs):
            return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
        if strong:
            dignity_items.append({
                "kind": "dignity_strong",
                "title": f"You make {GIFT[strong[0]['planet']]} look easy",
                "body": " ".join(STRONG[d["planet"]] for d in strong[:2]),
                "because": _and([f"{d['planet']} in {d['sign']}" for d in strong[:2]])
                           + (f", one of the strongest placements {strong[0]['planet']} can have."
                              if len(strong[:2]) == 1 else
                              ", among the strongest placements those planets can have."),
            })
        if strained:
            first = GIFT[strained[0]["planet"]]
            dignity_items.append({
                "kind": "dignity_strained",
                "title": f"{first[0].upper()}{first[1:]} costs you more than it looks",
                "body": " ".join(STRAINED[d["planet"]] for d in strained[:2])
                        + ("" if len(strained) > 1 else
                           " None of that is broken; you just had to learn by hand what comes free to other people."),
                "because": _and([f"{d['planet']} in {d['sign']}" for d in strained[:2]])
                           + (f", a placement where {strained[0]['planet']} has to work harder."
                              if len(strained[:2]) == 1 else
                              ", placements where those planets have to work harder."),
            })

    # A house stellium first, then dignity, then everything else. Three sign
    # stelliums in a row is repetition; a planet in domicile is a finding.
    # Ordering, most distinctive first — but the honesty card is never the thing
    # the cap removes. On a chart with no birth time it is the only explanation
    # for why the houses are missing, so it outranks everything.
    cannot = [x for x in standout if x.get("kind") == "unknown_time"]
    houses_first = [x for x in standout if x.get("kind") == "stellium_house"]
    rest = [x for x in standout if x not in houses_first and x not in cannot]
    standout = (cannot + houses_first[:1] + dignity_items + houses_first[1:] + rest)[:4]          # past four this stops being a reading

    # One slow planet on two parts of her, same aspect, would say the same
    # sentence twice; the second asks for the other wording.
    wiring, said = [], set()
    for t in a["tight_aspects"]:
        if unsure & {t["a"], t["b"]}:
            continue
        body = corpus.link_for_you(t["a"], t["b"], t["aspect"])
        if body in said:
            body = corpus.link_for_you(t["a"], t["b"], t["aspect"], variant=1)
        body = body or I.ASPECT_NOTE[t["aspect"]].capitalize() + "."
        said.add(body)
        wiring.append({"pair": f"{t['a']} {t['aspect']} {t['b']}", "orb": t["orb"],
                       "body": body})

    # One model call writes the whole personality read — tagline, vibe, the
    # sections people screenshot — as structured JSON from computed facts. It
    # replaced the separate opening-paragraph call, so the reading still costs
    # one request. Without a model the authored fallback fills the same shape.
    prof = profile.build(chart, a, time_known, sky, name, voice=voice) if want_prose else \
        {**profile.fallback(chart, a, time_known), "generated": False}
    if not want_prose:
        prof["sections"] = [{"key": k, "title": t, **prof[k]}
                            for k, t in profile.SECTIONS if prof.get(k)]
    generated = prof["generated"]
    opening = prof.get("vibe") or _fallback_opening(a)

    return {
        "opening": opening,
        "starters": _starters(a),
        "time_known": time_known,
        "unknown": a["unknown"],
        "opening_generated": generated,
        "cards": cards,
        "balance": {
            "element": a["element"], "modality": a["modality"],
            "element_note": I.ELEMENT_NOTE[a["element"]],
            "modality_note": I.MODALITY_NOTE[a["modality"]],
            "counts": a["element_counts"],
        },
        "standout": standout,
        "wiring": wiring,
        "facts": a,
        # Venus, Mars, Mercury, each with its own text — the questions people ask.
        "personal": personal.cards(chart, time_known),
        "profile": {k: prof.get(k) for k in ("tagline", "vibe", "sections",
                                             "green_flags", "red_flags")},
        # The sky itself at birth: measured, not interpreted.
        "sky": birthsky.describe(sky) if sky else [],
        # The classical layer: each doctrine with its public-domain source.
        "old": classical.items(chart, sky, time_known) if sky else [],
        "sky_facts": sky,
    }
