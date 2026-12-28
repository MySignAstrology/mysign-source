"""
When it lifts, and what is worth waiting for.

The Today card in copy arm v4 (engine/todaycard.py) says two things about time:
how long today's transit lasts, and the next date to look forward to. Both are
astronomy, so both are computed here and never by the model.

A slow planet touches a natal point for weeks and is exact on a day or two, so
what this returns is a date to say "around", never a day something happens.

Without a birth time the natal points are themselves uncertain (the Sun by half
a degree either way), which moves a slow planet's exact date by days for Jupiter
and Saturn and by months for the outer three. So then only those two are used,
and only the part of the month is named.
"""
import datetime as dt
import functools

from engine.chart import ASPECTS, FLAGS, local_noon_jd, natal_targets, swe
from engine.chart import _orb as orb_to

BODY = {"Sun": swe.SUN, "Mercury": swe.MERCURY, "Venus": swe.VENUS, "Mars": swe.MARS,
        "Jupiter": swe.JUPITER, "Saturn": swe.SATURN, "Uranus": swe.URANUS,
        "Neptune": swe.NEPTUNE, "Pluto": swe.PLUTO}
ANGLE = {name: angle for name, angle, _orb in ASPECTS}

# The rarer the visit, the more it is worth telling someone about. The harder
# ones are never skipped for a nicer one: they are ranked by the same numbers.
MOVER_W = {"Pluto": 1.0, "Neptune": 0.8, "Uranus": 0.95, "Saturn": 0.75, "Jupiter": 0.55}
POINT_W = {"Sun": 1.0, "Moon": 1.0, "Ascendant": 0.95, "Midheaven": 0.95, "Venus": 0.9,
           "Mars": 0.8, "Mercury": 0.8}
ASPECT_W = {"conjunction": 1.0, "opposition": 0.85, "square": 0.8, "trine": 0.75}
SATURN_RETURN = 1.2

ORB = 1.0               # a visit is within a degree
EXACT = 0.15            # and has to actually arrive, not turn back short
SOONEST, FURTHEST = 5, 120
LONGEST = 240           # days to look for the end of a transit
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December")


def say(day, time_known=True):
    """"February 4", or "early February" when the birth time isn't known."""
    month = MONTHS[day.month - 1]
    if time_known:
        return f"{month} {day.day}"
    return f"{'early' if day.day <= 10 else 'mid' if day.day <= 20 else 'late'} {month}"


@functools.lru_cache(maxsize=8192)
def _lon(body, day):
    return swe.calc_ut(local_noon_jd(day), BODY[body], FLAGS)[0][0]


def ends(head, chart, day):
    """The last day today's transit holds, or None when it is months away, when
    the Moon is the one moving, or when the point isn't in this chart."""
    target = natal_targets(chart).get(head.get("natal"))
    angle = ANGLE.get(head.get("aspect"))
    body = head.get("transit")
    if target is None or angle is None or body not in BODY:
        return None
    if not chart.get("time_known", True) and body not in ("Jupiter", "Saturn"):
        return None
    hold = max(ORB, orb_to(_lon(body, day), target, angle))
    for n in range(1, LONGEST):
        if orb_to(_lon(body, day + dt.timedelta(days=n)), target, angle) > hold + 1e-6:
            return day + dt.timedelta(days=n - 1)
    return None


def coming(chart, day):
    """Slow planets reaching this chart in the next four months, rarest first:
    [{"transit", "aspect", "natal", "date"}]. One date per planet and point."""
    known = chart.get("time_known", True)
    movers = MOVER_W if known else {k: MOVER_W[k] for k in ("Saturn", "Jupiter")}
    targets = natal_targets(chart)
    days = [day + dt.timedelta(days=n) for n in range(SOONEST - 1, FURTHEST + 2)]
    out = {}
    for body, mw in movers.items():
        track = [_lon(body, d) for d in days]
        points = dict(POINT_W, Saturn=0) if body == "Saturn" else POINT_W
        for point, pw in points.items():
            if point not in targets:
                continue
            for aspect, aw in ASPECT_W.items():
                if point == "Saturn" and aspect != "conjunction":
                    continue
                orbs = [orb_to(x, targets[point], ANGLE[aspect]) for x in track]
                for i in range(1, len(orbs) - 1):
                    if orbs[i] <= EXACT and orbs[i - 1] >= orbs[i] < orbs[i + 1]:
                        w = SATURN_RETURN if point == "Saturn" else mw * pw * aw
                        best = out.get((body, point))
                        if best is None or w > best[0]:
                            out[(body, point)] = (w, {"transit": body, "aspect": aspect,
                                                      "natal": point, "date": days[i]})
                        break
    return [v for _w, v in sorted(out.values(), key=lambda x: (-x[0], x[1]["date"]))]


def pick(chart, day, today=()):
    """The date for today's card. The three rarest take turns, so the card has
    something else to say tomorrow; what is already today's news is left out."""
    now = {(h.get("transit"), h.get("natal")) for h in today}
    found = [c for c in coming(chart, day) if (c["transit"], c["natal"]) not in now][:3]
    return found[day.toordinal() % len(found)] if found else None
