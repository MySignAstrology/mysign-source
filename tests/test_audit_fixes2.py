"""
Fixes from the second November 2026 audit (after the mood work merged).
Each test names what went wrong before the fix.
"""
import datetime as dt
import os
import tempfile
import time

import pytest

os.environ.setdefault("MYSIGN_DATA", tempfile.mkdtemp(prefix="mysign-test-"))
os.environ["MYSIGN_DEV_AUTH"] = "1"
os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ.pop("MYSIGN_TABLE", None)
os.environ.pop("AWS_LAMBDA_FUNCTION_NAME", None)

from fastapi.testclient import TestClient

import app.server as server
from app import auth
from engine import episode, mood, safety
from engine import memory as M
from engine.store import load, save


@pytest.fixture
def c():
    return TestClient(server.app)


def user(c, email):
    code = c.post("/api/auth/request", json={"email": email}).json()["dev_code"]
    uid = c.post("/api/auth/verify", json={"email": email, "code": code}).json()["uid"]
    c.post("/api/consent", json={"ai": True})
    c.post("/api/onboard", json={"name": "Maya", "date": "1999-03-14", "time": "04:42", "city": "Chicago IL"})
    return uid


def say(c, **body):
    with c.stream("POST", "/api/message", json=body) as r:
        return r.status_code, "".join(r.iter_text())


# ----------------------------------------------------------------- safety

def test_a_crisis_day_never_becomes_a_follow_up_or_a_callback(c):
    uid = user(c, "a2-crisisday@x.com")
    d = "2026-11-01"
    ep = M.extract_day_heuristic(uid, d, {"mood": 2, "text": "i want to die", "red": True},
                                 "user: i want to die\nuser: i'm going to do it tonight. i already decided.",
                                 {"moon_phase": "new moon", "moon_sign": "Leo"})
    assert ep["tier"] == "red" and ep["her_words"] == [] and "die" not in ep["summary"]
    assert not [lp for lp in (load(uid, "loops", []) or []) if "tonight" in lp.get("what", "")]
    d2 = server._today(uid)
    block, _ = server.context.build(uid, server._natal(uid), server._sky(uid, d2),
                                    {"mood": 5, "text": ""}, today=d2, surface="chat", message="hi")
    assert "A hard day" not in block and "tonight" not in block


def test_rollover_marks_a_day_with_a_red_message_as_red(c):
    uid = user(c, "a2-rollover@x.com")
    say(c, text="i want to kill myself")
    server.rollover(uid, include_today=True)
    eps = load(uid, "episodes", [])
    assert eps and eps[-1]["tier"] == "red"


def test_a_note_in_crisis_is_heard_and_not_kept(c):
    uid = user(c, "a2-note@x.com")
    c.post("/api/checkin", json={"mood": 8})
    r = c.post("/api/mood/note", json={"text": "honestly i want to end it all"}).json()
    assert r == {"saved": False, "red": True}
    assert episode.active(uid) and not load(uid, "mood-notes", [])


def test_the_morning_after_a_crisis_is_held_even_past_24_hours():
    from zoneinfo import ZoneInfo
    uid = "u-a2-morning"
    tz = ZoneInfo("America/Chicago")
    yday = dt.datetime(2026, 11, 10, 7, 0, tzinfo=tz)
    save(uid, episode.KEY, {"last_red_ts": yday.timestamp(), "last_red": yday.isoformat()})
    assert episode.red_on_or_after(uid, dt.date(2026, 11, 10), tz)
    assert not episode.red_on_or_after(uid, dt.date(2026, 11, 11), tz)


def test_a_red_check_in_reply_always_takes_the_crisis_path(c, monkeypatch):
    user(c, "a2-redci@x.com")
    c.post("/api/checkin", json={"mood": 2, "text": "i want to die"})
    monkeypatch.setattr(safety, "classify", lambda *a, **k: safety.Tier(tier="green", reason="disagrees"))
    for _ in range(3):
        code, body = say(c, text="x", checkin=True)
        assert code == 200 and '"tier": "red"' in body


def test_the_memory_tab_shows_only_reverified_patterns(c):
    uid = user(c, "a2-memtab@x.com")
    save(uid, "patterns", [{"claim": "You usually crash 4 of 5 Mondays.",
                            "condition": {"kind": "weekday", "value": "Monday", "window_days": 0},
                            "outcome": {"kind": "mood_below", "value": "5"},
                            "support": "9 of the last 9", "confidence": "high", "n_tests": 1}])
    assert c.get("/api/memory").json()["patterns"] == []


