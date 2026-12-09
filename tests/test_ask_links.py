"""
Compatibility links: "check our compatibility", answered on the web without an
account. The promises these pin:
- the page and its preview give away the sender's first name and nothing else;
- nothing is saved unless the friend ticks the box, and a typo never spends the link;
- one link, one person, whichever way it is answered (web form or in-app accept);
- the answer lands in her People, she gets a push, and the friend sees only the score;
- waiting links count against the free plan's people cap.
"""
import time

from fastapi.testclient import TestClient

import app.server as server
from engine import check as checker
from engine import plan, store
from tests.test_invites import linked_row, person

FRIEND = {"name": "Jo Ann", "date": "1995-03-14", "kind": "romantic", "share": True}


def ask(c):
    r = c.post("/api/invites/ask")
    assert r.status_code == 200, r.text
    return r.json()


def rows(c):
    """Her People, each row in full (the list leaves birth details out)."""
    return [c.get(f"/api/connections/{r['id']}").json()
            for r in c.get("/api/connections").json()["connections"]]


def test_link_page_shows_only_a_first_name():
    a = person("ask-page@x.com", name="Quin Avery", date="1994-01-09")
    link = ask(a)
    assert link["url"].endswith(f"/q/{link['token']}")
    page = TestClient(server.app).get(f"/q/{link['token']}")       # no cookie
    assert page.status_code == 200
    assert "Quin wants to check your compatibility" in page.text
    assert 'property="og:title" content="Quin wants to check your compatibility"' in page.text
    for private in ("Avery", "1994-01-09", "January"):
        assert private not in page.text
    assert page.headers["cache-control"] == "no-store"


def test_answer_adds_them_to_her_people_and_pings_her(monkeypatch):
    sent = []
    monkeypatch.setattr(server.push, "send", lambda uid, title, body, **kw: sent.append((body, kw)))
    a = person("ask-ok@x.com", name="Quin")
    link = ask(a)
    anon = TestClient(server.app)
    r = anon.post(f"/api/q/{link['token']}", json=FRIEND)
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["from"] == "Quin" and out["name"] == "Jo" and isinstance(out["score"], int)
    assert out["line"] and out["band"]
    # The score and why, never her chart: no planet, sign or birthday.
    assert set(out) == {"ok", "from", "name", "score", "band", "kind", "line", "dimensions",
                        "why", "card", "share_url", "join_url"}
    assert [d["key"] for d in out["dimensions"]] == ["spark", "ease", "staying"]
    assert all(set(w) == {"tone", "meaning"} for w in out["why"])
    told = str(out["why"]) + str(out["dimensions"])
    for private in ("Sun", "Moon", "Venus", "Mars", "Mercury", "trine", "square", "1994", "1996"):
        assert private not in told

    row = next(x for x in rows(a) if x["name"] == "Jo Ann")
    assert row["overall"] == out["score"] and row["kind"] == "romantic"
    assert row["birth_date"] == "1995-03-14" and row.get("linked_uid") is None
    assert len(sent) == 1 and "Jo checked your compatibility" in sent[0][0]
    assert sent[0][1]["url"] == f"/app?p={row['id']}"

    listed = a.get("/api/invites").json()["invites"][0]
    assert listed["ask"] and not listed["open"]
    assert listed["joined"][0]["name"] == "Jo" and listed["joined"][0]["person_id"] == row["id"]

    # Single use: the second answer is refused, and the page says so.
    assert anon.post(f"/api/q/{link['token']}", json={**FRIEND, "name": "Sam"}).status_code == 410
    assert anon.get(f"/q/{link['token']}").status_code == 410
    assert [x["name"] for x in rows(a)].count("Sam") == 0


