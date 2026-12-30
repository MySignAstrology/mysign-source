"""The short library behind v4's line (engine/lines_v4.py): every line would
pass the gate a written one has to, and is short enough to be repeated."""
import re

import pytest

from engine import lines, todaycard
from engine import lines_v3 as V3
from engine import lines_v4 as V
from tests.test_lines_v3 import BANNED, PLANETS, POINTS, SIGNS, TONES

PROPS = re.compile(r"\b(text|phone|emails?|inbox|group chat|draft|tabs?|calendar|list|screen|post|app)\b", re.I)


def every(v):
    tables = [*v.LINES.values(), v.OTHER, v.MOON, {"quiet": v.QUIET}, v.GENERAL]
    return [t for table in tables for options in table.values() for t in options]


def test_shapes():
    assert set(V.LINES) == POINTS and set(V.MOON) == set(SIGNS)
    assert all(set(t) == TONES for t in [*V.LINES.values(), V.OTHER, V.GENERAL])
    assert all(len(o) == 4 for t in [*V.LINES.values(), V.OTHER] for o in t.values())
    assert lines._tables("v4")[0] is V.LINES and lines._tables("v3")[0] is V3.LINES


def test_no_line_is_said_twice():
    got = every(V)
    assert len(got) == len(set(got)) and not set(got) & set(every(V3))


@pytest.mark.parametrize("text", every(V))
def test_every_line_is_short_and_safe(text):
    assert len(text) <= todaycard.LINE_AIM, len(text)
    assert todaycard.check_line(text, "") == ""
    assert "'" not in text and '"' not in text and "  " not in text
    assert not re.search(r"\b(" + "|".join(SIGNS + PLANETS) + r")\b", text)
    assert not PROPS.search(text)
    low = text.lower()
    assert not [w for w in BANNED if re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", low)]
