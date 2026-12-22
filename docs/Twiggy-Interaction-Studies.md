# Twiggy Genie · Making a better choice in less space

[Design direction](Twiggy-Design-Direction.md) · [Product requirements](../prd.md)

**Show the consequence beside the choice.** In the original concept, a customer comparing two big photos has to identify what “Swap” replaces, add the naan price mentally and work out whether the meal still fits the deadline. Keep the photography for open-ended discovery. Once the customer starts editing, give that space to comparable choices.

These three concept screens use fictional catalogue data and a simulated checkout. They illustrate the same meal in different layouts. A customer should be able to finish on either device.

## 1. Compare the whole meal

![Desktop showing three replacements alongside the unchanged ₹240 cart](Twiggy-Compare.png)

Replace the returning greeting with the current task. Name the outgoing dish and what stays once above the list. Keep the cart visible as a stable baseline. Use a single restaurant heading and show shared constraints once.

| Replacement | Dish price | With ₹60 naan | Change from ₹240 | Estimated arrival |
| --- | ---: | ---: | ---: | ---: |
| Palak Paneer | ₹170 | ₹230 | −₹10 | 25 min |
| Dal Makhani | ₹150 | ₹210 | −₹30 | 22 min |
| Paneer Butter Masala | ₹210 | ₹270 | +₹30 | 28 min |

**Refinement for the build** — Lead with Dal Makhani here. It ties for mildest, costs least and has the shortest estimate. Put “Save ₹30 · 2 min faster” directly below its total and drop the separate green sentence. If cheapest and quickest differ, state the trade-off. Compare estimated meal times, never promise an arrival.

On desktop, start with a 340–400 px cart, 96–112 px rows and 72–84 px thumbnails. Align totals with tabular numerals. Let long names wrap. On a phone, collapse the cart to a persistent “2 items · ₹240 · View cart” control and stack the same rows above the composer. Hide the control while the keyboard or a sheet needs that space. Keep the active request visible when scrolling back to older suggestions.

## 2. Show exactly what changes

<img src="Twiggy-Swap.png" width="360" alt="Mobile change sheet replacing Paneer Tikka with Dal Makhani, keeping Butter Naan and saving ₹30">

Use the sheet when proposing a change that needs a decision. Prefer **Preview swap** on rows that open it. For a direct, unambiguous edit, follow the existing cart flow and show the result inline. Avoid an extra confirmation for every edit. If two paneer lines match, ask which one first.

- **Make the change easy to scan.** Keep Remove and Add labels, shrink the photos to 64 px on small phones, and keep the unchanged side on one line. Retain the current quantity unless the customer specifies another. Apply the replacement in one validated edit. Closing a proposal leaves the cart untouched.
- **Offer a useful next action.** After success, show “Swapped to Dal Makhani · ₹210” with **Undo** if supported. Undo is a fresh validated edit against the resulting cart version. Remove it after intervening changes. If the original dish is unavailable, explain why and keep the current cart.
- **Recover in place.** If another tab or assistant changes the cart, refresh and label the revised total before another action. If a write times out, check the actual cart before inviting a retry. For a rejected swap, retain the original items and show the specific blocker.

## 3. Keep approval separate

<img src="Twiggy-Review.png" width="360" alt="Mobile simulated checkout with two dishes, ₹210 total, delivery details, constraints and expiring approval">

Use the server preview for every value. Keep the simulation notice, fees, full address, ETA, preferences, expiry and total visible or reachable above the action. Repeat the total on **Confirm order · ₹210**. Reserve saffron for time-sensitive information and use one consistent bowl mark on the left of the wordmark across all three screens.

On edit or expiry, replace Confirm with **Refresh review** and require fresh approval. Above ₹2,000, show the exact total again and wait for the required separate confirmation. During submission, prevent repeated taps. Reconcile an uncertain result before offering another order. Only the host can approve a group order. Keep private details out of guest views.

## What to prioritize

