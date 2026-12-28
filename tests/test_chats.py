"""
Chats (Dec 2026): separate conversations beside the daily one, about her
alone or her and up to three of her people (engine/chats.py).

One thread store, tagged by chat: the daily conversation never shows a chat's
messages, a chat never shows the daily ones, the model only sees the open
conversation, and a crisis is still a crisis inside a chat.
"""
from fastapi.testclient import TestClient

import app.server as server
from engine import memory, personmem, safety, thread
from engine.store import load, save
from tests.test_app import _streamed_text, last_uid, onboard, sign_in


def _say(c, text, chat=None):
    body = {"text": text, **({"chat": chat} if chat else {})}
    with c.stream("POST", "/api/message", json=body) as r:
        assert r.status_code == 200, r.read()
        return "".join(r.iter_text())


def _person(c, name, date):
    r = c.post("/api/connections", json={"name": name, "date": date, "relation": "friend"})
    assert r.status_code == 200, r.text
    return next(x["id"] for x in c.get("/api/connections").json()["connections"] if x["name"] == name)


def test_a_chat_keeps_its_own_conversation():
    c = TestClient(server.app)
    sign_in(c, "chats-own@x.com"); onboard(c)
    _say(c, "hello there")
    chat = c.post("/api/chats", json={"people": []}).json()
    assert chat["people"] == []
    _say(c, "what am i like in love", chat["id"])

    daily = c.get("/api/state").json()["thread"]
    assert [m["text"] for m in daily if m["role"] == "user"] == ["hello there"]
    mine = c.get(f"/api/chats/{chat['id']}").json()
    assert [m["text"] for m in mine["thread"] if m["role"] == "user"] == ["what am i like in love"]
    assert len(mine["thread"]) == 2 and all(m["chat"] == chat["id"] for m in mine["thread"])
    listed = c.get("/api/chats").json()["chats"]
    assert listed[0]["id"] == chat["id"] and listed[0]["preview"]


def test_a_chat_about_people_brings_their_day_and_lists_them():
    c = TestClient(server.app)
    sign_in(c, "chats-ppl@x.com"); onboard(c)
    leo = _person(c, "Leo", "1996-08-05")
    sam = _person(c, "Sam", "1998-05-02")
    chat = c.post("/api/chats", json={"people": [leo, sam]}).json()
    assert [p["name"] for p in chat["people"]] == ["Leo", "Sam"]
    assert all(p["sun_lon"] is not None for p in chat["people"])
    body = _say(c, "how do we all get along", chat["id"])
    # The demo path runs the same get_person_day lookup the model is handed.
    assert '"name": "get_person_day"' in body


def test_people_must_be_hers_and_at_most_three():
    c = TestClient(server.app)
    sign_in(c, "chats-limits@x.com"); onboard(c)
    assert c.post("/api/chats", json={"people": ["nope"]}).status_code == 404
    ids = [_person(c, n, "1995-06-0" + str(i + 1)) for i, n in enumerate(["A", "B", "C", "D"])]
    assert c.post("/api/chats", json={"people": ids}).status_code == 422


def test_a_deleted_person_leaves_the_chat():
    c = TestClient(server.app)
    sign_in(c, "chats-drop@x.com"); onboard(c)
    leo = _person(c, "Leo", "1996-08-05")
    chat = c.post("/api/chats", json={"people": [leo]}).json()
    assert c.delete(f"/api/connections/{leo}").status_code == 200
    assert c.get(f"/api/chats/{chat['id']}").json()["people"] == []


def test_deleting_a_chat_erases_its_messages_only():
    c = TestClient(server.app)
    sign_in(c, "chats-del@x.com"); onboard(c)
    _say(c, "daily words")
    chat = c.post("/api/chats", json={"people": []}).json()
    _say(c, "chat words", chat["id"])
    uid = last_uid()
    assert c.delete(f"/api/chats/{chat['id']}").status_code == 200
    assert c.get(f"/api/chats/{chat['id']}").status_code == 404
    left = [m["text"] for m in thread.recent(uid, 0)]
    assert "daily words" in left and "chat words" not in left
    # Nor is it kept in the log of what she asks (memory.remember_question).
    asked = [q["text"] for q in load(uid, "questions", [])]
    assert "daily words" in asked and "chat words" not in asked
    # A deleted chat takes no more messages.
    r = c.post("/api/message", json={"text": "hi", "chat": chat["id"]})
    assert r.status_code == 404


def test_checkins_stay_in_the_daily_conversation():
    c = TestClient(server.app)
    sign_in(c, "chats-ci@x.com"); onboard(c)
    chat = c.post("/api/chats", json={"people": []}).json()
    c.post("/api/checkin", json={"mood": 5, "text": "tired"})
    r = c.post("/api/message", json={"text": "checkin", "checkin": True, "chat": chat["id"]})
    assert r.status_code == 400


