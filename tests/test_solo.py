"""
"Read about someone": one saved person's own reading (engine/solo.py).

What these pin: it is about them alone, it never guesses a Moon the birthday
can't settle, under-18s get nothing about love, and one person costs one call.
"""
import datetime as dt
import json

import pytest

import app.server as server
from engine import profile, solo, spend, store
from engine.chart import natal
from engine.interpret import moon_sign_certain
from tests.test_invites import person

ITEM = {"text": "You stay late.", "because": "Sun in Aries"}
OUT = {"tagline": "All in.", "vibe": "You go first.", **{k: ITEM for k, _t in profile.SECTIONS},
       "green_flags": [], "red_flags": []}


@pytest.fixture
def calls(monkeypatch):
    seen = []
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-not-a-key")
    monkeypatch.setattr(server, "DEMO", False)

    def gen(chart, a, known, sky=None, name=None, client=None, voice="v2", to_them=None, on_part=None):
        assert to_them and not name        # said to them, by nobody's name
        seen.append(profile.facts(chart, a, known, sky, name))
        return json.loads(json.dumps(OUT))
    monkeypatch.setattr(profile, "generate", gen)
    return seen


def add(c, name="Theo", date="1995-04-11", **k):
    r = c.post("/api/connections", json={"name": name, "date": date, **k})
    assert r.status_code == 200, r.text
    return r.json()["id"]


def uncertain_day():
    d = dt.date(1995, 4, 1)
    while moon_sign_certain(d.year, d.month, d.day)[0]:
        d += dt.timedelta(1)
    return d


def test_one_call_then_kept_until_their_birth_time_changes(calls):
    c = person("solo-a@x.com", "Maya")
    city = c.get("/api/cities", params={"q": "Chicago"}).json()[0]["id"]
    cid = add(c, city=city, time="10:20")
    first = c.post(f"/api/connections/{cid}/solo").json()
    assert first["name"] == "Theo" and first["generated"] and len(first["sections"]) == 7
    assert c.post(f"/api/connections/{cid}/solo").json() == first
    assert len(calls) == 1
    assert "Maya" not in calls[0] and "Theo" not in calls[0]
    c.patch(f"/api/connections/{cid}", json={"kind": "friend"})
    c.post(f"/api/connections/{cid}/solo")
    assert len(calls) == 1
    c.patch(f"/api/connections/{cid}", json={"time": "17:30"})
    c.post(f"/api/connections/{cid}/solo")
    assert len(calls) == 2


def test_forgetting_them_deletes_the_reading_and_nobody_else_can_ask(calls):
    c = person("solo-b@x.com", "Maya")
    cid = add(c)
    c.post(f"/api/connections/{cid}/solo")
    uid = server.auth.uid_for("solo-b@x.com")
    assert f"solo-{cid}" in store.keys(uid)
    assert person("solo-c@x.com", "Eve").post(f"/api/connections/{cid}/solo").status_code == 404
    c.delete(f"/api/connections/{cid}")
    assert c.post(f"/api/connections/{cid}/solo").status_code == 404
    assert f"solo-{cid}" not in store.keys(uid)


def test_capped_per_day_with_the_short_version(calls):
    c = person("solo-d@x.com", "Maya")
    got = [c.post(f"/api/connections/{add(c, f'T{i}')}/solo").json()
           for i in range(spend.FREE_DAILY["solo"] + 1)]
    assert len(calls) == spend.FREE_DAILY["solo"]
    assert got[-1]["capped"] and "tomorrow" in got[-1]["message"] and got[-1]["sections"]


def test_under_18_never_reaches_the_model_or_reads_about_love(calls):
    c = person("solo-e@x.com", "Maya")
    d = dt.date.today().replace(day=1) - dt.timedelta(365 * 6)
    r = c.post(f"/api/connections/{add(c, 'Bea', d.isoformat())}/solo").json()
    assert not calls and r["minor"]
    assert not {"in_love", "toxic_trait", "when_mad", "at_work"} & {s["key"] for s in r["sections"]}
    assert r["vibe"] and not r["tagline"]


def test_a_moon_the_birthday_cannot_settle_is_never_named(calls):
    d = uncertain_day()
    chart = natal(d.year, d.month, d.day, 12.0, 0.0, 0.0)
    r = solo.build(chart, "Theo", False, (d.year, d.month, d.day), want_prose=False)
    assert "Moon" not in json.dumps({k: v for k, v in r.items() if k != "signs"})
    assert [s["sign"] is None for s in r["signs"]] == [False, True, True]
    assert r["sections"] and r["vibe"] and not r["tagline"]
    solo.build(chart, "Theo", False, (d.year, d.month, d.day))
    assert "Moon" not in calls[0] and "Sun in" in calls[0]
    assert "Moon" in chart["planets"]            # the caller's chart is left alone


def test_every_sign_has_an_authored_read():
    for m in range(1, 13):
        chart = natal(1994, m, 10, 15.0, 41.8, -87.6)
        r = solo.build(chart, "Theo", True, (1994, m, 10), want_prose=False)
        assert len(r["sections"]) == 7 and all(s["sign"] for s in r["signs"])
