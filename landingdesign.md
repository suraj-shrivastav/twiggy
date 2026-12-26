# Twiggy Genie: landing page design

Status: approved by the owner and built on branch `feat/landing`, 26 December 2026. Frontend only.

As built, where this differs from the sections below:

- `/` shows the landing page to signed-out visitors and the app to signed-in ones; `#signin` and `#signup` open the account form. The docs page is exported to `docs/index.html`. No backend change and no `/app` route (replaces section 9 routes).
- The owner asked for the pages to be written as if everything works: 30-day tokens, every listed client and every listed feature. Turning these on and testing them is the owner's step. ChatGPT is not listed.
- Client tiles are text tiles. Miso does not look toward a hovered tile.
- Miso on the public pages does not depend on the dock's `NEXT_PUBLIC_FEATURE_MASCOT` switch.
- No analytics (section 11).

## 1. Goal and audience

**Goal:** a first-time visitor understands in five seconds that they can order food by saying what they want, and clicks one of two buttons.

| Audience | What they want to see | Their action |
| --- | --- | --- |
| Food customer | A sentence turning into a cart, with the price visible | **Start ordering** |
| MCP user (developer, AI tool user) | Their client's name and a short setup | **Connect your AI** |
| Evaluator or recruiter | That it is real, safe and documented | Docs and GitHub |

One primary button (**Start ordering**) and one secondary button (**Connect your AI**). No other button competes with them.

### About click-through rate

No design can promise a 10x or 100x increase. There is also no landing page today, so there is no baseline. Treat the numbers in section 11 as the way to find out what works, and change one thing at a time.

## 2. Design principles

1. **Show the product, not adjectives.** The hero shows a real exchange and a real cart.
2. **One idea per section.** Each section answers one question.
3. **Alternate dark and light bands** so the page scans like reference 2.
4. **Claim only what is live.** See section 10.
5. **Miso guides the eye.** Miso appears where a decision happens: hero, MCP section and final button. No more.
6. **Mobile first.** Most food traffic is on phones.

## 3. References: what we take

| Reference | Take | Leave |
| --- | --- | --- |
| 1. "Open Source Claude Skills" poster | Huge two-tone uppercase headline, mascot holding a large tile, outlined pill caption, faint grid, corner marks, small sparkles | Its character (the GitHub cat), Claude's starburst as the hero object, its cream and orange values |
| 2. Food delivery landing page | Floating pill navbar, centred hero with device mock and floating tags, scrolling category ribbon, stat row, two side-by-side cards, dark three-card benefit band, search-style filter bar | Ratings, review avatars, user counts, app store badges, QR codes, discounts, testimonials, photography we do not have |

Colours, fonts and radii come from the existing app, not from either image.

## 4. Visual system

Source of truth: `frontend/src/app/globals.css`. The older palettes in `docs/Twiggy-Design-Direction.md` (green) and `docs/Twiggy-Tangerine-Club-Redesign-Plan.md` (tangerine) do not match the current app. Do not use them.

| Role | Token | Value |
| --- | --- | --- |
| Dark band background | `--ink` | `#0b0b0b` |
| Dark card | `--coal` | `#161616` |
| Light band background | `--bone` | `#e9e2d5` |
| Light card | `--bone-hi` | `#f4efe6` |
| Accent fill (tiles, main button on bone) | `--chilli` | `#c8401f` |
| Accent text on ink | `--ember` | `#e2583a` |
| Accent text on bone, small sizes | `--rust` | `#9c3014` |
| Dividers | `--hairline` on ink, `--bone-lo` on bone | |

Rules:

- No new colour literals. Make a light band by remapping the semantic tokens inside a class, the same way `.pick[data-rank="1"]` does today.
- `--chilli` text on `--bone` is for large headlines only. Small text uses `--rust`. Measure contrast in the built page.
- Main button: `--bone-hi` with ink text on dark bands (the current `--primary`); `--chilli` with white text on light bands.
- Flat design. No new shadows or gradients, apart from those inside Miso.

