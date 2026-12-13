# CommonByte | Product guide

## 01  Overview and access

CommonByte turns shared storage savings into a bill each customer can inspect. When another team joins an approved dataset, the cost of its public blocks is divided among more owners. A private adapter stays inside its organization.

### Read the dashboard
The savings figure compares conventional and allocated storage for a full window at current ownership. Logical size counts files as customers see them. Physical payload counts distinct stored chunks. The footprint graphic distinguishes public and private chunks. The ratio excludes infrastructure overhead such as backups.

### Understand the counts
Active organizations hold files. Shared public chunks have multiple owners. Outstanding statements include pending credits. Membership MRR multiplies active memberships by $19. A sandbox subscription scheduled to cancel can still appear active, so this figure cannot establish commercial revenue.

### Follow a change
Compare organization costs, open the ownership graph, review integrity incidents and follow the settlement and activity timelines. Expand a closed window to see the ownership segments, allocated charges and physical cost. A balanced window means allocated storage equals its physical storage charge.

### Operate privately
Run make hackathon-listen and then make hackathon in separate terminals. Open the private URL from make hackathon-link off camera. Refresh updates state and the lock control ends local access. The mobile menu slides in from the left. Escape closes inspectors or exits presentation mode. Keep the prototype on localhost and use sample data.

## 02  Organizations and Storage explorer

A university lab and a model host could share a public research corpus while keeping their experiments private. The prototype demonstrates this with the curated Orion-6 dataset. It does not make arbitrary customer uploads public.

### Organizations
Create an organization with a name, country and permanent resource billing mode. Save its tenant token privately. The operator manages the whole workspace. Tenant credentials allow scoped file operations through the API. The directory shows projected costs, logical size, Stripe customer and subscription state.

### Upload only missing bytes
Join or remove the public sample through the demo controls. Private sync divides a file into 64 KiB chunks, hashes them and checks the ordered manifest before sending missing payloads. Uploading the same name replaces the private reference. The demo accepts nonempty files up to 16 MiB. Transfer billing applies to accepted incremental payload.

### Find and inspect files
Search by name, organization or hash. Filter by organization or public/private namespace. Sort by filename, organization, size or chunk count and reverse the order. Open a file to inspect its digest, ordered blocks, sizes, authorized owner counts and last known health. Expand Physical chunks for a storage-level view.

### Verify, download and remove
Verify all files reconstructs them and tests integrity. A failed reconstruction blocks the download. Deleting a reference requires confirmation and discards unreferenced chunks. Removing a file changes future ownership while preserving settled charges. Seed all restores sample bytes only.

## 03  Cooperative economics

In the three-owner example, 21 logical chunks occupy nine physical chunks. At the accelerated sample rate of $1 per full chunk per window, the current allocation is $9 instead of $21. The $12 difference is a storage estimate.

### Trace ownership
Select a blue public chunk to follow its links to distinct organizations and inspect the rate. Multiple references from one organization do not earn extra votes. Private chunks stay with their owner. The bars compare conventional costs and current allocations for each organization.

### Test historical fairness
Start with Atlas alone. Six public chunks plus two private chunks cost $8. Add Boreal and Atlas falls to $5. Advance the window twice by 25%, then add Cirrus. The new Atlas rate is $4. The window estimate is ½ × $5 + ½ × $4 = $4.50. The allocation table shows both figures.

### Close a window
Settle window commits the remaining interval and signs the entries. Exact fractional shares are reconciled to cents using largest remainders with stable tie breaking. Inspect historical segments to see which organizations held the data at each point. Closing a window does not initiate a Stripe payment.

### Model the business
Expand the economics model and edit organizations, shared GB, private GB, retail and provider rates, and membership. It computes the customer bill, combined savings, provider revenue, physical cost and contribution. A one-cent range reflects rounding. The scenario is independent of invoices and excludes transfer, tax, processing and operational overhead.

## 04  Billing and Stripe settlement

Billing separates the current window projection, full-window savings and confirmed gross payments. Open a row under Statements to inspect a specific organization and window. Check the hosted invoice for a current amount due.

### Read a statement
Expand public storage, private storage, incremental transfer or integrity credits to see signed evidence. Ledger net, local credit, last verified Stripe net and gross payment answer different questions. Customer, invoice, payment event and Credit Note links lead to sandbox evidence when available.

### Controlled route
Link a Stripe customer. Create draft reserves an operation and sends the ledger lines. Sync & check reconciles amounts and applies eligible adjustments. Finalize repeats verification before opening the invoice. A mismatch blocks finalization. Use the hosted invoice to pay. A verified webhook supplies payment confirmation. A controlled customer can subscribe separately to membership.

### Native route
Checkout supports a membership plus recurring metered prices for shared storage, private storage and transfer. Send meters submits settled charge units with stable identifiers. Preview compares price IDs, quantities and totals after aggregation. One unit represents one cent of allocated charge. A native customer cannot also receive a controlled storage invoice. Native integrity adjustments require review.

### Review subscriptions and receipts
Subscriptions lists customer, membership, status and resource mode. Organizations provides Checkout and Preview. Signed ledger exposes each line, receipt, signature and the public verification key. Demo subscriptions use end-of-period cancellation. A hypothetical renewal preview leaves those settings intact.

## 05  Stripe monitor and Trust center

The hackathon workspace contains test transactions for fictional customers. The amounts below come from the sandbox run. The video uses a separate three-owner rehearsal to illustrate midpoint pricing. Its $4.50 estimate is separate from Atlas’s $4 paid invoice.