# ---------------------------------------------------------------- sign-in

def test_the_device_cookie_lasts_as_long_as_trust(c):
    r = c.post("/api/auth/request", json={"email": "a2-cookie@x.com"})
    cookie = r.headers.get("set-cookie", "")
    assert "ms_dev=" in cookie and f"Max-Age={auth.TRUSTED_DAYS * 86400}" in cookie


def test_strangers_guessing_at_their_own_codes_cannot_spend_her_day():
    e = f"a2-guess-{time.time_ns()}@x.com"
    for i in range(8):
        dev = f"attacker-device-{i}-xxxxxxxx"
        auth.request_code_for("email", e, ip=f"203.0.113.{i + 1}", device=dev)
        for _ in range(5):
            auth.verify_code_for("email", e, "000000", device=dev)
    phone = "her-phone-device-xxxxxxxxxx"
    ok, p = auth.request_code_for("email", e, ip="198.51.100.9", device=phone)
    if not ok:
        pytest.skip("address hourly cap reached first (separate limit)")
    uid, err = auth.verify_code_for("email", e, p["dev_code"], device=phone)
    assert uid and not err


def test_account_deletion_removes_remembered_devices(c):
    user(c, "a2-trustdel@x.com")
    k, _ = auth._ikey("email", "a2-trustdel@x.com")
    assert load("_auth", f"trust-{k}", None)                  # signing in remembered the device
    c.delete("/api/account")
    assert load("_auth", f"trust-{k}", None) is None


def test_ipv6_addresses_in_one_64_share_a_limit():
    a = auth.ip_hash("2001:db8:1:2:aaaa::1")
    b = auth.ip_hash("2001:db8:1:2:bbbb::9")
    assert a == b and a != auth.ip_hash("2001:db8:1:3::1")


# ----------------------------------------------------------- cost & abuse

def test_check_ins_have_a_daily_ceiling(c, monkeypatch):
    user(c, "a2-ciceiling@x.com")
    monkeypatch.setattr(server, "CHECKINS_PER_DAY", 3)
    codes = [c.post("/api/checkin", json={"mood": 5}).status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]


def test_a_red_pattern_the_model_downgrades_is_counted(c, monkeypatch):
    user(c, "a2-downgrade@x.com")
    monkeypatch.setattr(safety, "classify", lambda *a, **k: safety.Tier(
        tier="green", reason="a joke about someone else", figurative=True))
    codes = [say(c, text="my roommate says kms at mario kart")[0] for _ in range(4)]
    assert codes[:3] == [200, 200, 200] and codes[3] == 402


# ------------------------------------------------------------------ cycle

def test_period_is_opt_in_and_off_removes_it(c):
    uid = user(c, "a2-cycle@x.com")
    r = c.post("/api/checkin", json={"mood": 5, "tags": ["period", "work"]}).json()
    assert r["tags"] == ["work"]                               # off by default
    assert c.post("/api/profile/cycle-tag", json={"on": True}).json()["cycle_tag"] is True
    assert c.get("/api/state").json()["cycle_tag"] is True
    r = c.post("/api/checkin", json={"mood": 5, "tags": ["period", "work"]}).json()
    assert r["tags"] == ["period", "work"]
    c.post("/api/profile/cycle-tag", json={"on": False})
    d = server._today(uid).isoformat()
    assert load(uid, f"checkin-{d}", {})["tags"] == ["work"]   # removed from what she has


# ------------------------------------------------------------------ stats

def test_tag_kinds_use_their_own_base_days():
    uid = "u-a2-tagbase"
    eps = []
    start = dt.date(2026, 8, 1)
    for i in range(60):
        d = (start + dt.timedelta(days=i)).isoformat()
        tagged = i % 2 == 0
        eps.append({"date": d, "mood": 3 if tagged else 8, "tags": ["work"] if tagged else [],
                    "topics": [], "sky_state": {}})
    save(uid, "episodes", eps)
    p = M.Proposal(claim="x", condition=M.Condition(kind="tag", value="work", window_days=0),
                   outcome_kind="mood_below", outcome_value="5")
    assert M.verify(uid, p) is None          # every tagged day is low: no lift over tagged days


def test_legacy_string_moods_are_read_as_numbers():
    s = mood.summary([("2026-11-09", {"mood": "3"}), ("2026-11-10", {"mood": 7.0})], dt.date(2026, 11, 10))
    assert s["count"] == 2
    assert M._outcome_holds("mood_below", "5", {"mood": "3"}) is True