**Type:** Bricolage Grotesque 600 for headlines, Inter 400 to 700 for everything else (both already loaded). Headlines are uppercase in the hero and MCP section only, tight tracking, line height about 0.95.

| Element | Desktop | Mobile |
| --- | --- | --- |
| Hero headline | 88 px | 44 px |
| Section headline | 44 px | 30 px |
| Body | 17 px | 16 px |
| Kicker (small label above headline) | 13 px, letter-spaced, uppercase | 12 px |

**Layout:** content width 1200 px, 12 columns, section padding 112 px desktop and 64 px mobile. Radius: `--frame` for large cards, `--pill` for buttons and the navbar.

**Decoration:** faint square grid (hairline, low opacity) in the hero and MCP section, four corner marks, two or three four-point sparkles (the one in `Brand.tsx`). Decoration is `aria-hidden`.

## 5. Page map

| # | Section | Band | Question it answers |
| --- | --- | --- | --- |
| 0 | Floating navbar | ink pill | Where am I? |
| 1 | Hero | ink | What is this? |
| 2 | Craving ribbon | chilli | What can I ask for? |
| 3 | How it works | bone | Is it easy? |
| 4 | Two ways to order | bone | Which way suits me? |
| 5 | MCP connectors | ink | Does it work with my AI? |
| 6 | Trust and control | bone | Can it order something wrong? |
| 7 | Features | ink | What else does it do? |
| 8 | Quick connect | bone | How do I set it up? |
| 9 | FAQ | bone | What worries me? |
| 10 | Final call | chilli | What do I do now? |
| 11 | Footer | ink | Links and disclosures |

## 6. Sections

### 0. Navbar

Floating pill, 16 px from the top, stays on scroll.

`[bowl] Twiggy Genie` · How it works · MCP · Features · Docs · FAQ · `Sign in` · **`Start ordering`**

- Signed-in visitor: replace both buttons with **Open app**.
- Mobile: logo, **Start ordering**, menu button.

### 1. Hero

```
              ( ● ORDER BY CHAT OR FROM YOUR OWN AI )

                     SAY WHAT YOU CRAVE.
                     GENIE BUILDS THE CART.          <- second line in ember

       Tell Genie your mood, budget and diet. Check the total.
                  Nothing is ordered until you approve.

          [ Start ordering → ]     [ Connect your AI ]
             Simulated delivery · No payment needed

   "something sweet                              ₹100 Gulab Jamun
      under ₹300"          ( Miso, waving )      ₹100 Chocolate Brownie
    ── chat bubble          ┌─────────────┐      Total ₹200 · 51 min
                            │ live demo   │      [ Review order ]
          #Veg              │ panel       │              #NoPeanuts
                            └─────────────┘
```

- **Layout:** centred text, then a wide demo panel (chat on the left, cart on the right), as reference 2 does with its phone. Miso peeks over the panel's top edge.
- **Demo panel:** built from HTML using the app's card styles, not a screenshot. It plays once: sentence types, two dishes appear, cart totals, review button lights. About 6 seconds, then still. With reduced motion, show the final frame.
- Label the panel "Example". The dishes and prices above come from the demo catalogue (Coastal Point 47, Pune).
- **Floating tags:** `Veg`, `No peanuts`, `Under ₹300`, `30 min`. Four at most; two on mobile.
- The headline, both buttons and the top of the panel must be visible at 1366×768 and 390×844.

Headline alternatives to test:

- "Order food in your own words."
- "Hungry? Just say it."

### 2. Craving ribbon

A slow horizontal strip in chilli with sparkle separators:

`Something sweet under ₹300 ✦ Spicy veg, no peanuts ✦ Biryani for two ✦ Jain dinner ✦ Kuch teekha khana hai ✦ What did I order last time?`

- Each phrase is a link. It opens signup and pre-fills the composer after sign-in. This is the cheapest path from curiosity to use.
- Pauses on hover and focus. Static wrapped list with reduced motion.
- Test every phrase on the live app before showing it.

