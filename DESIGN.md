# CommonByte design review

A light, precise operator workspace uses blue dimensional storage blocks to explain the relationship between physical data and cost. Lead with dollars saved, move to the ownership map, then offer charge inspection and settlement. Smooth changes in ownership, bar lengths and amounts show the consequence of an action. Sliding inspectors preserve context. Respect reduced motion.

## Audit

| Screen | Five findings from the baseline |
|---|---|
| Overview | Savings buried, equal KPIs, empty MRR dominant, no price comparison, repetitive activity |
| Economics | Competing headings, decorative gradients, tiny hash targets, disconnected private counts, no visible change in owner count |
| Billing | Unclear amount due, pending credit ambiguity, no line grouping, repeated integration lists, unguarded finalization |
| Storage | No search, no sorting, exposed hash wall, no file health, no inspector |
| Organizations | Repeated boxes, few comparisons, unlabelled fields, inaccessible upload, credentials mixed with actions |
| Trust | Status in prose, scattered proof, no replay result, no compensation context, wide receipts |
| Demo | No progression, scattered controls, no focal figure, no financial sequence, weak fault feedback |
| Monitor | Duplicate refresh, equal counts, green error count, stale claims risk, empty panels |
| Auditor | Question competes with selectors, no example prompts, long evidence lines, timestamp noise, no foreground answer |

## System

Inter with tabular amounts and system monospace for identifiers. Display 52, metrics 36, page 30, section 20, subsection 16, text 14, metadata 12–13. Use 4/8/12/16/24/32/48/64 spacing. Canvas #f5f5f7, white work surfaces, ink #1d1d1f, divider #e5e5ea. Blue marks active controls and public storage. Slate marks private data. Stronger foreground variants preserve contrast. Reserve green for positive outcomes, amber for unresolved work, red for errors. Use native modal focus and Escape behavior. Never infer payment from a redirect or a local credit.

Snapshots use synthetic local sample files, a committed first window and a detected then repaired fault. No Stripe credentials are passed to the review server. Capture with python -m scripts.design_review STAGE after building.

## Visual review

The local before and after captures cover the nine views at 1440×900, 1366×768, 1920×1080, 768×1024 and 390×844. This repository includes a [sample capture](design-review/after/1-cooperative-economics-1440.png). The captures use an isolated workspace. The offline Stripe indicator and unconfirmed credits reflect its actual state.

1. The first review exposed a wrapped navigation label, ownership links below the laptop fold, ambiguous storage colors, weak credit labels and an auditor with no suggested starting point. Adjusted the sidebar and short-screen spacing, introduced the public/private key, distinguished ledger adjustments and added example questions.
2. The second review exposed excessive filename wrapping on tablets, a hard-to-dismiss toast and insufficient context for savings. Gave filenames a minimum width, centered feedback without conflicting transforms, showed bytes avoided in Overview and added the pre-sharing rate to chunk inspection. The final guide step now uses the monitor's signed payment table.

## Assessment

- **Hierarchy and composition** — One projected savings total anchors Overview. The ownership graph and aligned charges fit together on a 1366×768 laptop. On phones, charge bars follow the graph vertically.
- **Typography and consistency** — Inter, tabular amounts and shared status colors span all nine views. Truncated hashes keep the mobile graph compact. Open the inspector for full identifiers.
- **Interaction and accessibility** — Playwright exercises keyboard chunk selection, dialog cancellation, focus restoration, mobile navigation, search, sorting, downloads and the ten guide steps. Reduced motion is enabled during visual capture. Screen reader behavior and other browser engines remain untested.
- **Financial clarity** — Local ledger credits, Stripe adjustments and signed payments have separate evidence. Hosted invoices remain the source for current balances. An offline review cannot validate Checkout or post-payment Credit Note issuance.
- **Identity and demonstration** — Blue public blocks and slate private blocks connect the footprint to ownership. The guide presents the current workspace and never resets accounts. Prepare the initial owner manually before a timed demo.

Run `make smoke` for interaction tests and `../.venv/bin/python -m scripts.design_review after` for the matrix after a build. Use a separate stage for experiments to preserve the baseline.

## Verification record

The production build and isolated Chromium smoke test passed, including offline refresh recovery. All 45 final page and viewport combinations passed document and table width checks. The offline backend suite passed 24 tests and skipped the credential-dependent Stripe draft test. The separate read-only showcase passed against stored sandbox records, including $6.66 in controlled payments, the decline event, reconciliation and the local auditor's $0.50 sharing opportunity. No new Stripe transaction was created during the review.
