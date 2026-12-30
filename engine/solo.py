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
import hashlib
import json

from engine import interpret as I
from engine import profile
from engine.compat import ADULT, _age

VERSION = 2          # 2: said to "you" throughout


def sig(row, arm):
    """What the read rests on. Anything else changing keeps it."""
    basis = [VERSION, arm, row.get("name"), row.get("birth_ut"), bool(row.get("birth_time_known"))]
    return hashlib.sha256(json.dumps(basis, sort_keys=True).encode()).hexdigest()[:24]


def is_minor(birth_ymd, today=None):
    return _age(birth_ymd, today) < ADULT


def _authored(chart, a, known, unsure, minor):
    """The authored read, without what isn't for this person."""
    out = profile.fallback(chart, a, known)
    if unsure:
        out["tagline"] = None        # the signs are listed anyway
        if "Sun" in unsure:
            out["vibe"] = None
    if minor:
        for k in ("toxic_trait", "in_love", "when_mad", "at_work"):
            out[k] = None
        out["tagline"] = None        # it ends on their Venus
    return out


def build(chart, name, known, birth_ymd, voice="v2", want_prose=True, today=None, client=None,
          on_part=None):
    a = I.analyze(chart, time_known=known, birth_ymd=birth_ymd)
    minor = is_minor(birth_ymd, today)
    unsure = I.unsure(a)            # profile leaves these out of what it writes
    b = a["big3"]
    out = None
    signs = [{"label": p, "sign": None if p in unsure else b[p.lower()]["sign"]} for p in ("Sun", "Moon")]
    signs.append({"label": "Rising", "sign": b["rising"]["sign"] if known and b.get("rising") else None})

    def page(out, generated):
        return {
            "name": name, "time_known": known, "minor": minor, "signs": signs,
            "tagline": out.get("tagline"), "vibe": out.get("vibe"),
            "sections": [{"key": k, "title": t, **out[k]} for k, t in profile.SECTIONS if out.get(k)],
            "green_flags": out.get("green_flags") or [], "red_flags": out.get("red_flags") or [],
            "generated": generated}

    if want_prose and not minor:
        out = profile.generate(chart, a, known, client=client, voice=voice, to_them=name or "",
                               on_part=on_part and (lambda part: on_part(page(part, True))))
    if out:
        return page(out, True)
    return page(_authored(chart, a, known, unsure, minor), False)
