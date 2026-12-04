"""
Which copy a person gets: the current voice (v2) or the rewrite (v3).

Copy is tested the way Co–Star found its voice: write the new version, show it
to part of the audience, keep what people react to. A person's arm is fixed by
a hash of their id, so Today, the widget, the push and the readings always
agree with each other, and the arm is on every event they send (`variant`), so
reactions, read depth and return can be split by it.

MYSIGN_COPY_V3_PCT sets the share in v3 (0–100, default 50). 0 is the instant
rollback; 100 is the rollout. MYSIGN_COPY_FORCE=v2|v3 pins everyone, for local
runs and tests. Nothing here is stored: changing the percentage moves people
between arms the next time they open the app.
"""
import hashlib
import os

ARMS = ("v2", "v3")
DEFAULT_PCT = 50


def _pct():
    try:
        return max(0, min(100, int(os.environ.get("MYSIGN_COPY_V3_PCT", DEFAULT_PCT))))
    except ValueError:
        return DEFAULT_PCT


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
    return "v3" if slot(uid) < _pct() else "v2"


def is_v3(uid):
    return copy_variant(uid) == "v3"
