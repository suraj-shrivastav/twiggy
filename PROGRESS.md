# Progress

Record of finished work, open items and obstacles. Add an entry after each finished piece of work. Gate status and detailed evidence stay in the [master plan](docs/superpowers/plans/2026-12-22-twiggy-master.md).

Last updated: 23 December 2026.

## Status

| Area | State |
| --- | --- |
| Agent 2, backend B1–B6 | Implemented, committed, pushed and deployed |
| Gate G0 | Passed on Render |
| Gate G1 | **PASS** on 23 December; recovery mail test waived |
| Agent 2, B7–B9 | Not started |
| Agent 1, frontend | Released, not started |
| Agent 3, AI and MCP | Released, not started |

Live app: https://twiggy-8ja9.onrender.com

## Work done

### UI concepts, 23 December

Added [three interaction studies](docs/Twiggy-Interaction-Studies.md) covering meal comparison, swaps and simulated approval. Design only. Verify support for proposed cart totals and ETA before displaying savings. Usability testing remains open.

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

## Audit fixes, 23 December

All 17 findings are fixed, each with a test that failed first. The suite has 258 tests and passes on the local disposable database. ruff and mypy pass.

| Finding | Fix | Commit |
| --- | --- | --- |
| P1 exported address schema | Exporter refuses two models under one name | `dfa5c02` |
| P7 blank address | Delivery text is trimmed and required | `baf5a53` |
| P5 stale embedding hash | Hash uses the dish name | `7aa2553`, `a1f4e39` |
| P9 rounded paise | Exact comparison | `9f5f8bf` |
| P6 bad cart ID returned 500 | Typed 422 | `fa84b44` |
| P3 web contract | Session and CSRF, profile and tokens, write preconditions as in master C1 | `3db8f4b`, `b5170b1`, `172c29e` |
| P2 private cart actions | Web session only | `3532daf` |
| S1 stale credential | Expiry judged after the gate is won | `0983fe0` |
| S3 refresh race | One refresh per session | `3f19dd8`, `167fa1b` |
| S2 password reset | Claimed once, old credentials revoked first | `307802b` |
| S4 tests changed `twiggy_app` | Per-run login role | `213f2fa` |
| S5 wide grants | Migration `0003` | `0116fd5` |
| S7 replay data kept | Migration `0004` and worker cleanup | `f4b7a63` |
| S8 lost add events | One event per added or increased dish | `8e5df62` |
| S6 order and history disagree | One database snapshot | `238e1fc` |
| P8 chat contract | Approval names its prompt; events are typed | `7b5c6d3` |
| P4 ranking ignored the draft | Draft rules, cap, ETA, city and filters apply | `e2dda5a` |

Migrations `0003` and `0004` are applied to the Supabase development database, and the catalogue is imported again.

Deployed on Render. Readiness reports database and schema `ok`. A live web journey with a synthetic account passed: signup, login, profile, search, keyed add and replay, stale `412`, token issue and revoke, logout, evaluator token. Calls took 2 to 8 seconds.

**Changes Agent 1 must follow** (the generated `backend/contracts/openapi.json` is current):

- `GET /api/session` returns `authenticated`, `actor_id`, `profile_complete`, `csrf_token`, `features`. Signup, login and recovery send `X-CSRF-Token` too.
- Login returns the session. Logout returns the signed-out session with `200`.
- An address is `label`, `street`, `locality`, `city`. The browser sends no coordinates.
- Adding to the cart sends `If-Match: "<version>"` and `Idempotency-Key`; a stale version is `412`. Editing and cancelling require `idempotency_key`.
- Deleting an MCP token returns its metadata with `200`.

**Still open after these fixes:**

- Real Supabase recovery and verification emails are untested, so G1 stays blocked.
- The refresh queue is per process. A second instance would need a database claim.
- Not covered by the audit: parallel token requests from one address return `503`, and requests take 2 to 7 seconds on Render. The owner accepted the parallel `503` for now (23 December), assuming one signup is used from one device.
- Request and response samples for each private route are not written; only the OpenAPI schema is.

## G1 PASS, 23 December

Signup and verification passed with a real mailbox. The owner waived the recovery test and accepted the parallel token `503`. Tests (258), lint, types, image build, fresh import, hosted database audit, stream check and evaluator tokens were re-run. Details are in the [handoff record](docs/superpowers/plans/2026-12-22-twiggy-master.md#g1-handoff-record-23-december-2026).

**Custom SMTP will be added.** Until then, only Supabase team members receive mail, so other users cannot sign up while Confirm email is on.

## Re-review, 23 December

`re-review.md` was checked against the code. Four cheap items are fixed, test first:

| ID | Fix |
| --- | --- |
| N1 | `replace_cart` accepts only a JSON boolean |
| P3 | Every route publishes the real error envelope (`ErrorEnvelope`); cart add also lists `412` |
| N6 | `max_eta_minutes` is bounded by its database column |
| N2 | Only a browser session can issue or revoke tokens |

Full suite 273 passed; lint, format and types are clean.

**Deferred to B7:** P4 (ranking can suggest a dish the cart then rejects; ranking has no live caller and the cart still blocks it).

**Accepted for the MVP:** S2 (a login made during a password reset can survive it; a proper fix needs new credential state), S5, P7, N3, N4, N5, N7, N8 and N9.

## Next steps for the repository owner

1. Start Agent 1 (frontend) and Agent 3 (AI and MCP).
2. Before submission: add custom SMTP, then run recovery and reset on the deployed app.
3. Remove `ENABLE_SSE_SMOKE` from Render.
4. Add the external monitor for `/api/health/ready`, every 10 minutes, if not done.
5. Before Agent 3 starts real model calls, provide the AI provider keys.

Submission is assumed for 25 December. 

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

### Frontend security update · 23 December 2026

On branch `security/next-16.5.3` at base `a0b4bb8`, copied the 44 untracked frontend files into a separate worktree. Upgraded Next.js and eslint-config-next from 16.4.3 to 16.5.3 with npm, refreshed the lockfile and set `experimental.agentUpgrade` to `security`. The installed schema accepted the setting. Development rewrites, static export and other config values matched the original. The npm bulk advisory lookup returned seven matches for 16.4.3 and none for 16.5.3.

Three Playwright checks failed on both versions. Scoped the sign-in assertion to the main region so the Next.js route announcer cannot match. Moved dialog cleanup to a layout effect so the native dialog restores focus before removal. These fixes are available separately from the dependency and config changes.

Verified with Node 26.8.1 and npm 12.1.0. Cleared inherited development variables for the webpack production build. Clean npm ci, next --version, lint, typecheck, 15 Vitest tests, static export and all four Playwright cases twice passed. Browser checks used local static files and fixture API responses. No live backend or deployment was tested. The original checkout still has untracked frontend files. Preserve those local files before updating main after merge.

The owner approved a draft PR. The baseline in `b669793` matches all 44 original files byte for byte. Review `9c2fe54` for the security update and `8b5438d` for the browser fixes. Lint, typecheck, 15 unit tests, the static build and all four Playwright cases passed again before publication.
