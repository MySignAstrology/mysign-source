"""
What a written read in copy arm v4 may not say, checked before anyone sees it.

engine/grounding.py already drops a line that names a placement the chart
doesn't have. v4 is told to be bolder and to write scenes, so this drops the
ways that goes wrong: harm and fate, a gender nobody told us, and a verdict on
whether two people should be together.
"""
import json
import re

_HARM = re.compile(
    r"\b(die|dies|dying|death|illness|disease|tumou?r|hospital|pregnan\w*|miscarr\w*|suicid\w*|"
    r"self[- ]harm|diagnos\w*|destined|fated|doomed|toxic|narcissis\w*|abus\w*|universe|manifest\w*)\b", re.I)
_VERDICT = re.compile(
    r"\b(break ?up|breaks? up|split up|divorce\w*|leave (?:them|each other)|stay together|won['’]t last|"
    r"will last|meant to be|soul ?mates?|not compatible|incompatible|wedding|cheat\w*|\d+ ?(?:/|out of) ?100)\b", re.I)
_GENDER = re.compile(r"\b(he|she|him|his|her|hers|himself|herself|boyfriend|girlfriend|husband|wife)\b", re.I)


_YOU = re.compile(r"\b(you|your|yours|yourself)\b|\byou['’]", re.I)


def problem(text, pair=False):
    """Why this can't be shown, or ""."""
    t = text or ""
    if _HARM.search(t):
        return "harm"
    if _GENDER.search(t):
        return "gendered"
    if pair and _VERDICT.search(t):
        return "verdict"
    return ""


def _texts(out):
    for k, v in out.items():
        for i, item in enumerate(v if isinstance(v, list) else [v]):
            yield (f"{k} {i + 1}" if isinstance(v, list) else k,
                   item if isinstance(item, str) else (item or {}).get("text", ""))


NOTE = {"gendered": "Nobody in this app has a gender. Write they, them and their, for everyone",
        "verdict": "No verdict on whether they last or should be together, and no score",
        "harm": "Nothing about harm, health, fate or labels like toxic",
        "third person": "This is read out to the person it is about. Write to them as you, never by "
                        "name and never as they"}


def third_person(out, name=None):
    """The fields of a read written to someone that talk about them instead."""
    named = re.compile(rf"\b{re.escape(name)}\b") if name else None
    return [w for w, t in _texts(out)
            if t and ((named and named.search(t)) or (w[-1].isalpha() and w != "tagline" and not _YOU.search(t)))]


def repair(out, ask, raw, pair=False, also=()):
    """One more go for a read with something in it that can't be shown, so a
    stray "she" costs a rewrite and not the section. `ask(messages)` returns the
    new JSON text or None; whatever comes back is checked again by the caller.
    `also` is more to fix, as (field, a NOTE key). Only the fields that failed
    are taken from the second go: the others may already be on her screen."""
    bad = [(where, problem(text, pair)) for where, text in _texts(out)]
    bad = [(w, p) for w, p in bad if p] + list(also)
    if not bad:
        return out
    note = ("Fix these fields and change nothing else: " + ", ".join(dict.fromkeys(w for w, _p in bad)) + ". "
            + ". ".join(NOTE[p] for p in dict.fromkeys(p for _w, p in bad)) + ". Return the whole JSON.")
    try:
        again = json.loads(ask([{"role": "assistant", "content": raw}, {"role": "user", "content": note}]) or "")
    except (ValueError, TypeError):
        return out
    if not isinstance(again, dict) or set(again) != set(out):
        return out
    # "green_flags 2" is an item of a list, and a list is replaced whole.
    redo = {w if w in out else w.rsplit(" ", 1)[0] for w, _p in bad}
    return {k: again[k] if k in redo else v for k, v in out.items()}
