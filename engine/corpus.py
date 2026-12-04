"""
The interpretation corpus.

Roughly eleven hundred combinations, built compositionally rather than written
out flat — which is not a shortcut, it is how the subject actually works. An
astrologer does not memorise "Saturn in Scorpio in the 8th". They know what
Saturn does, what Scorpio does to whatever it touches, what the 8th house is
about, and they compose. Forty well-made primitives beat eleven hundred
mediocre strings, and they stay consistent with each other.

The piece that keeps it from reading mechanically is **essential dignity**.
Saturn in Libra is exalted and reads as competence; Saturn in Aries is in fall
and reads as the same function under strain. That is real traditional doctrine,
it is computable from the chart, and it is the first thing a practitioner checks.

This is source material handed to the model, not prose shown to a user. It needs
to be accurate, specific and dense — the voice happens downstream.

NOT REVIEWED BY AN ASTROLOGER. It is substantively conventional Western natal
astrology, and it is the thing to put in front of one instead of a blank page.
"""

# --------------------------------------------------------------- primitives

PLANETS = {
    "Sun":     dict(keyword="identity", function="what you are organized around",
                    wants="to matter, and to be seen mattering",
                    costs="everything becomes about whether it counted"),
    "Moon":    dict(keyword="emotional life", function="how you take care of yourself and register feeling",
                    wants="safety, and something familiar to return to",
                    costs="moods arrive before the reasons for them"),
    "Mercury": dict(keyword="mind", function="how you think and how you say it",
                    wants="to understand, and to be understood exactly",
                    costs="the explaining outlasts anyone's patience for it"),
    "Venus":   dict(keyword="desire", function="what you want and how you go about being wanted",
                    wants="closeness on terms that feel good",
                    costs="peace gets chosen over honesty"),
    "Mars":    dict(keyword="drive", function="how you push, and what you do with anger",
                    wants="to act, and to win the thing worth winning",
                    costs="the fight starts before the thinking finishes"),
    "Jupiter": dict(keyword="appetite for more", function="where you expand and what you believe is possible",
                    wants="more room, and a bigger frame to put things in",
                    costs="more is not always better and it takes a while to notice"),
    "Saturn":  dict(keyword="discipline", function="where you meet limits and build something that lasts",
                    wants="to be solid, and to have earned it",
                    costs="nothing feels finished, including you"),
    "Uranus":  dict(keyword="restlessness", function="where you break your own pattern",
                    wants="freedom, and the truth even when it costs the arrangement",
                    costs="disruption for its own sake reads as progress"),
    "Neptune": dict(keyword="imagination", function="where the edges dissolve — imagination, longing, escape",
                    wants="something larger than the literal",
                    costs="you cannot always tell what is true from what you needed"),
    "Pluto":   dict(keyword="intensity", function="what gets stripped down and rebuilt",
                    wants="depth, and control over what already controlled you",
                    costs="you cannot do it halfway even when halfway would do"),
}

# Points that are not planets but turn up in transits every day. Kept out of
# PLANETS so the placement/aspect tables (and coverage()) stay planet-only; the
# transit reading needs them, or about a third of Today's headlines arrived
# with an empty meaning.
POINTS = {
    "TrueNode":  dict(keyword="direction", name="North Node",
                      function="the direction you are growing toward, and the unfamiliar pull of it"),
    "Chiron":    dict(keyword="old sore spot", name="Chiron",
                      function="where an old hurt lives and where you know how to help others with it"),
    "Ascendant": dict(keyword="way of meeting the world", name="rising",
                      function="how you come across and how you start"),
    "Midheaven": dict(keyword="public direction", name="Midheaven",
                      function="career, reputation, what you are aiming at in public"),
}

SIGNS = {
    "Aries":       dict(style="fast and first, without waiting for permission",
                        shadow="starts more than it finishes"),
    "Taurus":      dict(style="slowly and physically, and once it commits, it stays",
                        shadow="digs in past the point of usefulness"),
    "Gemini":      dict(style="through talk, in several directions at once",
                        shadow="skims the surface when depth was the point"),
    "Cancer":      dict(style="protectively, and it remembers everything",
                        shadow="takes it personally and keeps it"),
    "Leo":         dict(style="warmly and visibly, and it wants someone to see it",
                        shadow="needs the audience more than it admits"),
    "Virgo":       dict(style="carefully, noticing what is wrong first",
                        shadow="mistakes the flaw for the whole"),
    "Libra":       dict(style="in relation to someone else, weighing both sides",
                        shadow="loses its own position while finding the fair one"),
    "Scorpio":     dict(style="privately and completely, or not at all",
                        shadow="controls by withholding"),
    "Sagittarius": dict(style="broadly, chasing the bigger point",
                        shadow="leaves before the difficult part"),
    "Capricorn":   dict(style="patiently, building toward something structural",
                        shadow="postpones the living until the work is done"),
    "Aquarius":    dict(style="at a slight distance, seeing the bigger pattern rather than the single case",
                        shadow="detaches exactly when presence was needed"),
    "Pisces":      dict(style="openly, absorbing whatever mood is in the room",
                        shadow="struggles to find the line between itself and everyone else"),
}

