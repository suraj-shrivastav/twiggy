# Twiggy Genie development standards

Build a reliable food-ordering journey from conversation through simulated delivery. The assignment brief governs grading. Use the [PRD](prd.md) for requirements and tool contracts, the [architecture](ARCHITECTURE.md) for component responsibilities, and the [flow diagrams](FLOW_DIAGRAMS.md) for end-to-end behavior.

## 1. Engineering principles

- Keep the code simple and explicit. Reuse a rule once multiple paths need it, and introduce abstractions when they serve a current requirement. Follow KISS, DRY, YAGNI, and separation of concerns.
- Use a modular monolith and build complete features through their normal entry points. Optimize measured bottlenecks and prefer the smallest change that preserves existing behavior.
- Write readable, typed code with clear names and testable boundaries. Follow established project conventions.
- Keep configuration, prompts, and business rules in their owning modules. Validate configuration at startup and version prompts used in evaluations.

## 2. Architecture and data ownership

- Keep the UI, Genie controller, MCP transport, commerce services, provider connectors, and data access in separate modules within the application.
- Route native chat, REST, and external MCP operations through the same commerce services. Those services own validation, pricing, availability, eligibility, checkout, and order transitions.
- Use PostgreSQL as the authoritative store for profiles, carts, previews, and orders. Render committed state in the UI. Store money as integer paise and preserve supplied catalogue IDs.
- Put provider-specific code at the integration boundary. Design contracts around current product behavior so components can be replaced independently.

## 3. AI and agent behavior

- Use the model for intent, conversation, recommendations, and tool proposals. The trusted controller verifies user intent and dispatches permitted tools. Commerce validates and executes.
- Ground dish names, prices, ingredients, availability, and ETAs in typed tool results. Report uncertainty when the data is missing. Ask one focused question when a material detail is unclear.
- Apply structured diet and allergen checks in code. Normalize known aliases, reject unknown exclusions, and exclude dishes when relevant allergen information is missing. Enforce these rules on add, replace, preview, and placement. In the assignment, an acknowledgement cannot override a declared allergy or active exclusion.
- Use profile and authoritative cart state to resolve follow-ups. Rank recommendations only after hard constraints pass. Preserve verified user constraints according to the draft rules in the PRD.
- Show the current priced preview and wait for explicit user approval. Genie’s controller binds approval to the visible preview. The backend requires a valid, unexpired confirmation ID and the second approval step above ₹2,000.

## 4. MCP server

- Use the latest stable MCP protocol and official Python SDK release covered by the PRD. Pin the tested SDK version. Verify the modern and legacy Streamable HTTP paths on the deployed endpoint.
- Preserve `/mcp`, the exact `POST /api/eval/token` contract, all eight required tools, and their required fields. Keep extensions compatible with existing callers.
- Give tools focused names, typed inputs and outputs, and structured errors with stable codes and actionable details. Keep handlers thin and delegate business behavior to commerce services.
- Verify the bearer on each request, derive the principal server-side, and scope all data access and actions to that principal. Test with an independent real MCP client.

## 5. Provider connectors

- Define typed boundaries for model, weather, speech, and other providers. Normalize provider responses into internal models before they reach the controller or UI.
- Keep credentials and provider configuration server-side. Handle authentication and token refresh where applicable, with bounded timeouts and retries. Back off on rate limits and surface actionable failures.
- Retry reads or safely idempotent writes. Reconcile an uncertain outcome before attempting another side-effecting write.
- Route real and simulated integrations through the same internal interface where they serve the same operation. Select the mode through configuration and label simulated status and transactions clearly.

## 6. User experience

- Build a responsive, keyboard-accessible chat-first interface with shared components and design tokens. Give controls accessible names and visible focus, and communicate status with text.
- Render dishes, cart lines, previews, and orders with structured components. Stream readable tool activity and use authoritative cart revisions to recover after reload, reconnect, or a conflict.
- Cover loading, empty, rejection, error, and success states. Show clear recovery actions. Present controls only when the corresponding behavior works, and display success after the server confirms it.

## 7. Security and reliability

- Validate inputs and permissions at every server entry point. Treat tool arguments, model output, imported catalogue text, and provider responses as untrusted data.
- Recheck the current price, availability, restaurant hours, diet, allergens, budget, and applicable ETA at checkout. Tie confirmations to the owner and exact snapshot. Consume the confirmation and create the order atomically, with at most one order per confirmation.
- Use cart versions and scoped idempotency keys where specified. Preserve user isolation, retain a recoverable state on failure, and prevent retry or concurrency from creating duplicate orders.
- Keep narrative catalogue content out of MCP results and model context. Resolve tool permissions and placement approval in trusted code. Keep secrets in runtime configuration and sensitive data out of telemetry.

## 8. Delivery, telemetry, and verification

- Follow **Understand → Plan → Implement → Test → Review → Document**. Deliver and verify one vertical slice at a time.
- Use Docker from day one. Verify the FastAPI image locally and on Fly.io, including a deployed SSE connection that receives events for more than five minutes. Run migrations and seed import explicitly.
- Instrument product events and operational traces as each path lands. Use stable event IDs to deduplicate retries. Record confirmed cart and order outcomes from the server. Carry a trace ID through Genie, model calls, MCP, and commerce. Capture timing, result codes, stream failures, and model usage when available. Keep raw chats, allergy profiles, street addresses, audio, and credentials outside both telemetry payloads.
- Test critical behavior through normal entry points, including bad inputs, user isolation, allergy and budget blocks, unavailable items, stale previews, high-value approval, retries, and provider or stream failures.
- Before completion, run the relevant lint, type-check, test, and build commands. Fix failures and report unverified checks explicitly. Keep the PRD, public API contracts, README, and `.env.example` current when a change affects them.
- For submission, run at least 25 supplied intents end to end and report success, violations, tool calls, latency, cost, and an observed failure with its rerun. Resolve hard safety violations before starting extras.

## 9. MVP scope

**Conversation → Food discovery → Constraint validation → Cart → User confirmation → Simulated delivery tracking**

Keep personalization, time and weather suggestions, Hinglish, shared carts, voice, and meal scheduling modular. Follow the PRD’s build order and feature switches. Revisit warning-only ordering after submission.

## 10. Git, commits, and pull requests

- Obtain explicit authorization before committing, pushing, opening a pull request, or performing destructive Git operations.
- Keep authorized commits small, atomic, and focused. Use Conventional Commits and validate changes before committing.
- Write pull request descriptions that explain the change, its rationale, and what was verified. Report relevant assumptions, limitations, and unfinished work.
- Keep secrets, debug artifacts, and unrelated changes out of commits. Omit AI attribution, branding, signatures, and co-author trailers unless disclosure is mandatory.

## Non-negotiable rules

- **AI interprets. The backend validates and executes.**
- **One commerce rule set serves all interfaces.**
- **Safety and explicit user consent take priority.**
- **Use verified product data and working features.**
- **Keep the design simple and extend it where the roadmap requires.**
