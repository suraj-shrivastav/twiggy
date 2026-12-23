# Twiggy Genie — Tangerine Club & Miso

**Document status:** Design and implementation planning only · 23 December 2026  
**Owner decisions:** Tangerine Club palette, Miso the chef mascot, futuristic minimal premium agentic UI. The mascot must have a chef hat.  
**Implementation:** Await separate owner authorization. This document changes no application behavior, dependencies, contracts, routes, assets, or existing feature flags.

## 1. Executive design direction

Twiggy should feel like a personal food concierge with a small, lovable chef companion. A customer arrives with a craving, describes what they want, watches meaningful progress, compares a few eligible dishes, adjusts their meal and explicitly confirms a simulated order. Every step takes place within the same coherent experience. The UI follows the user's intent by displaying appropriate structured components when the backend supplies the information needed to support them.

The product's strongest moment is the transition from a sentence such as “Find me something spicy and vegetarian for under ₹300” into a useful shortlist with photographs where available, clear prices, verified constraints and immediate actions. Miso gives the experience warmth during that transition. The live cart, explicit approval and order timeline provide practical control throughout.

### 1.1 Desired character of the product

| Quality | How it appears |
| --- | --- |
| Futuristic | Contextual surfaces, live tool progress, clean geometry, responsive state transitions and a compact contextual composer |
| Premium | Elegant hierarchy, tactile warm neutrals, restrained accent use, excellent food imagery, exact alignment and considered typography |
| Minimal | One dominant next action in each state, progressive disclosure, simple navigation and no promotional clutter |
| Agentic | Typed recommendations, comparisons, replacement proposals, review cards and order updates appear in response to supported user intent |
| Cute and human | Miso reacts to confirmed application events with small, charming gestures and occasional wit |
| Trustworthy | Clear eligibility, current prices, explicit confirmation, account isolation, honest failure and recoverable state |

Use the name **Twiggy Genie** throughout the product. Miso is the mascot and visible personality of Genie. The character does not imply a separate agent, separate model, authority or additional service. Preserve the existing app name and brand mark until a new logo is independently approved.

### 1.2 Scope and relationship to existing documents

This is a proposed visual and interaction revision of [Twiggy-Design-Direction.md](Twiggy-Design-Direction.md) and [Twiggy-Interaction-Studies.md](Twiggy-Interaction-Studies.md). Their existing transactional and accessibility guidance remains valuable. When approved for implementation, this plan supersedes their forest-green visual palette, visual styling and mascot direction only. It does not replace the [PRD](../prd.md), [DevSTD](../DevSTD.md), [master plan](superpowers/plans/2026-12-22-twiggy-master.md) or [frontend plan](superpowers/plans/2026-12-22-twiggy-frontend.md).

At the time of inspection, the workspace is on the backend's `feat/b7-turns` branch at `a57bf15`. The existing frontend has accounts, preferences, external MCP token controls, direct discovery, cart, order history and cancellation. Static Next.js export is served by the API image. Chat and checkout components exist but the generated `chatAvailable` flag is false. Agent 2 is adding backend turn support. Do not force-enable the unfinished routes for a design demonstration. Re-read the latest main branch and shared contracts before implementation, since other work is ongoing.

The redesign is primarily presentational. Preserve working feature components and their typed data flow, session and CSRF handling, idempotency, cart reconciliation, access controls, error and loading behavior. Previous verification of a functional slice is not evidence that the redesigned slice passes.

## 2. Creative references and visual translation

| Reference from owner | Useful qualities | Twiggy interpretation |
| --- | --- | --- |
| Futuristic cardiology dashboard | Integrated surfaces, soft geometric cutouts, clear chronological events | Compact shell with an intentional header, one conversation area and persistent cart. Use a chronological activity timeline for verified actions and orders. |
| Crypko character-generation screen | Distinctive wordmark, confident display type, asymmetric corners and memorable accent | Strong but compact branding, occasional shaped surface in the empty state and a focused tangerine action. Reserve oversized display type for the greeting. |
| Talk Flow mobile concept | Rounded panels, obvious action clusters, visual hierarchy within limited space | Card-based results, context-sensitive composer and cart drawer. Retain comfortable spacing and visible navigation labels. |
| Expressive robot reference | Consistent silhouette and recognizable poses across emotional states | Event-triggered expressions from Miso, with a small, carefully controlled visual vocabulary. |
| Plush companion reference (image(20261223-092429).webp) | Soft cream plush texture, tiny black eyes, rosy cheeks, tiny smile, oversized head, short limbs, seated posture and rounded silhouette | Original dumpling-shaped plush chef with an oversized toque, peach cheeks, little scarf and seated paws. Preserve the soft material and proportions as inspiration, not the precise headwear, pose or face design. |

The images are mood references. Do not trace, reproduce or ship the reference character or screenshot. All production assets should be original or appropriately licensed. This document describes the character precisely enough for an artist to develop an original model without requiring the reference image.

Keep the default theme warm and light. Use small charcoal surfaces for tool activity, selected navigation or key controls only where legibility supports them. Avoid a fully dark dashboard, excessive glassmorphism, heavy black device-like borders, permanently glowing gradients, novelty navigation and dense technical diagrams. Those treatments would compete with food and make practical tasks harder to scan.

## 3. Tangerine Club visual system

### 3.1 Locked brand palette

The five chosen colors are the source of the visual system.

| Raw token | Hex | Role |
| --- | --- | --- |
| Ink | `#22201F` | Wordmark, primary content, dark surfaces and text on bright accents |
| Cream | `#FAF4E8` | Main canvas, page backgrounds and quiet empty states |
| Tangerine | `#FF7849` | Primary branded actions, active accent, send button and small expressive details |
| Peach | `#FFC9A5` | User messages, selected contextual suggestions and soft branded surfaces |
| Sand | `#F0DDB5` | Secondary warm surfaces, decorative dividers and quiet highlights |

Aim for approximately 65% cream/white, 15% warm supporting neutrals, 12% ink and 8% tangerine in the interface, excluding photography. This is a composition guideline. Large orange areas become visually tiring, so keep vivid tangerine concentrated around meaningful actions.

### 3.2 Supporting tokens and semantic mapping

The additional colors below are proposed engineering values, subject to prototype verification. They preserve the chosen five-color identity while giving accessible feedback, borders and typography.