| Priority | Improvement | Product rule |
| --- | --- | --- |
| First | Compact comparison and a clear swap target | Use available structured data. A milder dish must have a known lower spice level. Never relax hard filters to fill three slots. |
| First | Explain an empty shortlist | “No milder options meet 30 min.” Offer **Show other restaurants** if supported. Preserve the cart until the customer agrees to a restaurant change. |
| First | Label preferences accurately | Use “Avoid peanuts” under **Your requirements** in place of the shield. Unknown allergen coverage blocks the dish. A preference label cannot certify safety. |
| Next | Show whole-cart outcomes before an edit | Requires verified, read-only pricing and ETA for the proposed cart, bound to the current draft. Until available, show verified dish facts and omit predicted totals, rankings based on them and savings. Never mutate a cart to obtain a quote. |
| Later | Contextual shortcuts and Undo | Offer one relevant action such as **Cheaper options** when feasible. Preserve hard constraints. Hide actions that cannot be safely completed. |

**Budget detail** — ₹240 uses 80% of ₹300. “Under ₹300” excludes ₹300 exactly. Avoid “₹60 available” here. Drop the meter on narrow screens before removing the written limit.

## Prototype checks

- At 360 px wide and at 200% text size, allow vertical scrolling without clipped prices or covered actions. Aim for 44 × 44 px touch targets. Give each repeated button a distinct accessible name such as “Preview replacing Paneer Tikka with Dal Makhani”.
- Test keyboard navigation, focus return when the sheet closes and a single spoken update on cart change. Announce expiry once. Keep the countdown silent between meaningful changes.
- Ask five first-time testers which item stays, what they will pay and whether selecting a swap places an order. Target four correct answers out of five for each question and zero accidental confirmations. These are proposed test targets.
- Exercise missing photos, a long Hinglish dish name, zero eligible results, a changed price, stale cart, expired review and a second approval above ₹2,000. Verify that an earlier approval cannot place a changed order.

## Appendix — image briefs

Mode · New image generation, one screen per prompt. The refinements above take precedence over illustrative details in the images.

### Compare

> High fidelity production UI screenshot for Twiggy Genie, premium Indian conversational food ordering. One finished screen only. Flat, straight-on, edge to edge, no device frame, no desktop wallpaper, no annotations, no presentation layout. A precise grid, quiet warm ivory #FAF8F3, ink forest green #123D30, charcoal, crisp white surfaces, hairline light warm grey dividers, restrained burnt orange highlights, sage. Editorial serif wordmark with a tiny original forest-green line drawing of a bowl of steaming food with an orange star. DM Sans-like contemporary clean humanist sans for interface and prices. Beautiful realistic Indian food photography shot with natural soft light on handmade plates. Practical readable text, exact rupee figures. No decorative flowers, giant greeting, gradients, gratuitous badges or excessive rounded cards. Landscape desktop 3:2. A dense, highly polished comparison screen, balanced spacing, left 68% and white right 32% cart separated by a fine vertical line. Slim header Twiggy Genie left, location pin “Pune” with chevron, right “Orders” and small circular S avatar. Left pane: short right aligned sage chat bubble “Can I swap the paneer for something milder?” Below, small green steam icon next to beautiful medium serif headline “Three milder options”. Subline “Replacing Paneer Tikka · Butter Naan stays”. Below, one neatly aligned comparison list with three spacious horizontal rows separated by lines. Each row has a sumptuous square cropped food photo at left about 100px, bold dish name and price, spice level and time below, and right aligned proposed whole meal total with a compact outlined action beneath. Column headings “Dish” and “New total”. Row 1 “Palak Paneer” “₹170 · Mild · 25 min” green creamy spinach paneer, “₹230” and “Swap”. Row 2 “Dal Makhani” “₹150 · Mild · 22 min” black lentils with cream swirl, “₹210” and “Swap”. Row 3 “Paneer Butter Masala” “₹210 · Medium · 28 min” orange curry, “₹270” and “Swap”. Below list a single soft sage line “Dal Makhani saves ₹30 and arrives soonest.” Bottom sticky white composer “Ask about your meal…” with forest green circular send button. Right cart panel: serif “Your cart” then “Spice Kitchen · 24 min”. Two compact rows each with unique small food thumbnail, minus 1 plus stepper, amounts “Paneer Tikka” ₹180 and “Butter Naan” ₹60. Under rows a fine forest green horizontal budget progress meter exactly 80 percent filled with text “₹240 of ₹300” and caption “Under ₹300 · Within 30 min”. One tidy line with leaf icon “Vegetarian” and shield icon “No peanuts”. Large whitespace then footer “Total” “₹240” and one forest green wide “Review order →” button. Keep all three suggested meals in left pane and only original two items in cart.