### 3. How it works

Kicker: HOW IT WORKS. Headline: **Craving to order in four steps.**

| Step | Title | Text | Visual |
| --- | --- | --- | --- |
| 1 | Say it | Type what you want in plain words. | Composer |
| 2 | Pick it | Compare a short list that fits your limits. | Dish card |
| 3 | Check it | See items, total, address and time. | Review panel |
| 4 | Approve it | Confirm, then follow the simulated delivery. | Status timeline |

Four cards in a row, large step numbers, stacked on mobile. Below them, a stat row like reference 2: **6 cities · 120 restaurants · 3,000 dishes**, captioned "in our demo catalogue".

### 4. Two ways to order

Headline: **One cart. Two doors.** Two large cards, like the iOS and Android cards in reference 2.

| Card | Text | Button |
| --- | --- | --- |
| **Chat on the web** | Ask Genie, edit the live cart, approve with one tap. | Start ordering |
| **From your AI assistant** | Connect over MCP and order from the tool you already use. | See setup |

A line joins them: "Same account. Same cart. Same rules."

### 5. MCP connectors (signature section)

This is the section people will screenshot. It follows reference 1.

```
   ┌ corner mark                                    corner mark ┐
                        BRING YOUR OWN
                        AI ASSISTANT                <- ember

        [Claude]                                    [Codex]
                      ,--- toque ---,
        [VS Code]    (   Miso holds   )             [Cursor]
                      \ ┌──────────┐ /
        [Gemini CLI]    │ Twiggy ⌣ │                [Any MCP client]
                        └──────────┘
                ( ● ONE URL · ONE TOKEN · 11 TOOLS )
                        [ Connect in 3 steps → ]
```

- **Centre:** Miso, large (about 360 px), holding a chilli rounded tile with the Twiggy bowl mark. Use `Miso` with the `hold` arms and lay the tile over the paws.
- **Around:** client tiles on two arcs, thin dashed lines to the centre tile. Each tile is a link to that client's setup on the docs page.
- **Hover or focus on a tile:** Miso looks toward it (`side` eyes) and the tile lifts 4 px.
- **Mobile:** Miso on top, tiles in a two-column grid, no lines.
- **Chips under the art:** `search` `menu` `cart` `preview` `order` `track` `cancel`.

Client tiles and what we know (official docs read on 26 December 2026; **none tested against Twiggy except Claude Code**):

| Client | Static bearer token | Tile state at launch |
| --- | --- | --- |
| Claude Code | Yes | Show |
| Claude (claude.ai and Desktop custom connector) | Yes, "API key" sign-in method | Show after one full test order |
| Codex CLI and IDE | Yes, `bearer_token_env_var` | Show after test |
| VS Code | Yes, `headers` | Show after test |
| Gemini CLI | Yes, `headers` | Show after test |
| Cursor | Not verified; its docs page redirected elsewhere | Show only after test |
| ChatGPT | Not verified | Leave out until tested |

Logos: use each company's official asset, unaltered, after reading its brand rules (not checked yet). Until then, use text tiles. Add the line "Names and logos belong to their owners. No endorsement implied."

### 6. Trust and control

Headline: **Genie suggests. You decide.** Three cards, as in the reference's benefit band.

| Card | Text | Visual |
| --- | --- | --- |
| Your diet and allergies hold | Blocked dishes cannot be added. | A dish marked "Blocked: peanut" |
| Your budget holds | The cap applies to the whole order. | Total against a cap bar |
| Nothing without your yes | You see the preview first. Above ₹2,000 you approve twice. | Approve and Decline buttons |

One qualification belongs in the FAQ and docs: with an external AI client, that client shows you the preview and asks for your approval. Twiggy checks the preview and the two-step exchange, not the screen you saw. Do not write "impossible to order by mistake".

### 7. Features

Bento grid: two large tiles, four small.

