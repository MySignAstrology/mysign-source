"""
"Your 2027": three dates from a birthday alone, for the public /2027 page.

The days people look up their year are the week after Christmas, so this is a
stranger's first taste in that window: one date in, three dated moments out,
and a story card to post. Like the check, it is arithmetic on the ephemeris:
no model call, nothing stored, and nothing it says can be invented.

What a date alone can vouch for is the Sun. Without a birth time the Sun is
known to within about 0.75 degrees (the day, in whatever time zone), so:
  - only aspects to the Sun are used, never the Moon, houses or angles;
  - a slow planet's pass is a hit within HIT_ORB, wider than the app's exact
    orb, and its date is given as "around" that day;
  - eclipses and lunations are the same instant for everyone, so their dates
    are exact.

Candidates are scored by how directly they touch her Sun, the best three kinds
are kept, then shown in date order. The new moon and full moon in her Sun's
sign happen every year, so there are always three.

Copy rules are skyevents': calm, a prompt to notice, never a forecast. Every
string here is linted against skyevents.BANNED by tests/test_yearahead.py.
"""
import datetime as dt
import functools

from engine.chart import SIGNS
from engine.ephemeris import FLAGS
from engine.skyevents import RETRO_REFLECT, eclipses, lunations, stations
from engine.swecompat import swe

YEAR = 2027
HIT_ORB = 1.0       # degrees: a slow planet's pass that counts as touching her Sun
ECLIPSE_ORB = 5.0   # degrees from her Sun (or the point opposite) for an eclipse
STATION_ORB = 2.0

ING = {"conjunction": "on", "opposition": "opposite", "square": "squaring",
       "trine": "trining", "sextile": "sextiling"}
VERB = {"conjunction": "meets", "opposition": "opposes", "square": "squares",
        "trine": "trines", "sextile": "sextiles"}
ANGLES = {"conjunction": 0, "opposition": 180, "square": 90, "trine": 120, "sextile": 60}
SOFT, HARD = ("conjunction", "trine", "sextile"), ("conjunction", "square", "opposition")

SLOW = {
    # body: (preferred aspects, line for a preferred aspect, line for any other)
    "Jupiter": (SOFT,
                "A stretch with more room in it. A good week to say yes to something bigger.",
                "Growth with some friction. A good week to notice what you've outgrown."),
    "Saturn": (HARD,
               "A checkpoint. A good stretch to commit to what's working and let go of what isn't.",
               "Slow, steady support. A good stretch to build something meant to last."),
}
BODY = {"Jupiter": swe.JUPITER, "Saturn": swe.SATURN}
# The short first sentence is what the story card shows under the title.
RETRO_LEAD = {"Mercury": "Time to revise.", "Venus": "Time to revisit.", "Mars": "Time to rework, not rush."}


def _jd(d, hour=0.0):
    return swe.julday(d.year, d.month, d.day, hour, swe.GREG_CAL)


def _date(j):
    y, m, d, _ = swe.revjul(j, swe.GREG_CAL)
    return dt.date(y, m, d)


def _sun(j):
    return swe.calc_ut(j, swe.SUN, FLAGS)[0][0]


def _sep(a, b):
    return abs((a - b + 180) % 360 - 180)


