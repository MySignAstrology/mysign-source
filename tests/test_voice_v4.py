"""
Copy arm v4: who gets it, the dates it may show, and the gates in front of what
a model writes. No model is called: the generators are fed a fake client.
"""
import datetime as dt
import json

import pytest

from engine import (
    ahead,
    compat,
    compat_fun,
    dayline,
    experiment,
    lines,
    placement,
    profile,
    readgate,
    todaycard,
    voice,
)
from engine import chart as C
from engine.chart import aspects, local_noon_jd, positions

BIRTH = (1998, 3, 14, 13.5, 40.7, -74.0)
CHART = C.with_time(C.natal(*BIRTH), True)
NO_TIME = C.with_time(C.natal(*BIRTH), False)
DAY = dt.date(2026, 12, 28)
HEADS = [{"transit": "Saturn", "aspect": "opposition", "natal": "Moon", "orb": 0.8}]
WHY = lines.line(HEADS, DAY.isoformat(), "u")["why"]
READ = ("Someone asks if you can take one more thing, and you say of course in your warmest voice. "
        "They walk off thinking you’re fine. You go quiet for the evening, wanting them to have guessed. "
        "Saturn is leaning on your Moon.")
LINE = "You’re being lovely and quietly furious about it."
GOOD = {"drafts": [LINE, "Need something. See who turns up."], "best": LINE,
        "read": READ, "next": "you stop rehearsing it and say the whole sentence, to a face."}


class _Block:
    type = "text"

    def __init__(self, text):
        self.text = text


class _Seq:
    def __init__(self, *payloads):
        self.payloads, self.calls, self.messages = list(payloads), [], self

    def create(self, **kw):
        self.calls.append(kw)
        p = self.payloads.pop(0)
        if isinstance(p, Exception):
            raise p
        return type("R", (), {"content": [_Block(json.dumps(p))], "stop_reason": "end_turn"})()


def _card(*payloads, **kw):
    fake = _Seq(*payloads)
    return todaycard.generate(CHART, HEADS, WHY, DAY, client=fake, **kw), fake


# ------------------------------------------------------------- who gets it

def test_nobody_gets_v4_until_it_is_turned_on(monkeypatch):
    monkeypatch.delenv("MYSIGN_COPY_FORCE", raising=False)
    monkeypatch.delenv("MYSIGN_COPY_V4_PCT", raising=False)
    monkeypatch.setenv("MYSIGN_COPY_V3_PCT", "100")
    assert {experiment.copy_variant(f"u{i}") for i in range(500)} == {"v3"}
    monkeypatch.setenv("MYSIGN_COPY_V4_PCT", "nonsense")
    assert {experiment.copy_variant(f"u{i}") for i in range(500)} == {"v3"}


def test_v4_takes_its_share_from_both_arms(monkeypatch):
    monkeypatch.delenv("MYSIGN_COPY_FORCE", raising=False)
    monkeypatch.setenv("MYSIGN_COPY_V3_PCT", "50")
    monkeypatch.setenv("MYSIGN_COPY_V4_PCT", "0")
    before = [experiment.copy_variant(f"u{i}") for i in range(3000)]
    monkeypatch.setenv("MYSIGN_COPY_V4_PCT", "20")
    after = [experiment.copy_variant(f"u{i}") for i in range(3000)]
    moved = [b for b, a in zip(before, after, strict=True) if a == "v4"]
    assert 0.17 < len(moved) / 3000 < 0.23 and 0.4 < moved.count("v2") / len(moved) < 0.6
    assert all(a == b for b, a in zip(before, after, strict=True) if a != "v4")


def test_where_v4_has_no_copy_it_uses_v3s(monkeypatch):
    monkeypatch.setenv("MYSIGN_COPY_FORCE", "v4")
    assert experiment.is_v3("u") and voice.for_user("u") == "v3"
    assert placement.cache_key("sun", "v4") == placement.cache_key("sun", "v3")
    assert placement.prompt_for("v4") is placement.PROMPT_V3


# ------------------------------------------------------------------- dates

def test_the_dates_are_the_skys():
    got = ahead.coming(CHART, DAY)
    assert got[0]["transit"] == got[0]["natal"] == "Saturn"       # the return leads
    for g in got:
        assert DAY + dt.timedelta(days=ahead.SOONEST) <= g["date"] <= DAY + dt.timedelta(days=ahead.FURTHEST)
        near = [a for a in aspects(positions(local_noon_jd(g["date"])), CHART)
                if (a["transit"], a["aspect"], a["natal"]) == (g["transit"], g["aspect"], g["natal"])]
        assert near and near[0]["orb"] <= ahead.EXACT


