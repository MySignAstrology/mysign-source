"""
A reading of someone else, on their own: "let's read about you".

The People tab could only say how a person fits with her. This is the same
personality read she gets herself (engine/profile.py), written to them as
"you", so she can read it out or hand them the phone. It never mentions her,
the score or the relationship.

Two things differ from her own read:

  a missing birth time is the usual case here, so a Sun or Moon that changed
  sign that day is left out of the facts instead of guessed from noon;

  someone under 18 gets authored lines only, with nothing about love, wanting
  or a "toxic trait".
"""
import copy
import hashlib
import json

from engine import interpret as I
from engine import profile
from engine.compat import ADULT, _age

VERSION = 1


def sig(row, arm):
    """What the read rests on. Anything else changing keeps it."""
    basis = [VERSION, arm, row.get("name"), row.get("birth_ut"), bool(row.get("birth_time_known"))]
    return hashlib.sha256(json.dumps(basis, sort_keys=True).encode()).hexdigest()[:24]


def is_minor(birth_ymd, today=None):
    return _age(birth_ymd, today) < ADULT


def _sure(chart, a):
    """The chart and its analysis without the points the birthday can't settle."""
    unsure = {p for p, ok in (("Sun", a.get("sun_sign_certain", True)),
                              ("Moon", a.get("moon_sign_certain", True))) if not ok}
    if unsure:
        chart, a = copy.deepcopy(chart), copy.deepcopy(a)
        for p in unsure:
            chart["planets"].pop(p, None)
        a["tight_aspects"] = [t for t in a["tight_aspects"] if not unsure & {t["a"], t["b"]}]
        a["stelliums"] = [s for s in a["stelliums"] if not unsure & set(s["planets"])]
    return chart, a, unsure


def _authored(chart, a, known, unsure, minor):
    """The authored read, minus every line resting on a point we can't vouch for."""
    out = profile.fallback(chart, a, known)
    sun = a["big3"]["sun"]["sign"]
    if unsure:
        for k, _t in profile.SECTIONS:
            if out.get(k) and any(f"{p} in " in out[k]["because"] for p in unsure):
                out[k] = None
        out["tagline"] = None        # it names the Moon; the signs are listed anyway
        out["vibe"] = None if "Sun" in unsure else I.SUN[sun]
    if minor:
        for k in ("toxic_trait", "in_love", "when_mad", "at_work"):
            out[k] = None
        out["tagline"] = None        # it ends on their Venus
    return out


def build(chart, name, known, birth_ymd, voice="v2", want_prose=True, today=None, client=None):
    a = I.analyze(chart, time_known=known, birth_ymd=birth_ymd)
    minor = is_minor(birth_ymd, today)
    sure_chart, sure_a, unsure = _sure(chart, a)
    out = None
    if want_prose and not minor:
        out = profile.generate(sure_chart, sure_a, known, None, name, client=client, voice=voice)
    generated = out is not None
    out = out or _authored(chart, a, known, unsure, minor)
    b = a["big3"]
    signs = [{"label": p, "sign": None if p in unsure else b[p.lower()]["sign"]} for p in ("Sun", "Moon")]
    signs.append({"label": "Rising", "sign": b["rising"]["sign"] if known and b.get("rising") else None})
    return {"name": name, "time_known": known, "minor": minor, "signs": signs,
            "tagline": out.get("tagline"), "vibe": out.get("vibe"),
            "sections": [{"key": k, "title": t, **out[k]} for k, t in profile.SECTIONS if out.get(k)],
            "green_flags": out.get("green_flags") or [], "red_flags": out.get("red_flags") or [],
            "generated": generated}
