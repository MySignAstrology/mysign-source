"""
Easier sharing: a sent score opens on the web with no account, and one link can
serve a whole group chat. What these pin:
- the page shows the score at once, never the name she saved them under, their
  birthday, or what she filed them as (a friend must not learn they're a crush);
- the same birthday sharpens the row she has; another one never touches it;
- a group link gives scores and never opens her chart, now or after sign-up;
- friends answering at the same moment all get saved.
"""
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

import app.server as server
from engine import check as checker
from engine import funnel, plan, store
from tests.test_ask_links import FRIEND, ask, rows
from tests.test_invites import person, saved, token_of

THEO = {"name": "Theo", "date": "1997-06-02", "share": True}


def send(a, row):
    r = a.post(f"/api/connections/{row['id']}/send")
    assert r.status_code == 200, r.text
    return token_of(r.json())


def answer(token, **over):
    return TestClient(server.app).post(f"/api/q/{token}", json={**THEO, **over})


def group(a):
    r = a.post("/api/invites/ask", json={"group": True})
    assert r.status_code == 200, r.text
    return r.json()["token"]


# ------------------------------------------------------------- a sent score

@pytest.mark.parametrize("kind", ["romantic", "family", "work", "friend"])
def test_the_page_opens_on_the_score_and_never_says_what_they_are_saved_as(kind):
    a = person(f"es-page-{kind}@x.com", name="Maya Rose")
    row = saved(a, "Theodore Lane")
    row = a.patch(f"/api/connections/{row['id']}", json={"kind": kind}).json()
    t = send(a, row)
    page = TestClient(server.app).get(f"/q/{t}")
    assert page.status_code == 200 and page.headers["cache-control"] == "no-store"
    assert f'property="og:title" content="Maya got {row["overall"]} with you on My Sign"' in page.text
    assert f'<div class="score">{row["overall"]}</div>' in page.text and 'data-mode="pair"' in page.text
    for leak in ("Theodore", "Lane", "Rose", "1997", "talking", "{{"):
        assert leak not in page.text, leak
    out = answer(t).json()
    assert out["score"] == row["overall"] and out["kind"] == "pair"
    assert out["line"] in checker.LINES["pair"].values()
    assert checker.verify(out["card"], server.auth.secret())["kind"] == "pair"
    assert out["why"] and out["dimensions"] and out["join_url"].startswith(f"/app?invite={t}&join=")


def test_the_same_birthday_keeps_her_row_and_what_she_knew(monkeypatch):
    sent = []
    monkeypatch.setattr(server.push, "send", lambda uid, title, body, **kw: sent.append((body, kw)))
    a = person("es-same@x.com", name="Maya")
    row = saved(a)
    before = rows(a)
    t = send(a, row)
    assert answer(t).status_code == 200
    assert rows(a) == before                     # she had a time; a date alone takes nothing away
    assert len(sent) == 1 and "added their birthday" in sent[0][0]
    assert sent[0][1]["url"] == f"/app?p={row['id']}"
    assert answer(t).status_code == 410          # one person, one answer


def test_their_own_birth_time_sharpens_her_row_in_place():
    a = person("es-time@x.com", name="Maya")
    row = a.post("/api/connections", json={"name": "Teddy", "relation": "talking", "date": THEO["date"]}).json()
    a.post(f"/api/connections/{row['id']}/checkin", json={"feel": "strained", "note": "kept"})
    out = answer(send(a, row), time="09:15", city="Chicago|Illinois|US").json()
    got = rows(a)
    assert len(got) == 1
    assert (got[0]["id"], got[0]["name"], got[0]["relation"]) == (row["id"], "Teddy", "talking")
    assert got[0]["birth_time_known"] and got[0]["overall"] == out["score"]
    assert a.get(f"/api/connections/{row['id']}/deep").json()["score"]["overall"] == out["score"]
    assert "kept" in a.get(f"/api/connections/{row['id']}/today").text


def test_another_birthday_never_touches_the_person_she_saved(monkeypatch):
    sent = []
    monkeypatch.setattr(server.push, "send", lambda uid, title, body, **kw: sent.append(body))
    a = person("es-other@x.com", name="Maya")
    row = saved(a, "Theo")
    before = rows(a)[0]
    assert answer(send(a, row), name="Ari", date="1999-06-21").status_code == 200
    got = {r["name"]: r for r in rows(a)}
    assert set(got) == {"Theo", "Ari"} and got["Theo"] == before
    assert "different birthday" in sent[0] and "Theo" in sent[0]


def test_joining_after_a_sent_score_links_the_row_she_had():
    a = person("es-join-a@x.com", name="Maya")
    row = saved(a, "Theo")
    t = send(a, row)
    key = answer(t).json()["join_url"].split("join=")[1]
    theo = person("es-join-b@x.com", name="Theo", date=THEO["date"])
    r = theo.post(f"/api/invites/{t}/accept", json={"share_chart": True, "join": key})
    assert r.status_code == 200, r.text
    got = rows(a)
    assert [r["id"] for r in got] == [row["id"]] and got[0]["linked"]


def test_nothing_is_saved_without_the_tick_and_minors_are_refused():
    a = person("es-tick@x.com", name="Maya")
    t = send(a, saved(a))
    before = rows(a)
    assert answer(t, share=False).status_code == 400
    assert answer(t, date="2015-01-01").status_code == 403
    assert rows(a) == before and answer(t).status_code == 200