| Feature | Size | Ships on the page |
| --- | --- | --- |
| Chat ordering with a live cart | Large | Yes |
| Order tracking and cancellation | Large | Yes (simulated) |
| Order history and "your usual" | Small | Yes, check live |
| Hinglish ordering | Small | Only if checked live |
| Voice in and out | Small | Only if `ENABLE_VOICE` is on live |
| Schedule a meal | Small | Only if `ENABLE_MEAL_SCHEDULING` is on live |
| Weather and meal-time picks | Small | Only if `ENABLE_CONTEXTUAL_SUGGESTIONS` is on; needs the "Weather data by Open-Meteo.com" link, and Open-Meteo's free API is for non-commercial use only |
| Taste memory | Small | Only if `ENABLE_PREFERENCE_MEMORY` is on live |

Group ordering stays off the page until it exists. Build the grid from a list, so a feature that is off leaves no hole.

### 8. Quick connect

Headline: **Connect in three steps.** Left: the steps. Right: a tabbed code card (Claude Code, Codex, VS Code, Gemini CLI, Claude app) with a copy button.

1. Sign in and open **External access**, then issue an MCP token.
2. Add the server to your client.
3. Ask: "Find me something sweet under ₹300."

Note under the card: state the real token lifetime, read from one setting. It is 24 hours today and the owner will increase it (section 14). Snippets are in section 7.

### 9. FAQ

| Question | Answer |
| --- | --- |
| Is the food delivered? | No. Ordering and delivery are simulated. No payment is taken. |
| Which cities? | Pune, Mumbai, Delhi, Bengaluru, Hyderabad, Chennai. |
| Can my AI order without asking me? | Twiggy requires a preview before placing. Your client is responsible for showing it and asking you. |
| Can my AI replace my cart? | It is told to ask first. A client with your token can do it, so connect only clients you trust. |
| Is my token safe? | It is shown once, lasts up to 24 hours, and you can revoke it at any time. |
| How are allergies handled? | Dishes are filtered on the allergens listed in the catalogue. This is a demo: do not rely on it for a real allergy. |

### 10. Final call

Chilli band, corner marks, Miso in `hungry` mood.
**Hungry yet?** `[ Start ordering ]` `[ Connect your AI ]`

### 11. Footer

Bowl mark, one-line description, Docs, API docs (`/api/docs`), GitHub (if the repository is public), "Simulated orders. No payment required."

## 7. Docs page (`/docs`)

One page, short, sticky contents list on the left, same theme, dark.

1. **Before you start:** account, saved profile.
2. **Get a token:** External access, Issue MCP token, copy once, 24 hours, revoke.
3. **Connect:** one tab for each client.
4. **Try it:** five example prompts.
5. **Tools:** table below.
6. **Ordering rules:** preview, approval, second approval above ₹2,000, one restaurant per cart.
7. **Errors:** table below.

