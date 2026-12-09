"""
Who works on My Sign. Their own accounts use the app every day, and with only
a few dozen real people, a handful of staff accounts can be most of a week's
numbers. They are kept apart, not removed: every event of theirs carries
staff=true for the lake, and the funnel counts never include them.

The list is one item, `_config/staff`, set with tools/staff.py. Read at most
once every five minutes per container, and a failed read counts nobody as
staff: the numbers should never break the app.
"""
import time

from engine.store import load

TTL_S = 300
_cache = {"at": 0.0, "uids": frozenset()}


def uids():
    now = time.time()
    if now - _cache["at"] > TTL_S:
        try:
            got = load("_config", "staff", {}) or {}
            _cache["uids"] = frozenset(u for u in got.get("uids") or [] if isinstance(u, str))
        except Exception:
            _cache["uids"] = frozenset()
        _cache["at"] = now
    return _cache["uids"]


def is_staff(uid):
    return bool(uid) and uid in uids()


def forget_cache():
    _cache["at"] = 0.0