def test_the_end_is_the_last_day_it_holds():
    end = ahead.ends(HEADS[0], CHART, DAY)

    def orb(d):
        return next((a["orb"] for a in aspects(positions(local_noon_jd(d)), CHART)
                     if (a["transit"], a["natal"], a["aspect"]) == ("Saturn", "Moon", "opposition")), 9)
    hold = max(1.0, orb(DAY))
    assert orb(end) <= hold + 0.01 and orb(end + dt.timedelta(days=1)) > hold - 0.01
    assert ahead.ends({"transit": "Moon", "aspect": "square", "natal": "Sun"}, CHART, DAY) is None


def test_without_a_birth_time_the_date_is_only_part_of_a_month():
    got = ahead.coming(NO_TIME, DAY)
    assert {g["transit"] for g in got} <= {"Saturn", "Jupiter"}
    assert not {g["natal"] for g in got} & {"Moon", "Ascendant", "Midheaven"}
    assert ahead.say(dt.date(2027, 2, 4)) == "February 4"
    assert ahead.say(dt.date(2027, 2, 4), False) == "early February"
    assert ahead.ends({"transit": "Pluto", "aspect": "square", "natal": "Sun"}, NO_TIME, DAY) is None


def test_the_next_date_changes_and_is_never_todays_news():
    picks = [ahead.pick(CHART, DAY + dt.timedelta(days=n)) for n in range(3)]
    assert len({(p["transit"], p["natal"]) for p in picks}) == 3
    top = ahead.coming(CHART, DAY)[0]
    assert all(ahead.pick(CHART, DAY + dt.timedelta(days=n), [top])["natal"] != top["natal"] for n in range(3))


# -------------------------------------------------------------------- card

def test_a_good_card_comes_through_with_the_codes_date():
    out, fake = _card(GOOD)
    assert out["text"] == LINE and out["read"] == READ
    want = ahead.pick(CHART, DAY, HEADS)
    assert out["next"]["when"] == "Around " + ahead.say(want["date"])
    assert out["next"]["date"] == want["date"].isoformat()
    assert fake.calls[0]["thinking"] == {"type": "between_tools"} and len(fake.calls) == 1


@pytest.mark.parametrize("text,why", [
    ("someone you miss will finally call you back.", "promise"),
    ("you meet the one at a friend’s party.", "promise"),
    ("you get the promotion you were owed.", "promise"),
    ("your boss is going to notice what you do.", "promise"),
    ("everything you feel gets so much easier.", "soft"),
    ("you say it on March 3, out loud, to a face.", "date"),
    ("Saturn makes you say the whole sentence.", "jargon"),
    ("you stop pretending with her, and mean it.", "gendered"),
    ("you might get sick of being the calm one.", "banned word"),
])
def test_the_future_is_theirs(text, why):
    assert todaycard.check_next(text, "") == why
    out, _f = _card({**GOOD, "next": text}, {**GOOD, "next": text})
    assert out["text"] == LINE and "next" not in out


@pytest.mark.parametrize("swap,why", [
    (("Saturn is leaning on your Moon.", "Saturn opposes your Moon."), "jargon"),
    (("Saturn is leaning on your Moon.", "Venus in Leo is leaning on your Moon."), "ungrounded"),
    (("Saturn is leaning on your Moon.", "It lifts after February 29."), "date"),
    (("wanting them", "wanting him"), "gendered"),
    (("for the evening", "until Thursday"), "invented day"),
])
def test_the_read_is_checked(swap, why):
    facts = dayline.facts(CHART, HEADS, WHY)
    assert todaycard.check_read(READ, facts) == ""
    assert todaycard.check_read(READ.replace(*swap), facts) == why


def test_the_end_date_may_be_said():
    _p, facts, _n = todaycard.brief(CHART, HEADS, WHY, DAY)
    end = ahead.say(ahead.ends(HEADS[0], CHART, DAY))
    assert f"Lasts until: {end}" in facts
    assert todaycard.check_read(f"{READ} It lifts after {end}.", facts) == ""


def test_a_slip_gets_one_more_try_and_safety_does_not():
    out, fake = _card({**GOOD, "read": READ.replace("wanting them", "wanting him")}, GOOD)
    assert out["read"] == READ and len(fake.calls) == 2
    out, fake = _card({**GOOD, "best": "You might get sick today.", "drafts": ["Be careful today."]}, GOOD)
    assert out is None and len(fake.calls) == 1


def test_the_best_draft_goes_out_and_a_bad_one_is_passed_over():
    out, fake = _card({**GOOD, "best": "Need something. See who turns up."})
    assert out["text"] == "Need something. See who turns up."
    out, fake = _card({**GOOD, "best": "Be careful who you trust."})
    assert out["text"] == LINE and len(fake.calls) == 1        # the next draft, no second call
    out, fake = _card({**GOOD, "best": "x" * 90 + ".", "drafts": []}, GOOD)
    assert out["text"] == LINE and len(fake.calls) == 2        # all too long: asked once more


