"""
Chats: separate conversations beside the daily one (Dec 2026).

The daily conversation (check-ins, the line of the day, the morning note) is
still the thread as it always was: messages with no "chat" key. A chat is a
short record here and its messages live in the same thread shards, tagged
with the chat's id. One store means safety, the nightly write-up, memory,
export and account deletion all keep seeing every word, whichever chat it
was written in.

A chat is about her alone, or her and up to MAX_PEOPLE of her saved people;
their charts and days come into each turn as lookups (see app/server.py).

One chat has kind "lune": the conversation with her planet, Lune, whom she
can text or talk to out loud. There is at most one, made on first open.
"""
import datetime as dt
import secrets

from engine.store import load, save

KIND = "chats"
MAX_CHATS = 50
MAX_PEOPLE = 3


def _all(uid):
    return load(uid, KIND, []) or []


def list_(uid):
    """Newest activity first."""
    return sorted(_all(uid), key=lambda c: c.get("updated") or c.get("created") or "", reverse=True)


def get(uid, cid):
    return next((c for c in _all(uid) if c.get("id") == cid), None)


def create(uid, people, now):
    """A new chat about her and `people` (connection ids, already checked)."""
    rows = _all(uid)
    if len(rows) >= MAX_CHATS:
        raise ValueError("full")
    at = (now or dt.datetime.now()).isoformat(timespec="seconds")
    chat = {"id": secrets.token_hex(5), "people": list(dict.fromkeys(people))[:MAX_PEOPLE],
            "created": at, "updated": at}
    save(uid, KIND, rows + [chat])
    return chat


def lune(uid, now):
    """Her one chat with Lune, made the first time she opens it. Not held to
    MAX_CHATS: it is part of the app, not one she started."""
    rows = _all(uid)
    hit = next((c for c in rows if c.get("kind") == "lune"), None)
    if hit:
        return hit
    at = (now or dt.datetime.now()).isoformat(timespec="seconds")
    chat = {"id": secrets.token_hex(5), "kind": "lune", "people": [], "created": at, "updated": at}
    save(uid, KIND, rows + [chat])
    return chat


def touch(uid, cid, now, preview=None):
    """Record activity, and the latest line for the list."""
    rows = _all(uid)
    for c in rows:
        if c.get("id") == cid:
            c["updated"] = now.isoformat(timespec="seconds")
            if preview is not None:
                c["preview"] = preview[:140]
    save(uid, KIND, rows)


def forget_person(uid, pid):
    """A person deleted from People leaves every chat they were in."""
    rows = _all(uid)
    changed = False
    for c in rows:
        if pid in (c.get("people") or []):
            c["people"] = [p for p in c["people"] if p != pid]
            changed = True
    if changed:
        save(uid, KIND, rows)


def delete(uid, cid):
    rows = _all(uid)
    keep = [c for c in rows if c.get("id") != cid]
    if len(keep) == len(rows):
        return False
    save(uid, KIND, keep)
    return True
