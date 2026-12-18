"""
Signing in on the website lasts one browser session (Dec 2026).

The cookie carries no Max-Age, so closing the browser ends it, and the token in
it stops working after WEB_SESSION_HOURS in case a browser restores session
cookies. Cookies minted under the old 90-day rule are refused, so everyone on
the web signs in once more. The iPhone app is untouched: it keeps a 90-day
bearer token in the Keychain.
"""
import time

from fastapi.testclient import TestClient

import app.server as server
from app import auth
from tests.test_app import sign_in  # sets the dev-auth env too


def _verify(c, email, headers=None):
    code = c.post("/api/auth/request", json={"email": email}).json()["dev_code"]
    return c.post("/api/auth/verify", json={"email": email, "code": code}, headers=headers or {})


def test_web_cookie_ends_with_the_browser():
    c = TestClient(server.app)
    r = _verify(c, "web-session@x.com")
    raw = r.headers["set-cookie"].lower()
    assert raw.startswith(auth.COOKIE + "=")
    assert "max-age" not in raw and "expires" not in raw, raw
    assert "httponly" in raw and "samesite=lax" in raw


def test_web_token_lasts_a_day_not_ninety():
    c = TestClient(server.app)
    _verify(c, "web-ttl@x.com")
    claims = auth._claims(c.cookies.get(auth.COOKIE))
    left = claims["e"] - time.time()
    assert auth.WEB_SESSION_SECONDS - 60 < left <= auth.WEB_SESSION_SECONDS
    assert c.get("/api/account/identifiers").status_code == 200


def test_old_ninety_day_web_cookie_is_refused():
    c = TestClient(server.app)
    sign_in(c, "web-old@x.com")
    uid = auth._claims(c.cookies.get(auth.COOKIE))["u"]
    old = auth.sign(uid, auth.session_version(uid))          # the pre-Dec-2026 90-day token
    stale = TestClient(server.app)
    stale.cookies.set(auth.COOKIE, old)
    r = stale.get("/api/account/identifiers")
    assert r.status_code == 401


def test_iphone_app_keeps_its_long_bearer_token():
    c = TestClient(server.app)
    r = _verify(c, "web-ios@x.com", headers={"x-client": "ios-app"})
    body = r.json()
    assert "set-cookie" not in r.headers
    left = auth._claims(body["token"])["e"] - time.time()
    assert left > 80 * 86400
    ios = TestClient(server.app)
    assert ios.get("/api/account/identifiers", headers={"authorization": "Bearer " + body["token"]}).status_code == 200