HOUSES = {
    1:  "how you come across and how you start",
    2:  "money, worth, and what you hold onto",
    3:  "how you talk, siblings, and everyday life",
    4:  "home, family, and where you come from",
    5:  "romance, play, and whatever you make",
    6:  "work, routine, health, and the daily grind",
    7:  "partnership, and who you become around one person",
    8:  "intimacy, other people's resources, what stays hidden",
    9:  "belief, travel, and what broadens your outlook",
    10: "career, reputation, and what you're known for",
    11: "friends, groups, and the future you want",
    12: "solitude, memory, and what runs beneath the surface",
}

ASPECTS = {
    "conjunction": dict(quality="are fused, so they never operate separately in you",
                        tone="this makes both louder, without being good or bad in itself"),
    "opposition":  dict(quality="pull against each other, a tug-of-war you keep negotiating rather than settling",
                        tone="it usually shows up through other people"),
    "square":      dict(quality="rub against each other, and the friction keeps you moving",
                        tone="it's uncomfortable, and it's often the reason you act"),
    "trine":       dict(quality="flow together easily, and you can rely on that",
                        tone="because it comes so easily, you rarely notice it working"),
    "sextile":     dict(quality="can help each other, but only if you take the opening",
                        tone="it's available, but it doesn't happen automatically"),
}

# ------------------------------------------------------- essential dignity
# Traditional rulerships, matching engine/interpret.RULER. This is the table an
# astrologer checks first, and the difference between a planet working with the
# grain and against it.

DOMICILE = {"Sun": ["Leo"], "Moon": ["Cancer"], "Mercury": ["Gemini", "Virgo"],
            "Venus": ["Taurus", "Libra"], "Mars": ["Aries", "Scorpio"],
            "Jupiter": ["Sagittarius", "Pisces"], "Saturn": ["Capricorn", "Aquarius"]}
EXALTATION = {"Sun": "Aries", "Moon": "Taurus", "Mercury": "Virgo",
              "Venus": "Pisces", "Mars": "Capricorn", "Jupiter": "Cancer",
              "Saturn": "Libra"}
OPPOSITE = {"Aries": "Libra", "Taurus": "Scorpio", "Gemini": "Sagittarius",
            "Cancer": "Capricorn", "Leo": "Aquarius", "Virgo": "Pisces",
            "Libra": "Aries", "Scorpio": "Taurus", "Sagittarius": "Gemini",
            "Capricorn": "Cancer", "Aquarius": "Leo", "Pisces": "Virgo"}

DIGNITY_NOTE = {
    # About her, not about the rule. "Under strain in this sign" described the
    # planet; these describe what it's like to be her with it.
    "domicile":  "you don't have to try at this one; it runs on its own, "
                 "and people assume it's effortless because it is",
    "exalted":   "this is one of your real strengths, and you undersell it",
    "detriment": "this one runs against your grain, so you learned it on "
                 "purpose, which is why you can explain it better than people "
                 "who never had to",
    "fall":      "this part of you comes out awkwardly under pressure; "
                 "it's real even when it's clumsy",
}


def dignity(planet, sign):
    """domicile / exalted / detriment / fall / None."""
    if sign in DOMICILE.get(planet, []):
        return "domicile"
    if EXALTATION.get(planet) == sign:
        return "exalted"
    if any(OPPOSITE[s] == sign for s in DOMICILE.get(planet, [])):
        return "detriment"
    ex = EXALTATION.get(planet)
    if ex and OPPOSITE[ex] == sign:
        return "fall"
    return None


# ---------------------------------------------------------------- composers
# Each returns structured facts, not finished prose. The model writes the voice;
# these decide what is true about the combination.

