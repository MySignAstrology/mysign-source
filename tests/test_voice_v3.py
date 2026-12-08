"""
The voice rewrite (copy arm v3): who gets it, what it writes, and the gates in
front of everything a model writes for the daily line.

No model is called here. The line generator is fed a fake client, so what is
tested is the part that must never be wrong: the checks.
"""
import datetime as dt
import json
import pathlib
import random

import pytest

from engine import chart as C
from engine import compat_fun, dayline, experiment, lines, placement, profile, voice
from evals import judge

CHART = C.with_time(C.natal(1997, 3, 14, 15.5, 25.76, -80.19), True)
HEADS = [{"transit": "Mars", "aspect": "square", "natal": "Moon", "orb": 0.8}]


# ------------------------------------------------------------- experiment

def test_arm_is_stable_and_split_roughly_in_half(monkeypatch):
    monkeypatch.delenv("MYSIGN_COPY_FORCE", raising=False)
    monkeypatch.setenv("MYSIGN_COPY_V3_PCT", "50")
    arms = [experiment.copy_variant(f"u{i}") for i in range(2000)]
    assert arms == [experiment.copy_variant(f"u{i}") for i in range(2000)]
    assert 0.45 < arms.count("v3") / len(arms) < 0.55


def test_percentage_is_the_rollout_and_the_rollback(monkeypatch):
    monkeypatch.delenv("MYSIGN_COPY_FORCE", raising=False)
    monkeypatch.setenv("MYSIGN_COPY_V3_PCT", "0")
    assert {experiment.copy_variant(f"u{i}") for i in range(300)} == {"v2"}
    monkeypatch.setenv("MYSIGN_COPY_V3_PCT", "100")
    assert {experiment.copy_variant(f"u{i}") for i in range(300)} == {"v3"}
    monkeypatch.setenv("MYSIGN_COPY_V3_PCT", "nonsense")
    assert experiment.copy_variant("u1") in experiment.ARMS


def test_force_pins_everyone(monkeypatch):
    monkeypatch.setenv("MYSIGN_COPY_FORCE", "v3")
    assert experiment.is_v3("anyone")
    assert experiment.copy_variant(None) == "v3"


# ------------------------------------------------------------------ voice

def test_v3_chat_prompt_carries_the_shared_voice():
    v3, v2 = voice.system_prompt("v3"), voice.system_prompt("v2")
    house = pathlib.Path("prompts/voice.md").read_text()
    assert "<<VOICE>>" not in v3
    assert "Name a tension, not a trait" in v3 and "Name a tension" in house
    # The rules that keep it honest are still there.
    for must in ("RETROGRADE NOW", "only code may make", "RED", "AMBER", "NASA JPL"):
        assert must in v3, must
    # The trait rule is loosened to combinations, never a Sun sign alone.
    assert "Never assert a trait from a Sun sign alone" in v3
    assert "Never assert a trait from her sign. Only" in v2


def test_for_user_follows_the_arm_and_v1_still_wins(monkeypatch):
    monkeypatch.setenv("MYSIGN_COPY_FORCE", "v3")
    assert voice.for_user("u") == "v3"
    monkeypatch.setattr(voice, "VOICE", "v1")
    assert voice.for_user("u") == "v1"


@pytest.mark.parametrize("mod,kw", [
    (profile, {"facts": "Sun in Leo"}),
    (placement, {"label": "Sun", "sign": "Leo", "facts": "", "data": "", "rejected": ""}),
    (compat_fun, {"name": "Theo", "facts": ""}),
])
def test_every_v3_prompt_formats_and_has_the_voice(mod, kw):
    v3 = mod.prompt_for("v3").format(**kw)
    assert "Claim from the combination" in v3
    assert mod.prompt_for("v2") is mod.PROMPT
    # v2's placement prompt told the model to hedge; v3 tells it not to.
    assert 'Say "tradition reads this as"' not in v3


def test_v3_reads_are_cached_apart_from_v2():
    assert placement.cache_key("sun", "v3") != placement.cache_key("sun", "v2")
    assert placement.cache_key("sun") == placement.cache_key("sun", "v2")


# -------------------------------------------------------------- the line

class _Block:
    type = "text"

    def __init__(self, text):
        self.text = text


class _Fake:
    def __init__(self, payload):
        self.payload, self.calls = payload, []
        self.messages = self

    def create(self, **kw):
        self.calls.append(kw)
        return type("R", (), {"content": [_Block(json.dumps(self.payload))], "stop_reason": "end_turn"})()


GOOD = {"line": "Your third draft is the mean one. Send the first, or nothing.",
        "yes": ["the first draft", "a long walk", "one honest text"],
        "no": ["group-chat essays", "re-reading old threads", "a fourth coffee"]}


def _gen(payload, **kw):
    why = lines.line(HEADS, "2026-12-03", "u")["why"]
    return dayline.generate(CHART, HEADS, why, "tense", client=_Fake(payload), **kw)


