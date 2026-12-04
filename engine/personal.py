"""
How you love, how you want, how you think.

The Sun, Moon and rising are the reading everyone gets. Venus, Mars and Mercury
are the reading people actually ask about — "why do I go for people like this",
"why do I go quiet when I'm angry", "why do I text like that" — and until now
they got one sign-style phrase shared by every planet, so Venus in Aries and
Mars in Aries said the same sentence.

These are written per planet, per sign. They are original prose in the app's
voice, built on the conventional Western meanings of each sign as they appear in
the public-domain tradition (Lilly's Christian Astrology, 1647; Alan Leo's
manuals, 1900s) and in practice since. Dignity is computed separately
(engine/corpus.py) and appended, so a Venus in her fall reads differently from
a Venus at home without anyone having to write that twice.

NOT REVIEWED BY AN ASTROLOGER. Put it in front of one.
"""
from engine import corpus

THEME = {
    "Venus": ("How you love", "what you find beautiful, what you want, and how you let yourself be wanted"),
    "Mars": ("How you want and fight", "desire, drive, and what you do with anger"),
    "Mercury": ("How you think and talk", "your mind, your mouth, and your texting"),
}

VENUS = {
    "Aries": ("You fall first and fast",
              "Attraction hits you like a decision already made, and the chase is half the fun. "
              "You'd rather be wanted recklessly than courted politely, and boredom ends it faster than any fight."),
    "Taurus": ("You love with your whole body",
               "Touch, good food, someone who shows up at the same time every week: that's romance to you. "
               "You're slow to choose and slower to leave, sometimes long after you should have."),
    "Gemini": ("You fall for minds first",
               "Your best flirting happened in writing, probably at 1am. You need someone who keeps surprising you; "
               "the second it gets predictable, you're mentally somewhere else."),
    "Cancer": ("You love like you're building a home",
               "You remember how they take their coffee and the name of their childhood dog. "
               "Feeling safe is the turn-on, and you test for it quietly, long before you say a word."),
    "Leo": ("You want to be adored, out loud",
            "Love should feel like being lit up, and you give it back with grand gestures and fierce loyalty. "
            "Being taken for granted hurts you more than any argument."),
    "Virgo": ("You love by noticing",
              "You fix the hinge, remember the appointment, bring the thing they mentioned once. "
              "You're more devoted than you look and more critical than you'd like, mostly of yourself."),
    "Libra": ("You're in love with the relationship itself",
              "Courtship, balance, two people getting it right: that's where you come alive. "
              "You'll smooth over a lot to keep the peace, and you're not always honest about how much."),
    "Scorpio": ("You love all the way or not at all",
                "Casual was never on the table. You want to know everything and you notice everything, "
                "and once you choose someone you're all in. So is your memory, if they betray it."),
    "Sagittarius": ("You need love to feel like freedom",
                    "The right person feels like a trip, not a cage. You fall for honesty and a big laugh, "
                    "and you go cold on anyone who tries to make your life smaller."),
    "Capricorn": ("You love like it's meant to last",
                  "Respect comes before romance for you. You show love by building something real, "
                  "which reads as reserved until someone has earned the warm version."),
    "Aquarius": ("You need to be friends first",
                 "Scripts bore you and possessiveness kills it. Love works when you can stay completely yourself inside it; "
                 "the fastest way to lose you is to try to own you."),
    "Pisces": ("You fall for the story",
               "You see the best version of people, sometimes before it exists. You forgive fast and fall hard, "
               "and the work is checking the person in front of you against the one you imagined."),
}

MARS = {
    "Aries": ("Your anger is fast and clean",
              "You want it now and you go straight at it. Your temper flares and it's over in ten minutes; "
              "you'd rather have the fight than the silence."),
    "Taurus": ("You're slow to anger and impossible to move",
               "You get there by not stopping. Push you and you dig in; "
               "push past that and you'll remember it for years."),
    "Gemini": ("You fight with words",
               "You argue fast and precisely, and you can find the one sentence that ends a conversation. "
               "You want ten things at once, and the right conversation is foreplay."),
    "Cancer": ("You go quiet when you're angry",
               "You'd rather sulk than shout, so the anger comes out sideways: the short reply, the door shut a little too hard. "
               "For people you love, you'll fight anyone."),
    "Leo": ("You want to win, and be seen winning",
            "You fight for your dignity more than for the outcome. Embarrass you in public and you'll remember it; "
            "respect you and you're generous straight away."),
    "Virgo": ("You put your anger into fixing things",
              "Frustrated, you get precise. You redo the spreadsheet and point out the error, "
              "and you're usually right, which doesn't always help."),
    "Libra": ("You hate the fight and you'll still win it",
              "You'd rather persuade than push, and you're very good at it. "
              "Anger gets weighed, softened and postponed until the pile is too high to ignore."),
    "Scorpio": ("Your will runs deep and quiet",
                "You don't announce what you want; you just don't stop. "
                "You hold anger for a long time, and by the time you move, you're three steps ahead."),
    "Sagittarius": ("You fight for what's right",
                    "You need a cause or a horizon to push toward. Your anger is blunt and blows over fast, "
                    "and nothing sets you off like being told what to think."),
    "Capricorn": ("You want it, so you build it",
                  "You work on a long timeline and almost never quit. Angry, you don't get louder, "
                  "you get colder, and people find that much scarier."),
    "Aquarius": ("You push against anything that boxes you in",
                 "You go hard for ideas and for other people. Angry, you detach, "
                 "and that cool distance cuts deeper than shouting would."),
    "Pisces": ("You get there sideways",
               "You move around obstacles, not through them. You'd rather dissolve a fight than win one, "
               "and you feel other people's anger as if it were yours."),
}

