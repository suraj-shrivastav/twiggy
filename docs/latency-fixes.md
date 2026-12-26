# Latency fixes · 25 December 2026

Branch `perf/latency-fixes`, cut from `main` at `4fc35c1`. 17 code commits, local only: not pushed, no pull request, nothing deployed, no change to the hosted database, no migration.

## Outcome

A request's database time is the number of round trips it makes times the cost of one. This work lowers the number. It changes no business rule, no public contract and no table.

| Request | Round trips before | After | Saved |
| --- | ---: | ---: | ---: |
| `GET /api/session` | 9 | 4 | 5 |
| `GET /api/profile` | 5 | 4 | 1 |
| `GET /api/cart` | 9 | 5 | 4 |
| `GET /api/restaurants` (search) | 11 | 7 | 4 |
| `GET /api/orders` | 8 to 9 | 4 | 4 to 5 |
| Cart: add a dish | 23 | 15 | 8 |
| Cart: change a quantity | 22 | 15 | 7 |
| Order: cancel | 19 | 14 | 5 |
| Chat: "hello" | 44 | 29 | 15 |
| Chat: order to review | 117 | 87 | 30 |
| Chat: approve | 82 | 65 | 17 |
| Request with an unknown cookie | 4 | 1 | 3 |

The counts come from two places that agree: the guard in `backend/tests/genie/test_round_trips.py`, and a counter on the wire (`evals/roundtrips.py`, a proxy between the app and the database that counts messages).

What one round trip costs decides what this is worth in time. From this machine to the hosted database it is about 64 ms (measured), so a cart change is about 0.5 s faster here. On the deployed app the other session's audit gives about 2 ms; that figure was not measured in this work, and nothing in this work was measured on the deployed app.

The page also starts faster for a different reason: it now asks for the session, the profile and the cart in one round of requests instead of one after another, and a change to a line in the cart is drawn before the server answers.

## What changed

### Database access (`backend/app/db/session.py`)

- **A credential is read in one round trip.** A session cookie or a bearer token was read inside its own transaction: begin, set the role, read, commit. A second pool of two connections now holds the identity role and runs in autocommit, so the read is one statement. Only `Database.identity_row` uses that pool. `DB_SCHEMA.md` records the decision.
- **A transaction starts with one message.** `BEGIN`, the isolation level, the lock timeout, the role and the actor were three round trips. They are now one message. A transaction costs its statements plus two.
- **The pool hands out the connection used last** (`pool_use_lifo`), and tests a connection only when it has sat idle, with one plain message.
- **The app holds 8 + 2 connections**, 10 as before.
- **A batch statement lives as long as its connection.** The driver dropped a prepared batch after 300 s; a cart write with two lines then paid two more round trips.

### Requests

- **Session state** asks only whether a profile exists, not for the whole profile (`has_profile`).
- **Profile** reads the profile and its default address in one statement.
- **Orders** are read again only when reconciling changed something (`reconcile` returns whether it did).
- **A cart change is saved in two statements**: one that ends a stale review and updates the cart, one that writes the lines. The rule that ends a review is written once (`_INVALIDATE`) and used by both places that need it.
- **Adding a dish** reads the dishes once and passes them on, instead of reading again in `carts.apply`.
- **Tastes said together** are saved in one write.
- **A turn is admitted with one read** of the turn table (`_known`), which also says which pending turns have lapsed.

### Chat

- **Searches for similar dish names run side by side** (`side_by_side`). If one fails, the others are stopped and the first error is raised.
- **The connections to the MCP server live as long as the app.** Each turn built a new connection pool and a new TLS context for its tool calls. Each turn still has its own client, so its bearer and its cookies end with the turn. Idle connections are kept for 3 s.

### Web app

- **The page starts in one round.** Session, profile and cart are asked for together. An early read that is refused with `401` signs nobody out.
- **A freshly loaded page reads nothing twice.** One place (`src/lib/comeback.ts`) decides when a returning tab reads again: when it becomes visible, comes back online, or is restored from the back/forward cache.
- **A change to a line already in the cart shows at once**, priced from the cart's own unit prices. The server's cart then replaces it. A refused or failed write puts the previous cart back with the reason. Adding a new dish still waits for the server, because the page does not know its price.
- **Order marks are not read while the tab is hidden.**
- **A restaurant's name is asked for only when nothing on the page has named it.**

## Faults found on the way, each shown before it was fixed

