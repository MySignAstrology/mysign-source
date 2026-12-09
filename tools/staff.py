"""
Mark the team's own accounts as staff (engine/staff.py), by sign-in email.

    python -m tools.staff add som@example.com other@example.com
    python -m tools.staff remove other@example.com
    python -m tools.staff list

Prints account ids only, never an email back. Needs the same store settings as
the server (MYSIGN_TABLE and AWS credentials for production).
"""
import sys

from app import auth
from engine.store import load, save


def main(argv):
    if not argv or argv[0] not in ("add", "remove", "list"):
        print(__doc__)
        return 2
    got = load("_config", "staff", {}) or {}
    have = list(got.get("uids") or [])
    if argv[0] == "list":
        print(f"{len(have)} staff accounts: {', '.join(have) or '-'}")
        return 0
    for email in argv[1:]:
        uid = auth.uid_for(email, create=False)
        if not uid:
            print("no account for one of the emails given; skipped")
            continue
        if argv[0] == "add" and uid not in have:
            have.append(uid)
        elif argv[0] == "remove" and uid in have:
            have.remove(uid)
    save("_config", "staff", {"uids": have})
    print(f"{len(have)} staff accounts now")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
