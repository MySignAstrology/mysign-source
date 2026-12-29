"""
No birth time, and the Moon (or Sun) changed sign that day: nothing the app
writes about that person may state one of the two signs as theirs.

"Read about someone" already kept to this (tests/test_solo.py). These cover the
person's own reading, Today, compatibility, the placement pages, the chat's
facts, and the reads saved before the fix.
"""
import json

import pytest

import app.server as server
from engine import (
    about,
    birthsky,
    cards,
    compat_fun,
    context,
    dayline,
    interpret,
    placement,
    profile,
    reading,
    tools,
)
from engine.chart import natal, with_time
from engine.store import load, save
from tests.test_invites import person

# 15 March 1993, New York: the Moon ran from late Sagittarius into Capricorn.
MOON_UT = (1993, 3, 15, 17.0, 40.71, -74.01)
MOON = with_time(natal(*MOON_UT), False)
# 20 March 1990, Los Angeles: the Sun entered Aries that afternoon.
SUN_UT = (1990, 3, 20, 20.0, 34.05, -118.24)
SUN = with_time(natal(*SUN_UT), False)
CASES = [("Moon", MOON, MOON_UT, ["Sagittarius", "Capricorn"]), ("Sun", SUN, SUN_UT, ["Pisces", "Aries"])]


def read(chart, ut, **k):
    return reading.build(chart, want_prose=False, time_known=False, birth_ymd=ut[:3], birth_ut=ut, **k)


@pytest.mark.parametrize("point,chart,ut,signs", CASES)
def test_the_reading_gives_both_signs_and_builds_on_neither(point, chart, ut, signs):
    r = read(chart, ut)
    card = next(c for c in r["cards"] if c["label"] == point)
    assert card["unsure"] and card["value"] == " or ".join(signs)
    assert all(s in card["body"] for s in signs)
    rest = json.dumps([r["profile"], r["standout"], r["wiring"], r["opening"], r["starters"]])
    for s in signs:
        assert f"{point} in {s}" not in rest and f"{s} {point}" not in rest
    assert not any(point in w["pair"] for w in r["wiring"])
    assert r["opening"] and r["profile"]["tagline"]
    texts = interpret.MOON if point == "Moon" else interpret.SUN
    assert r["opening"] not in [texts[s] for s in signs]


@pytest.mark.parametrize("point,chart,ut,signs", CASES)
def test_no_writer_is_handed_the_noon_sign(point, chart, ut, signs):
    a = interpret.analyze(chart, False, ut[:3])
    sky = birthsky.compute(ut, chart, False, "UTC")
    noon = chart["planets"][point]["sign"]
    other = "sun" if point == "Moon" else "moon"
    st = placement.structure(interpret.sure(chart, a)[0], other, False)
    facts = {
        "profile": profile.facts(chart, a, False, sky),
        "today": dayline.facts(chart, [], None),
        "pair": "\n".join(compat_fun._person_lines("your", chart, False)),
        "placement": placement.facts_text(st, chart, a, [], []),
        "chat": "\n".join(context.chart_lines(chart, {"birth_time_known": False, "birth_ut": ut})),
        "about": json.dumps(about.chart_view(chart, False)),
    }
    for where, text in facts.items():
        assert f"{point} in {noon}" not in text, where
    assert "SIGN UNCERTAIN: " + " or ".join(signs) in facts["chat"]
    at = tools.get_natal("u", chart)["placements"][point]["at"]
    assert at.startswith(" or ".join(signs))
    assert point in chart["planets"], "the caller's chart is left alone"


@pytest.mark.parametrize("point,chart,ut,signs", CASES)
def test_the_long_read_waits_for_a_birth_time(point, chart, ut, signs):
    a = interpret.analyze(chart, False, ut[:3])
    d = placement.build(chart, a, point.lower(), time_known=False, birth_ut=ut)
    assert d["unavailable"] and all(s in d["why"] for s in signs)