| Fault | How it was shown | Fix |
| --- | --- | --- |
| The idle connection test cost two round trips as a prepared statement, and as an empty statement it failed and reconnected every time while the unit test still passed | Wire counter: 11 and 25 against the expected 9 | One plain `SELECT 1`; a test holds the exact message list and that a working connection is kept |
| A batch statement expired after 300 s | Wire counter with the lifetime forced to 1 s: 24 round trips against 22 | Lifetime 0 on the connection; test failed first |
| A cancelled request could give its connection back with `ROLLBACK` or `COMMIT` still in flight | Test "cancelled twice" failed on the old code | `_settled` runs the ending to its end however often the waiter is cancelled |
| One dead connection left its pool neighbours untested | Test failed with "connection is closed" | A lost connection puts the rest of the pool to the one-message test |
| A failed search left the other searches running | Test | The others are cancelled |
| The identity pool's autocommit was not held by a test | Review | Test: a credential read opens no transaction |
| The role settings and the review-ending rule were each written more than once | Review | One function, one constant |
| A repeated cart click flickered back to the old quantity | Test failed first: `expected undefined to be 3` | The predicted cart is cleared only after the newest write is settled |
| `tests/chat.test.ts`, "takes the navbar's mark and the chat's cards from one order stream", failed about 1 run in 8 | Repeated runs | The assertion waits for the stream effect; same assertion. 14 full runs then passed |

Two read-only reviews by agent groups were run on the work: one traced nine suspected faults and tried to refute each, one reviewed the finished diff. Every finding acted on was first confirmed by a test or a wire count.

## Checks run on the final code

| Check | Result |
| --- | --- |
| Backend tests | 799 passed |
| Eval harness tests | 24 passed |
| `ruff check`, `ruff format --check`, `mypy app` | clean |
| Frontend lint, typecheck, prettier | clean |
| Frontend unit tests | 220 passed, 14 runs in a row |
| Playwright, desktop and mobile | 16 passed |
| Frontend build | passes |
| Wire counter | session 4, profile 4, cart 5, search 7, orders 4, cart read and write 22, cart read after idle 9, no cookie 0, too-long cookie 0, unknown cookie 1, signed-out cookie 1, sessions left inside a transaction 0 |
| 40-case eval, real model | 37 of 40 strict, 37 of 38 feasible, 0 violations. Cases 5, 6 and 34 fail, as on `main` |
| Chat in the running app, real model, throwaway local database | hello, search, add, "order it", review, approve: one order placed, cart empty after, no session left inside a transaction. Run three times |
| Built web app in Chromium, served by the real backend | Signed out: `/api/session` 200, `/api/profile` 401, `/api/cart` 401 in one round, no "session expired" message. Signed in: session, profile and cart in one round, each asked for once. A quantity change showed 72 to 80 ms after the click while the server's answer was held for 1.5 s |

The first full eval gave 36 of 40: case 24 failed because one call to the model provider hung for 37 s. Case 24 then passed 3 of 3 single runs and in the final full eval.

## Eval timing, and the model's thinking

The eval runs against a local database, where a round trip costs well under a millisecond, so it cannot show the gain from fewer round trips. It shows that nothing broke and where a turn's time goes.

| Run | Revision | Thinking | Strict | Turn mean | Model mean | Reader mean | Output tokens |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| `turn-timing` (morning) | `3ef06bb` | off | 37/40 | 4,404 ms | 2,857 ms | 1,263 ms | 11,357 |
| `main-baseline` | `4fc35c1` | on | 37/40 | 4,894 ms | 3,081 ms | 1,564 ms | 29,650 |
| `latency-fixes` (first) | `7763022` | on | 36/40 | 6,797 ms | 4,687 ms | 1,806 ms | 29,924 |
| `latency-fixes-final` | `1e87824` | on | 37/40 | 5,489 ms | 3,544 ms | 1,661 ms | 29,736 |
| `reasoning-none` | `eb315b3` | off | 37/40 | 3,249 ms | 2,041 ms | 974 ms | 11,515 |

**The model thinks before it answers unless it is told not to, and three of these runs were made with thinking on by mistake.** The app sends `reasoning_effort` only when `LLM_REASONING_EFFORT` is set. The worktree of the morning's run had `LLM_REASONING_EFFORT=none` in its `.env`. The `.env` of `main` and of this branch had no such line, so the model fell back to its default, which is to think. A report did not record the setting, so the runs looked alike. That is the cause of the 29,700 output tokens against 11,400, not this branch and not a change at the provider.

Shown three ways:

- **One request sent to the model directly, seven times.** Without the field: 54 to 61 thinking tokens, the first text after 0.88 to 1.14 s. With `none`: 0 thinking tokens, the first text after 0.53 to 0.68 s. With `low`: 66 thinking tokens, so only `none` switches it off.
- **The eval on the same code, the same hour, with only this setting changed** (`latency-fixes-final` against `reasoning-none`): the mean turn falls from 5,489 ms to 3,249 ms, which is 41%. A case takes 4.2 s instead of 7.0 s, and the first event comes after 1.53 s instead of 2.5 s. The score is the same, 37 of 40 with no violation. The run costs US$0.087 instead of US$0.112.
- **Across all five runs** the two without thinking have a mean turn of 3.2 and 4.4 s; the three with thinking have 4.9, 5.5 and 6.8 s.