def _ordinal(n):
    return f"{n}{'th' if 11 <= n % 100 <= 13 else {1:'st',2:'nd',3:'rd'}.get(n % 10,'th')}"


def placement(planet, sign, house=None):
    """A planet in a sign, optionally in a house. The most-asked combination."""
    p, s = PLANETS.get(planet), SIGNS.get(sign)
    if not p or not s:
        return None
    dig = dignity(planet, sign)
    out = {
        "planet": planet, "sign": sign, "house": house,
        "keyword": p["keyword"],
        "function": p["function"],
        "expressed": s["style"],
        "wants": p["wants"],
        "costs": p["costs"],
        "shadow": s["shadow"],
        "dignity": dig,
        "dignity_note": DIGNITY_NOTE[dig] if dig else None,
        "reading": f"Your {p['keyword']} works {s['style']}.",
    }
    if house:
        out["arena"] = HOUSES[house]
        out["reading"] += f" It plays out in {HOUSES[house]}."
    if dig:
        out["reading"] += f" {DIGNITY_NOTE[dig].capitalize()}."
    return out


# Two parts of her that are linked for life, said about her. The pair and the
# orb travel separately as the receipt.
#
# Every trine used to end "You can lean on that, and you probably under-use
# it." and every sextile "…when you make the effort", so three aspects on one
# screen read as one sentence three times. Now the sentence comes from the
# combination: the pairs of personal planets and angles are written out one by
# one, and a slow planet touching a personal one has its own line per aspect,
# about the part of her it touches. LINK_FOR_YOU is the last resort, for pairs
# of slow planets (a generation's aspect, not hers).
_FAMILY = {"conjunction": "fuse", "trine": "flow", "sextile": "flow",
           "square": "tense", "opposition": "tense"}

