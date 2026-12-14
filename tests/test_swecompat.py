"""
Swiss Ephemeris through one door (engine/swecompat.py): the same shapes from
pyswisseph and from its fork pysweph, which the Python 3.12 runtime needs.
"""
import pathlib
import re

from engine.swecompat import swe

ROOT = pathlib.Path(__file__).parent.parent


def test_every_module_imports_it_through_the_adapter():
    direct = [str(p.relative_to(ROOT)) for d in ("app", "engine", "tools", "tests")
              for p in (ROOT / d).rglob("*.py")
              if p.name not in ("swecompat.py", "test_swecompat.py") and re.search(r"^\s*(import swisseph|from swisseph)",
                                                         p.read_text(), re.M)]
    assert direct == []


def test_the_shapes_callers_expect():
    jd = 2451545.0
    xx, flag = swe.calc_ut(jd, swe.SUN, swe.FLG_SWIEPH | swe.FLG_SPEED)
    assert len(xx) == 6 and isinstance(flag, int)
    assert 280.3 < xx[0] < 280.4                       # the Sun, 1 Jan 2000, noon UT
    cusps, ascmc = swe.houses(jd, 40.0, -74.0, b"P")
    assert len(cusps) == 12
    assert abs(cusps[0] - ascmc[0]) < 1e-9             # house 1 starts at the Ascendant
