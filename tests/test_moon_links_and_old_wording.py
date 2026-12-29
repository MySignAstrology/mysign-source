"""
Two leftovers of the honest-Moon and new-wording work.

1. With no birth time the Moon can be seven degrees from where noon puts it, so
   no link between it and another planet may be stated, even on a day it stayed
   in one sign.
2. A compatibility read saved in an older wording is written again, once, and
   stays put when that can't happen today.
"""
import json

import pytest

import app.server as server
from engine import (
    compat,
    compat_fun,
    experiment,
    interpret,
    placement,
    profile,
    reading,
    spend,
)
from engine.chart import natal, with_time
from engine.store import load, save
from tests.test_unsure_signs import reading_key, someone


def tight_moon_day(settled=True):
    """An untimed noon chart whose Moon is within a degree of a personal link."""
    for month in range(1, 13):
        for day in range(1, 29):
            ut = (1993, month, day, 17.0, 40.71, -74.01)
            ch = with_time(natal(*ut), False)
            if bool(interpret.unsure_signs(ch, False)) is not settled and interpret.moon_linked(ch, False, 1.0):
                return ch, ut
    raise AssertionError("no such day")


def test_no_moon_link_without_a_birth_time():
    chart, ut = tight_moon_day()
    timed = interpret.analyze(chart, True, ut[:3])
    assert any("Moon" in (t["a"], t["b"]) for t in timed["tight_aspects"])
    a = interpret.analyze(chart, False, ut[:3])
    assert not any("Moon" in (t["a"], t["b"]) for t in a["tight_aspects"])
    assert "Moon in " in profile.facts(chart, a, False, None), "its sign is certain, so it stays"

    r = reading.build(chart, want_prose=False, time_known=False, birth_ymd=ut[:3], birth_ut=ut)
    assert not any("Moon" in w["pair"] for w in r["wiring"])
    told = next(x for x in r["standout"] if x["kind"] == "unknown_time")
    assert "Moon's links" in told["body"]

    for point in ("sun", "moon"):
        st = placement.structure(chart, point, False)
        assert not any("Moon" in (st["planet"], x["other"]) for x in st["aspects"])
        assert st["moon_links_unknown"]
        assert not placement.structure(chart, point, True)["moon_links_unknown"]
        assert not any(x.get("house") for x in st["ruler_chain"]), "nor a house"
        assert all(x["house"] for x in placement.structure(chart, point, True)["ruler_chain"])
    assert placement.structure(chart, "moon", True)["aspects"]


@pytest.mark.parametrize("mine,theirs,fixed", [
    ("exact", "exact", True), ("exact", "approximate", True),
    ("exact", "unknown", False), ("unknown", "exact", False), ("unknown", "unknown", False)])
def test_the_shared_chart_needs_both_birth_times_for_its_moon(mine, theirs, fixed):
    seen = 0
    for day in range(1, 13):
        rep = compat.deep({"birth_ut": [1994, 5, day, 14.0, 40.71, -74.01]},
                          {"birth_ut": [1992, 9, 20, 17.0, 34.05, -118.24]},
                          precision_a=mine, precision_b=theirs, name_b="Theo")
        comp = rep["composite"]
        assert comp["moon_fixed"] is fixed
        links = [a for a in comp["aspects"] if "Moon" in (a["a"], a["b"])]
        links += [n for n in rep["now"] if n["point"] == "Moon"]
        assert fixed or not links
        assert fixed or "relationship's Moon" not in compat.facts_for_model(rep, "Theo")
        seen += len(links)
    assert bool(seen) is fixed


def test_a_saved_reading_that_may_state_a_moon_link_is_written_again():
    _chart, ut = tight_moon_day()
    c, uid = someone("links-saved@x.com", "-".join(map(str, ut[:3])))
    assert not server._unsure(uid) and server._may_guess(uid, 2.0)
    assert server._placement_key(uid, "sun").endswith("-sure")
    c.get("/api/reading")
    key = reading_key(uid)
    old = load(uid, key, None)
    old.pop("sure")
    old.update(opening="Your Moon squares your Mars.", opening_generated=True)
    save(uid, key, old)
    assert c.get("/api/reading").json()["opening"] != old["opening"]
    # With a birth time the same read is fine.
    save(uid, key, old)
    prof = load(uid, "profile", {})
    save(uid, "profile", {**prof, "birth_time_known": True, "time_precision": "exact"})
    assert c.get("/api/reading").json()["opening"] == old["opening"]


# ------------------------------------------------------- the older wording

def fun(text):
    return {"headline": text, "dynamic": text, "sections": [], "green_flags": [], "watch_outs": []}


@pytest.fixture
def pair(monkeypatch, request):
    """Someone in the new wording with a read saved in the old one."""
    c, uid = someone(f"{request.node.name[:40]}@x.com".lower().replace("[", "-").replace("]", ""), "1993-03-14")
    city = c.get("/api/cities", params={"q": "Chicago"}).json()[0]["id"]
    cid = c.post("/api/connections", json={"name": "Theo", "date": "1995-04-11", "city": city,
                                           "time": "10:20"}).json()["id"]
    monkeypatch.setattr(server, "DEMO", False)
    monkeypatch.setattr(experiment, "copy_variant", lambda _uid: "v4")
    rep = compat.report_for(uid, server._row(uid, cid))
    rep.update(fun=fun("Old words."), reading="Old words.")
    save(uid, f"compat-{cid}", rep)
    return c, uid, cid


def test_an_older_wording_is_written_again_once(pair, monkeypatch):
    c, _uid, cid = pair
    calls = []
    monkeypatch.setattr(compat_fun, "generate", lambda *a, **k: calls.append(k["voice"]) or fun("New words."))
    d = c.get(f"/api/connections/{cid}/deep").json()
    assert d["fun_old"] and d["fun"]["headline"] == "Old words."
    for _ in range(2):
        assert c.post(f"/api/connections/{cid}/reading").json()["fun"]["headline"] == "New words."
    assert calls == ["v4"]
    d = c.get(f"/api/connections/{cid}/deep").json()
    assert "fun_old" not in d and d["fun"]["headline"] == "New words."


@pytest.mark.parametrize("why", ["failed", "capped"])
def test_the_old_one_stays_when_a_new_one_cannot_be_written(pair, monkeypatch, why):
    c, uid, cid = pair
    if why == "capped":
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
        monkeypatch.setattr(spend, "claim", lambda *a: False)
    monkeypatch.setattr(compat_fun, "generate", lambda *a, **k: None)
    r = c.post(f"/api/connections/{cid}/reading").json()
    assert r["fun"]["headline"] == "Old words." and not r.get("capped")
    assert load(uid, f"compat-{cid}", None)["fun"]["headline"] == "Old words."


@pytest.mark.parametrize("now,kept", [([], True), ([{"point": "Sun"}], True), ([{"point": "Moon"}], False)])
def test_a_rebuilt_report_keeps_the_read_unless_it_was_told_about_the_shared_moon(pair, now, kept):
    _c, uid, cid = pair                             # no birth time on her side
    row = server._row(uid, cid)
    rep = load(uid, f"compat-{cid}", None)
    rep.update(version=5, now=now, inputs=compat.inputs_sig(load(uid, "profile", {}), row, 5))
    save(uid, f"compat-{cid}", rep)
    new = compat.report_for(uid, row)
    assert new["version"] == compat.REPORT_VERSION
    assert ("fun" in new) is kept
    json.dumps(new)
