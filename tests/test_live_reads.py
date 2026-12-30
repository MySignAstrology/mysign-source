"""
What the live site showed on 29 Dec 2026: a Today card nobody ever got, readings
that kept a blank screen for 25 seconds, and someone's reading that called them
"they". These go through the real SDK to tests/fake_claude.py.
"""
import datetime as dt
import json
import time

import pytest

import app.server as server
from engine import (
    compat_fun,
    dayline,
    interpret,
    lines,
    models,
    partial,
    profile,
    readgate,
    store,
    todaycard,
)
from tests import fake_claude
from tests.test_invites import person
from tests.test_voice_v4 import BIRTH, CHART, DAY, HEADS, WHY

NATAL = CHART


@pytest.fixture
def claude(monkeypatch):
    srv, seen = fake_claude.start()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-not-a-key")
    monkeypatch.setenv("ANTHROPIC_BASE_URL", f"http://127.0.0.1:{srv.server_address[1]}")
    monkeypatch.setattr(server, "DEMO", False)
    yield seen
    srv.shutdown()


# ------------------------------------------------------------ the Today card

def test_the_today_card_and_the_line_are_requests_the_api_takes(claude):
    todaycard.generate(NATAL, HEADS, WHY, DAY)
    dayline.generate(NATAL, HEADS, WHY, "tense")
    assert {b["model"] for b in claude.seen} == {models.TODAY, models.DAYLINE}
    assert [fake_claude.refusal(b) for b in claude.seen] == [None] * len(claude.seen)


@pytest.mark.parametrize("model", list(fake_claude.THINKING))
def test_thinking_off_is_said_the_way_each_model_takes_it(model):
    assert fake_claude.refusal({"model": model, "thinking": models.no_thinking(model)}) is None


@pytest.fixture
def clock(monkeypatch):
    monkeypatch.setenv("MYSIGN_COPY_FORCE", "v4")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-not-a-key")
    at = {"t": time.time(), "calls": 0, "card": None}

    def gen(*a, **k):
        at["calls"] += 1
        return at["card"]
    monkeypatch.setattr(todaycard, "generate", gen)
    monkeypatch.setattr(lines, "time", type("T", (), {"time": staticmethod(lambda: at["t"])}))
    return at


def _line(uid, **k):
    return lines.for_user(HEADS, DAY.isoformat(), uid, natal=NATAL, **k)


def test_a_stand_in_line_is_tried_again_later_and_then_kept(clock):
    first = _line("retry-a")
    assert first["src"] == "lib" and "failed" not in first
    clock["card"] = {"text": "Written for you."}
    assert _line("retry-a") == first and clock["calls"] == 1       # too soon
    clock["t"] += lines.RETRY_GAP_S
    got = _line("retry-a")
    assert got["text"] == "Written for you." and got["src"] == "gen"
    clock["t"] += 9 * lines.RETRY_GAP_S
    assert _line("retry-a") == got and clock["calls"] == 2


def test_it_gives_up_after_a_few_tries_and_the_line_never_changes(clock):
    first = _line("retry-b")
    for _ in range(9):
        clock["t"] += lines.RETRY_GAP_S
        assert _line("retry-b") == first
    assert clock["calls"] == 1 + lines.RETRIES


@pytest.mark.parametrize("how", ["answered", "pushed", "red", "no key"])
def test_a_line_that_must_not_change_is_left_alone(clock, monkeypatch, how):
    uid = "retry-" + how.replace(" ", "")
    if how == "red":
        store.save(uid, f"checkin-{DAY - dt.timedelta(days=1)}", {"mood": 2, "red": True})
    if how == "no key":
        monkeypatch.delenv("ANTHROPIC_API_KEY")
    first = _line(uid)
    if how == "answered":
        store.save(uid, f"linereact-{DAY}", {"r": "yes"})
    if how == "pushed":
        assert _line(uid, sending=True) == first
    calls, clock["card"] = clock["calls"], {"text": "Written for you."}
    clock["t"] += 2 * lines.RETRY_GAP_S
    assert _line(uid) == first and clock["calls"] == calls


# ------------------------------------------------------- as it is written

def test_only_whole_fields_are_read_from_half_a_reply():
    whole = {"a": "one \"two\"", "b": {"text": "x", "because": "y"}, "c": [{"text": "z"}]}
    raw, seen = json.dumps(whole), []
    for i in range(len(raw) + 1):
        got = partial.fields(raw[:i])
        assert all(whole[k] == v for k, v in got.items())
        seen.append(len(got))
    assert seen == sorted(seen) and seen[-1] == 3 and set(seen) == {0, 1, 2, 3}
    assert partial.fields("") == partial.fields("sorry") == {}