# Pairs of personal planets and angles: fused, flowing, or in tension. Pairs
# that can only ever be conjunct (the Sun never gets far from Mercury or Venus)
# have only that line.
PAIR_FOR_YOU = {
    ("Sun", "Moon"): dict(
        fuse="What you want and what you need are the same thing. It makes you clear, and very hard to talk out of anything.",
        flow="What you want and what you need mostly agree. You don't waste much time arguing with yourself, and people find you easy to read.",
        tense="What you want and what you need keep arguing. You've talked yourself into and out of the same decision in one evening."),
    ("Sun", "Mercury"): dict(
        fuse="You think in the first person. Your opinions are part of who you are, so criticism of an idea lands like criticism of you."),
    ("Sun", "Venus"): dict(
        fuse="You want to be liked, and you're good at it. Charm is your default setting, and open conflict throws you more than you show."),
    ("Sun", "Mars"): dict(
        fuse="You go after things with your whole self. When you're in, everyone knows, and you take losing very personally.",
        flow="You act on what you want without much warm-up. Decide, move, done, and people call it confidence.",
        tense="You fight harder than the moment needs. Something small becomes a stand, and then you're defending a hill you never wanted."),
    ("Sun", "Ascendant"): dict(
        fuse="What people see is pretty much what you are. You couldn't play it cool if you tried.",
        flow="How you come across matches who you are, so first impressions of you tend to stick, in your favor.",
        tense="People meet one version of you and live with another, and you're tired of correcting the first impression."),
    ("Sun", "Midheaven"): dict(
        fuse="You want to be known for something, and you've been choosing what since you were young.",
        flow="Your work and your sense of yourself pull the same way. Being good at your job feels like being yourself.",
        tense="Who you are and what you're supposed to become keep clashing. The job that looks right on paper feels like a costume."),
    ("Moon", "Mercury"): dict(
        fuse="You can't think and feel separately. You talk out every mood and feel every conversation.",
        flow="You can put a feeling into words while it's still happening, which makes you the friend people call at midnight.",
        tense="Your head and your heart tell different stories. You say you're fine while drafting the three-paragraph text you won't send."),
    ("Moon", "Venus"): dict(
        fuse="You need affection the way other people need lunch. A cold reply can ruin your afternoon, and a kind one can fix it.",
        flow="You know how to make people feel looked after, and you let them look after you. Comfort runs both ways with you.",
        tense="What you need and who you're drawn to don't match. You go for the exciting one, then miss feeling safe."),
    ("Moon", "Mars"): dict(
        fuse="Your feelings come out as action. Upset, you clean the kitchen at midnight or send the text straight away.",
        flow="You act on your feelings fast and it usually works. You stand up for your people without having to think about it.",
        tense="Your temper lives next door to your feelings. You snap, regret it within the hour, then get cross with yourself for snapping."),
    ("Moon", "Ascendant"): dict(
        fuse="Your mood is on your face. People know how you feel before you've decided whether to tell them.",
        flow="You come across as warm and readable, and people relax around you quickly.",
        tense="You look calmer than you feel. People are surprised when you finally say how much something got to you."),
    ("Moon", "Midheaven"): dict(
        fuse="Your feelings go to work with you. You need a job you care about, and everyone can tell when you don't.",
        flow="You do your best work when you feel safe, and you're good at making work feel like home for other people.",
        tense="Home and work keep fighting over the same hours, and whichever one loses leaves you feeling guilty."),
    ("Mercury", "Venus"): dict(
        fuse="You flirt in sentences. The right words do more for you than flowers, and you know exactly how to word a compliment.",
        flow="You can say the hard thing nicely. People forgive you a lot because of how you put it.",
        tense="You say the nice thing instead of the true one, then resent having said it."),
    ("Mercury", "Mars"): dict(
        fuse="You think fast and say it faster. You win arguments, and occasionally regret how.",
        flow="You can make a decision and the case for it in one breath. People listen when you get going.",
        tense="Your words come out sharper than you meant. You hit send, reread it, and wince."),
    ("Venus", "Mars"): dict(
        fuse="What you want and how you go after it are the same move. When you're attracted to someone, they know.",
        flow="Flirting comes easily to you. You know what you want and you're not shy about letting someone see it.",
        tense="You want closeness and you want a fight, often from the same person on the same night."),
    ("Mercury", "Ascendant"): dict(
        fuse="People hear you before they see you. You're the one asking questions in the first five minutes.",
        flow="You talk easily with strangers, and people remember what you said.",
        tense="What you say and how you come across don't always match. You mean it as a joke and it lands as a verdict."),
    ("Mercury", "Midheaven"): dict(
        fuse="Your mouth is your career. Words, pitches and ideas are what people will know you for.",
        flow="You explain your work well, and it gets you further than you'd expect.",
        tense="You say too much or too little at work, then replay the meeting on the way home."),
    ("Venus", "Ascendant"): dict(
        fuse="People like you on sight, and you learned early how to use that.",
        flow="Charm comes naturally. You can make a tense room comfortable without saying much.",
        tense="You want to be liked and you hate needing it. You perform easygoing, then resent the performance."),
    ("Venus", "Midheaven"): dict(
        fuse="You want your work to be beautiful, or to be loved for it, ideally both.",
        flow="People like working with you, and being pleasant has quietly done a lot for your career.",
        tense="Love and ambition fight over your calendar, and you feel guilty choosing either."),
    ("Mars", "Ascendant"): dict(
        fuse="You come on stronger than you mean to. People read you as ready for a fight before you've said a word.",
        flow="You take the first step without waiting, and people follow because you look sure.",
        tense="You walk in braced for resistance, and sometimes you start the fight you were bracing for."),
    ("Mars", "Midheaven"): dict(
        fuse="You want to win at work, and you want people to see you win.",
        flow="Ambition looks good on you. You go after the job and usually get it.",
        tense="You clash with bosses and rules, and you'd rather quit than be managed badly."),
    ("Ascendant", "Midheaven"): dict(
        fuse="People judge your ambition by your first impression, so how you walk in matters more to your career than it should.",
        flow="People judge your ambition by your first impression, and yours tends to help.",
        tense="People judge your ambition by your first impression, and the two don't always tell the same story."),
}

# The part of her a slow planet touches, as a singular noun phrase.
TOUCHED = {"Sun": "your ego", "Moon": "your mood", "Mercury": "your mind",
           "Venus": "your love life", "Mars": "your ambition",
           "Ascendant": "the way you come across", "Midheaven": "your career"}