def test_nothing_is_saved_without_the_tick_and_typos_dont_spend_it():
    a = person("ask-tick@x.com", name="Quin")
    link = ask(a)
    anon = TestClient(server.app)
    url = f"/api/q/{link['token']}"
    assert anon.post(url, json={**FRIEND, "share": False}).status_code == 400
    assert anon.post(url, json={**FRIEND, "date": "1995-13-40"}).status_code == 400
    assert anon.post(url, json={**FRIEND, "date": "2015-01-01"}).status_code == 403   # under 18
    assert anon.post(url, json={**FRIEND, "time": "25:99", "city": "Chicago|Illinois|US"}).status_code == 400
    assert anon.post(url, json={**FRIEND, "city": "Nowhereville Zzz"}).status_code == 400
    assert rows(a) == []
    # Still open after all of that.
    r = anon.post(url, json={**FRIEND, "time": "06:30", "city": "Chicago|Illinois|US"})
    assert r.status_code == 200, r.text
    row = rows(a)[0]
    assert row["birth_time_known"] and row["place_known"]


def test_a_time_without_a_city_is_set_aside():
    a = person("ask-time@x.com", name="Quin")
    link = ask(a)
    r = TestClient(server.app).post(f"/api/q/{link['token']}", json={**FRIEND, "time": "06:30"})
    assert r.status_code == 200, r.text
    row = rows(a)[0]
    assert not row["birth_time_known"] and row["birth_time"] is None


def test_plain_invites_and_bad_tokens_are_not_answerable():
    a = person("ask-plain@x.com", name="Quin")
    plain = a.post("/api/invites").json()["token"]
    anon = TestClient(server.app)
    assert anon.post(f"/api/q/{plain}", json=FRIEND).status_code == 404
    assert anon.get(f"/q/{plain}").status_code == 404
    assert anon.post("/api/q/nope", json=FRIEND).status_code == 404
    assert anon.get("/q/<script>").status_code == 404


def test_cancelled_or_expired_links_are_gone():
    a = person("ask-gone@x.com", name="Quin")
    anon = TestClient(server.app)
    one = ask(a)["token"]
    assert a.delete(f"/api/invites/{one}").status_code == 200
    assert anon.post(f"/api/q/{one}", json=FRIEND).status_code == 404
    two = ask(a)["token"]
    rec = store.load("_invites", f"inv-{two}", None)
    store.save("_invites", f"inv-{two}", {**rec, "expires": time.time() - 1})
    assert anon.post(f"/api/q/{two}", json=FRIEND).status_code == 410
    assert rows(a) == []


def test_an_answered_link_cant_also_be_accepted_in_app():
    a = person("ask-both-a@x.com", name="Quin")
    b = person("ask-both-b@x.com", name="Theo")
    link = ask(a)
    assert TestClient(server.app).post(f"/api/q/{link['token']}", json=FRIEND).status_code == 200
    r = b.post(f"/api/invites/{link['token']}/accept", json={"share_chart": True})
    assert r.status_code == 404


def test_an_accepted_link_cant_also_be_answered_on_the_web():
    a = person("ask-acc-a@x.com", name="Quin")
    b = person("ask-acc-b@x.com", name="Theo")
    link = ask(a)
    assert b.post(f"/api/invites/{link['token']}/accept", json={"share_chart": True}).status_code == 200
    assert TestClient(server.app).post(f"/api/q/{link['token']}", json=FRIEND).status_code == 410


def test_waiting_links_count_against_the_free_cap(monkeypatch):
    monkeypatch.setattr(plan, "for_sale", lambda: True)
    a = person("ask-cap@x.com", name="Quin")
    for _ in range(plan.FREE_PEOPLE):
        ask(a)
    r = a.post("/api/invites/ask")
    assert r.status_code == 402 and r.json()["detail"]["code"] == "plus_people"


def test_deleting_her_account_kills_the_link():
    a = person("ask-del@x.com", name="Quin")
    link = ask(a)
    assert a.delete("/api/account").json() == {"deleted": True}
    anon = TestClient(server.app)
    assert anon.post(f"/api/q/{link['token']}", json=FRIEND).status_code in (404, 410)
    assert anon.get(f"/q/{link['token']}").status_code in (404, 410)