### Swap

> High fidelity production UI screenshot for Twiggy Genie, premium Indian conversational food ordering. One finished screen only. Flat, straight-on, edge to edge, no device frame, no desktop wallpaper, no annotations, no presentation layout. A precise grid, quiet warm ivory #FAF8F3, ink forest green #123D30, charcoal, crisp white surfaces, hairline light warm grey dividers, restrained burnt orange highlights, sage. Editorial serif wordmark with a tiny original forest-green line drawing of a bowl of steaming food with an orange star. DM Sans-like contemporary clean humanist sans for interface and prices. Beautiful realistic Indian food photography shot with natural soft light on handmade plates. Practical readable text, exact rupee figures. No decorative flowers, giant greeting, gradients, gratuitous badges or excessive rounded cards. Portrait mobile app screenshot, 9:16, no device frame. This is the MOBILE SWAP DECISION. Top status bar 9:41. Compact header brand Twiggy Genie and Pune with pin. Upper 35 percent shows original chat on ivory, a right-aligned sage bubble “Something milder than paneer tikka?” and response “Dal Makhani is milder and saves ₹30.” Below, a full-width white native bottom sheet occupying lower 65% with subtle top shadow, rounded top corners, grey drag handle, close X, editorial serif heading “Swap your main?” and small restaurant “Spice Kitchen”. Show two stacked full-width rows with matching size gorgeous food thumbnails. First row “Remove” small muted overline then “Paneer Tikka” with ₹180 at right and spicy grilled paneer cubes. Second row subtle sage tint “Add” overline then “Dal Makhani” with ₹150 and black lentils cream swirl. A small separate line “Butter Naan stays · ₹60”. Divider. Align “New total” bold left with ₹240 struck through, then bold ₹210 at right. Under that a compact forest line “Save ₹30 · 22 min estimate”. Small icon line “Vegetarian · No peanuts”. Wide dark forest button “Swap to Dal Makhani” and centered quiet secondary text “Keep my cart”. Show all text once, large legible controls, subtle home indicator. No composer over sheet, no checkout or place-order controls.

### Review

> High fidelity production UI screenshot for Twiggy Genie, premium Indian conversational food ordering. One finished screen only. Flat, straight-on, edge to edge, no device frame, no desktop wallpaper, no annotations, no presentation layout. A precise grid, quiet warm ivory #FAF8F3, ink forest green #123D30, charcoal, crisp white surfaces, hairline light warm grey dividers, restrained burnt orange highlights, sage. Editorial serif wordmark with a tiny original forest-green line drawing of a bowl of steaming food with an orange star. DM Sans-like contemporary clean humanist sans for interface and prices. Beautiful realistic Indian food photography shot with natural soft light on handmade plates. Practical readable text, exact rupee figures. No decorative flowers, giant greeting, gradients, gratuitous badges or excessive rounded cards. Portrait 9:16 MOBILE ORDER REVIEW screenshot full bleed with 9:41 phone status bar, no device. Header back chevron, centered Twiggy Genie wordmark and tiny illustrated bowl logo. Elegant checkout style with airy but compact receipt typesetting, no floating panels. Serif title “Review order” left. Burnt orange small clock icon beside “Review expires in 4:32”. Soft sage strip “Simulated order · No payment required”. Restaurant “Spice Kitchen” and right aligned subtle “Edit cart”. Two lines with attractive square small thumbnail, exact dish name and quantity and price aligned: “1 × Dal Makhani” ₹150 with dark creamy black lentils and “1 × Butter Naan” ₹60 with tandoori flatbread. Hairline rule. “Fees” ₹0. “Total” bold ₹210. Section with location pin and “Deliver to Home” then “12 Gulmohar Lane, Baner, Pune”. Clock icon and “Estimated arrival” with “22 min”. Thin rule. “Order preferences” with two clean rows with small outlined icons and full exact text “Vegetarian · No peanuts” and “Under ₹300 · Within 30 min”. Bottom pinned footer rich deep green button “Confirm order · ₹210” then centered “Decline” text. Strong readable contrast. No map or credit card or payment. Calm final consent surface, everything visible.