# What a slow planet does to that part of her, per aspect.
SLOW_FOR_YOU = {
    "Jupiter": dict(
        conjunction="{X} runs big. You give it more room, more hope and more airtime than anyone asked for.",
        trine="{X} lands on its feet more often than it should. You expect it to work out, and it mostly does.",
        sextile="{X} gets lucky when you say yes. The offer you nearly turned down is usually the good one.",
        square="{X} overshoots. You promise more, want more and plan more than one week can hold.",
        opposition="{X} swings between too much and not enough, and other people are usually the ones who tell you which."),
    "Saturn": dict(
        conjunction="{X} came with homework. You take it seriously, you doubt it early, and it gets sturdier every year.",
        trine="{X} has a backbone. You can be patient with it, and what you build there holds.",
        sextile="{X} improves the moment you put a routine around it. Structure helps you here more than inspiration does.",
        square="{X} comes with a strict inner critic. You hold it to a standard you'd never set for a friend.",
        opposition="{X} keeps running into someone else's rules: a boss, a parent, a partner who wants it done properly."),
    "Uranus": dict(
        conjunction="{X} doesn't follow a script. The minute it feels predictable, you change something, sometimes everything.",
        trine="{X} handles change well. You can reinvent it overnight and land fine.",
        sextile="{X} gets better when you try the odd idea. The unusual option tends to work for you.",
        square="{X} is jumpy. You cut things off, switch plans, then wonder why everything feels unsettled.",
        opposition="{X} keeps colliding with people who won't be pinned down, and part of you envies them."),
    "Neptune": dict(
        conjunction="{X} has no hard edges. You feel your way through it, and sometimes believe what you hoped over what happened.",
        trine="{X} has imagination on tap. You can turn a vague feeling into something people want to keep.",
        sextile="{X} softens when you make room for music, water or a long daydream. That isn't wasted time for you.",
        square="{X} goes foggy under pressure. You see what you wanted to see, then feel blindsided later.",
        opposition="{X} keeps meeting people you want to rescue or be rescued by. Check who's actually in front of you."),
    "Pluto": dict(
        conjunction="{X} has no casual setting. It's all or nothing, and you'd rather burn it down than fake it.",
        trine="{X} can rebuild itself from scratch. You come back from things that would flatten other people.",
        sextile="{X} gets stronger every time you look at the uncomfortable part on purpose.",
        square="{X} is wrapped up in control. You hold on hard, and letting go feels like losing.",
        opposition="{X} keeps getting tangled in other people's power games, and you're not always the innocent one."),
    "Chiron": dict(
        conjunction="{X} carries an old bruise. You're quietly expert at it because it hurt first.",
        trine="{X} is where old hurt turned into skill. You know the mistakes because you made them, and you're kind about it.",
        sextile="{X} gets easier every time you say the old hurt out loud.",
        square="{X} has a sore spot that one careless comment can still find in seconds.",
        opposition="{X} gets poked by other people's careless comments, and you end up teaching them where it hurts."),
    "TrueNode": dict(
        conjunction="{X} is where you're headed, not where you're comfortable. It's supposed to feel new.",
        trine="{X} moves you toward the person you're becoming without much fuss.",
        sextile="{X} opens doors toward where you're going, if you walk through them.",
        square="{X} keeps getting stuck between old habits and the next version of you.",
        opposition="{X} keeps pulling you back toward the familiar when the growth is the other way."),
}