def _events(r):
    assert r.headers["content-type"].startswith("text/event-stream")
    out = []
    for f in r.text.split("\n\n"):
        if f.startswith("event: "):
            head, data = f.split("\n", 1)
            out.append((head[7:], json.loads(data[6:])))
    return out


@pytest.mark.parametrize("kind", ["solo", "reading"])
def test_a_read_arrives_in_parts_and_ends_as_the_plain_answer(claude, kind):
    c = person(f"live-{kind}@x.com", "Maya")
    cid = c.post("/api/connections", json={"name": "Theo", "date": "1995-04-11"}).json()["id"]
    got = _events(c.post(f"/api/connections/{cid}/{kind}?live=1"))
    assert [e for e, _d in got[:-1]] == ["part"] * (len(got) - 1) and got[-1][0] == "done"
    body = [d if kind == "solo" else d["fun"] for _e, d in got]
    sizes = [len(b["sections"]) for b in body]
    assert sizes == sorted(sizes) and sizes[0] == 0 and sizes[-1] == 7 and len(got) > 8
    assert body[0]["tagline" if kind == "solo" else "headline"]
    calls = len(claude.seen)
    # Kept: asked again, by an old iPhone build or a new page, it is plain JSON.
    for q in ("", "?live=1"):
        assert c.post(f"/api/connections/{cid}/{kind}{q}").json() == got[-1][1]
    assert len(claude.seen) == calls


def test_a_read_that_breaks_off_still_ends_in_an_answer(claude, monkeypatch):
    c = person("live-broken@x.com", "Maya")
    cid = c.post("/api/connections", json={"name": "Theo", "date": "1995-04-11"}).json()["id"]
    monkeypatch.setitem(fake_claude.THINKING, models.READING, set())       # refuse everything
    event, d = _events(c.post(f"/api/connections/{cid}/solo?live=1"))[-1]
    assert event == "done" and not d["generated"] and d["sections"]
    monkeypatch.setattr(server.solo, "build", lambda *a, **k: 1 / 0)
    assert _events(c.post(f"/api/connections/{cid}/solo?live=1"))[-1][0] == "error"


def test_what_fails_the_checks_is_never_shown_on_the_way(claude):
    claude.say = "You were destined to win, with Venus in Leo."
    parts, a = [], interpret.analyze(CHART, True, BIRTH[:3])
    profile.generate(CHART, a, True, voice="v4", on_part=parts.append)
    assert parts and not any(v for p in parts for v in p.values())


# ------------------------------------------------------------- said to "you"

def _read(text, name_in=""):
    item = {"text": text, "because": "Sun in Pisces"}
    return {"tagline": "All in.", "vibe": "You go first.", **{k: dict(item) for k, _t in profile.SECTIONS},
            "green_flags": [{"text": "Shows up early.", "because": "Sun in Pisces"}],
            "red_flags": [{"text": f"{name_in}Leaves on read.", "because": "Sun in Pisces"}]}


def test_third_person_is_spotted_by_name_and_by_a_missing_you():
    assert readgate.third_person(_read("You stay late."), "Alex") == []
    assert len(readgate.third_person(_read("Alex asks you twice."), "Alex")) == 7
    assert len(readgate.third_person(_read("They ask twice."), "Alex")) == 7
    assert readgate.third_person(_read("You stay.", "Alex "), "Alex") == ["red_flags 1"]


def test_someone_elses_read_is_sent_back_until_it_says_you():
    from tests.test_voice_v4 import _Seq
    bad = _read("You stay late.")
    bad["needs"]["text"] = "Alex asks for room."
    again = _read("You ask for room.")
    fake = _Seq(bad, again)
    a = interpret.analyze(CHART, True, BIRTH[:3])
    out = profile.generate(CHART, a, True, client=fake, voice="v4", to_them="Alex")
    assert out["needs"]["text"] == "You ask for room."
    assert out["superpower"]["text"] == "You stay late."        # what was fine is not rewritten
    first = fake.calls[0]["messages"][0]["content"]
    assert "Alex" not in first and 'Speak to them as "you"' in first
    # Her own read is asked for as before.
    fake = _Seq(_read("You stay late."))
    profile.generate(CHART, a, True, client=fake, voice="v4", name="Maya")
    assert "WHO THIS IS FOR" not in fake.calls[0]["messages"][0]["content"]


def test_the_pair_read_keeps_its_shape_on_the_way(claude):
    from tests.test_voice_v4 import _pair
    rep, mine, theirs = _pair()
    parts = []
    done = compat_fun.generate(rep, "Theo", mine, theirs, True, True, voice="v4", on_part=parts.append)
    assert parts and all(set(p) == set(done) for p in parts) and parts[-1] == done
