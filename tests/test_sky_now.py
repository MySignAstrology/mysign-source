"""
The sky band: /api/sky/now gives everyone the planets as they stand right now,
from the same engine as the readings.
"""
import datetime as dt
import os
import pathlib
import sys
import tempfile

from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
os.environ.setdefault("MYSIGN_DATA", tempfile.mkdtemp(prefix="mysign-skynow-"))

from app import server
from engine.chart import jd_ut, positions


def test_public_cacheable_and_complete():
    r = TestClient(server.app).get("/api/sky/now")
    assert r.status_code == 200, "no sign-in: the band shows on the sign-in screen too"
    assert "public" in r.headers["cache-control"] and "max-age=600" in r.headers["cache-control"]
    body = r.json()
    names = [b["name"] for b in body["bodies"]]
    assert names == list(server.SKY_NOW_BODIES)
    for b in body["bodies"]:
        assert 0 <= b["lon"] < 360
        assert isinstance(b["retrograde"], bool)
        assert "°" in b["label"]
    assert body["at"].endswith("+00:00")


def test_matches_the_reading_engine():
    body = TestClient(server.app).get("/api/sky/now").json()
    at = dt.datetime.fromisoformat(body["at"])
    ref = positions(jd_ut(at.year, at.month, at.day, at.hour + at.minute / 60 + at.second / 3600))
    for b in body["bodies"]:
        # the same positions as the readings (the Moon moves ~0.55" a second)
        assert abs(b["lon"] - ref[b["name"]]["lon"]) < 0.01, b["name"]
        assert b["label"] == ref[b["name"]]["label"] or b["name"] == "Moon"


def test_the_app_loads_the_band():
    html = (pathlib.Path(__file__).parent.parent / "app" / "static" / "index.html").read_text()
    assert 'id="skyBand"' in html and "/static/skyband.js" in html
    js = (pathlib.Path(__file__).parent.parent / "app" / "static" / "skyband.js").read_text()
    assert "/api/sky/now" in js
    assert "NASA-approved" not in js and "within one arcsecond" in js


def test_sparkles_are_decoration_only():
    root = pathlib.Path(__file__).parent.parent / "app" / "static"
    js = (root / "sparkle.js").read_text()
    assert "prefers-reduced-motion: reduce" in js, "no sparkles for anyone who asked for less motion"
    assert 'aria-hidden="true"' in js
    css = (root / "tonight.css").read_text()
    assert "prefers-reduced-motion:reduce" in css.split("Sparkles on the writing")[1]
    assert "/static/sparkle.js" in (root / "index.html").read_text()


def test_your_own_messages_are_readable():
    # the Tonight bubble is cream moonlight: its text must be night ink, not near-white
    css = (pathlib.Path(__file__).parent.parent / "app" / "static" / "tonight.css").read_text()
    assert ".msg.user{color:#141526" in css