# A second line for each, so one slow planet touching two parts of her on the
# same aspect doesn't say the same sentence twice.
SLOW_FOR_YOU_ALT = {
    "Jupiter": dict(
        conjunction="{X} has no small setting. Whatever you feel or want there, you feel or want a lot of it.",
        trine="{X} gets the benefit of the doubt, from you and from other people. Things tend to go your way there.",
        sextile="{X} grows every time you say yes to something slightly too big.",
        square="{X} doesn't know when to stop. One more plan, one more yes, one more thing on the list.",
        opposition="{X} gets inflated by other people: their big ideas, their promises, their plans for you."),
    "Saturn": dict(
        conjunction="{X} grew up early. You learned to be careful with it before anyone told you to.",
        trine="{X} is built to last. You're patient with it, and it pays you back.",
        sextile="{X} rewards practice. Every time you repeat the boring version, it gets steadier.",
        square="{X} feels like it's on probation. You keep waiting to be told you did it wrong.",
        opposition="{X} keeps getting measured against someone else's standard, and you mind more than you say."),
    "Uranus": dict(
        conjunction="{X} runs on surprise. You're at your best the week everything changes.",
        trine="{X} gets better with a little chaos. You adapt fast when a plan falls apart.",
        sextile="{X} wakes up when you do something you've never done. Pick the unfamiliar option.",
        square="{X} gets restless fast. Nothing stays settled long, and part of you likes it that way.",
        opposition="{X} keeps getting shaken up by people who break the rules you were following."),
    "Neptune": dict(
        conjunction="{X} is half real, half dream. You see what could be so clearly you forget it isn't here yet.",
        trine="{X} is soft around the edges, in a good way. You pick up moods the way a radio picks up stations.",
        sextile="{X} gets clearer after music, a swim or a long walk. Make time for the drift.",
        square="{X} goes blurry when it matters. You trust the hopeful version and skip the evidence.",
        opposition="{X} keeps getting tangled with people who are hard to pin down. Ask for the plain answer."),
    "Pluto": dict(
        conjunction="{X} runs deep. You feel it more intensely than you show, and you never do it halfway.",
        trine="{X} has staying power. When you commit there, you change things for good.",
        sextile="{X} changes for the better when you stop protecting the old version of it.",
        square="{X} gets intense under pressure. You'd rather control the situation than trust it.",
        opposition="{X} draws in people who want power over it, and you push back hard."),
    "Chiron": dict(
        conjunction="{X} is where you got hurt first, and where you're wisest now.",
        trine="{X} helps other people heal. You say the thing you wish someone had said to you.",
        sextile="{X} heals a little more each time you help someone else with the same thing.",
        square="{X} flinches at old criticism, even years later. You hear it in comments nobody meant.",
        opposition="{X} keeps meeting people who press the old bruise, and you learn something from every one."),
    "TrueNode": dict(
        conjunction="{X} is the thing you're here to grow into. It feels new on purpose.",
        trine="{X} grows in the right direction when you stop overthinking it.",
        sextile="{X} has small openings toward who you're becoming. Take the small ones.",
        square="{X} keeps catching you choosing comfort over growth.",
        opposition="{X} keeps reaching for the old, safe version of you. The growth is the other way."),
}
# Which of the two lines each part of her gets first. The Moon and the rising
# sign are on different sides because they share slow aspects so often.
_SLOW_SIDE = {"Sun": 0, "Moon": 1, "Mercury": 0, "Venus": 1, "Mars": 0,
              "Ascendant": 0, "Midheaven": 1}

# Last resort: two slow planets, or anything the tables above don't cover.
LINK_FOR_YOU = {
    "conjunction": "{a} and {b} are welded together in you. Touch one and you've touched the other.",
    "trine": "{a} and {b} back each other up without being asked.",
    "sextile": "{a} and {b} help each other once you make the first move.",
    "square": "{a} and {b} grind against each other, and the friction is usually what gets you moving.",
    "opposition": "{a} and {b} pull in opposite directions, and other people tend to show you which one you've neglected.",
}


def link_for_you(a, b, aspect, variant=0):
    """A natal aspect as a sentence about her, or None without a table entry.
    `variant` asks for the other wording where there is one, so a screen that
    already used one line can show the next aspect differently."""
    if a == b or aspect not in _FAMILY:
        return None
    fam = _FAMILY[aspect]
    for pair in ((a, b), (b, a)):
        line = PAIR_FOR_YOU.get(pair, {}).get(fam)
        if line:
            return line
    for slow, touched in ((a, b), (b, a)):
        if slow in SLOW_FOR_YOU and touched in TOUCHED:
            x = TOUCHED[touched]
            table = (SLOW_FOR_YOU, SLOW_FOR_YOU_ALT)[(_SLOW_SIDE[touched] + variant) % 2]
            return table[slow][aspect].format(X=x[0].upper() + x[1:])
    pa, pb = YOUR_AREA.get(a), YOUR_AREA.get(b)
    t = LINK_FOR_YOU.get(aspect)
    if not (pa and pb and t):
        return None
    out = t.format(a=pa, b=pb)
    return out[0].upper() + out[1:]


def aspect_between(a, b, aspect):
    """Two natal placements in relationship."""
    pa, pb, asp = PLANETS.get(a), PLANETS.get(b), ASPECTS.get(aspect)
    if not pa or not pb or not asp or a == b:
        return None
    mechanism = (f"Your {pa['keyword']} and your {pb['keyword']} "
                 f"{asp['quality']}. {asp['tone'][0].upper()}{asp['tone'][1:]}.")
    return {
        "pair": f"{a} {aspect} {b}", "aspect": aspect,
        "quality": asp["quality"], "tone": asp["tone"],
        "reading": link_for_you(a, b, aspect) or mechanism,
        "mechanism": mechanism,
        "tension": aspect in ("square", "opposition"),
    }


