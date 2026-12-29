"""
What a chart actually says, computed rather than described.

Everything here is derived from the natal positions: the big three, element and
modality balance, stelliums, the tightest aspects, which houses are loaded, the
chart ruler. The model never decides any of it — it writes prose over facts this
module produced, exactly like the daily reading.

The interpretation text is a STARTER CORPUS. It is deliberately short, avoids
fortune-telling, and needs a working astrologer's pass before launch — that is
the "second moat" the spec calls for and it cannot be shortcut by an engineer
with a reference book.
"""
import copy

from engine import tradition
from engine.chart import SIGNS, jd_ut, positions

ELEMENT = {"Aries": "fire", "Leo": "fire", "Sagittarius": "fire",
           "Taurus": "earth", "Virgo": "earth", "Capricorn": "earth",
           "Gemini": "air", "Libra": "air", "Aquarius": "air",
           "Cancer": "water", "Scorpio": "water", "Pisces": "water"}

MODALITY = {"Aries": "cardinal", "Cancer": "cardinal", "Libra": "cardinal", "Capricorn": "cardinal",
            "Taurus": "fixed", "Leo": "fixed", "Scorpio": "fixed", "Aquarius": "fixed",
            "Gemini": "mutable", "Virgo": "mutable", "Sagittarius": "mutable", "Pisces": "mutable"}

# Traditional rulerships — used for the chart ruler, which is the planet the
# whole chart answers to.
RULER = {"Aries": "Mars", "Taurus": "Venus", "Gemini": "Mercury", "Cancer": "Moon",
         "Leo": "Sun", "Virgo": "Mercury", "Libra": "Venus", "Scorpio": "Mars",
         "Sagittarius": "Jupiter", "Capricorn": "Saturn", "Aquarius": "Saturn",
         "Pisces": "Jupiter"}

PERSONAL = ("Sun", "Moon", "Mercury", "Venus", "Mars")
ANGLES = ("Ascendant", "Midheaven")

SUN = {
    "Aries": "You'd rather be wrong fast than right slowly. You start the thing, send the text, book the flight, and sort out the details once you're already moving.",
    "Taurus": "You won't be hurried, and you're usually right not to be. What you build stays built, but one changed plan can wreck your whole afternoon.",
    "Gemini": "You need two things going at once to feel like yourself. Boredom is a real emergency for you, and you've left good things just because they stopped being new.",
    "Cancer": "You take things personally because you take them seriously. Years later, you still know exactly who showed up and who didn't.",
    "Leo": "It only counts if someone saw it. That isn't vanity: being witnessed is how you know you were really there.",
    "Virgo": "You see what's wrong before you see what's fine. It makes you brilliant at work and awake at 2am rewriting a sentence nobody else noticed.",
    "Libra": "Deciding alone feels like deciding with half the information. You ask three friends before you pick a restaurant, then want a fourth opinion.",
    "Scorpio": "There's no casual setting on you. You're all the way in or politely gone, and very few people get a second look behind the door.",
    "Sagittarius": "You need a bigger reason, or the details feel pointless. Being boxed in feels like a threat, and you say the honest thing before the tactful one.",
    "Capricorn": "You're playing a longer game than anyone in the room. From outside it looks cold; from inside, you're just already planning next year.",
    "Aquarius": "You see the pattern everyone else is standing in. It makes you clear-eyed, and very far away right when someone wanted you close.",
    "Pisces": "You walk into a room and leave with everyone's mood. Feeling things is easy; working out which feelings were ever yours is the hard part.",
}

MOON = {
    "Aries": "Your feelings arrive at full volume and leave just as fast. You're over it before anyone else has noticed there was an it.",
    "Taurus": "You calm down through your body: food, a bath, your own bed. You settle slowly and unsettle even slower, which is a strength until someone needs you to move.",
    "Gemini": "You haven't really felt something until you've said it out loud. You process by talking, texting and over-explaining, and silence leaves a feeling unfinished.",
    "Cancer": "You remember exactly how things felt, long after everyone else has moved on. You're the one who still has the birthday card from years ago.",
    "Leo": "You need your feelings seen, not solved. Being cheered on fixes more than any advice, and being ignored stings worse than being criticised.",
    "Virgo": "When you're upset, you find a job. You'll reorganize a drawer before you say what's wrong, and it works until the drawer is done.",
    "Libra": "You feel everyone else's mood before your own. You'll keep the peace for a week and only then notice you were furious.",
    "Scorpio": "You feel everything at full depth and show a fraction of it, on purpose. People who think they know you have usually met the edited version.",
    "Sagittarius": "When it gets heavy you need air: a walk, a drive, a plan to leave. Sometimes that's perspective and sometimes it's running, and you know which.",
    "Capricorn": "You manage feelings instead of having them, and you call it fine. It usually is. The one time it isn't, nobody sees it coming, including you.",
    "Aquarius": "You step back from your own feelings to study them. It keeps you steady, and it makes people think you don't care when you care a lot.",
    "Pisces": "Your mood and the room's mood blur together. You come home from a party carrying three people's problems and none of your own.",
}

