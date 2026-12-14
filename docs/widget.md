# Home-screen widget: `GET /api/widget`

Her morning in one small JSON payload, for an iOS/Android widget (the
Capacitor app, later) or a PWA shortcut. **Free forever** — there is no plan
check on this route, and a test (`tests/test_habit.py::test_widget_ignores_plan_entirely`)
fails if one is added. Co-Star moved its widget behind Pro-Star in 2025; ours
stays free on purpose.

## Request

```
GET /api/widget
Cookie: <session>            # same session as the app; 401 when signed out
If-None-Match: "<etag>"      # optional; 304 when nothing changed
```

## Response

```json
{
  "date": "2026-10-28",
  "my_score": 62,
  "band": "medium",
  "line": {"text": "…line of the day…", "why": "Because Venus trines your Moon."},
  "moon_phase": "Waxing Gibbous",
  "moon_illumination_pct": 84,
  "moon_sign": "Aries",
  "top":     {"cid": "9a8c2c7887ac", "name": "Mom",    "score": 22, "delta": -9,
              "reason": "Today's Mars sets off the square between Mom's Saturn and your Ascendant",
              "lasts": "lasts most of the week", "url": "/app?p=9a8c2c7887ac"},
  "easiest": {"cid": "…", "name": "Jordan", "score": 88, "delta": 4, "reason": "…",
              "lasts": "…", "url": "/app?p=…"},
  "url": "/app"
}
```

- `line` is exactly `/api/today`'s `line` (engine/lines.py): same text, same why.
- `top` is the head of `daily.rank_people` — the person today's sky moved most.
  `easiest` is the highest score today. Both are `null` when she has no people.
- Every reason is a `daily.day_score` reason for that pair at her local noon;
  nothing here is written by a model.
- Names are first names only. No mood, no check-in text, ever — the widget
  sits on a lock screen.

## Caching

- Server: cached per user per local day for 15 minutes (`WIDGET_TTL_S`), and
  dropped when her birth time changes. A cached read is a single store read.
- HTTP: `Cache-Control: private, max-age=300`, `ETag`, `Vary: Cookie`. Refresh on
  a timer with `If-None-Match`; an unchanged day costs a 304 with no body.

## The iPhone widget

`native/ios/App/MySignWidget/` (WidgetKit; the Lock Screen sizes need iOS 16). One widget, "Your day":

- **Small:** the day's score, rounded, and the Moon's sign.
- **Medium:** adds the line of the day and `top` (name, score, change, how long it lasts).
- **Lock Screen:** inline ("☽ Leo · your day 72"), rectangular (score and line) and circular (a gauge).

How it works:

- **Sign-in.** The app's session token lives in the Keychain under the shared access
  group `P6KRCT46JL.app.mysign.shared` (`MySignWidget/SharedSession.swift`,
  used by both targets). `TokenStore` writes it there and moves a token saved by an
  older build the next time the app opens. Signing out deletes it, reloads the
  widget, and the widget forgets the last day it kept.
- **Fetch.** `GET /api/widget` with `Authorization: Bearer`, `X-Client: ios-app`,
  `X-Tz` and `X-Widget: small|medium|inline|rectangular|circular`. It uses the
  ETag, so an unchanged day is a 304. The timeline refreshes every 45 minutes
  and just after midnight. A failed fetch shows the last good day, but only while
  that day is still today on the phone; after midnight it shows "Your day will
  show here soon" rather than yesterday's score.
- **Server.** The app tells `TokenStore.set` which server the session belongs to
  (the `MYSIGN_API` the shell was built with, `native/bridge.js`), and the widget
  asks that one. A build pointed at staging or a local server shows that
  server's day; a token saved before 1.6 falls back to the widget's `MySignAPI`.
- **Taps.** They open `mysign://open?to=<path>&from=widget`. `SceneDelegate` passes
  the path to `PushCenter.opened`, which applies the same check as a tapped
  notification, so the page opens the person (`?p=`) or lands on the line.
  The page records `widget_open`.
- **Measurement.** The server records `widget_seen` (with `surface` = the size)
  once per person per day. That is the count of people who keep the widget.

### Releasing a build with the widget

The release recipe signs by hand (`CODE_SIGNING_ALLOWED=NO`, then `codesign`).
With the widget, it has three more pieces:

1. **A bundle ID and profile for the widget.** Register `app.mysign.ios.widget`
   and make an App Store profile for it with the same distribution certificate.
2. **Entitlements.** Both entitlement files need `keychain-access-groups`:
   - the app: `P6KRCT46JL.app.mysign.ios` first, then `P6KRCT46JL.app.mysign.shared`;
   - the widget: `P6KRCT46JL.app.mysign.shared`.
3. **Signing order.** Sign `App.app/PlugIns/MySignWidget.appex` with its own
   entitlements, then the app. Add the widget to `provisioningProfiles` in
   `UploadManual.plist`.
