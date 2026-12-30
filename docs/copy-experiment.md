# The copy experiment (voice v3)

What it is: the rewrite of everything My Sign says, tested against the current
copy on real people before it replaces it. The house voice is
`prompts/voice.md`; the reasoning and research behind it are summarised in
`docs/voice-plan.md`.

## Who gets what

`engine/experiment.py` puts each person in `v2` (current copy) or `v3` (the
rewrite) by a hash of their id. Stable across devices and days.

| Env | Effect |
|---|---|
| `MYSIGN_COPY_V3_PCT` | share in v3, 0–100. Default 50. **0 is the instant rollback**, 100 the rollout |
| `MYSIGN_COPY_V4_PCT` | share in v4 (below), taken first from everyone. Default 0; **production is 100**, and **0 is the instant rollback** to v3 |
| `MYSIGN_COPY_FORCE` | `v2`, `v3` or `v4` for everyone (local runs, tests) |
| `MYSIGN_VOICE=v1` | still wins for the chat, as before |
| `MYSIGN_MODEL_DAYLINE` | model for the written line of the day (default Haiku 5.5) |
| `MYSIGN_MODEL_TODAY` | model for v4's Today card (default Sonnet 5.5) |

What differs between the arms:

| Surface | v2 | v3 |
|---|---|---|
| Madame Lune (chat) | `prompts/system-prompt.md` | `prompts/system-prompt-v3.md` + `prompts/voice.md` |
| Personality read, placement deep reads, compatibility read | `PROMPT` | `PROMPT_V3` (`prompt_for(voice)`), cached under their own keys so nobody's old read is overwritten |
| Line of the day (Today, widget, morning push) | `engine/lines.py` library | written for the person by `engine/dayline.py` (with "Yes today / Not today" lists), falling back to `engine/lines_v3.py` |
| Sky-event push | `skypush.compose` | `skypush.compose_v3` (title names the house, body is one action and when) |
| Morning "sky" push | current prompt | `cron.V3_PUSH` |

Shipped to everyone (fixes, not experiments): template chart text
(corpus/interpret/personal/profile fallback/reading), fixed UI copy, the NASA
JPL wording, the crisis-line default, the streak wording.

## Guard rails on the written line