def test_a_crisis_in_a_chat_gets_the_crisis_reply_in_that_chat():
    c = TestClient(server.app)
    sign_in(c, "chats-red@x.com"); onboard(c)
    chat = c.post("/api/chats", json={"people": []}).json()
    body = _say(c, "i want to kill myself", chat["id"])
    assert '"tier": "red"' in body
    assert _streamed_text(body) == safety.CRISIS_REPLY
    mine = c.get(f"/api/chats/{chat['id']}").json()["thread"]
    assert [m["role"] for m in mine] == ["user", "assistant"] and mine[1]["tier"] == "red"
    assert c.get("/api/state").json()["thread"] == []


def test_chats_need_sign_in():
    c = TestClient(server.app)
    for method, url in [("get", "/api/chats"), ("post", "/api/chats"),
                        ("get", "/api/chats/abc"), ("delete", "/api/chats/abc")]:
        assert getattr(c, method)(url).status_code in (401, 403), url


def test_lune_has_one_chat_and_answers_in_her_manner():
    c = TestClient(server.app)
    sign_in(c, "chats-lune@x.com"); onboard(c)
    a = c.post("/api/chats/lune").json()
    b = c.post("/api/chats/lune").json()
    assert a["id"] == b["id"] and a["kind"] == "lune" and a["people"] == []
    # Typed, in Lune's chat: the reader's manner applies, as it does out loud.
    body = {"text": "what am i like in love", "chat": a["id"], "reader": "juniper"}
    with c.stream("POST", "/api/message", json=body) as r:
        assert r.status_code == 200, r.read()
        r.read()
    listed = [x for x in c.get("/api/chats").json()["chats"] if x.get("kind") == "lune"]
    assert len(listed) == 1 and listed[0]["preview"]
    assert c.get("/api/state").json()["thread"] == []


# ---- what was remembered from a deleted chat (audit finding 9, Dec 2026) ----

def _backdate(uid, days=2):
    """Move everything said so far to an earlier day, as if it had been then."""
    import datetime as dt
    day = (server._today(uid) - dt.timedelta(days=days)).isoformat()
    for key in thread._shards(uid):
        msgs = load(uid, key, []) or []
        save(uid, key, None)
        save(uid, thread.INDEX, [k for k in load(uid, thread.INDEX, []) if k != key])
        for m in msgs:
            m["at"] = day + m["at"][10:]
            thread._put(uid, m)
    save(uid, "rolled_through", None)
    return day


def _everything(uid):
    import json

    from engine import store
    return json.dumps({k: load(uid, k, None) for k in store.keys(uid) if "#ctr" not in k})


def _two_conversations(email):
    c = TestClient(server.app)
    sign_in(c, email); onboard(c)
    uid = last_uid()
    _say(c, "The garden finally has tomatoes and I am proud of it")
    chat = c.post("/api/chats", json={"people": []}).json()["id"]
    _say(c, "I kissed Marcus behind the bakery and told nobody", chat)
    _say(c, "I have a secret interview with Zorblax on friday", chat)
    day = _backdate(uid)
    c.get("/api/state")                               # the day is written up
    return c, uid, chat, day


def test_deleting_a_chat_clears_what_was_remembered_from_it():
    c, uid, chat, day = _two_conversations("chats-mem@x.com")
    before = _everything(uid)
    assert "Marcus" in str(load(uid, "episodes", []))          # it was remembered
    assert "Zorblax" in str(load(uid, "loops", []))
    assert any(p["name"] == "Marcus" for p in load(uid, "profile", {})["people"])
    assert "bakery" in before

    sun, moon = (server._placement_key(uid, p) for p in ("sun", "moon"))      # the app's own keys
    save(uid, "placement-feedback", {"sun": {"a": "not_me"}})
    save(uid, sun, {"narrative": "you wrote about the bakery", "at": "2999-01-01T00:00:00"})
    save(uid, moon, {"narrative": "written before any of it", "at": "2001-01-01T00:00:00"})
    assert c.delete(f"/api/chats/{chat}").status_code == 200
    now = _everything(uid)
    for word in ("Marcus", "bakery", "Zorblax", "interview"):
        assert word not in now, word
    assert not [e for e in load(uid, "episodes", []) if e["date"] == day]
    assert load(uid, sun, None) is None and load(uid, moon, None) and load(uid, "placement-feedback", None)

    # The next open writes the day again, from the daily conversation alone.
    c.get("/api/state")
    ep = next(e for e in load(uid, "episodes", []) if e["date"] == day)
    assert "tomatoes" in str(ep) and "Marcus" not in str(ep)
    now = _everything(uid)
    assert "tomatoes" in now
    for word in ("Marcus", "bakery", "Zorblax"):
        assert word not in now, word


