# Progress

Record of finished work, open items and obstacles. Add an entry after each finished piece of work. Gate status and detailed evidence stay in the [master plan](docs/superpowers/plans/2026-12-22-twiggy-master.md).

Last updated: 23 December 2026.

## Status

| Area | State |
| --- | --- |
| Agent 2, backend B1–B6 | Implemented, committed, pushed and deployed |
| Gate G0 | Passed on Render |
| Gate G1 | **BLOCKED**: emailed-link flows |
| Agent 2, B7–B9 | Not started (after G1) |
| Agent 1, frontend | Not started (waits for G1 PASS) |
| Agent 3, AI and MCP | Not started (waits for G1 PASS) |

Live app: https://twiggy-8ja9.onrender.com

## Work done

### Planning and setup

- Reviewed the repository, product plans and seed data.
- Recorded owner decisions on seed data gaps: spice level 0 is accepted, with agreed handling for injections, duplicate names and missing items.
- Added the agent guide and the project Supabase MCP configuration.
- Set up environment keys for the development project.

### Backend (all on 22 December)

| Commit | Work |
| --- | --- |
| `7f2c7f0` | FastAPI foundation, public contracts, container build |
| `cb3ead4` | Schema with forced row-level security, catalogue import |
| `32b8b08` | Web sessions, scoped bearers, profiles, evaluator token route |
| `29b964c` | Eligibility rules, search, menu, personal cart, private ranking |
| `ac865c5` | Five-minute confirmation, second approval, atomic order placement |
| `abd0b83` | Simulated tracking, cancellation, history |
| `045ac3a` | Foundation journey and grant tests, fewer database round trips |
| `4772ec3` | Fixes for six review findings |
| `95125c4` | Setup, test and deployment guide |
| `db979f7` | Missing-field import report, AI client settings validation, auth refusal logging |
| `65a9134` | Deployment and gate evidence, interface notes, audited checklist |

The six review findings, all fixed with regression tests:

1. Bound cart constraints were not all stored.
2. Credential revocation was not rechecked under the write gate.
3. Password reset left other sessions and tokens alive.
4. Plain reads took the write gate.
5. The first high-value approval step was not saved under its idempotency key.
6. A connection health check had been removed (regression).

### Verification

- `pytest`: 196 passed. `ruff` and `mypy` clean.
- Catalogue: 6 cities, 120 restaurants, 3,000 dishes, no quarantined rows. A second import gives identical counts.
- Supabase schema matches a clean replay of the migrations. All 21 app tables force row-level security.
- One search-to-delivery journey passed against Supabase with an injected lunchtime clock.
- Real Supabase Auth: login, wrong password, profile save, refresh, logout and revocation passed.
- Deployed app: health and readiness pass. The evaluator token route issues tokens and rejects unknown allergens.
- Stream check: passed locally (36 of 36 events, 350 s). **Failed on Fly** (29 of 36 events, 314 s).

### External changes

- Fly app `twiggy-genie` created (one machine, region `lhr`) with runtime secrets. The smoke stream route is disabled.
- Migrations and catalogue applied to the Supabase development project.
- One journey run left expiring synthetic evaluator data in that project.

## Open items

- G0 stream check on Fly.
- Signup, verification, recovery and reset with a real mailbox.
- Separate rate limits for the private test harness (`PRIVATE_EVAL_TOKEN_LIMIT_*` are ignored).
- Request and response example for each private route.
- Unticked items in the [backend plan](docs/superpowers/plans/2026-12-22-twiggy-backend.md), which are partial or lack direct evidence.

## Hosting change

22 December: the owner chose a Render free web service instead of Fly, kept awake by an external monitor. Render deployment and stream check are pending.

The Fly app was deleted on 22 December at the owner's request. Render readiness passed once `DATABASE_URL` used the Supabase session pooler. The deployed stream check passed (36 of 36 events, 350 s).

New finding: parallel token requests from one address can get 503 (2 s lock timeout), and token calls take 5 to 8 s on the free instance.

Confirm email is turned off in Supabase for now (owner decision). Signup, login, profile, search, cart and logout passed on Render. Turn it on again before submission. The checks left synthetic `twiggy-check-…@example.com` accounts in the project.

## External audit, 23 December

`review.md` (17 findings, revision `2f539b7`) was validated, with no fixes made. All 17 describe real behaviour: 12 reproduced, 4 confirmed by reading the code (S4, S5, S7, P3), and P2 rests on an existing test. Fix before Agent 1 and Agent 3 start: P1, P3, P2, P7, P5, S1, S3, S2. The G0 row in the audit is out of date. The full suite passes (196) on the local disposable database.

## Next steps for the repository owner

1. Remove `ENABLE_SSE_SMOKE` from Render.
2. Add the external monitor for `/api/health/ready`, every 10 minutes, if not done.
3. Before submission: turn Confirm email on, set up mail delivery and run verification and recovery.
4. After G1 PASS, start Agent 1 and Agent 3. To start them earlier, say so: this overrides the current rule.
5. Before Agent 3 starts real model calls, provide the AI provider keys.

Submission is assumed for 25 December. The proposed latest G1 handoff is 23 December.

## Obstacles during Agent 2's work

| Obstacle | Effect | Outcome |
| --- | --- | --- |
| Very slow package download (about 100 KB/s) | Delayed setup. B1 code was written before its tests had run red. | B1 tests pass, but never had a red run. |
| Docker build failed while a pipe hid the exit code | Failure first looked like success | Found and fixed |
| Many slow round trips to Supabase | Slow coverage audit and import | Round trips reduced |
| Review found six defects | Rework on authentication and checkout | Fixed in `4772ec3` |
| Allergen race test had a customer with no allergy | Test expected the wrong result | Test corrected |
| Fly trial stops the machine after five minutes | Deployed stream check failed, G1 blocked | **Open**, needs a payment card |
| Supabase built-in mailer refused signup, then rate limited | Email flows unverified | **Open**, needs SMTP or a later retry |
| Refusal reason from Supabase was not logged | Hard to diagnose the signup failure | Logging added |
| Manual test instructions used a wrong OpenAPI path and placeholder emails | Extra test attempts | Correct path is `/api/openapi.json` |
| GitHub reports the repository moved | Push still works | Local remote URL not yet updated |