Server URL: `https://twiggy-8ja9.onrender.com/mcp` (generate it from the site's own origin).

Keep the token in an environment variable, `TWIGGY_TOKEN`. Do not commit it or paste it into a chat.

**Claude Code** (`.mcp.json`)

```json
{
  "mcpServers": {
    "twiggy": {
      "type": "http",
      "url": "https://twiggy-8ja9.onrender.com/mcp",
      "headers": { "Authorization": "Bearer ${TWIGGY_TOKEN}" }
    }
  }
}
```

**Codex** (`~/.codex/config.toml`)

```toml
[mcp_servers.twiggy]
url = "https://twiggy-8ja9.onrender.com/mcp"
bearer_token_env_var = "TWIGGY_TOKEN"
```

**VS Code** uses the same `mcpServers` shape as Claude Code in `.mcp.json`.

**Gemini CLI** (`settings.json`; whether `headers` expands variables is not verified, so test it)

```json
{
  "mcpServers": {
    "twiggy": {
      "httpUrl": "https://twiggy-8ja9.onrender.com/mcp",
      "headers": { "Authorization": "Bearer <your token>" }
    }
  }
}
```

**Claude app:** add a custom connector with the server URL, choose "API key", send as "Authorization: Bearer", paste the token.

**Cursor:** write this only after testing it.

Sources: [Claude Code](https://code.claude.com/docs/en/mcp), [Codex](https://learn.chatgpt.com/docs/extend/mcp?surface=cli), [VS Code](https://code.visualstudio.com/docs/agents/reference/mcp-configuration), [Claude connectors](https://support.claude.com/en/articles/11175166-getting-started-with-custom-connectors-using-remote-mcp), [Gemini CLI](https://geminicli.com/docs/tools/mcp-server/).

| Tool | What it does |
| --- | --- |
| `get_profile` | City, diet, allergens, default budget |
| `search_restaurants` | Restaurants with matching dishes |
| `get_menu` | One restaurant's dishes |
| `add_to_cart` | Add a dish |
| `update_cart` | Change or remove items |
| `view_cart` | Cart, total, limits |
| `preview_order` | Price the order and get a confirmation |
| `place_order` | Place an approved order |
| `track_order` | Simulated status |
| `cancel_order` | Cancel if still allowed |
| `list_orders` | Past orders |

| Error | Meaning | Fix |
| --- | --- | --- |
| `UNAUTHENTICATED` (401) | Token missing, expired or revoked | Issue a new token |
| `CART_RESTAURANT_CONFLICT` | Cart holds another restaurant | Agree to replace it |
| `BUDGET_EXCEEDED` | Over the cap | Remove items, or approve a higher cap on the web |
| `ALLERGEN_BLOCKED`, `DIET_BLOCKED` | Breaks your limits | Choose another dish |
| `RESTAURANT_CLOSED` | Closed now | Choose another restaurant |
| `EXPIRED_CONFIRMATION`, `STALE_PREVIEW` | Preview is old | Preview again |

## 8. Motion and accessibility

- One orchestrated moment (the hero demo). Elsewhere, short fade-and-rise on scroll, 180 to 250 ms.
- Honour `prefers-reduced-motion`: no typing, ribbon or float.
- Content is readable without JavaScript.
- Keyboard reaches every tile, tab and accordion with a visible focus ring. Tap targets at least 44 px.
- Text contrast 4.5:1, large text 3:1. Never colour alone for diet or blocked state.
- Miso and decoration are hidden from screen readers. The demo panel has one text summary.

## 9. Build notes

**Routes (recommended):** `/` landing, `/app` the current application, `/docs` the MCP guide.

Things that break if `/` changes, to handle in the same change:

- The auth callback redirects to `/?auth=...` (`backend/app/api/auth.py`). Point it at `/app`.
- The web app is a static export. `WebApp` (`backend/app/api/web.py`) serves `index.html` in folders but does not map `/docs` to `docs.html`. Fix one side and test both routes in the built image.
- Existing end-to-end tests expect the app at `/`.

**Components:** `frontend/src/features/landing/` with `Nav`, `Hero`, `DemoPanel`, `Ribbon`, `Steps`, `Doors`, `Connectors`, `Trust`, `Features`, `QuickConnect`, `Faq`, `FinalCall`, `Footer`. Reuse `Brand`, `Button` and `lucide-react`.

**Miso:** only `features/mascot/index.ts` may be imported from outside its folder, and it returns nothing unless `NEXT_PUBLIC_FEATURE_MASCOT` is set. Add a small static export there for the landing page and load it lazily.

**Performance targets:** largest contentful paint under 2.5 s on mobile, layout shift under 0.1, no new dependency, no video, art in SVG and CSS. The landing page must not wait for `/api/session` before it renders.

**Sharing:** page title, description, favicon and a 1200×630 social image based on the MCP section.

## 10. Check before publishing

These decide whether clicks turn into orders.

- [ ] A stranger can sign up on the live site with a normal email address. `PROGRESS.md` records that the built-in mailer reaches only team members until custom SMTP is added.
- [ ] Each feature shown is switched on and works on the live site.
- [ ] Each client tile has passed a full test: connect, search, add, preview, place.
- [ ] Every ribbon phrase returns a good result.
- [ ] The first page load is fast. The app is on a free service that sleeps without traffic; confirm the keep-awake monitor runs.
- [ ] No invented ratings, user counts, testimonials or partner claims.

- [ ] The token lifetime is raised (section 14) and the page, FAQ and docs show the new value.

## 11. Measuring success

| Event | Question |
| --- | --- |
| `landing_view` | How many arrive? |
| `cta_start_click`, `cta_connect_click` (with section) | Which section persuades? |
| `ribbon_phrase_click` | Which craving pulls? |
| `snippet_copy` (with client) | Which clients matter? |
| `signup_complete` | Does the click become an account? |
| `first_order` | Does the account become an order? |
| `first_mcp_call` | Does the copy become a connection? |

Primary measure: visitors who reach `first_order` or `first_mcp_call`. Click-through alone can rise while orders do not. No analytics exists for this yet; adding it is a separate decision.

A/B test in this order: headline, primary button text, demo panel against static image.

## 12. Build order

1. Routes, navbar, hero with static demo, footer.
2. MCP section and docs page.
3. How it works, two doors, trust, features, FAQ, final call.
4. Ribbon pre-fill, demo animation, social image.
5. Test at 390, 768, 1366 and 1920 px, keyboard and reduced motion.

## 13. Decisions for the owner

1. Move the app to `/app`? (Recommended.)
2. Which hero headline?
3. Official client logos, or text tiles for launch? (Recommended: text tiles until brand rules are read.)
4. Which switched features are on in the live app?

## 14. What expires or does not last

Owner decision, 26 December 2026: 24 hours is too short for an MCP token and will be increased. The new value is 30 days (decided the same day).

### MCP token lifetime

| Item | Today | Where |
| --- | --- | --- |
| Token issued in the web app (external) | 24 hours, and the code refuses more | `mcp_external_token_ttl_seconds`, `le=86400`, `backend/app/core/settings.py:45` |
| Evaluator token | 24 hours, fixed by the assignment (`prd.md`). Keep it | `eval_token_ttl_seconds` |
| Genie's internal token | 10 minutes or less, by design. Keep it | `mcp_delegated_token_ttl_seconds` |

To increase the external lifetime:

- Raise both the default and the `le=86400` limit. An environment variable alone cannot go above 24 hours.
- Keep a finite lifetime (`DB_SCHEMA.md` requires it) and keep revocation.
- A longer token stays useful to a thief for longer. Anyone holding it can order within the budget cap.
- Existing tokens keep their old expiry. Users issue a new one.
- Update this file, the docs page and the FAQ.

Seen on 26 December: Claude Code's connection to Twiggy failed with 401 `UNAUTHENTICATED`. The likely cause is an expired token; not confirmed.

### Other things that end a connection or lose state

| Item | Effect | Source |
| --- | --- | --- |
| Password reset | Revokes every web session and MCP token | `backend/app/core/auth.py` |
| Order preview | Expires after 5 minutes | `checkout.py`, `CONFIRMATION_LIFETIME` |
| Web session | Lasts 7 days by default | `web_session_ttl_seconds` |
| Evaluator customer | Expires with its 24-hour token | `DB_SCHEMA.md` |
| Server restart: dish IDs seen in chat | Genie must search again | `PROGRESS.md` |
| Server restart: delivery time stated in chat | The person states it again | `PROGRESS.md` |
| Server restart: conversation language | The next button turn answers in English | `PROGRESS.md` |
| Free host sleeps | Kept awake only by an external monitor. A scheduled order missed by more than 30 minutes is not placed | `README.md`, `PROGRESS.md` |
| Sign-up email | Built-in mailer reaches team members only until custom SMTP is added | `PROGRESS.md` |
| Parallel token requests from one address | 503; accepted by the owner on 23 December, not rechecked | `PROGRESS.md` |

Rows that cite `PROGRESS.md` repeat what it records and were not rechecked today.
