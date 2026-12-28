"""
Which copy a person gets: the first voice (v2), the rewrite (v3) or the next
one (v4: scenes, a longer Today card and dates to look forward to).

Copy is tested the way Co–Star found its voice: write the new version, show it
to part of the audience, keep what people react to. A person's arm is fixed by
a hash of their id, so Today, the widget, the push and the readings always
agree with each other, and the arm is on every event they send (`variant`), so
reactions, read depth and return can be split by it.

MYSIGN_COPY_V3_PCT sets the share in v3 (0–100, default 50). 0 is the instant
rollback; 100 is the rollout. MYSIGN_COPY_FORCE=v2|v3 pins everyone, for local
runs and tests. Nothing here is stored: changing the percentage moves people
between arms the next time they open the app.

MYSIGN_COPY_V4_PCT is v4's own share, taken first from everyone; the rest are
split between v2 and v3 as before. It defaults to 0: v4 reaches nobody until
real readers have picked it over v3 (docs/copy-experiment.md).
MYSIGN_COPY_FORCE takes v4 too.
"""
import hashlib
import os

ARMS = ("v2", "v3", "v4")
DEFAULT_PCT = 50
DEFAULT_V4_PCT = 0


def _pct(name="MYSIGN_COPY_V3_PCT", default=DEFAULT_PCT):
    try:
        return max(0, min(100, int(os.environ.get(name, default))))
    except ValueError:
        return default


def slot(uid, name="copy"):
    """0–99, stable for a person and an experiment name."""
    h = hashlib.sha256(f"{name}|{uid or ''}".encode()).digest()
    return int.from_bytes(h[:4], "big") % 100


def copy_variant(uid):
    forced = os.environ.get("MYSIGN_COPY_FORCE")
    if forced in ARMS:
        return forced
    if not uid:
        return "v2"
    # Its own hash, so raising v4 draws evenly from both older arms.
    if slot(uid, "copy-v4") < _pct("MYSIGN_COPY_V4_PCT", DEFAULT_V4_PCT):
        return "v4"
    return "v3" if slot(uid) < _pct() else "v2"


def is_v3(uid):
    """The rewrite or anything after it: where v4 has no copy of its own (the
    chat, placement reads, sky pushes) it uses v3's."""
    return copy_variant(uid) != "v2"