def sun_of(birth):
    """Her Sun from a date alone: the noon longitude, and whether every time
    zone's version of that day keeps it in one sign."""
    d = dt.date(*birth)
    # Local midnight in UTC+14 is 10:00 UT the day before; local midnight at the
    # end of the day in UTC-12 is 12:00 UT the day after.
    lo, noon, hi = _sun(_jd(d) - 14 / 24), _sun(_jd(d, 12.0)), _sun(_jd(d, 24.0) + 12 / 24)
    sign = SIGNS[int(noon // 30)]
    return {"lon": noon, "sign": sign, "certain": int(lo // 30) == int(hi // 30)}


def _passes(body, target, year):
    """Every pass of `body` over each aspect to `target` within HIT_ORB in
    `year`: daily samples for the shape, then hourly around each low point."""
    code = BODY[body]
    j0 = _jd(dt.date(year, 1, 1), 12.0)
    days = (dt.date(year + 1, 1, 1) - dt.date(year, 1, 1)).days
    lons = [swe.calc_ut(j0 + k, code, FLAGS)[0][0] for k in range(-1, days + 1)]
    out = []
    for aspect, angle in ANGLES.items():
        orbs = [abs(_sep(x, target) - angle) for x in lons]
        for i in range(1, len(orbs) - 1):
            if not (orbs[i] <= orbs[i - 1] and orbs[i] < orbs[i + 1] and orbs[i] < HIT_ORB + 0.5):
                continue
            jc = j0 + i - 1
            best_j, best = min(((jc + h / 24, abs(_sep(swe.calc_ut(jc + h / 24, code, FLAGS)[0][0],
                                                         target) - angle))
                                for h in range(-24, 25)), key=lambda x: x[1])
            if best <= HIT_ORB and _date(best_j).year == year:
                out.append({"aspect": aspect, "date": _date(best_j), "orb": round(best, 2)})
    return sorted(out, key=lambda p: p["date"])


def _slow_item(body, target, year):
    passes = _passes(body, target, year)
    if not passes:
        return None
    preferred, good, other = SLOW[body]
    pref = [p for p in passes if p["aspect"] in preferred]
    pick = (pref or passes)[0]
    same = [p["date"] for p in passes if p["aspect"] == pick["aspect"]]
    return {"kind": body.lower(), "date": pick["date"], "around": True,
            "title": f"{body} {VERB[pick['aspect']]} your Sun",
            "line": good if pref else other,
            "also": [d.isoformat() for d in same[1:]],
            "weight": 3 + (1 if pref else 0) - pick["orb"] / 2}


def _eclipse_item(target, evs):
    best = None
    for e in evs:
        lon = e["lon"]
        conj, opp = _sep(lon, target), _sep(lon, target + 180)
        orb = min(conj, opp)
        if orb > ECLIPSE_ORB or (best and orb >= best[0]):
            continue
        best = (orb, e, "on" if conj <= opp else "opposite")
    if not best:
        return None
    orb, e, side = best
    kind = "solar" if e["kind"] == "solar_eclipse" else "lunar"
    where = "near your Sun" if side == "on" else "opposite your Sun"
    return {"kind": "eclipse", "date": _date(e["jd"]), "around": False,
            "title": f"{e['type'].capitalize()} {kind} eclipse {where}",
            "line": "Eclipses are read as turning points. Notice what begins, or ends, around this one.",
            "also": [], "weight": 3.5 - orb / 2}


def _station_item(target, evs):
    best = None
    for s in evs:
        if s["kind"] != "station_rx":
            continue
        orb, aspect = min((abs(_sep(s["lon"], target) - a), n) for n, a in ANGLES.items())
        if orb <= STATION_ORB and (not best or orb < best[0]):
            best = (orb, s, aspect)
    if not best:
        return None
    orb, s, aspect = best
    where = f"{ING[aspect]} your Sun"
    return {"kind": "retrograde", "date": _date(s["jd"]), "around": False,
            "title": f"{s['body']} turns retrograde, {where}" if aspect != "conjunction"
                     else f"{s['body']} turns retrograde on your Sun",
            "line": f"{RETRO_LEAD[s['body']]} {RETRO_REFLECT[s['body']]}.", "also": [],
            "weight": 2.5 - orb / 2}


def _lunation_items(sign, evs):
    out = []
    for lu in evs:
        if lu["sign"] != sign:
            continue
        if lu["kind"] == "new_moon":
            out.append({"kind": "new_moon", "date": _date(lu["jd"]), "around": False,
                        "title": f"The new moon in {sign}",
                        "line": "Your sign's fresh start of the year. A natural day to set one intention.",
                        "also": [], "weight": 1.2})
        else:
            out.append({"kind": "full_moon", "date": _date(lu["jd"]), "around": False,
                        "title": f"The full moon in {sign}",
                        "line": "The peak of your sign's lunar year. A natural moment to notice what's come to light.",
                        "also": [], "weight": 1.0})
    return out


def _return_item(target, year, birth):
    """The Sun back at her birth degree: always once a year, near her birthday."""
    m, d = birth[1], min(birth[2], 28 if birth[1] == 2 else birth[2])
    j = _jd(dt.date(year, m, d), 12.0)
    for _ in range(4):                      # Newton on a speed of about 1 degree a day
        j -= ((_sun(j) - target + 180) % 360 - 180) / 0.9856
    return {"kind": "return", "date": _date(j), "around": True,
            "title": "Your solar return",
            "line": "The Sun back where it was when you were born: your personal new year. "
                    "A good day to choose a theme for the year.",
            "also": [], "weight": 0.8}


@functools.lru_cache(maxsize=4)
def _sky(year):
    """The year's events are the same for everyone: computed once per process."""
    j0, j1 = _jd(dt.date(year, 1, 1)), _jd(dt.date(year + 1, 1, 1))
    return j0, j1, eclipses(j0, j1), stations(j0, j1), lunations(j0, j1)


@functools.lru_cache(maxsize=4096)
def read(birth, year=YEAR):
    """birth is (y, m, d). Returns her Sun and exactly three dated moments."""
    sun = sun_of(birth)
    _, _, ecl, sta, lun = _sky(year)
    eclipse = _eclipse_item(sun["lon"], ecl)
    # A solar eclipse is a new moon and a lunar eclipse a full moon: never list the same night twice.
    moons = [m for m in _lunation_items(sun["sign"], lun) if not (eclipse and m["date"] == eclipse["date"])]
    pool = [_slow_item("Jupiter", sun["lon"], year), _slow_item("Saturn", sun["lon"], year),
            eclipse, _station_item(sun["lon"], sta), *moons, _return_item(sun["lon"], year, birth)]
    pool = sorted((p for p in pool if p), key=lambda p: -p["weight"])
    picked, kinds = [], set()
    for p in pool:
        if p["kind"] in kinds:
            continue
        picked.append(p)
        kinds.add(p["kind"])
        if len(picked) == 3:
            break
    picked.sort(key=lambda p: p["date"])
    return {
        "year": year,
        "sign": sun["sign"],
        "sign_certain": sun["certain"],
        "moments": [{"kind": p["kind"], "date": p["date"].isoformat(), "around": p["around"],
                     "title": p["title"], "line": p["line"], "also": p["also"]} for p in picked],
    }