| Semantic token | Value | Purpose |
| --- | --- | --- |
| `background` | Cream | Root canvas |
| `foreground` | Ink | Body text |
| `card`, `popover` | `#FFFFFF` | Cards, cart, dialog surfaces |
| `card-foreground`, `popover-foreground` | Ink | Text on those surfaces |
| `primary` | Tangerine | Main action background |
| `primary-foreground` | Ink | Main button text and icon |
| `primary-hover` | `#EC6538` | Hover and active accent |
| `accent`, `message-user` | Peach | Selected context and user messages |
| `accent-foreground` | Ink | Text on peach |
| `secondary`, `muted` | Sand / Cream respectively | Secondary surfaces |
| `secondary-foreground` | Ink | Secondary action text |
| `brand-accent` | Tangerine | Decorative brand details |
| `action-text` | `#A53B1B` | Underlined links and text actions on light surfaces |
| `muted-foreground` | `#665A53` | Metadata and secondary text |
| `divider`, `border` | Sand | Decorative separation |
| `input` | `#8F786B` | Visible form and outlined-control boundary |
| `ring` | Ink or dark action-text | Visible focus with light offset. Use cream on charcoal surfaces. |
| `success` / `success-surface` | `#1F684D` / `#E7F3EA` | Confirmed outcomes, vegetarian badge when semantically appropriate |
| `warning` / `warning-surface` | `#834700` / `#FFF1D5` | Recoverable warning, expiry, stale data |
| `destructive` / `destructive-surface` | `#B42318` / `#FFF0ED` | Rejected operations and dangerous actions |
| `destructive-foreground` | White | Text on solid destructive button |
| `info` / `info-surface` | `#2E5C85` / `#EAF2FA` | Neutral informational status |
| `dark-surface`, `dark-foreground` | Ink / Cream | Optional compact activity panel |

Define all raw UI values once in `frontend/src/app/globals.css` and derive the semantic variables from them. Keep the existing Tailwind `@theme inline` integration and semantic component classes. Update all UI and icon references to use the semantic layer, including hover, disabled and focus, dialogs, overlays and status states. Use `currentColor` for interface icons. Generate shadow and overlay colors centrally. Never hardcode a hex value or utility palette color in another interface component. The color-theme test currently expects a ten-color palette. Update it deliberately for the new raw palette and semantic mapping, preserving the raw-color scan and runtime token substitution test.

Photographs and pre-rendered original mascot assets contain intrinsic image colors. Keep them separate from interface controls and exclude only the explicitly scoped asset files from the UI token check.

### 3.3 Contrast and color semantics

Calculated contrast ratios from the proposed solid hex values:

| Pair | Approximate contrast | Decision |
| --- | ---: | --- |
| Ink on cream | 14.81:1 | Main text |
| Ink on tangerine | 6.21:1 | Primary CTA |
| Ink on peach | 10.93:1 | User message |
| White on tangerine | 2.61:1 | Avoid for button text |
| Ink on hover tangerine | 5.01:1 | Hover remains readable |
| Muted foreground on cream | 6.08:1 | Metadata |
| Action text on cream | 5.91:1 | Links |
| Input boundary on cream | 3.78:1 | Visible control outline |
| Success text on success surface | 5.85:1 | Confirmed state |
| Warning text on warning surface | 6.56:1 | Expiry and recovery |
| Destructive text on destructive surface | 5.93:1 | Errors and blocked lines |

These are calculated design-time values, not browser audit results. Measure the rendered combinations, including opacity, focus, contrast on photography, dark surfaces and zoom. Target at least 4.5:1 for ordinary text, 3:1 for large text and meaningful control boundaries. Use icon plus label for status, diet, allergens and eligibility. Orange communicates brand and action, green success, red rejection, brown warning. Never use a color alone to imply safety.

Orange buttons need a discernible boundary or high-contrast ink outline on cream where the background edge itself is necessary to identify the control. Focus gets a visible 2–3 px ring and offset. Use consistent hover/pressed states without shifting geometry.

### 3.4 Typography

Retain the existing locally bundled DM Sans and Fraunces to keep the redesign coherent, economical and lightweight. DM Sans is the primary UI font and should dominate the application. Fraunces is restricted to the Twiggy wordmark, one welcome title and rare editorial moments. The effect should feel contemporary rather than ornate. Consider a subset of a Devanagari font only when script coverage is proven insufficient. No runtime remote font service.

| Role | Desktop | 360 px mobile | Weight / behavior |
| --- | --- | --- | --- |
| Welcome headline | 36–44 px | 28–32 px | 600; short, max two or three lines |
| Section heading | 22–24 px | 20 px | 600 |
| Card / dish name | 17–18 px | 16–17 px | 600–700, wrap long names |
| Body, chat, forms | 16 px | 16 px | 400–500, line height 1.5 |
| Button | 15–16 px | 16 px | 600, visible labels |
| Metadata | 14 px | 14 px | 400–500, wrap |
| Price | 16–18 px | 16–18 px | 600–700, tabular numerals |
| Cart total | 24–28 px | 22–24 px | 700, tabular numerals |

Use actual currency and exact server amounts. Preserve INR formatting, Unicode rupee glyph and local names. Avoid text transformations on dish names, warnings, addresses or user messages. No forced all-caps or letter-spaced price labels.

### 3.5 Geometry, spacing, surfaces, icons

- Keep the 4 px base unit. Use 4, 8, 12, 16, 24, 32, 40 and 48 px as the common scale.
- Desktop shell edge 24–32 px, tablet 20 px, phone 12–16 px. Cards use 16 px internal padding; compact rows may use 12 px.
- Use 12–14 px control corners, 16–20 px cards, 24 px large containers and rounded sheet corners. Use pills only for compact chips and appropriate segmented controls. A single shaped visual edge on the welcome panel may add a memorable design feature after accessibility review.
- Separate adjacent sections with space and thin warm rules. A soft shallow shadow is reserved for raised composer, modal or drawer. Avoid nesting every row in its own card.
- Continue using Lucide icons with consistent 18–20 px visual sizes. Important actions have visible labels or accessible names. Icons should never replace required explanatory text.
- Every touch target should be at least 44 × 44 CSS px, including steppers, close, copy and send. Avoid adjacent tiny targets.
- Keep imagery and animated character assets outside complex live layouts. Reserve dimensions before they load.

## 4. Miso — original chef mascot

### 4.1 Character brief

Miso is a tiny living dumpling with the comforting feel of a premium cream plush toy. The character feels like a skilled chef who is quietly amused by indecision. The silhouette must read as a chef even at 48 px. Miso's cuteness comes from the proportions, gentle face, round paws, tactile material and small expressive gestures.

Make Miso unmistakably original. The reference toy has a very soft suit, large cream hood, rounded headphones and a small inset face. Use its softness and seated proportions. Replace the headphone silhouette with an unmistakable oversized chef's toque. Give Miso a dumpling-shaped plush head/body, a subtle curved seam suggesting dough folds and a tiny tangerine neckerchief. Headphones are omitted. The chef hat stays on in every approved pose, including sleep, surprise, listening, offline and cancellation.

### 4.2 Model sheet specifications