# How a moving planet touches a fixed one, for today. ASPECTS describes two
# natal planets bound for life ("fused, so they never operate separately in
# you"), and the transit gloss used to borrow it: "Mars is meeting your identity
# — fused, so they never operate separately in you. It passes quickly." A square
# was still "meeting". The model echoed it (audit MEDIUM-5).
TRANSIT_ASPECTS = {
    "conjunction": dict(verb="is arriving on",
                        quality="that part of you is switched on and louder than usual"),
    "square":      dict(verb="is pressing on",
                        quality="it chafes, and the friction pushes you to act"),
    "opposition":  dict(verb="is pulling against",
                        quality="it tends to show up through someone else, asking for balance"),
    "trine":       dict(verb="is flowing to",
                        quality="that part of you comes easier than usual"),
    "sextile":     dict(verb="is opening a door to",
                        quality="there is an opening, if you take it"),
}


# ---------------------------------------------------- transits, about her
#
# The reading used to be built from the mechanism: "Chiron is arriving on your
# appetite for more: that part of you is switched on and louder than usual."
# Every word was true, and she had to translate it into her own life herself.
# Now the sentence is about her life — which part of it, and what today does
# to it — and the planets travel with it as the reason, shown underneath.

# The part of her life each natal point stands for, as the object of a sentence.
YOUR_AREA = {
    "Sun": "who you are", "Moon": "your heart", "Mercury": "what's on your mind",
    "Venus": "your love life", "Mars": "what you're going after",
    "Jupiter": "your hopes", "Saturn": "your responsibilities",
    "Uranus": "your need for freedom", "Neptune": "your dreams",
    "Pluto": "what you keep private", "Chiron": "an old hurt",
    "TrueNode": "the direction you're growing in", "Ascendant": "how you come across",
    # One noun phrase each, no "and": two of them get joined in one sentence.
    "Midheaven": "your career", "IC": "your home life",
    "Descendant": "your closest relationships",
}

# What each moving planet does to that part of her life: meeting it (fuse),
# easing it (flow), or pressing on it (tense). Fast movers speak of today;
# slow ones of right now, and say how long.
_TRANSIT_TONE = {"conjunction": "fuse", "trine": "flow", "sextile": "flow",
                 "square": "tense", "opposition": "tense"}
YOUR_DAY = {
    "Sun": dict(
        fuse="Today puts {area} on show. Let people see it; don't explain it.",
        flow="Things come easily around {area} today. Say yes to the first good thing.",
        tense="Today pokes at {area}. If you snap at someone, that's why. Apologize fast."),
    "Moon": dict(
        fuse="Your mood rides on {area} today and turns by the hour. Don't decide anything late at night.",
        flow="There's a softness around {area} today. Text the person you'd tell first.",
        tense="You're touchy about {area} today. Eat something before you reply to anyone. It passes in a day or two."),
    "Mercury": dict(
        fuse="You can't stop thinking about {area} today. Write it down so it stops looping.",
        flow="You can say what you mean about {area} today. Send the message you've drafted.",
        tense="Anything you say about {area} comes out wrong today. Read it twice before you send it."),
    "Venus": dict(
        fuse="Something sweet lands on {area} today. Take the compliment without arguing.",
        flow="Things go easy around {area} today. Make a plan you'd actually enjoy.",
        tense="You want comfort around {area} today. Skip the late-night order and call someone."),
    "Mars": dict(
        fuse="There's heat and urgency around {area} today. Use it on a task, not a person.",
        flow="You've got push for {area} today. Do the hard part first.",
        tense="Everything around {area} feels rushed today. Count to ten before you hit send."),
    "Jupiter": dict(
        fuse="There's room to grow around {area} right now. Ask for more than you planned to.",
        flow="Lucky breaks turn up around {area} right now. Say yes to the invitation.",
        tense="You'll overdo it around {area} right now. Pick one thing and do it properly."),
    "Saturn": dict(
        fuse="Life is checking how serious you are about {area}. What you build now holds.",
        flow="Work you put into {area} right now sticks. Make the boring plan.",
        tense="Things around {area} feel heavy right now. Do one small, boring thing about it each day."),
    "Uranus": dict(
        fuse="Something around {area} wants shaking up right now. Change one thing you'd normally never touch.",
        flow="There's room for something new around {area} right now. Try the odd idea.",
        tense="You're restless about {area} right now. Change one thing; don't burn it all down to feel free."),
    "Neptune": dict(
        fuse="Everything around {area} looks soft-focus right now. Enjoy it, and check the details twice.",
        flow="Your imagination runs wild around {area} right now. Make something with it.",
        tense="You can't see {area} clearly right now. Don't decide anything big until the fog lifts."),
    "Pluto": dict(
        fuse="Something around {area} is being rebuilt from the ground up right now. Let the old version go.",
        flow="You have more say over {area} than you think right now. Use it quietly.",
        tense="Things around {area} feel intense and out of your hands right now. Hold on to what you can control."),
    "Chiron": dict(
        fuse="An old sore spot around {area} is close to the surface right now. Go easy on it.",
        flow="You can make peace with {area} right now. Say the thing you never said.",
        tense="Something about {area} stings right now. It's an old wound, so treat it gently."),
    "TrueNode": dict(
        fuse="Life keeps nudging {area} toward who you're becoming. Follow the nudge.",
        flow="Growing around {area} comes easier right now. Take the next step.",
        tense="You're torn between old habits and something new around {area}. Pick the new one once."),
}

