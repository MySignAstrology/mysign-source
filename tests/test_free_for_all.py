"""
Everything free for everyone, for now (Som, 2026-12-15): MYSIGN_FREE_FOR_ALL=1.

Every account gets Plus limits and nothing is for sale. Turning it off must put
every gate back as it was, because no stored plan is touched.
"""
import datetime as dt
import secrets

from engine import plan, spend


def _uid():
    return "u-ffa-" + secrets.token_hex(4)


def test_off_by_default_the_free_cap_holds(monkeypatch):
    monkeypatch.delenv("MYSIGN_FREE_FOR_ALL", raising=False)
    uid, d = _uid(), dt.date(2026, 12, 15)
    got = sum(plan.claim_message(uid, d)[0] for _ in range(plan.FREE_MESSAGES_PER_DAY + 3))
    assert got == plan.FREE_MESSAGES_PER_DAY
    assert plan.get(uid)["tier"] == "free"


def test_on_everyone_is_plus_and_questions_do_not_run_out(monkeypatch):
    monkeypatch.setenv("MYSIGN_FREE_FOR_ALL", "1")
    uid, d = _uid(), dt.date(2026, 12, 15)
    assert plan.get(uid) == {"tier": "plus", "source": "free_for_all", "until": None, "granted_by": None}
    assert all(plan.claim_message(uid, d)[0] for _ in range(plan.FREE_MESSAGES_PER_DAY + 10))
    assert plan.full_view(uid)
    assert plan.may_add_person(uid, 50)


def test_on_nothing_is_for_sale(monkeypatch):
    monkeypatch.setenv("MYSIGN_FREE_FOR_ALL", "1")
    monkeypatch.setitem(plan.PRICES, "available", True)
    monkeypatch.setitem(plan.APP_STORE, "available", True)
    assert not plan.for_sale()


def test_on_deep_reads_get_the_plus_allowance(monkeypatch):
    monkeypatch.setenv("MYSIGN_FREE_FOR_ALL", "1")
    uid = _uid()
    n = sum(1 for _ in range(spend.DAILY["natal"] + 2) if spend.claim(uid, "natal"))
    assert n == spend.DAILY["natal"]


def test_a_paying_subscriber_keeps_their_own_plan(monkeypatch):
    monkeypatch.setenv("MYSIGN_FREE_FOR_ALL", "1")
    uid = _uid()
    plan.grant(uid, "plus", source="stripe")
    assert plan.get(uid)["source"] == "stripe"


def test_analytics_count_what_people_pay_for(monkeypatch):
    monkeypatch.setenv("MYSIGN_FREE_FOR_ALL", "1")
    assert plan.stored_tier(_uid()) == "free"


def test_on_no_price_point_is_sent(monkeypatch):
    import json
    monkeypatch.setenv("MYSIGN_FREE_FOR_ALL", "1")
    assert "$" not in json.dumps(plan.shown_prices())
    monkeypatch.delenv("MYSIGN_FREE_FOR_ALL")
    assert plan.shown_prices() is plan.PRICES


def test_no_price_on_the_public_pages():
    import pathlib
    root = pathlib.Path(__file__).resolve().parent.parent
    for f in ["app/static/terms.html", "app/static/refunds.html", "site/ig.html", "site/index.html"]:
        html = (root / f).read_text()
        assert "$9.99" not in html and "$59.99" not in html, f


def test_on_the_circles_form_does_not_mention_a_free_first_circle(monkeypatch):
    # The note explains a limit; with everything free there's no limit to explain.
    import app.server  # noqa: F401  (loads app.social without an import loop)
    from app import social
    monkeypatch.setenv("MYSIGN_FREE_FOR_ALL", "1")
    assert social.list_circles(uid=_uid())["plan_note"] == ""
    monkeypatch.delenv("MYSIGN_FREE_FOR_ALL")
    monkeypatch.setitem(plan.PRICES, "available", True)
    assert "first circle is free" in social.list_circles(uid=_uid())["plan_note"]