| Attribute | Direction |
| --- | --- |
| Silhouette | Large rounded dumpling head, soft torso, no sharp edges. Small seated body, stubby paws, feet tilted slightly outward. Narrow waist is unnecessary. |
| Proportions | Excluding hat, head is roughly 55–60% of head-plus-body height and 1.3–1.5× the body width. Hat adds roughly 20–25% to overall height. Keep top and brim visible. |
| Hat | A creamy-white fabric toque with a broad rounded brim and three soft lobes; slightly oversized and lightly tilted by a few degrees. One small tangerine stitched dot or thread mark at the band. Original chef silhouette, no logos. |
| Face | Smooth warm-cream oval inset into fuzzy dumpling head. Two simple glossy dark eyes, widely spaced, tiny curved mouth and very subtle peach-pink blush. Avoid a detailed nose, tiny eyebrows or complex facial anatomy. |
| Paws | Two small soft arms resting in front, tiny rounded feet. Gestures use one paw or whole-body tilt so the silhouette remains recognizable. |
| Accent | Short tangerine neckerchief with a compact knot below the face. It ties the mascot to Tangerine Club and distinguishes it from a generic plush toy. |
| Texture | Dense soft microfiber plush or velvety felt, gentle seams, matte smooth face and softly stitched hat. No plastic robot shine or noisy fur texture at small sizes. |
| Lighting | Soft diffuse studio light from upper left, warm rim light and a low, unobtrusive ground contact shadow. Keep transparent assets uncluttered. |
| Palette | Cream and ivory plush, peach blush, ink eyes, tangerine scarf. Keep the character lighter than charcoal UI surfaces and recognizable on white or cream by its silhouette and subtle outline. |
| Expression | Quiet warmth, wide-eyed curiosity, gentle closed-eye joy. A small smile is the default. Avoid exaggerated sadness, human-like teeth or unsettling realism. |

Miso should look like the same character in every frame and pose. Do not vary the face position, scarf, hat design, fabric, overall material or proportions randomly between generated images. The hat must never be cropped out at a small icon size. For expression variants, lock the approved neutral character reference and use that model as the source.

### 4.3 Placement and scale

| Surface | Proposed character size | Use |
| --- | --- | --- |
| Sign-in / welcome desktop | 120–168 px | A single welcoming illustration above or next to short greeting |
| Welcome mobile | 88–112 px | Compact seated pose; content and sign-in action remain dominant |
| Desktop composer dock | 56–72 px | Persistent small Miso beside the composer, independent of scroll |
| Mobile composer | 40–48 px | Compact character portrait including chef hat; shrink or collapse to avatar when keyboard or sheet removes space |
| Assistant message/avatar | 28–36 px | Simple static head with chef hat. Avoid repeating animated full bodies throughout transcript. |
| Activity / empty / success | 72–112 px only if space permits | Optional one-shot pose after verified event |
| Approval, credential, error dialogs | Hidden or tiny neutral mark | Preserve trust, privacy, focus and explicit action hierarchy |

One animated mascot instance at a time within the ordering workspace. The greeting can use the larger static seated character before a conversation begins, then transition to the dock. Do not keep a second character floating in front of the cart or cover message text, controls, dialog or mobile safe-area. On reduced motion, narrow screen or failed asset load, show the same recognizable static avatar. The complete app must be operable without the mascot.

### 4.4 Personality and writing

Warm, concise, observant, lightly witty. Write like a helpful chef, with a restrained voice and practical choices. Use direct factual copy when money, allergies, authentication, cancellation, conflicts or confirmation are involved. Miso never guilt-trips the customer or celebrates before completion. No jokes about allergens, health, budget inadequacy or the customer being slow. No artificial urgency, unsolicited offers, random generated chatter or repetitive animation.

Example safe decorative copy, subject to actual capability:

| Situation | Example |
| --- | --- |
| Welcome | “What's cooking today?” |
| First search | “Let me check the menu.” |
| Multiple choices | “A few contenders for lunch.” |
| Clarification | “A little more detail, chef?” |
| No matching dishes | “No dishes match those requirements. We can try a different cuisine.” |
| Successful simulated order | “Order confirmed. Tiny chef dance!” |
| Recoverable connection problem | “Connection interrupted. Checking your current order.” |

Do not imply live cooking, real delivery, personalization or safety that is not backed by the app. Decorative lines should be chosen from small local copy sets, normally once per milestone. Essential status text remains outside Miso and is driven by actual state. Voice/speech is a separate PRD feature and must not be introduced by the character. No automatic audio.

### 4.5 Expressions, animation and trigger priority

| State | Trusted trigger | Pose and timing | Essential UI |
| --- | --- | --- | --- |
| Idle | No active turn or operation | Gentle blink and breathing, optional stretch after a long pause | Composer available |
| Compose | User types or focuses composer | Tiny attentive head tilt once, then still | Message input; no claim of listening |
| Listening | Explicit recording started, only if voice feature exists and is enabled | Lean slightly forward, chef hat intact | Visible recording state and Stop control |
| Thinking | Valid current turn submitted, waiting for first meaningful event | Paw against cheek, subtle movement | “Working on your request…” |
| Searching | Verified tool-start event with search action label, or direct search pending | Brief looking-around pose, optional tiny magnifying glass | Real search label |
| Checking requirements | Verified relevant tool or deterministic validation pending | Tiny recipe-card pose | Actual requirements label, no certification |
| Selection ready | Current typed recommendations or direct results received | Small smile / one nod | Real cards and actions |
| Clarification | Active current-turn clarification | Curious tilt, raised paw | Actual question and response options if supplied |
| Cart updated | Authoritative cart update accepted | Short paw clap, no repeated celebration | Updated lines and confirmed total |
| Awaiting approval | Active review or explicit change prompt | Still, attentive, neutral | Exact visible approval action |
| Simulated order placed | Confirmed current order from backend | One cheerful hop or bow, 600–900 ms | Receipt ID, total and simulated label |
| Rejected / conflict | Typed domain failure or stale revision | Slight concerned expression, still | Plain error, retained cart, recovery action |
| Offline / reconciling | Connection loss or uncertain write / turn | Resting neutral pose, no faux progress | Stale/syncing warning, appropriate controls disabled |
| Cancelled | Server confirms cancellation | Small neutral nod | Cancelled status and timestamp |
| Sleep | Long idle while visible, no approval pending | Closed eyes, no auto-speech | No change to functionality |

State priority is: security/account reset → uncertainty/offline/error → active approval → busy/current tool → newly confirmed success → compose → idle. The typed backend state remains authoritative even when the mascot asset is absent. Higher-priority state interrupts lower-priority decorative transitions. Reset on account switch and unmount. Derive mascot state from current verified events, turn ID/sequence, request activity and authorized UI actions using a pure presentation adapter. Deduplicate confirmed milestones and ignore obsolete stream events. No LLM request, prompt modification, model-controlled markup, backend write or new polling solely for the mascot.

#### Motion system