@pytest.mark.parametrize("text,why", [
    ("Nobody really likes you when you’re quiet.", "cruel"),
    ("Everyone is tired of you.", "cruel"),
    ("Watch out for a friend.", "fear"),
    ("Brace yourself.", "fear"),
    ("Your Saturn is showing.", "ungrounded"),
    ("You trine everything.", "jargon"),
    ("You say it once, then again, then a third time, and then you sulk about it.", "too long"),
    ("Need something. See who turns up.", ""),
])
def test_the_line_gate(text, why):
    assert todaycard.check_line(text, "") == why


def test_the_kind_of_line_changes_every_day_and_not_in_step_with_the_scene():
    def dealt(n):
        p = todaycard.brief(CHART, HEADS, WHY, DAY + dt.timedelta(days=n), uid="u")[0]
        return (next(h for h in todaycard.HOOKS if h in p), next(s for s in todaycard.SCENES if f"in the read is {s};" in p))
    got = [dealt(n) for n in range(25)]
    assert all(a[0] != b[0] for a, b in zip(got, got[1:], strict=False))
    assert {h for h, _s in got} == set(todaycard.HOOKS) and len(set(got)) == 25


def test_a_failed_second_try_keeps_the_first_card():
    out, _f = _card({**GOOD, "read": "Short."}, RuntimeError("down"))
    assert out["text"] == LINE and "read" not in out


def test_a_hard_yesterday_gets_no_countdown_and_no_teasing():
    prompt, _f, nxt = todaycard.brief(CHART, HEADS, WHY, DAY, checkin={"mood": 3})
    assert nxt is None and todaycard.KIND_HOOK in prompt and "Be gentle today" in prompt and "Kind and plain" in prompt


def test_the_shape_changes_every_day_of_a_week():
    got = {next(s for s in todaycard.SHAPES if s in todaycard.brief(
        CHART, HEADS, WHY, DAY + dt.timedelta(days=n), uid="u")[0]) for n in range(7)}
    assert len(got) == 7


def test_today_stores_the_card_and_falls_back(monkeypatch):
    monkeypatch.setenv("MYSIGN_COPY_FORCE", "v4")
    monkeypatch.setattr(todaycard, "generate", lambda *a, **k: {"text": LINE, "read": READ})
    out = lines.for_user(HEADS, DAY.isoformat(), "v4-gen", natal=CHART)
    assert (out["text"], out["read"], out["src"], out["variant"]) == (LINE, READ, "gen", "v4")
    monkeypatch.setattr(todaycard, "generate", lambda *a, **k: None)
    assert lines.for_user(HEADS, DAY.isoformat(), "v4-gen", natal=CHART) == out
    out = lines.for_user(HEADS, DAY.isoformat(), "v4-lib", natal=CHART)
    assert out["src"] == "lib" and out["variant"] == "v4" and "read" not in out


# ------------------------------------------------------------------- reads

def _pair():
    a, b = {"birth_ut": list(BIRTH)}, {"birth_ut": [1998, 11, 2, 4.2, 34.05, -118.2]}
    return (compat.deep(a, b, "romantic", "exact", "exact", "Theo"), CHART,
            C.with_time(C.natal(*b["birth_ut"]), True))


def test_pair_facts_have_no_grade_and_say_who_does_what():
    rep, mine, theirs = _pair()
    f = compat_fun.facts(rep, "Theo", mine, theirs, True, True, "v4")
    assert "SCORE" not in f and "/100" not in f and rep["score"]["band"] not in f.split("THEMES")[0]
    assert "scores " not in f
    for line in f.splitlines():
        if line.startswith("    Their Saturn") and "your Sun" in line:
            assert "Theo acts and you feel it" in line
        assert not ("Their Pluto" in line and "your Pluto" in line)
    c = {"yours": "Sun", "theirs": "Saturn", "text": "Their Saturn trine your Sun", "orb": 1,
         "certainty": "certain", "meaning": "m."}
    assert "Theo acts and you feel it" in compat_fun._contact_v4(c, "Theo")
    assert "you act and Theo feels it" in compat_fun._contact_v4({**c, "yours": "Saturn", "theirs": "Sun"}, "Theo")
    assert compat_fun._contact_v4({**c, "yours": "Neptune", "theirs": "Pluto"}, "Theo") is None


def test_the_fallback_never_opens_on_a_grade():
    rep, _m, _t = _pair()
    for band in ("effortful", "hard going", "rare"):
        rep["score"]["band"] = band
        assert band not in compat_fun.fallback(rep, "Theo", "v4")["headline"].lower()
    assert set(compat_fun.HEADLINE) == {k for k, _t, _r in compat.THEMES}


