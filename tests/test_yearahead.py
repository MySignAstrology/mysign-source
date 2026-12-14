"""
"Your 2027" (engine/yearahead.py, /api/year, /2027) and the check's story card.
Run with: python -m pytest tests/test_yearahead.py -q
"""
import datetime as dt
import os
import tempfile
import xml.etree.ElementTree as ET

import pytest

os.environ.setdefault("MYSIGN_DATA", tempfile.mkdtemp(prefix="mysign-year-"))
os.environ["MYSIGN_DEV_AUTH"] = "1"
os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ.pop("MYSIGN_TABLE", None)

from fastapi.testclient import TestClient

import app.server as server
from engine import cards, funnel, skyevents, yearahead
from engine.ephemeris import FLAGS
from engine.swecompat import swe

BIRTH = "1994-12-01"


@pytest.fixture
def c():
    return TestClient(server.app, follow_redirects=False)


def _count(step):
    return funnel._counts(dt.date.today()).get(step, 0)


def _birthdays(step=11):
    d = dt.date(1960, 1, 1)
    while d < dt.date(2008, 1, 1):
        yield (d.year, d.month, d.day)
        d += dt.timedelta(days=step)


# ---------------------------------------------------------------- the engine
def test_every_birthday_gets_three_dated_moments_in_2027_in_order():
    for b in _birthdays():
        r = yearahead.read(b)
        dates = [m["date"] for m in r["moments"]]
        assert len(dates) == 3, b
        assert dates == sorted(dates), b
        assert all(d.startswith("2027-") for d in dates), b
        assert len({m["kind"] for m in r["moments"]}) == 3, b


def test_an_eclipse_and_its_own_new_or_full_moon_are_one_moment():
    for b in _birthdays(step=3):
        ms = yearahead.read(b)["moments"]
        ecl = {m["date"] for m in ms if m["kind"] == "eclipse"}
        assert not any(m["kind"] in ("new_moon", "full_moon") and m["date"] in ecl for m in ms), (b, ms)


def test_nothing_it_says_predicts_or_frightens():
    for b in _birthdays(step=17):
        for m in yearahead.read(b)["moments"]:
            text = f"{m['title']} {m['line']}".lower()
            assert not any(w in text for w in skyevents.BANNED), (b, text)


def _lon(body, iso, hour=12.0):
    d = dt.date.fromisoformat(iso)
    return swe.calc_ut(swe.julday(d.year, d.month, d.day, hour), body, FLAGS)[0][0]


def test_a_jupiter_or_saturn_date_is_a_real_pass_over_her_sun():
    checked = 0
    for b in _birthdays(step=7):
        sun = yearahead.sun_of(b)["lon"]
        for m in yearahead.read(b)["moments"]:
            if m["kind"] not in ("jupiter", "saturn"):
                continue
            body = swe.JUPITER if m["kind"] == "jupiter" else swe.SATURN
            aspect = next(a for a, v in yearahead.VERB.items() if f" {v} " in m["title"])
            sep = abs((_lon(body, m["date"]) - sun + 180) % 360 - 180)
            # within the hit orb, plus a day's motion either side of noon
            assert abs(sep - yearahead.ANGLES[aspect]) <= yearahead.HIT_ORB + 0.3, (b, m)
            assert m["around"] is True
            checked += 1
    assert checked > 50


def test_the_new_moon_in_her_sign_is_in_her_sign():
    r = yearahead.read((2001, 10, 31))
    nm = next(m for m in r["moments"] if m["kind"] == "new_moon")
    assert nm["title"] == "The new moon in Scorpio"
    assert 210 <= _lon(swe.SUN, nm["date"]) < 240 + 1


def test_a_cusp_birthday_says_it_cannot_be_sure_of_the_sign():
    assert yearahead.read((1990, 7, 23))["sign_certain"] is False
    assert yearahead.read((1990, 7, 10))["sign_certain"] is True


# ---------------------------------------------------------------- the cards
def _svg(text):
    root = ET.fromstring(text)
    assert root.get("width") == "1080" and root.get("height") == "1920"
    return root


def test_the_2027_card_is_a_story_with_no_birthday_on_it():
    r = yearahead.read((1994, 12, 1))
    svg = cards.yearahead_card(r["year"], r["sign"], r["moments"])
    _svg(svg)
    assert "1994" not in svg and "1 Dec" not in svg.replace("11 Dec", "")
    assert "mysignapp.com/2027" in svg and "Sagittarius Sun" in svg


def test_the_check_story_card_escapes_names():
    svg = cards.compat_story_card("<b>Sam</b>", "Theo & co", 71, "strong", estimate=True)
    _svg(svg)
    assert "<b>" not in svg and "&amp;lt;b&amp;gt;" not in svg and "&lt;b&gt;Sam" in svg
    assert "check yours: mysignapp.com/check" in svg


# ---------------------------------------------------------------- the API
def test_the_api_reads_counts_and_keeps_nothing(c):
    made = _count("year_made")
    r = c.post("/api/year", json={"date": BIRTH})
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    j = r.json()
    assert j["sign"] == "Sagittarius" and len(j["moments"]) == 3
    assert BIRTH not in r.text
    assert _count("year_made") == made + 1


def test_the_card_comes_from_a_post(c):
    r = c.post("/api/year/card.svg", json={"date": BIRTH})
    assert r.status_code == 200 and r.headers["content-type"].startswith("image/svg+xml")
    _svg(r.text)
    assert c.get("/api/year/card.svg").status_code == 405


def test_sharing_is_counted(c):
    shared = _count("year_shared")
    assert c.post("/api/year/shared").status_code == 200
    assert _count("year_shared") == shared + 1


@pytest.mark.parametrize("date,code", [("not-a-date", 400), ("2015-01-01", 403)])
def test_bad_or_young_birthdays_are_refused(c, date, code):
    assert c.post("/api/year", json={"date": date}).status_code == code


def test_the_page_is_served(c):
    r = c.get("/2027")
    assert r.status_code == 200 and "Your <em>2027,</em>" in r.text


def test_the_check_story_card_is_signed_like_the_link(c):
    d = c.post("/api/vs", json={"date_a": "1996-07-22", "date_b": "1995-11-03",
                               "name_a": "Sam", "name_b": "Theo"}).json()
    r = c.get(f"/api/vs/story/{d['token']}.svg")
    assert r.status_code == 200
    _svg(r.text)
    assert "Sam &amp; Theo" in r.text and str(d["score"]) in r.text
    assert c.get("/api/vs/story/not.real.svg").status_code == 404