### Stripe monitor
Review controlled gross payments, latest checks per reference, signed deliveries and unresolved API jobs. Recovered attempts stay in history. Filter API operations, signed events and reconciliation by ID, state or event. The summaries use up to 100 recent observations and 120 deliveries. Check outstanding statements separately from API errors.

### Follow a payment
Atlas declined then paid $4 on retry. After three failed reconstructions, a $0.34 Stripe Credit Note credited its customer balance. The net became $3.66. Boreal paid $2.66 after a draft adjustment. Controlled payments totaled $6.66 gross and $6.32 net. The Credit Note was not a cash refund.

### Check the second route
Two $19 membership invoices were paid with test cards using invoice collection after automatic collection required authentication. Northstar’s native meters reported 150 shared units, zero private and zero transfer. Its $20.50 hypothetical renewal matched the ledger. No renewal was collected. Check the current ledger for further activity and unsynced credits.

### Trust center
Inspect conservation, receipt authenticity, replay protection, last-known storage health and Stripe reconciliation. Review each incident’s affected references and compensation. The public key verifies provider signatures. A signature alone cannot prove the provider measured every byte correctly.

## 06  Demo control room and Billing Auditor

Use a disposable workspace for destructive tests. Use the hackathon workspace for inspecting completed Stripe evidence. The guide works on the currently loaded database and never resets it.

### Give the demonstration
Present demo walks through an initial owner, additional owners, deduplication, reduced charges, conservation, replay, corruption, compensation, invoicing and payment. Next and Back change the explanation. The controls run actual operations. Use the timeline and Stripe monitor to verify what happened.

### Challenge the system
Replay usage tests duplicate rejection. Tamper receipt checks whether modified evidence is rejected. The one-cent mismatch is a local finalization guard test. Inject corruption changes a public sample block on disk. Verify all files detects damage and calculates bounded eligible credits. Seed all and verify again to restore the sample. A local credit still requires Stripe synchronization.

### Ask about a bill
Select Atlas AI and Window 1. Ask why you were credited, what you paid or what could reduce your bill. Local Qwen picks a relevant evidence category. The backend reconstructs facts from the ledger, incidents, storage manifests and verified Stripe records. For a healthy four-owner sample, one additional eligible owner would reduce Atlas’s $3.50 storage estimate to $3.20.

### Prepare for the stage
The hackathon launcher warms Qwen in the background. Run make warm-ai after waking the laptop. Check Qwen loaded. If the model is unavailable, use the deterministic evidence directly. The model cannot supply amounts, issue credits, edit invoices or authorize payments.

## 07  Would international customers buy it?

The most promising first customer is a model hosting provider that serves multiple organizations using the same licensed public artifacts. A team storing mostly private files has little reason to pay a sharing fee. Sandbox subscriptions prove technical feasibility only.

### A buyer’s break-even test
Suppose three teams each need 600 shared GB and 100 private GB at $0.10 per GB-month. Each pays $30 for allocated storage plus $19 membership, or $49. A conventional alternative without membership costs $70. That leaves $21 per team before transfer, migration and other costs. With only 60 shared GB, the storage saving is $4 and the fee makes CommonByte $15 more expensive.

### Why the model shows a different saving
The app compares against conventional storage with the same membership, giving $89 versus $49 in the 600 GB example. A buyer should compare against their actual alternative. On the provider side, three $49 bills yield $147. At $0.06 per physical GB, 900 GB costs $54. The remaining $93 must cover every other expense.

### Validate across markets
Recruit labs and model hosts in two target markets. Use approved content and measure the overlap, total bill, upload time and recovery experience against each buyer’s baseline. Request a paid renewal at a quoted price. Record objections about licensing, data residency, support, currency, tax handling and reliability. A country selector and USD sandbox billing do not establish international readiness.

### What remains
The current build is a single-process demo with curated public content. Before commercial use, validate durable replication and recovery, tenant isolation, compliance requirements, billing operations, scale and provider margins.

## 08  Five ways to investigate a bill

The auditor supports follow-up questions within one organization and window. It retains up to four turns in memory. Changing scope, refreshing the page or clearing the conversation resets context. A source label distinguishes local model selection from rule-based responses.

### Compare two statements
Select Atlas AI and Window 2. Ask “Why did my bill change?” Compare shows the preceding billed window and the selected one, including public storage, private storage, transfer and integrity credits. Expand the windows to inspect receipt IDs, ownership intervals and Stripe references. A ledger net may still need settlement.

### Investigate exceptions
Choose Exceptions or ask “Investigate failures.” Review outstanding adjustments, signed payment failures, later recoveries, subscription preview mismatches and incomplete operations. The panel separates the selected statement from account-wide subscription checks. Inspect the linked records before deciding what to do.

### Estimate eligible savings
Ask “What could I save?” and follow up with “What about two more?” Savings models one, two or three additional public owners. The backend checks the approved manifest and all six block hashes before running the allocation engine. If the checks fail, it withholds the estimate. The scenario assumes participation and excludes transfer and membership.

### Forecast resource costs
Forecast compares the current open window with the next full one. Current cost uses elapsed segments, current ownership and transfer so far. Next-window storage assumes unchanged ownership. Transfer uses the mean of billed windows among the last three closed windows, or zero without history. This estimate excludes membership and future credits. It is independent of the selected historical statement.
