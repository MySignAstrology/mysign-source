"""The team's own accounts: marked in the numbers, left out of the funnel."""
import app.server as server
from app import activity, events
from engine import funnel, staff, store
from tests.test_invites import person


def _set(uids):
    store.save("_config", "staff", {"uids": uids})
    staff.forget_cache()


def _capture(monkeypatch):
    sent = []
    monkeypatch.setattr(activity.forward, "stream", lambda: "s")
    monkeypatch.setattr(activity, "_forward", lambda envs: sent.extend(envs))
    return sent


def test_staff_events_are_marked_and_the_funnel_skips_them(monkeypatch):
    c = person("staff-a@x.com", name="Som")
    uid = server.auth.uid_for("staff-a@x.com", create=False)
    _set([uid])
    try:
        sent = _capture(monkeypatch)
        r = c.post("/api/activity", json={"session": "s-abc12345", "app_version": "ios-1.0",
                                          "events": [{"type": "tap", "name": "x", "props": {"staff": False}}]})
        assert r.status_code == 200, r.text
        assert sent and sent[-1]["props"]["staff"] == "true" and sent[-1]["app_version"] == "ios-1.0"
        assert funnel.hit(uid, "first_message") is False
    finally:
        _set([])


def test_others_cant_mark_themselves_staff(monkeypatch):
    c = person("staff-b@x.com", name="Pat")
    sent = _capture(monkeypatch)
    c.post("/api/activity", json={"session": "s-abc12345", "app_version": "web",
                                  "events": [{"type": "tap", "name": "x", "props": {"staff": True}}]})
    assert sent and "staff" not in sent[-1]["props"] and sent[-1]["app_version"] == "web"
    uid = server.auth.uid_for("staff-b@x.com", create=False)
    staff.forget_cache()
    assert staff.is_staff(uid) is False


def test_a_bad_app_version_is_dropped():
    assert events.envelope({"at": 1.0, "ty": "tap", "n": "x"}, source="app",
                           app_version="<script>")["app_version"] is None