- Normal UI transition 140–220 ms. Use easing with quick start and gentle finish.
- Character small gestures 200–500 ms. Celebration at most 900 ms, once per confirmed order. Blink briefly at long irregular intervals while visible and idle; avoid continuous bouncing.
- During long agent waits, keep pose mostly static. A short restrained loop is acceptable only while an actual operation is pending. No animation implying progress percent, estimated seconds or tool work that the application cannot verify.
- Use transform and opacity for routine movements, avoid layout recalculation. Pause animations and timers in hidden tabs, background dialogs and offscreen areas. Cancel cleanly when operation or identity changes.
- Provide reduced-motion behavior that suppresses idle, bounce and celebratory movement while retaining static expressions and status text. Avoid flashes, rapid rotations and autoplay sounds.
- Keep decorative character content out of the keyboard focus order and aria-hidden when redundant. Provide an accessible label only where the mascot conveys unique nondecorative meaning, preferably convey meaning in ordinary status text.

### 4.6 Asset production plan (future only)

Preferred implementation for this release: original pre-rendered plush artwork with a handful of transparent pose images, displayed through lightweight CSS transforms and opacity. This achieves the tactile aesthetic without a resident 3D engine. A small vector head/avatar and static fallback improve legibility at 32–48 px. A richer 2D rig or pre-rendered 3D animation can follow after the core journey passes its release gates. Rive/Lottie are alternatives only after a package, licensing, performance and accessibility review. Do not introduce WebGL, real-time 3D physics or a heavy animation library for the baseline.

First produce a neutral model sheet and approve silhouette and small-size legibility. Produce matched image variants only after the neutral concept is accepted. Suggested target for first release: neutral seated, attentive, thinking, success, concerned, sleep. Reuse neutral or concerned poses with different real status text for remaining states. A long-term rig can add distinct paw and hat motion later.

| Proposed asset | Format / deliverable | Requirement |
| --- | --- | --- |
| Model sheet | PNG/SVG reference or layered artist source | Front, 3/4 and side, identical scale, separate hat detail, facial expression grid |
| Neutral master | 1024 × 1024 transparent PNG source | Original plush Miso with full hat and paws visible, centered with breathing room |
| Optimized poses | 256 and/or 384 px alpha WebP | Consistent canvas, baseline and bounding box so updates never jump |
| Head avatar | Small original SVG or optimized WebP | Legible chef hat, eyes and scarf/brand hint at 32/48 px |
| Stills / fallback | Same neutral asset | No animation or JS-dependent state required |
| Source and license record | Markdown manifest | Origin, usage rights, approved version, source dimensions, byte size and color variant |

Proposed runtime asset budgets are ≤35 KB for the avatar, ≤70 KB per optimized pose and ≤350 KB combined for core poses. First view loads neutral only; load needed assets progressively. Measure on the actual build. No large sprite sheet containing unused states, continuous video, external image service or images encoded into JavaScript. Prefer local hashed assets and a predictable rendering box.

#### Art brief for the first future concept render

> Create an original, irresistibly cute miniature plush dumpling chef named Miso for a premium AI food concierge. Full-body seated in a gentle natural posture, enormous rounded cream dumpling head with a smooth warm cream inset face, two tiny widely spaced glossy black dot eyes, tiny curved smile, soft peach blush, tiny stubby arms folded loosely in front, rounded seated feet, matte tactile cream microfiber plush, delicate dough-fold seam, a noticeably oversized soft ivory chef's toque with three rounded puffs and a broad fabric brim, and a tiny short tangerine neckerchief. Make the chef hat central to the silhouette and fully in frame. Contemporary collectible plush character, softly diffused studio light, restrained warm neutral palette with tangerine accent, original toy-like identity, front three-quarter view, generous negative space and plain transparent backdrop. No headphones, words, logos, props, metallic robot shell, human teeth, complex scenery or copyrighted character resemblance. Preserve the face and silhouette for all later expressions.

Follow-up brief: render the approved Miso in the six required poses, each as a separate asset using the same model reference and view, camera, scale, crop, cloth, scarf, hat and light. Maintain the exact eye spacing, silhouette and paws. Vary only pose and expression. Each pose uses a transparent backdrop or is cleanly separated by the artist, with no generated text. Inspect edges at 48 px, 72 px and 160 px. Reject any result that changes costume, loses the hat or creates distracting facial details.

## 5. Agentic interface architecture

### 5.1 Composition principle

Keep a single conversation workspace with a persistent commerce context. Change the content area as useful results arrive instead of opening a different page for every tool. The workspace includes real chat when available, structured results, a live cart, settings and order history. Direct search remains usable when chat is unavailable or when a user wants manual control.

| Region | Responsibility |
| --- | --- |
| Header | Brand, active city, Orders, profile, optional Menus shortcut |
| Conversation / discovery | User input history, readable progress, assistant response, structured result panels |
| Composer dock | Stable text input, send, relevant supported shortcuts, Miso beside it |
| Cart | Current items, quantity controls, constraints, fees, total, review availability |
| Sheet/modal | Settings, menu browsing, explicit replacement, cancellation, order detail and other bounded tasks |
| Feedback area | Busy, stale, error and success announcements tied to appropriate scope |

The transcript is not a raw tool log. Show concise action labels and useful results. Underlying commerce results must still be handled by the existing validated typed UI. Do not render arbitrary model HTML, CSS, links or code as application UI. Avoid a generic chart or visual solely because a model produced numbers.

### 5.2 Responsive layout

| Viewport | Layout |
| --- | --- |
| Desktop, ≥1200 px | Content max width about 1440 px. Header spans shell, chat/discovery uses remaining 65–70%, persistent cart 30–35% (target 340–400 px). Conversation content centered within its column with readable line length and width for result cards. |
| 900–1199 px | Two columns if usable minimum width remains; cart about 300–340 px. Results compact to one or two columns depending on space. |
| Below about 900 px | Single-column conversation. Cart becomes a bottom entry and modal sheet, using existing responsive behavior as starting point. Header wraps if required. |
| 360 px | 12–16 px safe edges; compact header shows city and profile through labeled controls, Orders remains discoverable. Single-column cards. Cart entry displays count and exact total above safe-area when keyboard is closed. Composer stays reachable. |
| 200% zoom / short viewport | Allow reflow and vertical scroll. Collapse the mascot to static avatar or hide decorative region. Avoid fixed-height traps and ensure the focused input, latest user action and dialog controls stay reachable. |

Use CSS grid/flex, minmax and container width where appropriate. Verify breakpoints against actual content, long labels and browser zoom. Maintain a single meaningful main landmark, stable scroll container and sensible screen reader order. Do not create overlapping fixed elements. Use safe-area padding and account for mobile software keyboard. When a modal is open, background composer and mascot remain inactive; the modal has focus containment and returns focus to the originating control or a logical fallback.

### 5.3 Empty and returning state