def test_a_member_goes_to_the_app_and_old_links_still_work():
    a = person("es-old@x.com", name="Maya")
    t = send(a, saved(a))
    b = person("es-old-b@x.com", name="Theo", date=THEO["date"])
    r = b.get(f"/q/{t}", follow_redirects=False)
    assert r.status_code == 302 and r.headers["location"].endswith(f"/app?invite={t}")
    old = TestClient(server.app).get(f"/api/i/{t}", follow_redirects=False)
    assert f"/q/{t}" in old.text
    # A record from before this change has no band; the page still opens.
    rec = store.load("_invites", f"inv-{t}", None)
    del rec["pair"]["band"]
    store.save("_invites", f"inv-{t}", rec)
    assert TestClient(server.app).get(f"/q/{t}").status_code == 200


def test_opens_and_answers_are_counted_apart():
    a = person("es-count@x.com", name="Maya")
    t = send(a, saved(a))
    before = funnel.report(1)["totals"]
    anon = TestClient(server.app)
    anon.get(f"/q/{t}")
    assert funnel.report(1)["totals"]["card_opened"] == before["card_opened"]
    for _ in range(3):
        anon.post(f"/api/q/{t}/open")
    answer(t)
    after = funnel.report(1)["totals"]
    assert after["card_opened"] == before["card_opened"] + 1
    assert after["card_answered"] == before["card_answered"] + 1
    assert after["q_opened"] == before["q_opened"] and after["ask_answered"] == before["ask_answered"]


# ------------------------------------------------------------ a group chat

def test_one_group_link_takes_many_answers_and_then_stops(monkeypatch):
    monkeypatch.setattr(server, "GROUP_MAX_USES", 3)
    a = person("es-group@x.com", name="Maya")
    t = group(a)
    for n in ("Jo", "Sam", "Ari"):
        r = answer(t, name=n, kind="friend")
        assert r.status_code == 200, r.text
        assert "join_url" not in r.json()
    assert answer(t, name="Late").status_code == 410
    assert sorted(r["name"] for r in rows(a)) == ["Ari", "Jo", "Sam"]
    inv = a.get("/api/invites").json()["invites"][0]
    assert inv["group"] and not inv["open"] and len(inv["joined"]) == 3


def test_the_same_friend_twice_is_one_person():
    a = person("es-twice@x.com", name="Maya")
    t = group(a)
    one, two = answer(t, name="Jo").json(), answer(t, name="jo ").json()
    assert one["score"] == two["score"] and len(rows(a)) == 1
    assert len(store.load("_invites", f"inv-{t}", None)["used_by"]) == 1


def test_a_group_link_never_opens_her_chart():
    a = person("es-door@x.com", name="Maya")
    t = group(a)
    b = person("es-door-b@x.com", name="Theo", date=THEO["date"])
    assert answer(t).status_code == 200
    for body in ({"share_chart": True}, {"share_chart": True, "join": "x" * 20}):
        r = b.post(f"/api/invites/{t}/accept", json=body)
        assert r.status_code == 404 and "Maya" in r.text
    got = TestClient(server.app).get(f"/api/invites/{t}").json()
    assert got == {"from": "Maya", "valid": False, "reason": "group"}
    assert not any(r.get("linked") for r in rows(a)) and rows(b) == []


def test_friends_answering_at_once_are_all_saved():
    a = person("es-race@x.com", name="Maya")
    t = group(a)
    names = ["Al", "Bo", "Cy", "Di", "Ed", "Flo"]
    with ThreadPoolExecutor(6) as ex:
        got = list(ex.map(lambda n: answer(t, name=n).status_code, names))
    assert got == [200] * 6
    assert sorted(r["name"] for r in rows(a)) == names
    assert len(store.load("_invites", f"inv-{t}", None)["accepted"]) == 6


def test_a_group_link_is_no_way_round_the_free_cap(monkeypatch):
    a = person("es-cap@x.com", name="Maya")
    t = group(a)
    monkeypatch.setattr(plan, "for_sale", lambda: True)
    for i in range(plan.FREE_PEOPLE):
        assert answer(t, name=f"P{chr(65 + i)}").status_code == 200
    r = answer(t, name="Extra")
    assert r.status_code == 409 and len(rows(a)) == plan.FREE_PEOPLE


def test_cancelling_a_group_link_stops_it():
    a = person("es-cancel@x.com", name="Maya")
    t = group(a)
    answer(t, name="Jo")
    assert a.delete(f"/api/invites/{t}").status_code == 200
    assert answer(t, name="Sam").status_code == 404
    assert [r["name"] for r in rows(a)] == ["Jo"]


def test_a_link_for_one_is_still_for_one():
    a = person("es-one@x.com", name="Maya")
    t = ask(a)["token"]
    anon = TestClient(server.app)
    assert "join_url" in anon.post(f"/api/q/{t}", json=FRIEND).json()
    assert anon.post(f"/api/q/{t}", json={**FRIEND, "name": "Sam"}).status_code == 410


def test_only_a_couple_who_said_so_is_told_about_attraction():
    """Every pair of birthdays here, read as family, as work and as a sent score."""
    a = person("es-romance@x.com", name="Maya")
    dates = ["1995-03-14", "1992-10-02", "1999-06-21", "1988-01-30", "1990-08-08", "1997-06-02"]
    seen = {"romantic": "", "family": "", "work": ""}
    for kind in seen:
        t = group(a)
        for i, d in enumerate(dates):
            r = answer(t, name=f"{kind[:3].title()}{chr(65 + i)}", date=d, kind=kind)
            seen[kind] += " ".join(w["meaning"] for w in r.json()["why"])
    assert server._ROMANCE.search(seen["romantic"])          # the words exist to be left out
    assert not server._ROMANCE.search(seen["family"] + seen["work"])
    row = saved(a, "Crush")
    a.patch(f"/api/connections/{row['id']}", json={"kind": "romantic"})
    assert not server._ROMANCE.search(str(answer(send(a, row)).json()["why"]))
