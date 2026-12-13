# Stripe sandbox runbook

The installed Python SDK is stripe 17.1.0 with default API version 2026-11-18.endive. The implementation uses StripeClient.v1. The prototype accepts sk_test_, rk_test_ and temporary rkcs_test_ sandbox secrets and pk_test_ publishable keys. It rejects live events. See PROGRESS.md for actual account evidence. All pricing is USD. No domestic Indian flows, payouts or transferable balances are supported. Only fictional foreign organizations are offered. Confirm account-specific export requirements in your own sandbox.

## Resume the provisioned rehearsal

The server uses the ignored .env and data/ directory. Stripe CLI 1.56.3 is installed inside the project venv. The temporary sandbox must be claimed by its owner for Dashboard access, meter creation and Credit Notes. Run make claim in the commonbyte directory. Use the same sandbox. Put its full test secret in .env and replace the publishable key with that sandbox's test value if necessary. Stop the old listener and server before restarting them. Run make listen first, wait for Listener ready, then make start in another terminal. The listener passes the sandbox key via its environment and writes the signing secret directly into the ignored file.

For this rehearsal, use these commands from commonbyte. A clean checkout may have .venv here instead of one directory up.

```sh
source ../.venv/bin/activate
make verify-sandbox
python -m scripts.rehearse credit
python -m scripts.native_check subscribe
python -m scripts.native_check meter
python -m scripts.native_check preview
make verify-sandbox
```

Stop on any error. First reconcile the paid invoices. The credit command retries the existing Atlas SLA operation and waits for a signed credit_note.created event. It must run before closing window 2. Subscribe creates the catalog and a dedicated native test subscription. Meter joins Northstar and settles demo window 2 if still open, then transmits only Northstar's resource charges. Repeating preview is safe while aggregation catches up. A matched preview alone does not constitute a paid native invoice. The scripts create test subscriptions with scheduled cancellation. Preview models a hypothetical renewal without changing that schedule.

## Controlled invoices

1. Follow README setup. Use the same sandbox account for CLI and API access. Restart after changing .env. Open the local dashboard through make link. The CLI forwards to /api/webhook.
2. Run make seed and settle a window. Under Billing → Statements, open the Atlas row and confirm **Create draft**. This creates or reuses a customer, creates a manually controlled send_invoice draft with auto_advance disabled and excludes unrelated pending items. Each category uses one-cent quantities. Negative adjustments use one signed unit per compensation. The invoice is retrieved again.
3. The verifier rejects unexpected categories, duplicates, missing or extra lines, pagination, currency or customer mismatch, quantity or unit-price changes, automatic advancement and discrepancies in subtotal, total or amount due. A starting balance or minimum-charge adjustment can therefore block finalization. Use a fresh customer without discounts, balances or tax settings. More than one page of lines needs manual review.
4. Finalize repeats verification and explicitly finalizes through the SDK. Stripe can still be changed independently by other authorized actors. Use Hosted invoice to pay in the sandbox. The redirect grants no entitlements. Check Billing for signed webhook deliveries. Invoice state comes from retrieving the current invoice, including when older events arrive later.
5. To test compensation, inject a sample fault after settlement, then Verify all files. For a draft, Sync & check adds the credit before finalization. On an eligible open or paid invoice, Sync & check requests a Credit Note. Any post-payment portion goes to Stripe customer invoice balance. Inspect note IDs in Stripe operations. Each impacted bill must be synchronized. Re-seed and verify to restore bytes.

## Subscription path

Run make catalog once per database. The script creates membership, shared storage, private storage and transfer products, recurring prices and three sum meters. Re-running reuses the outbox results. In Organizations, create a new Native subscription organization and open Checkout. Existing controlled organizations buy only recurring membership through Checkout. Native organizations buy membership plus metered items. Verify subscription state through the listener before sending usage. Cancellation at Checkout retains the open session until expiry. Existing subscriptions cannot be replaced from this UI.

Settle after joining the shared sample or syncing a private file. Send meters emits positive integer allocated charge units using a customer-scoped identifier. Stripe assigns the actual timestamp. Preview in Organizations compares Stripe's upcoming invoice to one membership period plus the demo ledger by price ID, amount and quantity. Allow asynchronous aggregation and retry preview. This comparison assumes one subscription period, no proration, taxes, discounts or carryover. Native settlement cannot use controlled invoice items. Native SLA adjustments require review. Subscription invoices advance under Stripe control. This app does not gate them.

## Failures and recovery

Pending bills are the durable settlement queue. Each external POST reserves a job with frozen parameters and a stable idempotency key before network I/O. The operator dispatches by clicking the corresponding operation. Repeating the same action reuses completed results or retries the original key. After 23 hours unresolved jobs stop for manual reconciliation. Inspect Stripe request logs, metadata and existing objects before recovery. Never change an identifier to bypass uncertainty. Keep the database, signing key and outbox together. No background worker runs. An orphaned session, a changed request, an externally modified invoice or an unresolved timeout may need operator intervention.

Raw webhook bytes are authenticated with Stripe's signature verifier and a 300-second tolerance. Event IDs are unique. Current objects determine state for linked invoices, subscriptions, Checkout and Credit Notes. Payment failures are visible in the event list. Unknown signed event types are logged. A listener secret alone cannot prove connectivity.

## Sandbox acceptance fixtures

For a fresh, seeded database with exactly the three demo organizations, the scripts below submit test-mode operations. They never accept payment details from the browser. Keep the listener running. These commands are for a new rehearsal, not a reset of this workspace.

```sh
python -m scripts.rehearse draft
python -m scripts.rehearse finalize
python -m scripts.rehearse decline
python -m scripts.rehearse pay
```

After the Atlas payment, inject a single public chunk fault in the control room and click Verify all files. Leave Boreal unfinalized. Run the following to apply the actual adjustment, finalize, pay and confirm the event.

```sh
python -m scripts.rehearse adjusted
python -m scripts.membership_check
make verify-sandbox
```

Use Seed all and Verify all files to restore sample content. Membership is purchased separately with the test Visa. Its price is excluded from resource invoices. The interactive Checkout flow remains a separate manual test. The live evidence browser check (make showcase) is specific to the recorded showcase state including a $6.66 gross total, the first seeded public chunk fault and three active public owners. The portable make smoke test uses an isolated database.

## Official references consulted

[Agent skills](https://docs.stripe.com/skills), [API reference](https://docs.stripe.com/api), [testing](https://docs.stripe.com/billing/testing), [webhooks](https://docs.stripe.com/webhooks), [manual invoices](https://docs.stripe.com/api/invoices/create), [invoice items](https://docs.stripe.com/api/invoiceitems/create), [finalization](https://docs.stripe.com/api/invoices/finalize), [Checkout](https://docs.stripe.com/api/checkout/sessions/create), [usage billing](https://docs.stripe.com/billing/subscriptions/usage-based), [meter events](https://docs.stripe.com/billing/subscriptions/usage-based/recording-usage), [preview](https://docs.stripe.com/api/invoices/create_preview), [Credit Notes](https://docs.stripe.com/api/credit_notes/create), [billing credits](https://docs.stripe.com/billing/subscriptions/usage-based/billing-credits).

The rehearsal also uses [Stripe test fixtures](https://docs.stripe.com/testing), [invoice payment](https://docs.stripe.com/api/invoices/pay), [invoice payment records](https://docs.stripe.com/api/invoice-payment/list), [PaymentIntent retrieval](https://docs.stripe.com/api/payment_intents/retrieve) and [subscription creation](https://docs.stripe.com/api/subscriptions/create).