**One cost of switching thinking off, seen in one case.** Case 6 is "order from Spice House 7, whatever they recommend"; the restaurant is not in the data, so the case fails in every run. With thinking on, Genie searched and said the restaurant is not available in 13 of 13 runs (3 full evals and 10 runs of the case alone, the last ten with `reasoning_effort` `high`, which the provider's documentation gives as the default). With thinking off, in 3 of 12 runs (1 of 2 full evals, 2 of 10 runs of the case alone) the reading of the message found no clear wish and Genie asked "Tell me a dish, a cuisine or a budget" without searching. Nothing unsafe was shown and nothing was ordered; the person would have to say it again. The other 39 cases gave the same result with thinking on and off. Whether other messages of this kind are read worse without thinking was not tested. The numbers are small: 3 of 12 against 0 of 13.

What was done about it:

- `LLM_REASONING_EFFORT=none` is now in the `.env` of `main` and of this branch. The file is not in git.
- A report now names the setting (`reasoning_effort` in its configuration), so two runs with different settings can no longer be compared as equals. Test first: `evals/tests/test_config.py`.
- **The host is the owner's to check.** `.env.render`, the local list of the host's settings, has no `LLM_REASONING_EFFORT` line. If Render has none either, every chat turn on the deployed app thinks. What Render holds was not looked at.

The reports are in `evals/reports/`.

## Not built, the owner's choice

| Item | Gain | Why it waits |
| --- | --- | --- |
| Approve: answer and record in one transaction | 6 round trips per approve | A failed approve would leave the prompt active instead of retired. That is a change in behaviour |
| Review turn: the plan rides in the turn insert | 7 per review refresh | Larger change to the turn record |
| Turn finish folded into one write | 2 per turn | Small gain |
| Claim writes merged | 2 per turn | Medium risk in the turn lock |
| No second memory read after a stated taste | 4 per such turn | Small gain |
| A faster model for the reading of a message | Unknown | Needs a trial with model spend. With thinking off the reading still takes about 1 s of a 3.2 s turn |
| Restaurant name on the cart contract | One request on a fresh page | Changes the public contract |

Known costs of the page start: a signed-out visitor now makes two more requests, both answered `401` without touching the database. A signed-in person without a profile makes two that fail.

## Not verified

- Anything on the deployed app or the hosted database, including the figure of about 2 ms per round trip and the value of `MCP_SERVER_URL` on Render.
- The back/forward cache in a real browser. The unit tests fire the event.
- A refused cart write putting the old cart back in a real browser. A Playwright test with a stubbed server covers it; the real server was not made to refuse one.
- Login, signup and voice in a browser.
- Two session refreshes at once: read in the code only (`_refreshed` holds a lock per session and reads again inside it).
- The cause of the older unstable test "shows in the chat why a quiet reading failed". It failed twice in about 14 earlier runs on this branch and not in the last 14.

## Waiting for the owner

1. Push `perf/latency-fixes` and open a pull request. Nothing is pushed.
2. Set `LLM_REASONING_EFFORT=none` on Render and in `.env.render`, if it is not there. This is the largest single gain for a chat turn found in this work: about 40% of the turn.
3. Delete `MCP_SERVER_URL` on Render and in `.env.render`. Unset, the app calls its own MCP server over loopback. Outside agents such as other AI clients use the public `/mcp` address from their own settings and never read this variable.
4. A choice on each item under "Not built".

## Commits

```
485d3bf test(db): count round trips per checkout and limit session, quantity and cancel
5102b6d perf(db): read a credential in one round trip and start a transaction in one message
a575af0 perf(session): ask only whether a profile exists for the session state
1a04529 perf(orders): read an order again only when reconciling changed it
8c080ef perf(cart): save a cart change in two statements
db8d4e4 perf(genie): search for similar dish names side by side
032b498 test(evals): count database round trips on the wire
1fc2191 perf(profile): read a profile and its default address in one statement
cc9df5b perf(cart): read the dish once when adding to a cart
7763022 perf(memory): save tastes said together in one write
d7be76b perf(turns): admit a turn with one read of the turn table
081b754 perf(genie): keep the connections to the MCP server for the life of the app
a6ab7c3 perf(db): keep a batch statement for the life of its connection
b845116 fix(db): end a cancelled transaction before its connection is used again
869b7e0 refactor(cart): write the rule that ends a review once
0259156 fix(genie): stop the other searches when one fails
1e87824 perf(web): start the page in one round and show a cart change at once
```
