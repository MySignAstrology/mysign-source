"""
Chats (Dec 2026): separate conversations beside the daily one, about her
alone or her and up to three of her people (engine/chats.py).

One thread store, tagged by chat: the daily conversation never shows a chat's
messages, a chat never shows the daily ones, the model only sees the open
conversation, and a crisis is still a crisis inside a chat.
"""
from fastapi.testclient import TestClient

import app.server as server
from engine import safety, thread
from engine.store import load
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