def test_a_day_with_only_the_deleted_chat_stays_gone_and_other_days_stay():
    c = TestClient(server.app)
    sign_in(c, "chats-mem2@x.com"); onboard(c)
    uid = last_uid()
    memory.upsert_episode(uid, {"date": "2024-05-05", "summary": "Archived, untouched.", "people": ["Priya"],
                                "topics": [], "her_words": []})
    chat = c.post("/api/chats", json={"people": []}).json()["id"]
    _say(c, "I kissed Marcus behind the bakery and told nobody", chat)
    day = _backdate(uid)
    c.get("/api/state")
    assert {e["date"] for e in load(uid, "episodes", [])} == {"2024-05-05", day}
    c.delete(f"/api/chats/{chat}")
    c.get("/api/state")
    assert [e["date"] for e in load(uid, "episodes", [])] == ["2024-05-05"]


def test_people_and_follow_ups_she_has_elsewhere_survive_the_chat():
    c = TestClient(server.app)
    sign_in(c, "chats-mem3@x.com"); onboard(c)
    uid = last_uid()
    _person(c, "Leo", "1996-08-05")
    _say(c, "big interview at the design agency on friday")
    chat = c.post("/api/chats", json={"people": []}).json()["id"]
    _say(c, "do you think Leo knows about the design agency interview on friday", chat)
    _backdate(uid)
    c.get("/api/state")
    n = len(load(uid, "loops", []))
    assert n
    c.delete(f"/api/chats/{chat}")
    assert any("interview" in loop["what"] for loop in load(uid, "loops", []))
    assert any(p["name"] == "Leo" for p in load(uid, "profile", {})["people"])


def test_an_archived_day_is_cleared_too():
    uid = "chat-archive"
    save(uid, "profile", {"people": []})
    save(uid, "episodes-2025", [{"date": "2025-03-01", "summary": "secret", "people": [], "topics": []},
                                {"date": "2025-03-02", "summary": "kept", "people": [], "topics": []}])
    thread.append(uid, {"id": "a", "role": "user", "text": "secret", "at": "2025-03-01T10:00:00", "chat": "c1"})
    assert memory.forget_chat(uid, "c1") == 1
    assert [e["summary"] for e in load(uid, "episodes-2025", [])] == ["kept"]


def test_words_she_had_forgotten_do_not_return_when_the_day_is_rewritten():
    uid = "chat-forgotten"
    ep = {"date": "2026-12-01", "her_words": ["Leo lied to me", "the soup was good"], "summary": "Soup.",
          "person_ids": ["p1"], "people": ["Leo"]}
    assert memory._without_forgotten(uid, ep) == ep
    save(uid, "forget-p1", [personmem._key("quote", "2026-12-01", "Leo lied to me")])
    assert memory._without_forgotten(uid, ep)["her_words"] == ["the soup was good"]
    save(uid, "forget-p1", [personmem._key("day", "2026-12-01", "She and Leo fell out.")])
    out = memory._without_forgotten(uid, ep)
    assert out["summary"] == personmem.REMOVED and out["person_ids"] == []


def test_a_topic_pattern_that_only_the_chat_supported_goes(monkeypatch):
    from engine import unlocks
    uid = "chat-pattern"
    pats = [{"outcome": {"kind": "topic_present", "value": "theo"}, "condition": {}},
            {"outcome": {"kind": "topic_present", "value": "work"}, "condition": {}},
            {"outcome": {"kind": "mood_below", "value": "4"}, "condition": {}}]
    save(uid, "patterns", pats)
    monkeypatch.setattr(unlocks, "reverify", lambda u, p: None)
    memory._drop_topic_patterns(uid, {"theo"})
    assert load(uid, "patterns", []) == pats[1:]


def test_a_reply_still_being_written_does_not_land_in_a_deleted_chat(monkeypatch):
    c = TestClient(server.app)
    sign_in(c, "chats-race@x.com"); onboard(c)
    uid = last_uid()
    chat = c.post("/api/chats", json={"people": []}).json()["id"]
    real = server._demo_reply

    def deletes_meanwhile(*a, **kw):
        assert c.delete(f"/api/chats/{chat}").status_code == 200
        return real(*a, **kw)
    monkeypatch.setattr(server, "_demo_reply", deletes_meanwhile)
    _say(c, "what am i like in love", chat)
    assert not [m for m in thread.recent(uid, 0) if m.get("chat") == chat]
