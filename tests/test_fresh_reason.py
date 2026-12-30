"""The line of the day leads with something new (salience.score_day led_log).
Before, someone who never chatted got the same slow planet for weeks."""
import datetime as dt

from engine import chart as C
from engine import context, lines, salience, store
from engine.chart import aspects, positions
from tests.test_voice_v4 import BIRTH

DAY = dt.date(2026, 12, 31)
BIRTHS = [BIRTH, (1991, 8, 2, 6.0, 34.0, -118.2), (2003, 11, 20, 21.0, 51.5, 0.0), (1987, 5, 9, 9.5, 41.9, -87.6)]


def walk(natal, uid, led):
    """The aspect behind the line on each of 30 mornings, as the app picks it."""
    out = []
    for n in range(30):
        day = DAY + dt.timedelta(days=n)
        sky = {"aspects_to_natal": aspects(positions(C.local_noon_jd(day)), natal), "upcoming": []}
        v = salience.score_day(sky, today=day, led_log=lines.led(uid) if led else None)
        lines.for_user(v["headlines"], day.isoformat(), uid)
        out.append((v["mention_keys"][0], v["band"], v["score"]))
    return out


def test_the_reason_is_new_most_mornings():
    same = {True: 0, False: 0}
    for i, b in enumerate(BIRTHS):
        natal = C.with_time(C.natal(*b), True)
        for led in same:
            got = walk(natal, f"fresh-{i}-{led}", led)
            same[led] += sum(a[0] == b[0] for a, b in zip(got, got[1:], strict=False))
    assert same[True] <= 0.1 * 29 * len(BIRTHS) < same[False]


def test_how_strong_the_day_is_does_not_change():
    natal = C.with_time(C.natal(*BIRTH), True)
    assert [g[1:] for g in walk(natal, "band-a", True)] == [g[1:] for g in walk(natal, "band-b", False)]


def test_today_and_the_push_use_it_and_the_chat_does_not(monkeypatch):
    uid, seen = "fresh-ctx", []
    natal = C.with_time(C.natal(*BIRTH), True)
    store.save(uid, "daily_seen", {"2026-12-30": {"text": "x", "why": "", "led": "Saturn-square-Moon"}})
    real = context.score_day
    monkeypatch.setattr(context, "score_day", lambda *a, **k: seen.append(k["led_log"]) or real(*a, **k))
    sky = {"aspects_to_natal": [], "upcoming": []}
    for surface in ("push", "chat"):
        context.build(uid, natal, sky, {"text": "", "mood": None}, today=DAY, surface=surface)
    assert seen == [{"2026-12-30": ["Saturn-square-Moon"]}, None]


def test_the_note_never_leaves_the_server():
    h = [{"transit": "Mars", "aspect": "square", "natal": "Venus"}]
    first = lines.for_user(h, "2026-12-31", "led-a")
    assert "led" not in first and lines.for_user(h, "2026-12-31", "led-a") == first
    assert lines.led("led-a") == {"2026-12-31": ["Mars-square-Venus"]}
