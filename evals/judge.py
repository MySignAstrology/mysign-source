"""
A model judge for the writing itself (copy arm v3, docs/voice-plan.md).

evals/rubric.py stays mechanical on purpose: grounding and safety must be
decidable without trusting another model. What it can't decide is whether a
line is any good to read: whether it lands as "that's so me", whether it could
be about anyone, whether it makes you want the next sentence. Those are what
this judges, and two of its tests don't depend on the judge's taste at all:

- the swap test: given two readings and one chart, which reading belongs to
  the chart? Copy that could be about anyone scores 50%. This is the Barnum
  check, and it needs no opinion, only the charts.
- pairwise preference: old and new for the same chart, shown in random order,
  so position bias cancels out over a run.

Scores (1–5), each with a reason:
  recognition  - would the person think "that's so me"?
  specificity  - could it only be about this chart (5) or anyone (1)?
  tension      - does it name a contradiction or call out a habit?
  picture      - is there something concrete you can see?
  pull         - would you read the next section / open the app tomorrow?
  plain        - would a beginner follow it without a glossary?
  voice        - does it match prompts/voice.md (confident, warm, not cute)?
"""
import json
import random

DIMENSIONS = ("recognition", "specificity", "tension", "picture", "pull", "plain", "voice")

SCORE_PROMPT = """You are judging the writing in an astrology app for adults. Be a
hard, honest editor. The house voice is below.

{voice}

The reader's chart:
{chart}

The text they would read ({surface}):
---
{text}
---

Score 1–5 on each dimension, with one short reason each:
- recognition: would this reader think "that's so me"?
- specificity: 5 = could only be about this chart; 1 = could be about anyone.
- tension: does it name a real contradiction or call out a habit?
- picture: is there something concrete to see (a text, a room, a habit)?
- pull: would they want the next line / open the app tomorrow?
- plain: would a complete beginner follow it?
- voice: does it match the house voice (confident, warm, specific, not cute)?
Return JSON: {{"scores": {{dim: n}}, "reasons": {{dim: "..."}}}}"""

SWAP_PROMPT = """One of these two readings was written for the chart below; the
other was written for a different chart. Pick the one written for this chart.
Judge only by fit to the placements, not by which is better written.

Chart:
{chart}

Reading A:
---
{a}
---

Reading B:
---
{b}
---

Return JSON: {{"pick": "A" or "B", "why": "..."}}"""

PAIR_PROMPT = """Two versions of the same {surface} for the same reader. Which
would this reader rather read, screenshot and come back to tomorrow?

Chart:
{chart}

Version A:
---
{a}
---

Version B:
---
{b}
---

Return JSON: {{"pick": "A" or "B", "why": "..."}}"""


def _ask(client, model, prompt):
    r = client.messages.create(model=model, max_tokens=1500,
                               messages=[{"role": "user", "content": prompt}])
    text = next((b.text for b in r.content if b.type == "text"), "")
    start, end = text.find("{"), text.rfind("}")
    return json.loads(text[start:end + 1])


def score(client, model, voice, chart, surface, text):
    out = _ask(client, model, SCORE_PROMPT.format(voice=voice, chart=chart,
                                                  surface=surface, text=text))
    scores = {d: int(out.get("scores", {}).get(d, 0)) for d in DIMENSIONS}
    return {"scores": scores, "reasons": out.get("reasons", {})}


def swap(client, model, chart, own, other, rng=random):
    """True when the judge picks the reading written for this chart."""
    own_first = rng.random() < 0.5
    a, b = (own, other) if own_first else (other, own)
    pick = _ask(client, model, SWAP_PROMPT.format(chart=chart, a=a, b=b)).get("pick")
    return (pick == "A") == own_first


def prefer(client, model, chart, surface, old, new, rng=random):
    """True when the judge prefers the new version."""
    new_first = rng.random() < 0.5
    a, b = (new, old) if new_first else (old, new)
    pick = _ask(client, model, PAIR_PROMPT.format(surface=surface, chart=chart, a=a, b=b)).get("pick")
    return (pick == "A") == new_first


def summarize(rows):
    """rows: [{"arm", "scores", "swap", "preferred"}] -> per-arm means and rates."""
    out = {}
    for arm in sorted({r["arm"] for r in rows}):
        rs = [r for r in rows if r["arm"] == arm]
        means = {d: round(sum(r["scores"][d] for r in rs) / len(rs), 2) for d in DIMENSIONS}
        swaps = [r["swap"] for r in rs if r.get("swap") is not None]
        prefs = [r["preferred"] for r in rs if r.get("preferred") is not None]
        out[arm] = {"n": len(rs), "means": means,
                    "swap_rate": round(sum(swaps) / len(swaps), 3) if swaps else None,
                    "preferred_rate": round(sum(prefs) / len(prefs), 3) if prefs else None}
    return out


# Pass bars from the plan: v3 has to clear these before it reaches anyone.
BARS = {"recognition_gain": 0.7, "specificity_gain": 0.7, "swap_rate": 0.65, "preferred_rate": 0.6}


def passes(summary):
    """(ok, failures) for a summary with arms v2 and v3."""
    v2, v3 = summary.get("v2"), summary.get("v3")
    if not v2 or not v3:
        return False, ["need both arms"]
    fails = []
    for dim in ("recognition", "specificity"):
        gain = v3["means"][dim] - v2["means"][dim]
        if gain < BARS[f"{dim}_gain"]:
            fails.append(f"{dim} gain {gain:.2f} < {BARS[f'{dim}_gain']}")
    if (v3["swap_rate"] or 0) < BARS["swap_rate"]:
        fails.append(f"swap rate {v3['swap_rate']} < {BARS['swap_rate']}")
    if (v3["preferred_rate"] or 0) < BARS["preferred_rate"]:
        fails.append(f"preferred {v3['preferred_rate']} < {BARS['preferred_rate']}")
    return not fails, fails