RISING = {
    "Aries": "You come across as ready for a fight, even when you were just walking fast. People decide you're brave before you've done anything brave.",
    "Taurus": "You read as calm and unhurried, whatever is happening underneath. People lean on you because you look like you won't tip over.",
    "Gemini": "You read as quick and curious, and strangers talk to you in line at the store. People think they know you after ten minutes. They've met the trailer.",
    "Cancer": "You read as gentle, so people tell you things. What they miss is that you're quietly assessing them the whole time.",
    "Leo": "You take up more room than you think. People remember your entrance and your laugh, even on days you wanted to disappear.",
    "Virgo": "You read as composed and slightly reserved, like you're still checking the details. You usually are.",
    "Libra": "You read as easy to be around, which makes you very easy to hide behind. Nobody guesses you've been annoyed for an hour.",
    "Scorpio": "You read as contained and a little intense. People find you hard to place, and they keep trying anyway.",
    "Sagittarius": "You read as open and unbothered before you've decided whether you are. People invite you places on the strength of it.",
    "Capricorn": "You read as older than you are and more in control than you feel. People hand you the job before you've asked for it.",
    "Aquarius": "You read as slightly apart from the group, even in the middle of it. People find you interesting before they find you warm.",
    "Pisces": "You come across as soft and easy to talk to. Strangers tell you their life story, and you leave carrying some of it.",
}

HOUSE = {
    1: "how you come across and how you start things", 2: "money, worth, and what you hold onto",
    3: "how you talk, siblings, and everyday life", 4: "home, family, and where you come from",
    5: "romance, play, and whatever you make", 6: "work, routine, health, and the daily grind",
    7: "partnership and who you become around one person", 8: "intimacy, shared money, and what stays hidden",
    9: "belief, travel, and what broadens your outlook", 10: "career, reputation, and what you're known for",
    11: "friends, groups, and the future you want", 12: "solitude, memory, and what runs beneath the surface",
}

ELEMENT_NOTE = {
    "fire": "You run on momentum. Give you something to chase and you're unstoppable; take it away and you go flat within a week.",
    "earth": "You trust what you can touch, check and finish. Big talk without a plan makes you tune out.",
    "air": "You think your way through life before you feel your way through it. If you can't explain it yet, it isn't real to you yet.",
    "water": "You take everything in feeling-first, whether you want to or not. You knew the mood of the room before you took your coat off.",
}

MODALITY_NOTE = {
    "cardinal": "You're brilliant at starting. Finishing is the part that needs a system, and probably a friend checking in.",
    "fixed": "You hold your position. Changing your mind costs you a lot, which is exactly why it means something when you do.",
    "mutable": "You adapt to anything, fast. It's a strength right up until nobody, including you, knows where you actually stand.",
}

ASPECT_NOTE = {
    "conjunction": "these two are welded together in you; touch one and you've touched the other",
    "opposition": "these two pull in opposite directions, and other people tend to show you which one you've neglected",
    "square": "these two grind against each other, and the friction is usually what gets you moving",
    "trine": "these two back each other up without being asked, so you rarely notice how much it helps",
    "sextile": "these two help each other once you make the first move",
}


def natal_aspects(chart, max_orb=6.0):
    """Aspects between the natal placements themselves. `chart.aspects` compares
    transits to natal, which would pair every planet with itself here."""
    pts = {k: v["lon"] for k, v in chart["planets"].items()}
    pts.update({k: v["lon"] for k, v in chart["angles"].items()})
    angles = [("conjunction", 0), ("opposition", 180), ("square", 90),
              ("trine", 120), ("sextile", 60)]
    names = list(pts)
    out = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            sep = abs(pts[a] - pts[b]) % 360
            if sep > 180:
                sep = 360 - sep
            for label, exact in angles:
                orb = abs(sep - exact)
                if orb <= max_orb:
                    out.append({"a": a, "b": b, "aspect": label, "orb": round(orb, 2)})
    return sorted(out, key=lambda x: x["orb"])