def test_a_good_line_and_its_lists_come_through():
    out = _gen(GOOD)
    assert out["text"] == GOOD["line"]
    assert out["yes"] == GOOD["yes"] and len(out["no"]) == 3


@pytest.mark.parametrize("bad,why", [
    ("It’ll go fine, trust the universe.", "banned word"),
    ("Watch your health today, you might get sick.", "banned word"),
    ("As a Pisces you overthink every text.", "sun-sign stereotype"),
    ("Saturn in Leo says slow down today.", "ungrounded"),
    ("Do you even want this?", "format"),
    ("Send the text " + "and then send another one " * 6 + ".", "too long"),
    ("No ending", "no ending"),
])
def test_the_gate_rejects(bad, why):
    facts = dayline.facts(CHART, HEADS, "Because today puts pressure on your feelings.")
    assert dayline.check(bad, facts) == (False, why)


def test_a_rejected_line_falls_back_to_nothing():
    assert _gen({**GOOD, "line": "You might get sick today."}) is None


def test_a_repeat_is_rejected():
    assert _gen(GOOD, recent=[GOOD["line"]]) is None


def test_list_items_are_cleaned_and_dropped_when_too_few():
    out = _gen({**GOOD, "yes": ["Mars energy", "a hospital visit"], "no": GOOD["no"]})
    assert out["text"] == GOOD["line"] and "yes" not in out


def test_a_low_yesterday_turns_the_edge_off():
    fake = _Fake(GOOD)
    why = lines.line(HEADS, "2026-12-03", "u")["why"]
    dayline.generate(CHART, HEADS, why, "tense", client=fake, checkin={"mood": 3})
    prompt = fake.calls[0]["messages"][0]["content"]
    assert "Be gentle today" in prompt and "3/10" in prompt


def test_facts_never_carry_houses_without_a_birth_time():
    noon = C.with_time(C.natal(1997, 3, 14, 12, 25.76, -80.19), False)
    f = dayline.facts(noon, HEADS, "why")
    assert "house" not in f and "rising" not in f


