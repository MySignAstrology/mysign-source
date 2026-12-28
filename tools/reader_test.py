"""
Which voice do real people want about themselves? One page per person.

Every blind test of copy arm v4 so far had AI readers judging invented people.
This writes a page for each real reader about their own chart, with v3 and v4
side by side as A and B in a random order, and a key only you keep. They read
it and send back a short code such as "ABB".

    people.csv    name,date,time,city      (time may be empty)
    ANTHROPIC_API_KEY=… python tools/reader_test.py people.csv
    python tools/reader_test.py --score answers.csv      (name,code)

Everything goes to data/reader-test/, which git ignores: these are real birth
details, so ask first, send each person only their own page, and delete the
folder when you are done. About five model calls a person.
"""
import argparse
import csv
import datetime as dt
import html
import json
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from engine import chart as C
from engine import dayline, interpret, lines, profile, salience, todaycard

OUT = pathlib.Path("data/reader-test")
ROUNDS = (("today", "Your morning"), ("top", "You, in short"), ("read", "You, in more words"))
SECTIONS = ("superpower", "toxic_trait", "in_love")


def _p(text):
    return f"<p>{html.escape(text or '')}</p>"


def write(name, chart, known, born, day, client=None):
    """{round: {"v3": html, "v4": html}}, or None when a model call failed: a
    library line against a written one would not be a fair pair."""
    log = {}
    heads = salience.score_day({"aspects_to_natal": C.aspects(C.positions(C.local_noon_jd(day)), chart),
                                "upcoming": []}, mention_log=log, today=day)["headlines"]
    if not heads:
        return None
    why = lines.line(heads, day.isoformat(), name)["why"]
    old = dayline.generate(chart, heads, why, lines.TONE.get(heads[0]["aspect"], lines.FLOW), name=name,
                           client=client)
    new = todaycard.generate(chart, heads, why, day, name=name, uid=name, client=client)
    facts = interpret.analyze(chart, known, born)
    reads = {v: profile.generate(chart, facts, known, None, name, client=client, voice=v) for v in ("v3", "v4")}
    if not (old and new and all(reads.values())):
        return None
    nxt = new.get("next")
    out = {"today": {"v3": f"<h3>{html.escape(old['text'])}</h3>" + _p(why),
                     "v4": f"<h3>{html.escape(new['text'])}</h3>" + _p(new.get("read"))
                           + (_p(f"{nxt['when']}, {nxt['text']}") if nxt else "")}}
    out["top"] = {v: f"<h3>{html.escape(r['tagline'])}</h3>" + _p(r.get("vibe")) for v, r in reads.items()}
    out["read"] = {v: "".join(f"<h4>{t}</h4>" + _p(r[k]["text"]) for k, t in profile.SECTIONS
                              if k in SECTIONS and r.get(k)) for v, r in reads.items()}
    return out


PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<meta name="robots" content="noindex"><title>Which one is you?</title>
<style>body{{font:17px/1.5 system-ui,sans-serif;max-width:60rem;margin:0 auto;padding:1.25rem;color:#15152b}}
.two{{display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(17rem,1fr))}}
article{{border:1px solid #ccc9dd;border-radius:12px;padding:1rem 1.2rem}}h3{{font-size:1.35rem;line-height:1.25}}
h4{{margin:1rem 0 0}}b.l{{color:#5b3fd1;font-size:1.3rem}}</style>
<h1>Which one is you, {name}?</h1>
<p>Three pairs, written from your birth chart. For each, pick the one you would rather open tomorrow
and would send to a friend. Reply with three letters in order, like <b>ABB</b>. There is no right answer.</p>
{pairs}<p>Thank you. For fun and reflection: nothing here predicts what will happen to you.</p></html>"""


def page(name, rounds, rng):
    """(html, key) with A and B shuffled for every round."""
    pairs, key = [], ""
    for i, (k, title) in enumerate(ROUNDS, 1):
        order = ["v3", "v4"]
        rng.shuffle(order)
        key += "A" if order[0] == "v4" else "B"          # the letter that is v4
        pairs.append(f"<h2>{i}. {title}</h2><div class=two>" + "".join(
            f"<article><b class=l>{letter}</b>{rounds[k][v]}</article>"
            for letter, v in zip("AB", order, strict=True)) + "</div>")
    return PAGE.format(name=html.escape(name), pairs="".join(pairs)), key


def score(answers, keys):
    """{round: [times v4 was picked, answers]}"""
    out = {k: [0, 0] for k, _t in ROUNDS}
    for name, code in answers:
        code = "".join(c for c in code.upper() if c in "AB")
        if name not in keys or len(code) != len(ROUNDS):
            print(f"skipped {name}: no page, or the code isn't {len(ROUNDS)} letters")
            continue
        for (k, _t), got, want in zip(ROUNDS, code, keys[name], strict=True):
            out[k][0] += got == want
            out[k][1] += 1
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--score", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    keyfile = OUT / "key.json"
    keys = json.loads(keyfile.read_text()) if keyfile.exists() else {}
    with open(a.csv, newline="") as f:
        rows = list(csv.DictReader(f))
    if a.score:
        for k, (won, n) in score([(r["name"], r["code"]) for r in rows], keys).items():
            print(f"{k}: v4 picked {won} of {n}")
        return
    from app.server import _chart_from
    rng = random.SystemRandom()
    for i, r in enumerate(rows, 1):
        chart, ut, known, *_rest = _chart_from(r["date"], (r.get("time") or "").strip() or None, r["city"])
        rounds = write(r["name"], C.with_time(chart, known), known, tuple(int(x) for x in ut[:3]), dt.date.today())
        if not rounds:
            print(f"{r['name']}: a model call failed, run it again")
            continue
        text, keys[r["name"]] = page(r["name"], rounds, rng)
        (OUT / f"reader-{i:02d}.html").write_text(text)
        keyfile.write_text(json.dumps(keys, indent=1))
        print(f"{r['name']}: {OUT}/reader-{i:02d}.html")


if __name__ == "__main__":
    main()
