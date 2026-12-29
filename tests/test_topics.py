"""What people ask about: weekly totals, with nothing that leads back to anyone."""
import datetime as dt
import json

import pytest

from engine import store, topics
from tests.test_app import c, last_uid, onboard, sign_in  # noqa: F401


@pytest.fixture
def seen(monkeypatch):
    got = []
    monkeypatch.setattr(topics, "count", lambda *a, **k: got.append((a, k)))
    return got


@pytest.mark.parametrize("text,want", [
    ("When will I find love?", {"love", "timing"}),
    ("Does he like me?", {"person"}),
    ("Are we compatible?", {"match"}),
    ("why am I like this", {"self"}),
    ("what does my 7th house mean", {"chart"}),
    ("should I quit my job for more money", {"work", "money"}),
    ("why does my mom do that", {"family"}),
    ("ok thanks", {"other"}),
    ("¿Cuándo voy a encontrar el amor?", {"love", "timing"}),
    ("¿Somos compatibles?", {"match"}),
    ("¿Por qué son así los días?", {"other"}),       # "son" and "el" aren't people
    ("el perro", {"other"}),
    ("this app doesn't work", {"other"}),
    ("my mom has cancer", {"family"}),               # an illness is no topic
    ("I don’t know who am I", {"self"}),
])
def test_topics(text, want):
    assert set(topics.of(text)) == want


def test_a_saved_name_is_a_person_but_is_not_kept():
    assert topics.of("What about Priya?", ["Priya", "", None]) == ["person"]
    assert topics.of("What about Priyanka?", ["Priya"]) == ["other"]
    topics.count("What about Priya?", ["Priya"], day=dt.date(2001, 1, 3))
    assert store.counters("_study", "topics-2001-W01") == {"messages": 1, "person": 1}


def test_every_topic_has_words_and_a_label():
    assert set(topics._WORDS) | {"other"} == set(topics.LABELS)


def test_only_finished_weeks_and_five_or_more_are_shown():
    base = dt.date(2003, 6, 2)
    for _ in range(6):
        topics.count("love", day=base)
    for _ in range(4):
        topics.count("money", day=base)
    topics.count("love", suggested=True, day=base)
    during = topics.report(today=base + dt.timedelta(days=6))
    assert during["topics"] == [] and during["messages"] is None and during["hidden"] == 0
    after = topics.report(today=base + dt.timedelta(days=7))
    assert [(r["topic"], r["messages"]) for r in after["topics"]] == [("love", 6)]
    assert after["hidden"] == 1 and after["messages"] == 10
    assert after["suggested"] is None                # one tap is too few to show
    assert "money" not in json.dumps(after)
    assert topics.report(today=base + dt.timedelta(weeks=14))["topics"] == []


def _say(c, text, **kw):  # noqa: F811
    headers = kw.pop("headers", {})
    with c.stream("POST", "/api/message", json={"text": text, **kw}, headers=headers) as s:
        body = "".join(s.iter_text())
    assert s.status_code == 200, body


def test_a_message_is_counted_without_the_account(c, seen):  # noqa: F811
    sign_in(c, "topics1@x.com"); onboard(c)
    _say(c, "When will I find love?")
    _say(c, "Are we a good match?", suggested=True)
    assert [(a[0], a[2]) for a, _ in seen] == [("When will I find love?", False),
                                               ("Are we a good match?", True)]
    assert last_uid() not in repr(seen)


def test_who_and_what_is_never_counted(c, seen, monkeypatch):  # noqa: F811
    sign_in(c, "topics2@x.com"); onboard(c)
    _say(c, "i want to kill myself")
    assert seen == []
    sign_in(c, "topics3@x.com"); onboard(c)
    _say(c, "love?", headers={"Sec-GPC": "1"})
    _say(c, "love?", headers={"DNT": "1"})
    c.post("/api/privacy/analytics", json={"off": True})
    _say(c, "love?")
    sign_in(c, "topics7@x.com"); onboard(c)
    from engine import staff
    monkeypatch.setattr(staff, "is_staff", lambda uid: True)
    _say(c, "love?")
    assert seen == []


def test_a_failed_count_never_costs_the_reply(c, monkeypatch):  # noqa: F811
    sign_in(c, "topics4@x.com"); onboard(c)
    monkeypatch.setattr(topics, "count", lambda *a, **k: 1 / 0)
    _say(c, "When will I find love?")


def test_the_topic_reaches_no_event_or_log(c, monkeypatch, capsys):  # noqa: F811
    from app import activity
    evs = []
    real = activity.track
    monkeypatch.setattr(activity, "track", lambda uid, name, *a, **k: (evs.append((name, a, k)), real(uid, name, *a, **k))[1])
    sign_in(c, "topics5@x.com"); onboard(c)
    capsys.readouterr()
    _say(c, "When will I find love?")
    out = capsys.readouterr()
    assert "topics" not in out.out + out.err
    assert any(e[0] == "message_sent" for e in evs) and "love" not in repr(evs)


def test_the_report_is_for_the_team_only(c):  # noqa: F811
    sign_in(c, "topics6@x.com"); onboard(c)
    assert c.get("/api/ops/topics").status_code in (401, 403, 404)


def test_the_pages_say_so(c):  # noqa: F811
    pv = c.get("/privacy").text
    assert "What people ask about, as weekly totals" in pv
    assert topics.FLOOR == 5 and "fewer than five" in pv
    assert topics.TTL_DAYS == 400 and "about 13 months" in pv
    app = c.get("/app").text
    assert app.count("anonymous weekly") == 3        # consent, Settings, Settings again