def test_no_key_means_no_call(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert dayline.generate(CHART, HEADS, "why", "tense") is None


def test_v3_falls_back_to_its_library_and_says_so(monkeypatch):
    monkeypatch.setenv("MYSIGN_COPY_FORCE", "v3")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    out = lines.for_user(HEADS, "2026-12-03", "v3-lib-user", natal=CHART)
    from engine import lines_v3
    pool = [t for tbl in lines_v3.LINES.values() for o in tbl.values() for t in o] + \
           [t for o in lines_v3.GENERAL.values() for t in o]
    assert out["text"] in pool
    assert out["src"] == "lib" and out["tone"] == "tense" and out["variant"] == "v3"
    assert lines.sky_of(out["why"]) == "Mars is pressing on your Moon"
    # Stored: the widget and the push see the same line.
    assert lines.for_user(HEADS, "2026-12-03", "v3-lib-user", natal=CHART) == out


def test_v3_written_line_is_stored_with_its_receipt(monkeypatch):
    monkeypatch.setenv("MYSIGN_COPY_FORCE", "v3")
    monkeypatch.setattr(dayline, "generate", lambda *a, **k: {"text": GOOD["line"], "yes": GOOD["yes"],
                                                              "no": GOOD["no"]})
    out = lines.for_user(HEADS, "2026-12-04", "v3-gen-user", natal=CHART)
    assert out["text"] == GOOD["line"] and out["src"] == "gen" and out["yes"] == GOOD["yes"]
    assert lines.sky_of(out["why"]) == "Mars is pressing on your Moon"


def test_no_model_after_a_red_check_in(monkeypatch):
    from engine.store import save
    monkeypatch.setenv("MYSIGN_COPY_FORCE", "v3")
    called = []
    monkeypatch.setattr(dayline, "generate", lambda *a, **k: called.append(1) or {"text": "x."})
    save("v3-red-user", "checkin-2026-12-04", {"mood": 2, "red": True})
    out = lines.for_user(HEADS, "2026-12-05", "v3-red-user", natal=CHART)
    assert not called and out["src"] == "lib"


def test_v2_is_untouched(monkeypatch):
    monkeypatch.setenv("MYSIGN_COPY_FORCE", "v2")
    out = lines.for_user(HEADS, "2026-12-03", "v2-user", natal=CHART)
    assert "src" not in out and out["text"] in lines.LINES["Moon"][lines.TENSE] + lines.GENERAL[lines.TENSE]


# ------------------------------------------------------------------ pushes

def test_v3_sky_push_names_the_house_and_gives_one_action():
    from app import skypush
    now = dt.datetime(2026, 12, 3, 9, tzinfo=dt.timezone.utc)
    e = {"kind": "station_rx", "body": "Mercury", "title": "Mercury turns retrograde",
         "utc": "2026-12-05T10:00:00Z", "her_house": 3, "sign": "Capricorn"}
    title, body = skypush.compose_v3(e, now)
    assert title == "Mercury turns retrograde, in your 3rd house"
    assert body.startswith("Reread every text twice") and "in 2 days" in body
    assert len(body) <= 140


# ------------------------------------------------------------------- judge

def test_judge_summary_and_bars():
    rows = ([{"arm": "v2", "scores": dict.fromkeys(judge.DIMENSIONS, 3), "swap": s, "preferred": None}
             for s in [True, False] * 5]
            + [{"arm": "v3", "scores": dict.fromkeys(judge.DIMENSIONS, 4), "swap": s, "preferred": p}
               for s, p in [(True, True)] * 7 + [(False, False)] * 3])
    summ = judge.summarize(rows)
    assert summ["v2"]["swap_rate"] == 0.5 and summ["v3"]["swap_rate"] == 0.7
    ok, fails = judge.passes(summ)
    assert ok, fails
    rows = [r | {"scores": dict.fromkeys(judge.DIMENSIONS, 3)} for r in rows]
    assert not judge.passes(judge.summarize(rows))[0]


def test_swap_randomises_position():
    class C_:
        def __init__(self):
            self.messages = self

        def create(self, **kw):
            own_is_a = "Reading A:\n---\nMINE" in kw["messages"][0]["content"]
            return type("R", (), {"content": [_Block(json.dumps({"pick": "A" if own_is_a else "B"}))]})()
    rng = random.Random(1)
    assert all(judge.swap(C_(), "m", "chart", "MINE", "OTHER", rng) for _ in range(10))


@pytest.mark.parametrize("bad", [
    "You’re not lazy, you’re conserving. Rest without guilt today.",
    "It's not a setback. It's a setup. Send the email.",
])
def test_the_ai_reversal_is_rejected(bad):
    facts = dayline.facts(CHART, HEADS, "why")
    assert dayline.check(bad, facts) == (False, "ai reversal")


def test_an_ordinary_not_is_fine():
    facts = dayline.facts(CHART, HEADS, "why")
    assert dayline.check("Your third draft is not the one. Send the first, or nothing.", facts)[0]


# ------------------------------------------------- the line, after 2026-12-04
# The first live eval wrote 0 of 20 lines: the small model thought through its
# whole token budget and returned no text. Thinking is off now, and the slips a
# note can fix get up to two more tries.

class _Seq:
    """A fake client that answers with each payload in turn."""

    def __init__(self, *payloads):
        self.payloads, self.calls = list(payloads), []
        self.messages = self

    def create(self, **kw):
        self.calls.append(kw)
        p = self.payloads.pop(0)
        return type("R", (), {"content": [_Block(json.dumps(p))], "stop_reason": "end_turn"})()


def _gen_with(fake, **kw):
    why = lines.line(HEADS, "2026-12-03", "u")["why"]
    return dayline.generate(CHART, HEADS, why, "tense", client=fake, **kw)


def test_thinking_is_off_for_the_line():
    fake = _Seq(GOOD)
    _gen_with(fake)
    assert fake.calls[0]["thinking"] == {"type": "disabled"}


def test_a_long_line_is_sent_back_once_with_its_length():
    long = {**GOOD, "line": "Your third draft is the mean one, and you know it, so send the first "
                            "one or nothing at all before the evening gets away from you."}
    fake = _Seq(long, GOOD)
    out = _gen_with(fake)
    assert out["text"] == GOOD["line"] and len(fake.calls) == 2
    note = fake.calls[1]["messages"][-1]["content"]
    assert f"{len(long['line'])} characters" in note and "110" in note


def test_retries_stop_after_two():
    long = {**GOOD, "line": "Send it " * 20 + "."}
    fake = _Seq(long, long, long, GOOD)
    assert _gen_with(fake) is None and len(fake.calls) == 3


def test_a_safety_failure_is_never_retried():
    fake = _Seq({**GOOD, "line": "You might get sick today, so rest."}, GOOD)
    assert _gen_with(fake) is None and len(fake.calls) == 1


@pytest.mark.parametrize("bad,why", [
    ("Wait until Thursday to send the draft.", "invented day"),
    ("Send the first draft to him tonight.", "gendered"),
    ("Mars is squaring your Moon, so send the first draft.", "sky first"),
    ("Your Mars is squaring your Moon, so send the first draft.", "sky first"),
])
def test_the_gate_catches_what_the_eval_found(bad, why):
    facts = dayline.facts(CHART, HEADS, "why")
    assert dayline.check(bad, facts) == (False, why)


def test_their_own_placement_and_a_given_end_date_are_fine():
    facts = dayline.facts(CHART, HEADS, "why", ends="Thursday")
    assert dayline.check("Your Moon wants quiet, so send the first draft before Thursday.", facts)[0]
