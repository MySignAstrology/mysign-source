"""
Old copy against new, offline, before anyone sees it (docs/voice-plan.md §9).

For N random adult birth charts this writes the personality read and the line
of the day in both copy arms (v2, the current voice; v3, the rewrite), then:
- scores each with the judge (evals/judge.py) on recognition, specificity,
  tension, picture, pull, plain and voice;
- runs the swap test: can the judge tell which of two readings was written
  for this chart? Generic copy scores 50%;
- asks which of v2 and v3 this reader would rather read (order randomised);
- runs the mechanical gates on every v3 line (engine/dayline.check).

Prints a summary and whether v3 clears the bars in evals/judge.BARS. Needs
ANTHROPIC_API_KEY. Writes every generated text to --out so a person can read
them too.

    python tools/eval_copy.py --n 40 --out /tmp/copy-eval.json
"""
import argparse
import datetime as dt
import json
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from engine import chart as C
from engine import dayline, interpret, lines, models, profile
from evals import judge

# The strongest model judges; it runs offline, a few hundred calls a run.
JUDGE_MODEL = models.OPUS
CITIES = [(25.76, -80.19), (40.71, -74.01), (34.05, -118.24), (51.51, -0.13), (19.43, -99.13),
          (41.88, -87.63), (-33.87, 151.21), (48.86, 2.35), (6.52, 3.38), (28.61, 77.21)]


def random_chart(rng):
    y = rng.randint(1975, 2006)
    d = dt.date(y, 1, 1) + dt.timedelta(days=rng.randint(0, 364))
    lat, lon = rng.choice(CITIES)
    return C.with_time(C.natal(d.year, d.month, d.day, rng.uniform(0, 24), lat, lon), True), (d.year, d.month, d.day)


def chart_text(ch):
    L = [f"{p} in {v['sign']}" + (f", house {v['house']}" if v.get("house") else "")
         for p, v in ch["planets"].items() if p in ("Sun", "Moon", "Mercury", "Venus", "Mars")]
    L.append(f"Rising {ch['angles']['Ascendant']['sign']}")
    return "\n".join(L)


def profile_text(p):
    return "\n".join([p.get("tagline") or "", p.get("vibe") or ""]
                     + [f"{s['title']}: {s['text']}" for s in p.get("sections", [])])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default="copy-eval.json")
    a = ap.parse_args()
    import anthropic
    client = anthropic.Anthropic()
    rng = random.Random(a.seed)
    voice = pathlib.Path("prompts/voice.md").read_text()
    charts = [random_chart(rng) for _ in range(a.n)]
    reads = {"v2": [], "v3": []}
    rows, dump = [], []
    for ch, ymd in charts:
        an = interpret.analyze(ch, True, ymd)
        for arm in ("v2", "v3"):
            out = profile.generate(ch, an, True, voice=arm, client=client)
            reads[arm].append(profile_text(out) if out else "")
    for i, (ch, _) in enumerate(charts):
        other = (i + 1) % len(charts)
        ct = chart_text(ch)
        for arm in ("v2", "v3"):
            text = reads[arm][i]
            if not text:
                continue
            sc = judge.score(client, JUDGE_MODEL, voice, ct, "personality read", text)
            sw = judge.swap(client, JUDGE_MODEL, ct, text, reads[arm][other], rng)
            pref = (judge.prefer(client, JUDGE_MODEL, ct, "personality read",
                                 reads["v2"][i], reads["v3"][i], rng) if arm == "v3" else None)
            rows.append({"arm": arm, **sc, "swap": sw, "preferred": pref})
            dump.append({"i": i, "arm": arm, "chart": ct, "text": text, **sc})
    # The line of the day: v3 written lines through the gate.
    day = dt.date.today()
    gate = {"ok": 0, "rejected": 0}
    # A fixed tense transit, so every chart is written for the same kind of day.
    for ch, _ in charts[: min(20, len(charts))]:
        heads = [{"transit": "Mars", "aspect": "square", "natal": "Moon", "orb": 1.0}]
        why = lines.line(heads, day.isoformat(), "eval")["why"]
        got = dayline.generate(ch, heads, why, "tense", client=client)
        gate["ok" if got else "rejected"] += 1
        if got:
            dump.append({"arm": "v3", "surface": "dayline", "chart": chart_text(ch), **got})
    summary = judge.summarize(rows)
    ok, fails = judge.passes(summary)
    pathlib.Path(a.out).write_text(json.dumps({"summary": summary, "dayline_gate": gate,
                                               "passes": ok, "failures": fails, "items": dump},
                                              indent=1))
    print(json.dumps(summary, indent=1))
    print("dayline gate:", gate)
    print("PASS" if ok else "FAIL: " + "; ".join(fails))


if __name__ == "__main__":
    main()
