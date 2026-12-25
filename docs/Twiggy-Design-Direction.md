# Twiggy Genie — UI/UX design direction

See the [compact comparison, mobile swap and checkout studies](Twiggy-Interaction-Studies.md) for the active ordering flow.

**Design decision · 23 December 2026**  
Use Brewly (#3) for the visual identity, FoodKo (#7) for food presentation, SwiftGo (#2) for structured tasks and Loop (#6) for a small touch of personality. Build the experience around a conversation and a live cart. The strongest visual moment should be the point where a customer’s sentence becomes a short, appetizing selection they can act on.

![Desktop concept showing Genie’s recommendations and a ₹240 cart for Pune](Twiggy-Desktop-Concept.png)

*Illustrative desktop concept. The restaurant, dishes, prices, timing and photography are examples. The application must use current commerce data. This document guides design and leaves the [PRD](../prd.md), [frontend plan](superpowers/plans/2026-12-22-twiggy-frontend.md) and implementation gates in force.*

## 1. Who we are designing for

A customer may know the dish, have only a craving, or need a meal that satisfies several constraints. The most useful screen answers three questions at once. What can I eat? What have I selected? What will happen if I confirm?

These are audience hypotheses inferred from the PRD, pending user research.

| Audience | Need | Design response |
| --- | --- | --- |
| Busy professionals | Order quickly with a delivery deadline | Lead with available choices and estimated minutes. Keep cart edits in context. |
| Students and price-conscious customers | Understand the cost of the entire meal | Show payable total and cap together. Distinguish per-item prices from the order budget. |
| Undecided customers | Choose without browsing hundreds of items | Offer a short comparison with one factual reason per suggestion. |
| Customers with dietary restrictions or allergies | Understand why an item qualifies or is blocked | Show active restrictions, unknown data and plain-language reasons, with eligible alternatives when available. |
| Repeat customers | Reuse preferences with minimal effort | Make saved settings visible. Revalidate prices, availability and eligibility on each new order. |
| English and Hinglish speakers | Describe meals naturally | Allow mixed-language content and long local names. Show only supported language capabilities. |

**Primary journey** — Express a preference → compare dishes → adjust quantities or swap → check cart and restrictions → review → explicitly confirm → track simulated delivery.

Design for the return journey too. A user reopening a tab needs the current cart, the status of a pending action and a clear next step.

## 2. Critical review of all eight references

Numbers follow upload order. The references are mobile concepts. None demonstrates the complete desktop conversation, transaction recovery or keyboard journey. The scores are visual heuristics, not user-study results. Accessibility observations flag risks that need measurement in a prototype.

### Scorecard

Weights are product fit 25%, usability 20%, visual appeal 15%, modern aesthetics 15%, distinctiveness 10%, accessibility 10% and scalability 5%. Scores are out of ten. Totals below use those weights and round once to one decimal.

| Reference | Fit | UX | Visual | Modern | Distinctive | Access | Scale | Weighted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| #3 Brewly | 9 | 8.5 | 9.5 | 9 | 8.5 | 8.5 | 8.5 | **8.9** |
| #7 FoodKo | 8.5 | 8.5 | 9 | 9 | 7 | 7.5 | 9 | **8.4** |
| #2 SwiftGo | 7.5 | 8.5 | 8.5 | 8.5 | 7 | 7.5 | 9 | **8.0** |
| #6 Loop | 6 | 7.5 | 8.5 | 8.5 | 9.5 | 7 | 6.5 | **7.5** |
| #8 Dark gourmet | 6.5 | 6.5 | 9.5 | 8.5 | 9 | 6.5 | 6.5 | **7.5** |
| #1 FoodieGo | 7.5 | 8 | 7 | 7 | 5 | 7 | 8 | **7.2** |
| #4 Red Order Flow | 6.5 | 7 | 7.5 | 7 | 8 | 6.5 | 6 | **7.0** |
| #5 Minimal coffee | 6 | 6 | 7.5 | 7 | 6.5 | 5.5 | 6 | **6.4** |

### #3 Brewly — primary visual direction

Forest green, a warm canvas and editorial type give the coffee photography a deliberate setting. The cart still feels like part of the same brand after the hero photograph disappears. This makes Brewly the strongest foundation for a product that moves from discovery to careful confirmation.

Borrow the type contrast, restrained primary actions and simple product rows. Expand the photography beyond a single café aesthetic. Avoid rewards panels, dark promotional headers and tiny add buttons. Keep green visually separate from vegetarian labels and safety status so the brand accommodates every diet.

### #7 FoodKo — best food components

The burger and pizza views make price, quantity and action easy to find. Compact dessert rows demonstrate how a long menu can coexist with richer featured dishes. Use those two densities for recommendations and browsing. Remove repetitive orange accents, floating shadows, loyalty tiles and discount carousels. The generic marketplace identity is its main weakness.

### #2 SwiftGo — best structure for practical tasks

The parcel timeline, delivery details and forms group complex information into readable sections. Borrow its spacing, field order, timeline and secondary actions for addresses, order review and history. Strengthen pale text and field boundaries. Avoid copying the service dashboard, redundant nested cards and map-heavy tracking.

### #6 Loop — strongest brand personality

A recognizable silhouette and expressive empty states make Loop memorable. Give Genie an original bowl-and-steam mark with one saffron spark. Use it in greetings, empty states and success moments. Limit animation and keep serious moments direct. The generous empty space, icon-only navigation and pastel contrast would struggle with a long cart or an allergy conflict.

### #8 Dark gourmet — photography reference

Dramatic light and careful plating make the dishes look premium. Use side lighting, tactile ceramics and rich colors in photographs. The faint labels and black surfaces demand consistently excellent assets and offer little guidance for long conversations. Reserve a full dark theme for separate exploration.

### #1 FoodieGo — familiar flow

The full sequence makes cart, checkout and tracking easy to recognize. Retain these familiar steps and obvious quantity changes. The promotional home, dense orange branding and introductory slides delay a customer who already knows what they want. Avoid importing payment and coupon controls into the simulated MVP.

### #4 Red Order Flow — useful mobile patterns

The order-summary sheet preserves context and groups the total with the next action. Adopt that pattern with generous controls, readable labels and a consistent price. The reference shows different totals in the summary and CTA. Twiggy must derive both from the same quote. Reserve red for errors and destructive decisions. Keep stylized capitals out of transactional text.

### #5 Minimal coffee — useful restraint, insufficient hierarchy

Sparse composition works for an empty state and single-product imagery. Small gray labels, decorative motifs and inconsistent spacing leave limited room for variants, allergens and changing totals. Use whitespace to group related content. Test every screen with real long names, multiple lines and missing images.

**Suggested influence** — 40% Brewly, 25% FoodKo, 15% SwiftGo, 10% Loop, 5% dark gourmet and 5% Red Order Flow. These describe creative emphasis. Avoid mixing six visual styles on one screen.

## 3. Visual system

### Palette

| Token | Hex | Role |
| --- | --- | --- |
| Deep forest | `#123D30` | Wordmark, primary actions and selected controls |
| Botanical green | `#1D5945` | Hover and secondary emphasis |
| Warm ivory | `#FAF8F3` | Conversation canvas |
| White | `#FFFFFF` | Cart, composer and product surfaces |
| Soft sage | `#E6EFE8` | User messages and selected preferences |
| Burnt saffron | `#B94B1F` | Small culinary accents |
| Charcoal | `#202621` | Main text |
| Muted olive gray | `#606A62` | Secondary text |
| Soft stone | `#E5E5DC` | Decorative separators only |
| Deep red | `#B42318` | Errors and hard restrictions |

Aim for roughly 65% warm neutrals, 20% white, 10% forest and 5% accents. Let food provide most of the color. Use stronger boundaries for controls that depend on an outline for recognition. Never encode safety by color alone.

### F1 requirement — one global color theme

Define the ten palette values above once as CSS custom properties in `frontend/src/app/globals.css`, loaded by the root layout. Map Tailwind and shadcn/ui to those same variables. Use semantic names in components so changing a theme value updates the whole application.

| Semantic variables | Palette source |
| --- | --- |
| `--background`, `--foreground` | Warm ivory, charcoal |
| `--card`, `--popover`, `--primary-foreground` | White |
| `--card-foreground`, `--popover-foreground`, `--destructive-foreground` | Charcoal for cards and popovers, white on deep red |
| `--primary`, `--accent-foreground` | Deep forest |
| `--primary-hover`, `--ring` | Botanical green |
| `--accent`, `--message-user` | Soft sage |
| `--brand-accent` | Burnt saffron |
| `--muted-foreground`, `--input` | Muted olive gray |
| `--divider` | Soft stone, decorative only |
| `--destructive` | Deep red |

Use semantic utilities such as `bg-primary`, `text-foreground` and `hover:bg-primary-hover`. Use `currentColor` for interface icons. Define additional states, overlays and shadow colors centrally. Avoid raw color literals, fixed Tailwind palette classes, arbitrary color values and component-local palette copies, including in generated UI components. Food photos are outside this rule.

**Before closing F1 and at each UI milestone**, check frontend styles, components and interface SVGs for hardcoded colors. Temporarily change the global primary token in browser developer tools and verify that primary actions and selected controls update together on desktop and mobile. Check hover, focus, disabled and error states, then record the result with the milestone evidence.

### Typography and spacing

Pair **Fraunces** for the wordmark and a few expressive headings with **DM Sans** for messages, controls, prices and warnings. Use tabular figures for prices. Check ₹, long Indian dish names and mixed-script content. Consider Noto Sans Devanagari for relevant script coverage. Alternatives include Newsreader with Manrope, Instrument Serif with Geist, or Lora with Inter. Use one pair consistently.

| Element | Desktop | Mobile |
| --- | ---: | ---: |
| Welcome | 44–48 px | 32–36 px |
| Page heading | 32 px | 26 px |
| Section heading | 22–24 px | 20 px |
| Dish name | 17–18 px | 16–17 px |
| Conversation | 16–17 px | 16 px |
| Buttons | 15–16 px | 16 px |
| Metadata | 14 px | 14 px |
| Nonessential supporting labels | 13 px | 13 px |

Use a 4 px base and 8 px spacing rhythm. Allow 16–20 px inside cards and at mobile page edges, 24–32 px between desktop sections. Use 14–16 px card corners, 8–10 px for small controls, 12–14 px buttons and 14–18 px inputs. Keep shadows for elevated content. Use rounded-stroke icons, visible focus and 150–250 ms transitions with reduced-motion alternatives.

## 4. Responsive experience

### Desktop

Use a slim header with the Twiggy Genie mark, current city, Orders and Profile. Center the application within roughly 1,440 px. Give conversation about two thirds of the width and keep the cart around 340–400 px where space allows. Constrain text lines independently of the recommendation grid. Collapse to a cart sheet when two panels squeeze essential controls.

The user speaks in a sage bubble. Genie answers directly on ivory. A short factual reply introduces two or three comparable choices. Keep the composer reachable at the bottom and preserve scroll position while reading earlier messages. The live cart shows restaurant, quantities, price, restrictions, total and a review action. Do not add a permanent navigation sidebar.

### Mobile

Lead with the conversation. Stack recommendations at narrow widths. Keep a persistent cart summary above the composer once the cart has items, for example **2 items · ₹240 — View cart**. Opening it reveals an expandable sheet. Preserve the conversation, restore focus on close and ensure the soft keyboard never covers the input or primary action. Avoid stacking a second fixed navigation bar beside these controls.

Use a dedicated, scrollable review surface for final consent. Keep fees, address, restrictions and total readable at large text sizes. When a modal sheet is open, contain keyboard focus and return it to its trigger after dismissal.

## 5. Interaction details

### Start with a useful question

After required sign-in, greet the customer with “What are you craving today?” Offer a few editable starters such as “Something spicy under ₹300”, “Lunch within 30 minutes” and “Help me choose dinner”. Let users type immediately. City-only exploration should work before saving a delivery address. Request that address when the user needs it.

### Recommendations and dish details

Show the dish, restaurant, price, estimated time, relevant diet and spice, one verified reason and a clear action. Use richer photos for shortlisted options and compact rows for long menus. Show restaurant rating as a restaurant fact. If a requested dish has multiple prices or spice levels, surface the actual difference and ask one focused question when needed.

Design an equally usable photo-free variant. Lead with a strong dish name, price and comparison facts. Collapse unused image space or use a restrained category illustration. Never imply a generic photo shows the precise dish, or infer ingredients from a picture. Do not assume photography exists for all 3,000 dishes.

### Example interaction

> **Customer** — Something spicy and veg under ₹300, within 30 minutes.  
> **Genie** — Two picks from Spice Kitchen.

Paneer Tikka costs ₹180 and Butter Naan costs ₹60. The current total is ₹240. Replacing the paneer with ₹220 Veg Biryani would make the total **₹280**. Adding it would cost **₹460**, so offer a swap with an explicit target and updated total. Keep the cart unchanged until the customer chooses. If eligibility changes, refresh the offer before accepting it.

The example assumes the remaining items meet the same constraints. “Under ₹300” means strictly below ₹300 for the complete payable order. Show “Up to ₹300” only when equality is permitted.

### Conversation and activity

Use plain language for actual tool activity. “Finding nearby restaurants…”, “Checking the menu…”, “Updating your cart…” and “Preparing your order summary…” are appropriate only while those operations run. Announce completed changes and errors once. Keep raw tool payloads and internal reasoning out of the transcript.

A recommendation leaves the cart unchanged. After an edit, show the server-confirmed quantity and total. When an edit is ambiguous, ask one question. Before switching restaurants, identify what would be removed. Keep replacement consent, a budget increase and order confirmation as separate actions.

### Preferences, blockers and recovery

Distinguish saved profile requirements, current-order restrictions and temporary search preferences. Label exclusions in words. Never imply guaranteed allergen safety. If an item contains peanuts, say “This dish contains peanuts and conflicts with your saved allergy preferences.” If coverage is missing, say “We couldn’t verify the allergen information for this dish.” Block the affected action and offer a verified alternative where possible.

Allow removal or reduction to repair a blocked cart. Explain the difference between emptying items and discarding a draft. During a cart write, disable conflicting actions and add no waiting line. A change to dishes already in the cart shows at once, priced from the cart's own unit prices, and anything else waits for the server. The cart the server returned then replaces it and brings the controls back; a refused or failed write puts the previous cart back with the reason. Recover the existing turn and authoritative cart or receipt. Never repeat an order because the connection dropped.

### Review and approval

Present the restaurant, quantities, line amounts, charges, payable total, exact delivery address, ETA, constraints, expiry and simulation label in a single review. Provide **Edit**, **Decline** and **Confirm order · ₹240**. The cart’s **Review order** action opens this step without placing an order.

Above ₹2,000, show the exact total again and wait for a separate affirmative action. A mixed response such as “Yes, but make it two” is an edit. Replace stale reviews after any material change. Display success only after receiving the confirmed order. For an uncertain outcome, show “Checking order status…” and recover the original receipt.

### Tracking and history

Use the persisted timeline from Placed through Accepted, Preparing, Out for delivery and Delivered. Include the verified timestamp, simulation label and eligible cancellation action. Display cancellation as terminal. Retain manual refresh when streaming is unavailable. Avoid invented driver identities, GPS routes and unsupported arrival precision.

## 6. Accessibility and validation

- [ ] Check normal text at 4.5:1 or better, large text at 3:1 and essential graphical control boundaries at 3:1. Test actual rendered combinations, including focus and errors.
- [ ] Aim for 44–48 px touch targets. Give quantity controls accessible names that include the dish.
- [ ] Complete the journey using only a keyboard. Test focus order, sheets, dismissal, focus restoration and sticky controls.
- [ ] Verify 360 px and narrower layouts, 200% zoom, long names, mixed-language content and an open soft keyboard.
- [ ] Test screen-reader announcements for committed cart changes, blocked items, total changes, approval and recovery. Avoid announcing individual streamed tokens.
- [ ] Verify that color, icons and motion always have text equivalents. Respect reduced motion.
- [ ] Compare loading, empty, incomplete search, genuine no-match, failed search, missing photo, unavailable ETA and stale-review states.
- [ ] Test an allergy conflict, a restaurant change, a budget increase, high-value second approval and disconnect immediately after confirmation. Confirm the user can always tell whether an order exists.

## 7. Design priorities and exclusions

| Priority | Screens and states |
| --- | --- |
| P0 | Conversation, recommendations, live cart, constraints, mobile ordering, review and approval, authentication, blocked actions |
| P1 | Dish detail, restaurant menu, tracking, history, account and credential controls, connection recovery |
| P2 | Optional features only when their dependencies are ready |

Priority describes design exploration. Every mandatory PRD flow remains required. Avoid purple AI gradients, glass panels, decorative dashboards, oversized pills, deep shadows, emoji-heavy controls, animated AI orbs, promotional carousels and unnecessary onboarding. Let the distinctive elements be the typography, original Genie mark and the way a spoken request turns into a clear, editable meal.

## Appendix — sample image brief

The desktop concept uses the built-in image generator. This is the generation prompt for the design team.

> Create one original, high-fidelity desktop web app screenshot for “Twiggy Genie”, a conversational Indian food ordering assistant. Landscape 3:2, flat and front-facing, edge-to-edge finished application with no browser chrome, device frame, artboard, watermark or presentation annotations. A beautifully typeset culinary magazine meets a practical ordering interface. Warm ivory #FAF8F3, white cart, deep forest green #123D30, soft sage user bubble, restrained burnt saffron. Fraunces-like expressive serif for headline and wordmark, DM Sans-like practical sans serif for UI. Strong hierarchy, high contrast, spacious grid, 14px corners, delicate dividers, minimal shadows. No gradients, dashboard sidebar, promotions or extra sections.
> Slim horizontal header: custom small line-art bowl with curling steam and a saffron spark beside the forest-green wordmark “Twiggy Genie” at left. Pin icon and “Pune” dropdown nearby. Right aligned “Orders” with a receipt icon and small sage circular “S” avatar.
> Beneath header: left two-thirds conversation on ivory, right third white full-height cart with subtle vertical dividing rule. In the left column, large elegant deep green serif greeting “Good evening, Suraj.” End with a fine botanical-style hand-drawn saffron sprig accent. Under it a right-aligned sage message “Something spicy and veg under ₹300, within 30 minutes.” Then on the left a small bowl mark and concise Genie reply “Two picks from Spice Kitchen.” Under that, two beautifully aligned white dish cards side by side with richly textured edge-to-edge landscape photographs in warm natural daylight. First photo: charred orange paneer tikka cubes with peppers, onion and mint chutney on a handmade ceramic plate. Second: aromatic vegetable biryani with saffron rice, mint, vegetables and fried onions in a rustic bowl. Clear names “Paneer Tikka” and “Veg Biryani”, respective prices “₹180” and “₹220”, respective metadata “Veg · Spicy · 24 min” and “Veg · Spicy · 28 min”. First card action “In cart” with checkmark. Second card action “Swap” in a forest outline button. Below, generous bottom composer with placeholder “Ask Genie about your meal…” and circular forest green up-arrow send button on right.
> Right panel: “Your cart” in serif, then “Spice Kitchen”. Two compact rows each with small square food thumbnail, name, quantity control “−  1  +” and right aligned price. “Paneer Tikka” ₹180 and “Butter Naan” ₹60. Thin rule. “Order preferences” followed by three tidy icon and text rows “Vegetarian”, “Under ₹300”, “Within 30 min”. Near bottom “Total” and bold “₹240” aligned right. One wide deep-green “Review order” button with white arrow. All labels spelled exactly, legible Indian rupee amounts. Keep every area aligned and all controls visible.