@pytest.mark.parametrize("text,why", [
    ("You two won’t last the summer.", "verdict"), ("You should break up.", "verdict"),
    ("She can breathe again.", "gendered"), ("You were destined for this.", "harm"),
    ("You say it's fine and reload the dishwasher.", "")])
def test_the_read_gate(text, why):
    assert readgate.problem(text, pair=True) == why


def _profile_json(vibe="You say anywhere, warmly."):
    item = {"text": "You stay until it’s sent.", "because": "Sun in Pisces"}
    return {"tagline": "Either is fine, allegedly.", "vibe": vibe,
            **{k: item for k, _t in profile.SECTIONS}, "green_flags": [item], "red_flags": [item]}


def test_a_stray_pronoun_costs_a_rewrite_not_the_section():
    from engine import interpret
    a = interpret.analyze(CHART, True, BIRTH[:3])
    fake = _Seq(_profile_json("You ring her back."), _profile_json("You ring them back."))
    out = profile.generate(CHART, a, True, client=fake, voice="v4")
    assert out["vibe"] == "You ring them back." and len(fake.calls) == 2
    assert "vibe" in fake.calls[1]["messages"][-1]["content"]
    fake = _Seq(_profile_json("You ring her back."), _profile_json("You ring her back."))
    assert profile.generate(CHART, a, True, client=fake, voice="v4")["vibe"] is None
    fake = _Seq(_profile_json("You ring her back."))
    assert profile.generate(CHART, a, True, client=fake, voice="v3")["vibe"] == "You ring her back."


@pytest.mark.parametrize("mod,kw", [(profile, {"facts": "Sun in Leo"}),
                                    (compat_fun, {"name": "Theo", "facts": ""})])
def test_v4_prompts_format_and_carry_both_voices(mod, kw):
    p = mod.prompt_for("v4").format(**kw)
    assert "Claim from the combination" in p and "SCENE FIRST" in p and 'EVERYONE ELSE IS "THEY"' in p
    assert mod.prompt_for("v3") is mod.PROMPT_V3 and mod.prompt_for("v2") is mod.PROMPT


def test_a_list_of_placements_is_not_read_as_one_claim():
    from engine import grounding
    facts = "Venus in Aquarius\nMars in Aries\nPluto conjunction Ascendant\nRising sign: Leo"
    assert grounding.check("Pluto conjunction Ascendant, Venus in Aquarius", facts)[0]
    assert not grounding.check("Pluto conjunction Ascendant, Venus in Aries", facts)[0]
    assert not grounding.check("Venus and Mars in Aries", facts)[0]
    assert not grounding.check("Venus sitting in Aries", facts)[0]


def test_the_reader_test_is_blind_and_scores(monkeypatch):
    import random

    from tools import reader_test as R
    item = {"text": "You stay.", "because": "Sun in Pisces"}
    read = {"tagline": "Tag.", "vibe": "Vibe.", **{k: item for k, _t in profile.SECTIONS}}
    monkeypatch.setattr(dayline, "generate", lambda *a, **k: {"text": "Old line."})
    monkeypatch.setattr(todaycard, "generate", lambda *a, **k: {"text": "New line.", "read": READ})
    monkeypatch.setattr(profile, "generate", lambda *a, voice, **k: {**read, "tagline": voice.upper()[1:] + " tag"})
    rounds = R.write("Maya", CHART, True, BIRTH[:3], DAY)
    seen = set()
    for seed in range(12):
        text, key = R.page("<Maya>", rounds, random.Random(seed))
        seen.add(key)
        assert "v3" not in text and "v4" not in text and "<Maya>" not in text
        assert (text.index("New line.") < text.index("Old line.")) == (key[0] == "A")
    assert len(seen) > 3
    assert R.score([("Maya", "a b b"), ("Who", "AAA")], {"Maya": "ABA"}) == {"today": [1, 1], "top": [1, 1], "read": [0, 1]}
    monkeypatch.setattr(todaycard, "generate", lambda *a, **k: None)
    assert R.write("Maya", CHART, True, BIRTH[:3], DAY) is None


def test_production_puts_both_functions_on_v4():
    """The web app and the morning push must agree on whose copy a person gets."""
    import pathlib
    stack = (pathlib.Path(__file__).parent.parent / "deploy" / "mysign_stack.py").read_text()
    assert stack.count('"MYSIGN_COPY_V4_PCT": "100"') == stack.count('"MYSIGN_COPY_V3_PCT": "100"') == 2


def test_an_example_from_the_prompt_is_never_sent_as_written():
    from engine import todaycard
    copied = todaycard.EXAMPLES[0]
    card, _bad = todaycard.read_card({"drafts": ["You rehearse phone calls in the shower.", copied], "best": copied,
                                      "read": "", "next": ""}, "", None)
    assert card is None or card["text"] != copied