MERCURY = {
    "Aries": ("You think out loud, fast",
              "You reach the conclusion before the explanation. You say what you think, debate for fun, "
              "and send the reply before you've finished reading the message."),
    "Taurus": ("You think slowly and you're usually right",
               "You need time to take something in, and once you've decided, you don't budge. "
               "Rush you and you go quiet; give you a day and you'll have the answer."),
    "Gemini": ("Your mind never stops",
               "Forty tabs open, three conversations going, a joke ready for each. "
               "You get bored the second something has been fully explained."),
    "Cancer": ("You remember how it was said",
               "You keep the exact words people used and how they felt. "
               "You think best when you feel safe, and you get defensive fast when you don't."),
    "Leo": ("You talk like there's an audience",
            "You tell a story well and you like the room to listen. You think in big opinions, "
            "and you take criticism of an idea as criticism of you."),
    "Virgo": ("You notice everything",
              "You catch the typo, the inconsistency, the thing nobody else saw. "
              "The cost is lying awake replaying a sentence you said at lunch."),
    "Libra": ("You see every side",
              "You think by talking it over, and you weigh everything before you decide, sometimes for weeks. "
              "You can say a hard thing so kindly that people thank you for it."),
    "Scorpio": ("You read between the lines",
                "You hear what people mean, not what they say. You keep secrets well, "
                "and in an argument you find the sore spot in seconds."),
    "Sagittarius": ("You'd rather be honest than careful",
                    "You think in big ideas and skip the details. Your mouth runs half a second ahead of your tact, "
                    "and you've apologized for a true thing more than once."),
    "Capricorn": ("You think like a strategist",
                  "You say less than you know and mean every word. Your humour is so dry people miss it, "
                  "and your one-line replies scare people more than you realise."),
    "Aquarius": ("Your mind runs on its own logic",
                 "You think in systems and patterns, a step ahead of the conversation. "
                 "You'll argue the other side just to see whether it holds, then forget you were joking."),
    "Pisces": ("You think in pictures and feelings",
               "You pick up on things nobody said, and you remember how a conversation felt better than what was in it. "
               "Step-by-step instructions lose you by step two."),
}

TABLES = {"Venus": VENUS, "Mars": MARS, "Mercury": MERCURY}

# What a planet retrograde at birth looks like in her, behaviour first. The
# astrology is one clause at the end, said plainly.
RETRO = {
    "Mercury": "You understand things on the second pass: the conversation makes sense an hour later, in the shower",
    "Venus": "You take your time trusting what you want, and old flames get a second look before new ones get a first",
    "Mars": "You'd rather prepare than charge, so your drive shows up as stamina, not a sprint",
}


def _ordinal(n):
    return f"{n}{'th' if 11 <= n % 100 <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def cards(chart, time_known=True):
    """One card per planet: headline, body, where it plays out, dignity."""
    out = []
    for planet in ("Venus", "Mars", "Mercury"):
        p = chart["planets"].get(planet)
        if not p:
            continue
        title, body = TABLES[planet][p["sign"]]
        theme, about = THEME[planet]
        card = {"planet": planet, "theme": theme, "about": about, "sign": p["sign"],
                "label": p["label"], "title": title, "body": body,
                "retrograde": p.get("retrograde", False)}
        if time_known and p.get("house"):
            card["house"] = p["house"]
            card["arena"] = (f"It plays out most in {corpus.HOUSES[p['house']]}, "
                             f"your {_ordinal(p['house'])} house.")
        dig = corpus.dignity(planet, p["sign"])
        if dig:
            card["dignity"] = dig
            card["dignity_note"] = corpus.DIGNITY_NOTE[dig].capitalize() + "."
        if card["retrograde"]:
            # Modern reading: the old texts count retrogradation as a debility,
            # and the "turned inward" gloss is twentieth-century. Behaviour
            # first, the astrology in one clause.
            card["retro_note"] = f"{RETRO[planet]}. That's {planet}, retrograde when you were born."
        out.append(card)
    return out