def moon_sign_certain(y, m, d):
    """
    Without a birth time the Moon sign is not guaranteed either. The Moon covers
    roughly 13 degrees a day, so it crosses a sign boundary on about two days in
    five. Check this chart's actual day rather than assuming.
    """
    a = SIGNS[int(positions(jd_ut(y, m, d, 0.0))["Moon"]["lon"] // 30)]
    b = SIGNS[int(positions(jd_ut(y, m, d, 23.99))["Moon"]["lon"] // 30)]
    return a == b, a, b


def sign_steady(jd_centre, body):
    """
    (certain, signs) for a body across the 24 hours centred on `jd_centre`.

    An unknown-time chart is built at local noon, so noon plus or minus twelve
    hours is exactly her local birth day — no timezone needed. The old check
    used the UT day, and in Los Angeles that called a third of Moon-ingress
    days certain when they weren't.
    """
    seen = []
    for h in range(-12, 13):
        sign = SIGNS[int(positions(jd_centre + h / 24)[body]["lon"] // 30)]
        if sign not in seen:
            seen.append(sign)
    return len(seen) == 1, seen


def unsure(a):
    """The points whose sign the birthday alone can't settle: {"Sun", "Moon"},
    one of them, or neither. Always empty with a birth time."""
    return {p for p, ok in (("Sun", a.get("sun_sign_certain", True)),
                            ("Moon", a.get("moon_sign_certain", True))) if not ok}


def unsure_signs(chart, time_known=True):
    """{"Moon": ["Sagittarius", "Capricorn"]} for each point that changed sign on
    an unknown-time birth day, in the order it passed through them."""
    if time_known or not chart or not chart.get("jd"):
        return {}
    found = {p: sign_steady(chart["jd"], p) for p in ("Sun", "Moon")}
    return {p: signs for p, (steady, signs) in found.items() if not steady}


def moon_linked(chart, time_known=True, orb=6.0):
    """True when an untimed chart's noon Moon makes a link this close, which is
    what anything written before those were left out may have stated."""
    return not time_known and bool(chart) and any(
        "Moon" in (t["a"], t["b"]) for t in natal_aspects(chart, orb))


def sure(chart, a):
    """
    (chart, analysis, unsure points) with every point the birthday can't settle
    taken out, for anything that writes about a person. A sign left in the facts
    is a sign that gets stated. The caller's own chart is left alone.
    """
    gone = unsure(a)
    if gone:
        chart, a = copy.deepcopy(chart), copy.deepcopy(a)
        for p in gone:
            chart["planets"].pop(p, None)
        a["tight_aspects"] = [t for t in a["tight_aspects"] if not gone & {t["a"], t["b"]}]
        a["stelliums"] = [s for s in a["stelliums"] if not gone & set(s["planets"])]
    return chart, a, gone


def analyze(chart, time_known=True, birth_ymd=None, rulerships=None):
    """
    Everything the reading is allowed to claim.

    With no birth time, that is much less than it looks. The ascendant moves
    through all twelve signs in a day — measured on one real chart, eight
    distinct rising signs across twenty-four hours — so the rising sign, every
    house placement, the chart ruler and anything angular are not approximate
    without a time. They are invented. They get omitted rather than guessed.
    """
    planets, angles = chart["planets"], chart["angles"]

    def sign_of(lon):
        return SIGNS[int(lon // 30)]

    asc_sign = sign_of(angles["Ascendant"]["lon"])
    big3 = {
        "sun": {"sign": planets["Sun"]["sign"],
                "house": planets["Sun"]["house"] if time_known else None},
        "moon": {"sign": planets["Moon"]["sign"],
                 "house": planets["Moon"]["house"] if time_known else None},
        "rising": {"sign": asc_sign} if time_known else None,
    }

    moon_certain = sun_certain = True
    moon_signs, sun_signs = [planets["Moon"]["sign"]], [planets["Sun"]["sign"]]
    if not time_known:
        if chart.get("jd"):
            moon_certain, moon_signs = sign_steady(chart["jd"], "Moon")
            sun_certain, sun_signs = sign_steady(chart["jd"], "Sun")
        elif birth_ymd:
            moon_certain, lo, hi = moon_sign_certain(*birth_ymd)
            moon_signs = [lo] if moon_certain else [lo, hi]
    # A sign that may not be hers is not evidence for anything below.
    guessed = {p for p, ok in (("Sun", sun_certain), ("Moon", moon_certain)) if not ok}

    # Weighted: the personal planets and the angles carry a chart, the outers
    # describe a generation.
    elements, modalities = {}, {}
    for name, p in planets.items():
        if name in ("TrueNode", "Chiron"):
            continue
        if name in guessed:
            continue
        w = 2 if name in PERSONAL else 1
        elements[ELEMENT[p["sign"]]] = elements.get(ELEMENT[p["sign"]], 0) + w
        modalities[MODALITY[p["sign"]]] = modalities.get(MODALITY[p["sign"]], 0) + w
    # The angles are weighted heavily because they carry a chart — which is
    # exactly why they must not count when the birth time is unknown. Including
    # a guessed ascendant here would tilt the whole balance on noise.
    if time_known:
        for a in ANGLES:
            sg = sign_of(angles[a]["lon"])
            elements[ELEMENT[sg]] = elements.get(ELEMENT[sg], 0) + 2
            modalities[MODALITY[sg]] = modalities.get(MODALITY[sg], 0) + 2

    by_house, by_sign = {}, {}
    for name, p in planets.items():
        if name in ("TrueNode", "Chiron"):
            continue
        by_house.setdefault(p["house"], []).append(name)
        # A Moon that could be in either of two signs is not evidence for a
        # stellium in one of them: "3 planets in Capricorn: Moon, Uranus,
        # Neptune" was two planets and a coin flip.
        if name in guessed:
            continue
        by_sign.setdefault(p["sign"], []).append(name)

    # A stellium usually shows up twice — the same planets sit in one sign AND
    # one house. Reporting both reads as two findings when it is one, so they
    # are merged and the house leads, being the more specific claim.
    stelliums = []
    house_st = {h: ps for h, ps in sorted(by_house.items()) if len(ps) >= 3}
    sign_st = {sg: ps for sg, ps in by_sign.items() if len(ps) >= 3}
    for h, ps in house_st.items():
        also = next((sg for sg, sps in sign_st.items() if set(sps) == set(ps)), None)
        stelliums.append({"kind": "house", "where": h, "planets": ps, "also_sign": also})
        if also:
            sign_st.pop(also)
    for sg, ps in sign_st.items():
        stelliums.append({"kind": "sign", "where": sg, "planets": ps, "also_sign": None})

    aspects = natal_aspects(chart)
    tight = [a for a in aspects if a["orb"] <= 2.0
             and (a["a"] in PERSONAL + ANGLES or a["b"] in PERSONAL + ANGLES)]
    if not time_known:
        # The angles move all day; an aspect to one of them means nothing here.
        # Nor does one to the Moon, even when its sign holds: it can be seven
        # degrees from where noon puts it, and these are within two.
        moves = {*ANGLES, "Moon"}
        tight = [a for a in tight if not moves & {a["a"], a["b"]}]
    tight = tight[:5]

    if not time_known:
        # A house stellium is an artifact of the assumed noon; a sign stellium
        # is not. Keep the second, drop the first.
        stelliums = [s for s in stelliums if s["kind"] == "sign"]

    # Whichever scheme the app is configured for — it decides the chart
    # ruler, and it should agree with the corpus voice.
    ruler = tradition.rulerships(rulerships).get(asc_sign, RULER[asc_sign])
    return {
        "big3": big3,
        "time_known": time_known,
        "moon_sign_certain": moon_certain,
        # Every sign the Moon passes through across her birth day, in order.
        "moon_signs": moon_signs,
        "sun_sign_certain": sun_certain,
        "sun_signs": sun_signs,
        "unknown": [] if time_known else [
            "rising sign", "every house placement", "the chart ruler",
            "which planets are angular",
        ],
        "element": max(elements, key=elements.get),
        "element_counts": elements,
        "modality": max(modalities, key=modalities.get),
        "modality_counts": modalities,
        "stelliums": stelliums,
        "tight_aspects": tight,
        "retrogrades": [n for n, p in planets.items()
                        if p["retrograde"] and n not in ("TrueNode",)],
        "angular": [n for n, p in planets.items()
                    if p["house"] in (1, 4, 7, 10) and n in PERSONAL] if time_known else [],
        "loaded_houses": ([h for h, ps in sorted(by_house.items()) if len(ps) >= 2]
                          if time_known else []),
        "chart_ruler": ({"planet": ruler, "sign": planets[ruler]["sign"],
                         "house": planets[ruler]["house"]}
                        if time_known and ruler in planets else None),
    }
