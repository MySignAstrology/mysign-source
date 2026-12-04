"""
The v3 line-of-the-day library (engine/lines_v3.py), the fallback for the v3
copy arm. These pin the copy rules in prompts/voice.md and the shapes
engine/lines.py reads the tables with.
"""
import re

from engine import lines
from engine import lines_v3 as V

TONES = {lines.FLOW, lines.TENSE, lines.FUSE}
POINTS = {"Venus", "Moon", "Sun", "Mercury", "Mars", "Jupiter", "Saturn",
          "Ascendant", "Midheaven", "Chiron"}
SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio",
         "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
PLANETS = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus",
           "Neptune", "Pluto", "Chiron", "Node", "Midheaven", "Ascendant"]
BANNED = ["universe", "manifest", "divine", "journey", "energy", "vibes", "vibe",
          "destined", "is coming", "will", "it’ll", "it'll", "you may find",
          "is associated with", "holding space", "i hear you"]


def every_line():
    for table in V.LINES.values():
        for options in table.values():
            yield from options
    for options in V.OTHER.values():
        yield from options
    for options in V.MOON.values():
        yield from options
    yield from V.QUIET
    for options in V.GENERAL.values():
        yield from options


def test_shapes_and_counts():
    assert set(V.LINES) == POINTS == set(lines.LINES)
    for point, table in list(V.LINES.items()) + [("other", V.OTHER)]:
        assert set(table) == TONES, point
        for tone, options in table.items():
            assert len(options) == 6, (point, tone)
    assert set(V.MOON) == set(SIGNS) == set(lines.MOON)
    assert all(len(v) == 4 for v in V.MOON.values())
    assert len(V.QUIET) == 6
    assert set(V.GENERAL) == TONES and all(len(v) == 12 for v in V.GENERAL.values())
    assert len(list(every_line())) == 10 * 18 + 18 + 48 + 6 + 36


def test_every_line_is_distinct_and_new():
    seen = list(every_line())
    assert len(seen) == len(set(seen)), [t for t in seen if seen.count(t) > 1]
    v2 = set()
    for tables in (lines.LINES.values(), [lines.OTHER], [lines.GENERAL]):
        for table in tables:
            for options in table.values():
                v2.update(options)
    v2.update(t for options in lines.MOON.values() for t in options)
    v2.update(lines.QUIET)
    assert not v2 & set(seen), v2 & set(seen)


def test_short_typeset_never_a_question():
    for text in every_line():
        assert len(text) <= 100, (len(text), text)
        assert "'" not in text and '"' not in text, f"straight quote: {text}"
        assert "?" not in text, text
        assert text[0].isupper(), text
        assert text.rstrip("”")[-1] in ".!", text
        assert text == text.strip() and "  " not in text, text


def test_no_sign_or_planet_names():
    names = re.compile(r"\b(" + "|".join(SIGNS + PLANETS) + r")\b", re.I)
    for text in every_line():
        assert not names.search(text), text


def test_no_banned_words_or_predictions():
    for text in every_line():
        low = text.lower()
        for word in BANNED:
            assert not re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", low), (word, text)


def test_no_emoji():
    for text in every_line():
        assert all(ord(ch) < 0x2190 for ch in text), text


def test_v3_tables_plug_into_the_picker():
    LINES_, OTHER_, MOON_, QUIET_, GENERAL_ = lines._tables("v3")
    assert LINES_ is V.LINES and OTHER_ is V.OTHER and MOON_ is V.MOON
    assert QUIET_ is V.QUIET and GENERAL_ is V.GENERAL
    groups = lines._candidates([{"transit": "Mars", "aspect": "square", "natal": "Moon"}], None, "v3")
    assert [t for t, _ in groups[0]] == V.LINES["Moon"][lines.TENSE]
    assert [t for t, _ in groups[-1]] == V.GENERAL[lines.TENSE]
    quiet = lines._candidates([], "Leo", "v3")
    assert [t for t, _ in quiet[0]] == V.MOON["Leo"]


def test_no_library_line_uses_the_ai_reversal_or_a_harm_word():
    """The gate in front of written lines (engine/dayline.check) holds the
    library too: no "you're not X, you're Y", nothing from the banned list."""
    from engine import dayline
    from engine import lines_v3 as L
    pool = [t for tbl in L.LINES.values() for o in tbl.values() for t in o]
    pool += [t for o in L.OTHER.values() for t in o] + [t for o in L.MOON.values() for t in o]
    pool += list(L.QUIET) + [t for o in L.GENERAL.values() for t in o]
    for line in pool:
        assert not dayline._AI_TELL.search(line), line
        assert not dayline._BANNED.search(line.replace("’", "'")), line
