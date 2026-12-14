"""
Work done once, before Lambda takes the SnapStart snapshot.

With SnapStart, init runs when a version is published and every new instance
starts from a snapshot of the finished process. Anything loaded here is
already in memory on every restored instance; anything loaded lazily is paid
for by the first visitor to reach that instance. The expensive lazy things
are the first city searches (the index is 61 MB; a few searches bring in
the pages that matter without snapshotting all of it), the ephemeris files,
and importing the Anthropic SDK.

Runs only when Lambda says this init is for a snapshot; local dev, tests and
non-SnapStart deploys never call it. Never fails the boot: a warm-up that
breaks just means a slower first request.
"""
import os
import time

from app.log import emit


def for_snapshot():
    return os.environ.get("AWS_LAMBDA_INITIALIZATION_TYPE") == "snap-start"


def warm():
    t0 = time.monotonic()
    done = []
    try:
        from app import cities
        for q in ("par", "lon", "new york", "los angeles", "mumbai"):
            cities.search(q)
        done.append("cities")
    except Exception as e:
        emit("snapwarm.failed", part="cities", error_type=type(e).__name__)
    try:
        from engine import chart
        chart.natal(1990, 6, 15, 12.0, 40.71, -74.0)
        done.append("chart")
    except Exception as e:
        emit("snapwarm.failed", part="chart", error_type=type(e).__name__)
    try:
        import anthropic  # noqa: F401
        done.append("anthropic")
    except Exception as e:
        emit("snapwarm.failed", part="anthropic", error_type=type(e).__name__)
    emit("snapwarm", parts=done, ms=round((time.monotonic() - t0) * 1000))