# How long a slow transit lasts, said differently for each planet so two on
# one screen never repeat the same sentence.
SLOW_TAIL = {
    "Jupiter": "It lasts a few months.",
    "Saturn": "It runs for months, so pace yourself.",
    "Uranus": "It comes and goes over the next year or so.",
    "Neptune": "It drifts in and out for a year or more.",
    "Pluto": "It works slowly, over a year or two.",
    "Chiron": "It comes and goes for months.",
    "TrueNode": "It lasts a few months.",
}


def transit_for_you(transiting, natal_point, aspect):
    """The personal sentence for a transit, or None when there is no table
    entry (the caller falls back to the mechanism-led reading)."""
    tone = _TRANSIT_TONE.get(aspect)
    area = YOUR_AREA.get(natal_point)
    day = YOUR_DAY.get(transiting)
    if not tone or not area or not day:
        return None
    s = day[tone].format(area=area)
    return s[0].upper() + s[1:]


def transit(transiting, natal_point, aspect):
    """A moving planet meeting a fixed one. What the daily reading is built on."""
    pt = PLANETS.get(transiting) or POINTS.get(transiting)
    pn = PLANETS.get(natal_point) or POINTS.get(natal_point)
    asp = TRANSIT_ASPECTS.get(aspect)
    if not pt or not pn or not asp:
        return None
    slow = transiting in ("Jupiter", "Saturn", "Uranus", "Neptune", "Pluto",
                          "TrueNode", "Chiron")
    mover = pt.get("name", transiting)
    mechanism = (f"{'The ' if transiting == 'TrueNode' else ''}{mover} {asp['verb']} your {pn['keyword']}: "
                 f"{asp['quality']}.")
    you = transit_for_you(transiting, natal_point, aspect)
    tail = SLOW_TAIL.get(transiting, "It lasts a few months.") if slow else "It passes quickly."
    reading = f"{you} {tail}" if you and slow else you or f"{mechanism} {tail}"
    return {
        "transit": f"{transiting} {aspect} natal {natal_point}",
        "moving": pt["function"], "fixed": pn["function"],
        "quality": asp["quality"],
        "duration": "weeks to months — this is a season, not a day" if slow
                    else "days — it passes",
        # About her first; the mechanism is kept for anyone who wants it.
        "reading": reading,
        "mechanism": mechanism,
        "slow": slow,
    }


def synastry(their_planet, my_house):
    """Their planet landing in one of your houses — the overlay that explains
    why one person changes a particular area of your life."""
    p = PLANETS.get(their_planet)
    if not p or my_house not in HOUSES:
        return None
    return {
        "overlay": f"their {their_planet} in your {_ordinal(my_house)}",
        "their_function": p["function"],
        "your_arena": HOUSES[my_house],
        "reading": f"Their {p['keyword']} lands in your {_ordinal(my_house)} house: "
                   f"{HOUSES[my_house]}. That part of your life stirs when they're around.",
    }


def coverage():
    """Every combination this corpus can answer — the number that used to be 60."""
    signs, houses = list(SIGNS), list(HOUSES)
    planets, aspects = list(PLANETS), list(ASPECTS)
    pairs = [(a, b) for i, a in enumerate(planets) for b in planets[i + 1:]]
    return {
        "planet_sign": len(planets) * len(signs),
        "planet_sign_house": len(planets) * len(signs) * len(houses),
        "aspect_pairs": len(pairs) * len(aspects),
        "transits": len(planets) * len(planets) * len(aspects),
        "synastry": len(planets) * len(houses),
        "dignities": sum(1 for p in planets for s in signs if dignity(p, s)),
    }