First-time users see a small Miso welcome, short heading “What are you craving today?”, one description of the task if needed and three concise supported prompt suggestions. Example prompts: “A veg lunch under ₹300”, “Something spicy” and “Quick dinner”. Clicking a suggestion pre-fills editable text. User can review and send deliberately using the existing input flow. Do not send automatically or trigger any purchase. Hide these prompts when chat is off, showing existing structured search and filters instead.

For returning users, show current cart and confirmed context as soon as available. Recover latest valid state and avoid resetting the conversation simply for a new visual session. Do not invent previous messages if server recovery cannot supply them. If context is unavailable, say so clearly.

### 5.4 Structured UI per intent

| User intent | Component and information | Real action / fallback |
| --- | --- | --- |
| Search by craving or constraints | Recommendation group, 2–4 initial candidates when available, factual match reason and active constraints | Add or open menu. Direct filters if chat unavailable. Never pad results with ineligible dishes. |
| Compare dishes | Aligned comparison rows or two cards with price, known diet, spice, ETA, availability and reason | Choose or swap. Whole-cart outcomes shown only when verified read-only result supports them. |
| Ask about a dish | Menu/detail card with name, exact price, declared ingredients/allergens and coverage | Add if eligible. unknowns remain explicit. |
| Modify cart | Current lines plus typed replacement proposal or updated quantity | Confirm replacement or perform direct validated edit, depending on contract. |
| Set constraints | Visible requirement summary and contextual filter controls | Saved preferences and draft constraints remain distinct. Revalidate cart on changes. |
| Request review | Authoritative full review card | Separate approve, decline and edit actions. No new behavior through décor. |
| Track order | Owner-authorized timeline and current snapshot | Manual refresh now. Live stream only when supported. |
| Cancel order | Exact selected order, status, amount and confirmation | Server eligibility, then explicit cancel action; reconcile race or lost reply. |
| Ask an unsupported question | Plain-language response and safe next step when available | Keep existing cart unchanged. |

### 5.5 Event-driven presentation and boundaries

The current generated contracts include `text_delta`, `tool_started`, `tool_finished`, `recommendations`, `replacement_required`, `review_required`, `cart_updated`, `order_updated`, `error` and `done`. These are contract definitions today. Their presence alone does not prove a live route is available.

| Typed input / state | Presentation responsibility |
| --- | --- |
| Turn create / pending state | Busy label and stable input; prevent duplicate submissions per existing semantics |
| `text_delta` | Plain text streamed into the current response, batched for rendering if necessary. Screen reader gets meaningful completion updates rather than each token. |
| `tool_started`, `tool_finished` | Compact trusted activity rows with real operation labels and pending/success/failure status; avoid displaying model scratch work or secrets |
| `recommendations` | Reuse structured dish cards, preserve server rank and IDs, record impression only under existing contract |
| `cart_updated` | Accept only current authoritative revision and update cart, badge and Miso together |
| `replacement_required` | Exact target and prior cart; use current active display ref and explicit choice |
| `review_required` | Current approved-for-display snapshot, reference/step and expiry; no raw approval secrets to user or mascot |
| `order_updated` | Render receipt or tracking only from an authorized server snapshot; celebrate placement only once |
| `error`, stream disconnect | Scope error and preserve safe content; fence stale approval and mutation controls |
| `done` | Conclude current turn only; do not infer order placement from terminal event |

For page refresh, reconnect, uncertain operation or duplicate event, follow existing C1/C2 recovery and sequence rules. Re-fetch current authority when required. Account epoch clears user-specific state; late responses cannot modify new identity. Presentational state consumes established stores and contracts. It must not become a second source of cart, order, budget, eligibility, approval or account truth. Use explicit server feature flags and generated route detection. If a result type is unsupported, fall back to safe text and normal browsing; do not synthesize an enabled control.

## 6. Screen-by-screen specification

### 6.1 Sign in, signup, recover and reset

Desktop uses a split composition, keeping the Miso welcome and short product story on the cream left section, and a white subtly rounded sign-in surface on the right. Use the selected theme, compact wordmark and original static character. Form labels are persistent, inputs are spacious, the primary tangerine button has ink text and secondary links have darker accent text. The page explains that orders are simulated.

Mobile stacks wordmark, compact character/welcome and form. Avoid excessive height. Recovery, signup, verified callback and password reset retain the same panel geometry; no promotional cards. Preserve correct browser autocomplete, password constraints, errors and callback cleanup. Wrong password keeps email, rejected reset explains password unchanged, 403 shows its actual problem, and expired sessions recover safely. No mascot performance or animation during sensitive credential actions.

### 6.2 Header and navigation

A narrow warm header with wordmark left, city selector/context nearby, and Orders/profile controls to the right. On phone, collapse decorative text but maintain accessible names, access to Orders and profile. Use dark text on cream for basic navigation and reserved tangerine accent for selected or primary actions. Switching city is an explicit settings action and retains the existing rule to clear prior-city address fields. Include ordinary menus when supported. No separate sidebar for features the app does not implement.

### 6.3 Conversation and composer

User messages appear in peach surfaces with ink text, visually distinct from assistant responses on the cream canvas or lightly separated white surfaces. Assistant avatar uses a compact chef-hat head mark. Assistant text and cards should feel like one response. Keep maximum text column around 65–75 characters and let cards use more width. Old recommendation actions that are no longer valid must remain visibly inactive or be removed in accordance with existing behavior.

Composer is a white elevated panel with rounded corners, a 56–64 px comfortable initial height on desktop and mobile, and a larger text area only when content requires it. Send is a clear tangerine button with dark icon/text and accessible name. The mascot dock is aligned beside it, never inside the input hit area. Display actual busy state and preserve typed input on recoverable failure. Use the existing submit semantics and contract size limits. A voice button exists only when implemented and enabled, never merely decorative. Suggestions are contextually relevant, editable and never auto-submit. Keep focus and scrolling stable when new streamed text or cards appear. If user scrolls up, do not force them to the latest response; offer a small return-to-latest control if needed.

### 6.4 Agent activity timeline

Place a compact activity group immediately before the resulting response when work occurs. Pending rows have a small status icon and explicit action text, completed actions can collapse to a summary such as “Checked menus and requirements” only when actual typed events support it. Expand details on request. No fake percentage, artificial waiting animation, hidden reasoning, sensitive payload or exact private address. Avoid showing many repeated tool labels. Keep one current busy indication, pause decorative motion during errors and announce completion meaningfully.

### 6.5 Recommendations and restaurant/menu browsing

Use rich imagery for a short recommendation shortlist where approved assets exist. Feature cards use a consistent 4:3 food image region, name and short restaurant attribution, right-aligned or adjacent exact price, relevant metadata, plain-language reason and one main add/swap action. Desktop can show two cards side-by-side when space is sufficient; mobile stacks cards. A long menu uses compact rows with optional 56–72 px thumbnails, text and action. Preserve existing filtering, cuisine, ceiling, spicy selection, empty/error state and pagination behavior.