# ------------------------------------------------ the friend joins

def answered(a, body=FRIEND):
    link = ask(a)
    r = TestClient(server.app).post(f"/api/q/{link['token']}", json=body)
    assert r.status_code == 200, r.text
    return link, r.json()


def test_the_card_carries_names_and_score_only():
    a = person("ask-card@x.com", name="Quin Avery")
    _, out = answered(a)
    got = checker.verify(out["card"], server.auth.secret())
    assert got["names"] == ["Jo", "Quin"] and got["score"] == out["score"]
    assert out["share_url"].endswith(f"/api/vs/r/{out['card']}")
    assert "Avery" not in str(got)
    assert TestClient(server.app).get(f"/api/vs/story/{out['card']}.svg").status_code == 200


def test_joining_after_answering_links_them_both_ways(monkeypatch):
    sent = []
    monkeypatch.setattr(server.push, "send", lambda uid, title, body, **kw: sent.append((uid, body, kw)))
    a = person("ask-join-a@x.com", name="Quin")
    link, out = answered(a)
    token, key = link["token"], out["join_url"].split("join=")[1]
    assert out["join_url"] == f"/app?invite={token}&join={key}"
    before = next(x for x in rows(a) if x["name"] == "Jo Ann")

    # Spent for everyone else, open again with their key.
    anon = TestClient(server.app)
    assert anon.get(f"/api/invites/{token}").json()["valid"] is False
    assert anon.get(f"/api/invites/{token}?join={key}").json() == {"from": "Quin", "valid": True, "join": True}
    assert anon.get(f"/api/invites/{token}?join=wrong-key-123").json()["valid"] is False

    jo = person("ask-join-b@x.com", name="Jo Ann", date=FRIEND["date"])
    r = jo.post(f"/api/invites/{token}/accept", json={"share_chart": True, "join": key})
    assert r.status_code == 200, r.text
    assert r.json()["person"]["name"] == "Quin"

    # Her row for Jo is the same row, now linked: her notes stay with them.
    after = next(x for x in rows(a) if x["name"] == "Jo Ann")
    assert after["id"] == before["id"] and after["linked"]
    assert [x["name"] for x in rows(a)].count("Jo Ann") == 1
    assert linked_row(jo, "Quin")["linked"]
    ping = [s for s in sent if "joined My Sign" in s[1]]
    assert len(ping) == 1 and ping[0][1].startswith("Jo ") and ping[0][2]["url"] == f"/app?p={before['id']}"

    # The key works once.
    theo = person("ask-join-c@x.com", name="Theo", date=FRIEND["date"])
    assert theo.post(f"/api/invites/{token}/accept",
                     json={"share_chart": True, "join": key}).status_code == 404


def test_a_different_birthday_joins_as_a_row_of_its_own():
    a = person("ask-join-d@x.com", name="Quin")
    link, out = answered(a)
    key = out["join_url"].split("join=")[1]
    other = person("ask-join-e@x.com", name="Sam", date="1990-10-10")
    r = other.post(f"/api/invites/{link['token']}/accept", json={"share_chart": True, "join": key})
    assert r.status_code == 200, r.text
    assert sorted(x["name"] for x in rows(a)) == ["Jo Ann", "Sam"]
    assert not next(x for x in rows(a) if x["name"] == "Jo Ann").get("linked")


def test_the_open_is_counted_once_and_only_by_the_page(monkeypatch):
    got = []
    monkeypatch.setattr(server.funnel, "tally", lambda step, day=None: got.append(step))
    a = person("ask-open@x.com", name="Quin")
    link = ask(a)
    anon = TestClient(server.app)
    anon.get(f"/q/{link['token']}")                     # a link preview: counts nothing
    assert got == []
    for _ in range(3):
        assert anon.post(f"/api/q/{link['token']}/open").status_code == 200
    assert got == ["q_opened"]
    assert anon.post("/api/q/not-a-real-token-x/open").status_code == 200
    assert got == ["q_opened"]