def test_a_settled_moon_or_a_birth_time_changes_nothing():
    for chart, known in ((natal(*MOON_UT), True), (with_time(natal(1993, 3, 14, 17.0, 40.71, -74.01), False), False)):
        assert interpret.unsure_signs(chart, known) == {}
        a = interpret.analyze(chart, known)
        assert interpret.sure(chart, a)[0] is chart
        assert f"Moon in {chart['planets']['Moon']['sign']}" in profile.facts(chart, a, known)
        assert "Moon" in profile.fallback(chart, a, known)["tagline"]


def test_both_signs_fit_on_the_share_card():
    svg = cards.chart_card("Ana", [("Moon", "Sagittarius or Capricorn", "not certain")], "")
    assert 'font-size="44" fill="' + cards.INK + '">Sagittarius or Capricorn' in svg


# ------------------------------------------------------------ what is saved

def someone(email, date="1993-03-15", **k):
    """Signed in, with a birthday and no birth time (so noon, in New York)."""
    c = person(email, "Ana")
    uid = server.auth.uid_for(email)
    prof = load(uid, "profile", {})
    ut = [*map(int, date.split("-")), 17.0, 40.71, -74.01]
    save(uid, "profile", {**prof, "birth_ut": ut, "birth_time_known": False, **k})
    return c, uid


def reading_key(uid):
    return next(k for k in server.store.keys(uid) if k.startswith("reading-"))


@pytest.mark.parametrize("date,again", [("1993-03-15", True), ("1993-03-11", False)])
def test_a_saved_reading_is_written_again_only_where_it_could_be_wrong(date, again):
    c, uid = someone(f"unsure-saved-{again}@x.com".lower(), date)
    c.get("/api/reading")
    key = reading_key(uid)
    old = load(uid, key, None)
    old.pop("sure")
    old.update(opening="Your Capricorn Moon runs the show.", opening_generated=True)
    save(uid, key, old)
    r = c.get("/api/reading").json()
    assert (r["opening"] != old["opening"]) is again
    assert (load(uid, key, None).get("sure") is True) is again
    # Written since the fix: kept.
    kept = {**load(uid, key, None), "opening": "Kept.", "opening_generated": True, "sure": True}
    save(uid, key, kept)
    assert c.get("/api/reading").json()["opening"] == "Kept."


@pytest.mark.parametrize("date,again", [("1993-03-15", True), ("1993-03-14", False)])
def test_a_saved_compatibility_read_is_too(monkeypatch, date, again):
    c, uid = someone(f"unsure-pair-{again}@x.com".lower(), date)
    city = c.get("/api/cities", params={"q": "Chicago"}).json()[0]["id"]
    cid = c.post("/api/connections", json={"name": "Theo", "date": "1995-04-11", "city": city,
                                           "time": "10:20"}).json()["id"]
    monkeypatch.setattr(server, "DEMO", False)
    calls = []

    def gen(*a, **k):
        calls.append(1)
        return {"dynamic": "New.", "headline": "New."}
    monkeypatch.setattr(compat_fun, "generate", gen)
    c.post(f"/api/connections/{cid}/reading")
    assert len(calls) == 1
    rep = load(uid, f"compat-{cid}", None)
    rep["fun"].pop("sure")
    save(uid, f"compat-{cid}", rep)
    assert (c.get(f"/api/connections/{cid}/deep").json().get("fun") is None) is again
    for _ in range(2):
        c.post(f"/api/connections/{cid}/reading")
    assert len(calls) == (2 if again else 1)


def test_the_wheel_marks_it_and_the_long_read_is_kept_apart():
    c, uid = someone("unsure-wheel@x.com")
    w = c.get("/api/reading").json()["wheel"]
    moon = next(q for q in w["planets"] if q["name"] == "Moon")
    assert moon["either"] == ["Sagittarius", "Capricorn"] and not moon["say"]
    assert not any("either" in q for q in w["planets"] if q["name"] != "Moon")
    assert server._placement_key(uid, "sun").endswith("-sure")
    assert c.get("/api/placement/moon").json()["unavailable"]