Use authentic Indian cuisine photography or original generic dish illustrations with clearly documented provenance. Do not attach arbitrary image search results to database rows, invent a restaurant photo or imply generated imagery depicts the exact item. Catalogue images are missing in the current public Dish shape. Confirm whether a trusted image mapping exists before adding them. If none, the baseline uses a neutral compact culinary placeholder or text-only card with no invented photo. Optional curated local assets keyed by trusted dish IDs are a separate approved asset task; never use untrusted restaurant descriptions to generate UI or prompts. Keep imagery informative, appetizing and secondary to price and eligibility.

Show known spice, diet, allergens, availability and ETA in human-readable terms. Distinguish unknown from none; unknown allergen coverage may be selectable only if the server marks eligible and no active exclusion requires verified coverage. No visual promise of allergy-free food based on a leaf, green chip or mascot reaction. Do not show example menu prices as live data.

### 6.6 Comparison, swap and conflict repair

For comparing two to four eligible dishes, use aligned rows with the same image and text structure. On desktop a side-by-side view may be suitable for two candidates; on mobile rows are simpler. Show only comparable returned facts. If an exact proposed cart quote exists, show old total and new total, quantity and retained lines. Otherwise show verified per-item price and explain that final cart amount is checked by the server. No inferred savings, fabricated comparison ranks or fake whole-order ETA.

For swapping, show Remove and Add clearly with exact quantity and dish names. Show unchanged items in a short compact section. No edit occurs before explicit approval when required. Closing leaves the cart unchanged. Cross-restaurant replacement clearly explains all items that would be removed and waits for affirmative selection. Preserve existing version binding. Rejected or stale operation preserves authoritative state and presents recovery. Where a cart blocker can be tied to an exact menu ID from a trusted read, identify the affected line and offer a verified eligible alternative. Otherwise report the aggregate blocker honestly.

### 6.7 Live cart and order budget

Desktop cart remains visible alongside conversation, with a white surface, clear heading and current restaurant when known. Use compact lines showing name, exact line amount, quantity stepper, swap and remove. Keep requirements below or immediately near lines, fee and total above the main action. Use familiar control placement and no decorative chart unless it helps.

Show order budget, relevant constraints and optional ETA limit as chips or concise text. A small budget bar is optional only if exact current total/cap are known. Accessible text gives amounts regardless of bar. Respect the difference between strict “under” and an inclusive cap as defined by the server. Do not calculate a new quote on the client. Cart total and footer are sourced from the same accepted snapshot. No optimistic committed quantity, price, success or approval. During pending edits, show a local loading state without making the whole page unusable. Disable conflicting writes/review according to existing behavior and use verified state for recovery.

On phone, a compact cart entry shows item count and total, opens an accessible drawer, and leaves enough room for the composer. If current state is unknown show syncing/stale label. When keyboard is open, avoid covering message field or focused control. Drawer includes empty state, items, requirements, totals, manage-draft controls and review action when enabled. Preserve empty-cart versus discard-draft distinction, higher cap approval amount, idempotency, and fresh explicit authorization when needed.

### 6.8 Account settings and external MCP access

Settings becomes a quiet, structured sheet on desktop and mobile, with clear account, food preferences, delivery and external access sections. Use active city, diet, allergen checklist and exact budget. Forms have labels, visible validation and clear Save action. No face or visual implication that an unknown allergen is safe. Existing address must not silently transfer to a different city. City-only discovery remains available.

External MCP access retains its issue, reveal-once, explicit Copy, dismiss and revoke flow. Show metadata and expiry without raw token in the ordinary list. Reveal remains temporary and private, clear on dismissal, route change/account switch or unmount. No mascot around token reveal, no token in telemetry, storage, screenshots, model context or animation. Copy only on explicit action, preserve manual fallback. Internal delegated credentials stay hidden. UI must not issue a token merely because settings opened.

### 6.9 Review and checkout

Keep the existing explicit approval flow. Review is a prominent authoritative card or sheet with restaurant, exact items/quantities/prices, fees, total, current destination, ETA or window, constraints, expiry and a conspicuous simulated-order label. Use ink typography, white surface, clear orange main confirmation with exact amount and distinct decline/edit paths. No extra success animation, celebratory copy, preselected agreement or visual pressure before placement.

Expired, obsolete, modified or uncertain preview loses its approval control and asks for refresh or a new valid review. Above ₹2,000, follow the backend's required separate confirmation, using exact amount and active reference/step. No UI-derived approval threshold or conversion of generic yes into unrelated approval. Juxtapose amount and action clearly; verified action supplies current references according to existing C2 contract only. Prevent repeated submissions, handle receipt recovery before retry and show simulated-order receipt only after the authoritative order exists. Keep Miso neutral or hidden during consent and celebrate once after confirmed placement.

### 6.10 Order history, tracking and cancellation

Style the existing Orders sheet as compact white rows with restaurant, total, order status and relevant timestamps. Loading and empty states are distinct. Older orders appears only with real cursor; selection binds to explicit authorized opaque ID. Preserve query-based refresh/reopen and closing behavior.

Detail displays current simulated status, timestamp, items, exact total and applicable delivery window. Use the cardiology reference's timeline idea in simpler vertical form. Highlight current verified state and preceding actual events with icons and labels. Future steps can be neutral lifecycle labels if clearly distinguished from actual completed events; no fabricated timestamps or predicted progress percentages. Offline detail marks stale and disables cancellation until verified. Existing manual refresh remains available. Live stream behavior waits for the supported feature.

Cancellation is shown only when server says eligible. Confirm the selected order and exact total with a destructive action separate from keep-order. Report success only after server confirms. If preparation begins before cancellation, reconcile updated status and show rejection. Lost reply refreshes and preserves retry identity. Miso acknowledges cancellation quietly after confirmation. No confetti or guilt-inducing language.

### 6.11 Optional surfaces

Treat voice, Hinglish, memory, live tracking, weather/time, shared orders and scheduling as existing gated PRD features. Their eventual visual language uses the same component system. No decorative enabled controls or speculative UI routes. Record any extra design changes separately when those contracts are ready. Agent 3 and Agent 2 retain ownership of their behavior and security responsibilities.

## 7. Proposed component boundaries and migration

These are future design tasks, not files to create now. Existing paths are relative to `frontend/`. Prefer extending established components before extracting new modules.