`engine/dayline.check` runs on every generated line before anyone sees it:
grounded (every planet/sign/house is in their chart or today's sky), no
health/death/pregnancy/outcome words, no Sun-sign stereotypes, no emoji or
questions, ≤110 characters, not seen in 60 days. Anything that fails, a red
check-in yesterday, a slow model (6 s) or no key falls back to the v3 library.
The reason under the line is always the code's sentence, never the model's.

## Before rollout: offline

```
ANTHROPIC_API_KEY=… python tools/eval_copy.py --n 40 --out /tmp/copy-eval.json
```

Writes v2 and v3 personality reads for 40 random charts and 20 written lines,
then the judge (`evals/judge.py`): seven 1–5 scores, the swap test (can the
judge tell which reading belongs to which chart; generic copy scores 50%) and
blind preference. Bars: recognition and specificity +0.7, swap ≥ 65%,
preferred ≥ 60%. Read the dump, too: numbers don't catch a line that's cruel.

## In production: what to read

Weekly, by `variant`:

```sql
-- Does the line land? (the one-tap reaction under it)
SELECT props['variant'] AS arm, props['kind'] AS src, props['value'] AS said, count(*) AS n
FROM mysign_analytics.events
WHERE name = 'line_react' AND dt >= cast(current_date - interval '7' day AS varchar)
GROUP BY 1, 2, 3 ORDER BY 1, 2, 3;

-- Reading time: people who read each section for 10s+, and median bucket
SELECT props['variant'] AS arm, props['surface'] AS surface, props['section'] AS section,
       count(DISTINCT uid) AS readers,
       count(DISTINCT CASE WHEN cast(props['secs'] AS integer) >= 10 THEN uid END) AS read_10s,
       approx_percentile(cast(props['secs'] AS integer), 0.5) AS median_secs
FROM mysign_analytics.events
WHERE name = 'read' AND type = 'heartbeat' AND dt >= cast(current_date - interval '7' day AS varchar)
GROUP BY 1, 2, 3 ORDER BY 1, 2, 3;

-- Read to the end of a placement read (the last section is "edge")
SELECT props['variant'] AS arm,
       count(DISTINCT CASE WHEN props['section'] = 'heart' THEN uid END) AS started,
       count(DISTINCT CASE WHEN props['section'] = 'edge' THEN uid END) AS finished
FROM mysign_analytics.events
WHERE name = 'read' AND props['surface'] = 'place' AND dt >= cast(current_date - interval '7' day AS varchar)
GROUP BY 1;

-- Return: share of people active on day 1 and day 7 after their first day in the window
WITH first AS (SELECT uid, props['variant'] AS arm, min(dt) AS d0 FROM mysign_analytics.events
               WHERE uid IS NOT NULL AND dt >= cast(current_date - interval '21' day AS varchar) GROUP BY 1, 2),
days AS (SELECT DISTINCT uid, dt FROM mysign_analytics.events
         WHERE uid IS NOT NULL AND dt >= cast(current_date - interval '21' day AS varchar))
SELECT arm, count(*) AS people,
       avg(CASE WHEN EXISTS (SELECT 1 FROM days x WHERE x.uid = f.uid AND x.dt = cast(date(f.d0) + interval '1' day AS varchar)) THEN 1.0 ELSE 0 END) AS d1,
       avg(CASE WHEN EXISTS (SELECT 1 FROM days x WHERE x.uid = f.uid AND x.dt = cast(date(f.d0) + interval '7' day AS varchar)) THEN 1.0 ELSE 0 END) AS d7
FROM first f GROUP BY 1;

-- Shares, pushes opened, paywall to purchase
SELECT props['variant'] AS arm, name, count(*) FROM mysign_analytics.events
WHERE name IN ('share_line', 'push_opened', 'push_sent', 'paywall_shown', 'subscription_started')
  AND dt >= cast(current_date - interval '7' day AS varchar)
GROUP BY 1, 2 ORDER BY 1, 2;

-- Recognition per placement section ("This is me" / "Not me")
SELECT props['variant'] AS arm, props['kind'] AS point, props['section'] AS section,
       props['value'] AS fit, count(*) FROM mysign_analytics.events
WHERE name = 'placement_fit' AND dt >= cast(current_date - interval '7' day AS varchar)
GROUP BY 1, 2, 3, 4;
```

Guard rails to watch every day of the first week: `dayline.rejected` and
`dayline.failed` log rates, the red-tier classifier rate, `compat_fun.ungrounded`
/ `profile` grounding drops, push disables, "Not really" rate.

## Rollout

**Now (2026-12-03, Som's call): 100%, set in `deploy/mysign_stack.py`.** With
no v2 arm there is no live A/B; compare v3 against the weeks before the
deploy instead (same queries, split by date). Set it to 0 there to roll back.

The original plan:

1. Deploy with `MYSIGN_COPY_V3_PCT=10` for 48 hours; watch the guard rails.
2. 50 for two to three weeks, until the line reaction and reading time read.
3. 100 if v3 wins; 0 at any point to roll back. Old prompts stay in the repo.
4. Monthly: drop the bottom tenth of library lines by "Not really", write new
   ones, re-run `tools/eval_copy.py`.

## v4: scenes, a longer Today card, and dates to look forward to

Built 2026-12-25. **On for everyone from the first deploy after 2026-12-27
(Som's call)**, set for both functions in `deploy/mysign_stack.py`. Set it to 0
there, or on the two functions directly, to go back to v3. It was
chosen blind over v3 by three AI readers judging six invented people. That is a
reason to try it on people, not a result.

| Surface | What changes |
|---|---|
| Today | `engine/todaycard.py`: the line, a 45 to 65 word read behind it, and the next date worth waiting for. Falls back to the short library, `engine/lines_v4.py` |
| Compatibility | `compat_fun.PROMPT_V4`: no score or band in the facts, who acts on whom spelled out, slow-planet contacts everyone their age shares left out. The fallback headline is never a grade, and the app says "Slow burn" and "Opposites" for the two bottom bands |
| Personality | `profile.PROMPT_V4`: `prompts/voice-v4.md` over `prompts/voice.md`, shorter |
| Chat, placement reads, pushes | v3's, unchanged |

**The daily line (30 Dec 2026).** The line is the whole notification, so it is
one short thing worth repeating: 60 characters is the aim and 70 the limit. The
model writes four drafts and names the strongest; the first that passes
`todaycard.check_line` goes out. Five kinds take turns (`HOOKS`): a call-out,
a let-off, a dare, a compliment, something oddly specific.

- *A new reason most days.* `salience.score_day(led_log=…)` moves a transit
  down once it has led a line. On 60 invented charts over 30 days the lead
  matched the day before on 76% of mornings without it and 3% with it. The day's
  strength and the chat don't use it.
- *One line about her, every day.* Naming one of her people is a P.S. under it,
  at most weekly (`server.morning_people_line`). It used to replace the line.
- *Nothing on the lock screen explains it.* The title is "My Sign" (or the
  kinder one after a hard day); the reason is the first thing under it in the app.
- *"Send this to someone"* (`sendLine`) shares the words and the website's
  address with `?from=line`. No invite, no name, no chart.

How to tell if it works: `push_opened` over `push_sent` for `morning`, taps on
`sendLine` and `shareLine`, and "Yes, exactly" against "Not really". No real
person has been sent one yet, and the model's own lines haven't been read by
real people.

**The future rule.** The date is astronomy and comes from `engine/ahead.py`; the
model never writes one. The theme is a reading. The event belongs to the reader:
`todaycard.check_next` drops anything that promises a person, money, a job or a
meeting, or says what somebody else will do. Dates are "around", because a slow
planet is close for weeks. Without a birth time only the part of the month is
named. The morning after a check-in of 4 or lower there is no countdown.

`engine/readgate.py` drops harm, guessed genders and stay-or-go verdicts from
the two long reads, after one repair pass.

**Cost.** One Sonnet call a day for each person who opens Today, in place of a
Haiku one, plus a second call when a slip needs fixing.

**The original order**, skipped for the rollout but still worth doing: about 20 real people read v3 and v4 side by side without being told
which is which (`tools/reader_test.py`); a working astrologer checks the meanings; then 10%, 50%, 100%.
Watch `todaycard.rejected`, `todaycard.trimmed`, `todaycard.failed`,
`compat_fun.gated` and `profile.gated`.
