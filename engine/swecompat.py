"""
Swiss Ephemeris, in one shape whichever Python binding is installed.

pyswisseph (the original binding) ships builds up to Python 3.11 only; its
maintained fork pysweph ships 3.12+ (needed for Lambda SnapStart). Same C
library, same numbers, two differences in shape, both evened out here:

- calc_ut returns (xx, retflag, serr) in pysweph; callers expect (xx, retflag).
- houses returns 13 cusps in pysweph, the C layout with an unused cusps[0];
  callers expect the 12 houses, house 1 first.

Every module imports `swe` from here, never swisseph directly
(tests/test_swecompat.py keeps it that way).
"""
import swisseph as _s


class _Swe:
    def __getattr__(self, name):
        return getattr(_s, name)

    @staticmethod
    def calc_ut(*a, **k):
        r = _s.calc_ut(*a, **k)
        return r[0], r[1]

    @staticmethod
    def houses(*a, **k):
        cusps, ascmc = _s.houses(*a, **k)
        return (tuple(cusps[1:]) if len(cusps) == 13 else cusps), ascmc


swe = _Swe()