| Area | Current location | Intended migration |
| --- | --- | --- |
| Global theme | `src/app/globals.css`, `src/app/layout.tsx` | Replace palette raw tokens and mapping, standardize spacing/geometry/type, maintain local fonts and static export |
| Identity | `src/components/Brand.tsx` | Apply new colors and mark scale. Keep wordmark stable. |
| Shared controls | `src/components/ui/button.tsx`, `Sheet.tsx` | Extend semantic variants and responsive presentation without losing dialog focus semantics |
| Main shell | `src/components/Shell.tsx`, `src/features/Workspace.tsx` | Adapt header, responsive panels, cart entry, structured content region and mascot dock |
| Chat | `src/features/chat/Composer.tsx`, `Conversation.tsx`, `Transcript.tsx`, `stream.ts` | Restyle valid states, render compact activity/components. Preserve streaming recovery and event sequence handling. |
| Catalogue | `src/features/catalogue/Results.tsx` | Shared recommendation card, menu row and conditional image treatment. Split component if necessary for clarity. |
| Cart | `src/features/cart/CartPanel.tsx`, `useCart.ts`, `state.ts`, `repair.ts` | Restyle cart and repair UI; preserve mutation payloads and authoritative calculations |
| Account | `src/app/page.tsx`, `src/features/account/*` | Restyle form and settings; preserve identity epoch, token privacy and callback recovery |
| Approval | `src/features/checkout/ReviewCard.tsx`, `approval.ts` | Present review and separate confirmation. Coordinate with current contract before enabling. |
| Orders | `src/features/orders/Orders.tsx` | History rows, status timeline and cancellation presentation with existing semantics |
| Miso | Proposed `src/features/mascot/` | Self-contained presentation component, typed state derivation, pose mapping and accessible static fallback. No API dependency of its own. |
| Assets | Proposed `public/mascot/` and an asset manifest | Approved local character assets and compact fallback; review static export and hashed/versioned caching |

Retain generated DTOs and routes as outputs of their generator. Never edit them to make a mock feature appear live. Keep shared styles in global theme and reuse semantic components. Avoid introducing a new global state store for decorative mascot state or duplicating existing commerce state. Keep screen composition separate from logic. Use a pure state derivation function tested against events and read model snapshots, not model free text. Any design fixtures belong only in tests or separately approved design previews. Do not ship a mock production chat or fake catalogue data.

## 8. Performance, reliability and accessibility

The current latency diagnosis in [OPTIMIZATION.md](OPTIMIZATION.md) identifies network/database round trips as major contributors. This redesign can improve perceived responsiveness but does not solve that measured backend bottleneck. Performance optimization remains separately deferred unless the owner explicitly opens it.

Proposed presentation budgets to verify on the same app build and representative test device:

| Metric | Target for redesign |
| --- | --- |
| Tap/click visual feedback | Busy/pressed state reflected within 100 ms when browser is idle |
| Core transition | 140–220 ms without blocking input or causing layout jumps |
| Mascot | Neutral/avatar loads first, lazy-load other poses, total core asset budget ≤350 KB |
| Runtime | No extra API or LLM calls solely for animation; pause offscreen/hidden motion |
| Initial script | Aim for ≤30 KB additional compressed JS for redesign-related functionality relative to measured baseline; no new large runtime dependency without review |
| Visual stability | Reserve image/card space, target CLS ≤0.1 in controlled test; measure actual results |
| Interaction | Aim for INP ≤200 ms where measurable, compare original and redesigned production build under equivalent conditions |
| Long wait | Preserve visible context and meaningful local status; no fake progress or duplicate retry |

Treat these as design targets, not measured current metrics or infrastructure SLAs. Capture cold/warm startup, first usable search, cart write, turn activity and checkout separately. If a budget fails, investigate asset weight, layout and render tasks before proposing new infrastructure. Defer ambitious motion first. Do not remove or weaken session checks, revalidation or approvals to meet presentation goals.

### Accessibility and resilience checklist

- [ ] Every action has a clear accessible name; repeated controls specify relevant item or order.
- [ ] Visible keyboard focus, correct tab order and one sensible main landmark.
- [ ] Dialog focus trapped and restored; Escape closes when safe. Active form, pending actions and consent remain understandable.
- [ ] Touch targets ≥44 × 44 CSS px, with no overlap. Long dish names, restaurant names and INR amounts wrap/read without clipping.
- [ ] Desktop, 768 px and 360 px layouts checked with 200% zoom/text and keyboard. Composer and cart reachable on short screens.
- [ ] Color pairs measured in rendered UI; text labels supplement icons/status color. Check every hover, disabled, error and focus state.
- [ ] Screen reader announces meaningful status and errors, avoids repetition on streaming deltas or countdown seconds.
- [ ] Reduced-motion suppresses unnecessary animation; static fallback tested without mascot assets. No auto audio or unexpected focus.
- [ ] Slow network, reconnect, reload, session invalidation, duplicate event, failed write and cross-tab updates preserve recoverable context.
- [ ] No screenshot, telemetry, prompt or decorative UI contains credentials or raw private data. Private address appears only in authorized relevant settings/review.
- [ ] Feature flags validated in enabled/disabled states. No active preview/control for an unavailable backend behavior.

## 9. Delivery plan, sequencing and responsibilities

This is a future work plan. All checkboxes are pending and require owner authorization before implementation. Work against the latest approved main revision on a dedicated frontend branch with clean baseline. Do not use the backend agent's active branch for redesign changes. Prioritize submission safety and avoid destabilizing the baseline on the four-day schedule. Agent 1 owns frontend presentation only. Agent 2 continues backend/contract/deployment work. Agent 3 continues Genie/MCP orchestration. Share contract dependencies explicitly.

### R0 — Design freeze and baseline

- [ ] Owner reviews this plan and endorses or adjusts supporting colors, layout, typography, Miso art direction and scope.
- [ ] Establish latest approved branch baseline, read PRD, DevSTD, F1–F8 status and current generated schema.
- [ ] Capture current desktop and 360 px screenshots from test account with safe redaction; record baseline tests, performance, known defects and feature flags.
- [ ] Preserve current reproducible production candidate and evidence in case redesign exceeds scope or time.
- [ ] Approve core art sheet and exact public usage rights before integrating mascot assets.

**Exit:** Signed-off design spec and verified baseline, with no ambiguity about which core paths are enabled and which rely on Agents 2/3.

### R1 — Global theme and shared components

- [ ] Apply central Tangerine Club tokens and semantic mappings.
- [ ] Refine spacing, type, button variants, focus, dialog, layout rules and system feedback.
- [ ] Restyle sign-in, signup/recovery/reset, profile and external access.
- [ ] Update theme tests, test token substitution globally, run existing account and privacy regressions, and inspect the sign-in/settings layouts.

**Exit:** F1/F2 behavior preserved, no raw component color literals, all relevant accessibility states measured.

### R2 — Workspace, catalogue and cart

- [ ] Implement responsive shell, compact header, workspace panels and stable composer/cart-entry layout.
- [ ] Restyle search/filter UI, result cards, menu rows and comparison/repair sheets with truthful imagery strategy.
- [ ] Restyle live cart, steppers, budget and constraints, replacement confirmation and blocked line repair.
- [ ] Validate exact price/quantity, city changes, offline, cart conflict, rejected mutation, same-key retry and account switches using existing tests and browser checks.

**Exit:** Desktop and 360 px manual ordering/search/cart paths pass without chat. Product identity is visible even if Miso assets or Agent 3 are pending.

### R3 — Miso baseline

- [ ] Produce an approved neutral model sheet and six consistent original poses with the chef hat present.
- [ ] Export optimized assets and record manifest, usage rights and bytes.
- [ ] Add static fallback, responsive placement, pure state mapping and optional lightweight animation.
- [ ] Confirm no new API calls, no duplicate celebrations, no severe performance regression and no mascot occlusion or focus issues.
- [ ] Test reduced-motion mode, feature-off paths, expired sessions and hidden-tab behavior.

**Exit:** Miso enhances the existing working independent flow without needing the chat endpoint. If time is short, ship a single approved static chef pose and defer richer animation.

### R4 — Live Genie presentation (dependent on A2/A3)

- [ ] Integrate themed composer, transcript, real tool activity and recommendation panels with current C2 routes/events.
- [ ] Map validated turn states to supported Miso gestures and ignore late/obsolete signals.
- [ ] Implement actual review, replacement and separate approval presentation only against live verified contracts.
- [ ] Verify cross-client edits, unknown/rejected constraints, lost replies, stale approval, replay, restart and current order receipt.

**Exit:** F4/F5 and G3 integration evidence from real authenticated flows. Keep disabled if dependency incomplete. Contract fixtures are not live proof.

### R5 — History, tracking, polish and final verification

- [ ] Restyle order history/detail/cancel and verify current eligibility, paging, reload and stale state.
- [ ] Test whole independent flows at desktop and 360 px, plus actual integrated ordering when available. Run accessible keyboard, zoom, screen reader and responsive checks.
- [ ] Compare original/redesigned performance, record real screenshots and redacted test evidence.
- [ ] Confirm build and deployment compatibility with static export, local assets and same-origin APIs.
- [ ] Update design direction references and PROGRESS only with verified completion status. Review changes with owner before commit/push/publish.

**Exit:** All applicable existing release gates remain intact. No breaking behavior, no hidden new endpoints or assets and no unsupported features shown. Preserve original candidate if any high-impact regression remains.

### Recommended priority under the existing deadline

R0 → R1 → R2 provide most of the new visual identity with no Agent 3 dependency. The mascot prototype in R3 can start as a single static pose once approval and asset are available. R4 depends on the real controller and API. Prioritize working search, cart and approval over decorative transitions. Defer additional mascot props, alternate dark theme, complex graphics, voice embellishments and optional PRD extras until the baseline passes. Time-box richer asset production after verifying the core ordering journey. No visual change should consume the final verification buffer.

## 10. Acceptance test matrix

Use [the frontend plan](superpowers/plans/2026-12-22-twiggy-frontend.md), current unit tests and existing browser fixture scenarios. The live Skydive checklist in the F6 worktree can be reused after checking current location and scope. Add cases before changing behavior. Use only designated test accounts, authorized disposable carts and simulated test orders. Record PASS/FAIL/BLOCKED independently for desktop and mobile.

| ID | Scenario | Expected evidence |
| --- | --- | --- |
| RQA-01 | Theme changed once at root | All relevant primary actions and branding update together; semantic status colors stay appropriate; no component literal |
| RQA-02 | Open app at 1366 × 860 and 360 × 800 | Intentional hierarchy, no overflow, mascot/composer/cart controls visible and stable. No console error. |
| RQA-03 | Wrong password, reset rejection, 403, expired session | Correct message, retained fields where safe, no reset loop or stale user data |
| RQA-04 | Update city/preferences/address | No address carryover, correct persisted diet/allergens/budget, city-only discovery possible |
| RQA-05 | Issue/copy/dismiss/revoke external token | Reveal once, no storage/log leak, metadata only after dismissal |
| RQA-06 | Search, menu and unknown fields | Eligible current data, exact INR amounts, useful empty and failure states |
| RQA-07 | Cart, swap, quantity and restaurant replacement | Explicit consent where required, server-confirmed totals and draft revision, conflict and lost-reply recovery |
| RQA-08 | Allergy or budget block | Honest reason and exact supported alternative; no unsafe implied eligibility |
| RQA-09 | Mascot state and fallback | Correct current state, chef hat always visible, no extra calls, reduced motion and hidden-tab behavior |
| RQA-10 | Current streaming turn and recovery | Typed activity/results, no duplicate actions, stale event suppressed; blocked until real routes ready |
| RQA-11 | Review, expiry, high-value approval, duplicate click | Exact snapshot and separate assent, no placement on stale/rejected step; blocked until live integration ready |
| RQA-12 | Orders detail, status refresh and cancellation | Real selected owner order, accurate timestamp, cancel only if eligible and success verified |
| RQA-13 | Keyboard and screen reader | Focus order, modal return, accessible labels, one meaningful announcement |
| RQA-14 | 200% zoom, 360 px, keyboard open, missing photos and long labels | No clipped totals or covered action; neutral placeholders and static character fallback |
| RQA-15 | Cold/warm production build and slow connection | Baseline comparison, measured assets and interaction feedback, no unnecessary request or animation |
| RQA-16 | Account switch and two actors | Previous user-specific data, cart, orders, approvals and tokens disappear; other actor resources unavailable |

Before release run lint, typecheck, affected unit tests, static build and browser checks. Existing commands are `npm run lint`, `npm run typecheck`, `npm test`, `npm run build` and `npm run e2e` in frontend. Regenerate contracts via `npm run generate` only when required by approved backend changes. Keep generated Next.js AGENTS.md out of commits. Distinguish mocked/DOM checks from real browser and live backend verification; report environment blockers accurately. F8 release sign-off and existing eval requirements remain unchanged.

## 11. Approval and handoff

**Selected by the owner:** Tangerine Club and Miso the chef. Chef hat mandatory.  
**Proposed design decisions for review:** light cream default, charcoal text and accents, ink text on tangerine CTAs, existing locally bundled fonts, original plush dumpling chef with three-lobed toque and scarf, static-first asset strategy, restrained event-driven animation, responsive workspace preserving live cart and current flows.

The next designer or implementer should read this file together with the existing product and engineering contracts. The best first visual deliverable, after approval, is an original Miso model sheet followed by high-fidelity desktop and 360 px welcome, recommendation, cart/compare and review studies. Evaluate those screens for actual readability, transaction accuracy and responsive behavior before changing production layout. Use illustrative prices and foods only in clearly labeled design studies.

Pause if a proposed UI requires new data (such as verified photographs or projected cart quotes), a new controller event or changed authorization semantics. Discuss the need with its owning agent and the owner. The current safe behavior remains available. Never invent backend fields to implement a visual design.

**No implementation is authorized by this document. No assets have been generated, no code has been modified and no product verification has been performed for the redesign.**
