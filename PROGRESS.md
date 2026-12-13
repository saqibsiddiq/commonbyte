# CommonByte readiness · December 13, 2026

**Ready to demonstrate controlled settlement.** The full native metering and post-payment Credit Note tracks still require a claimed sandbox. No live payments were made.

## Stripe evidence

Stripe CLI 1.56.3 forwarded real sandbox events. The API verified the raw request signature before recording each event ID. The independent readback retrieved Stripe invoices, paid invoice payments, PaymentIntents, expanded card charges, subscription items and the membership price. The following are UTC delivery times.

| Evidence | Result |
|---|---|
| Controlled draft and explicit finalization | Atlas $4.00 matched signed charges. Stripe returned an open invoice and hosted payment URL. |
| Decline at 00:12:45 | Stripe returned card_declined and invoice.payment_failed. The same invoice stayed open with zero paid. |
| Recovery at 00:12:49 | The same invoice received a successful $4.00 card payment. Signed invoice.paid updated the app. |
| Real disk fault | One public chunk failed SHA-256. Three files failed reconstruction. Each organization received a 34¢ ledger entry for its settled share. All files passed after restoration. |
| Pre-finalization compensation | Boreal's $3.00 draft included a negative 34¢ Stripe item. Verification succeeded and the adjusted $2.66 card payment was confirmed at 00:14:45. |
| Membership | Product, $19 monthly Price, active Subscription and $19 card payment at 00:14:00. Stripe's hypothetical renewal preview matched the membership ledger calculation to the cent. The subscription is set to cancel at period end. |
| Route separation | Readback found only the membership price on Boreal's subscription, no resource meters on controlled accounts and one successful payment per verified invoice. Database triggers prevent changing routes. No live native resource submission was possible with this key. |
| Atlas post-payment credit | Stripe denied Credit Note creation. Atlas paid $4.00 and has a $3.66 local net. The 34¢ difference is pending. No refund or Stripe customer balance credit has been issued. |
| Cirrus | Local charges and credit only. No Stripe invoice was submitted. |

The two controlled invoices collected $6.66. With the separate membership, confirmed sandbox payments total $25.66. Only the approved test PaymentMethods and Stripe invoice pay API were used. No one entered card details in a browser. Stripe returned a hosted payment URL, but an interactive hosted payment and Checkout onboarding were not tested. A separate membership subscription was created via the API.

Full object IDs are in the operator's Stripe monitor and local ignored data/STRIPE_EVIDENCE.md. Recheck with make verify-sandbox. The test originally skipped for missing credentials ran successfully once provisioned. The initial draft rejection for a missing customer email was reconciled against an empty Stripe invoice list before retry. Customer creation now supplies an example.com address.

## Quality checks

- 25 tests passed, zero skipped with credentials. Without a sandbox key only the genuine draft test skips.
- TypeScript and Vite production build passed. Isolated Chromium exercised nine pages, three organizations, a shared hash, timeline advance, settlement, replay, tamper and mismatch rejection, real corruption, restoration and a two-version transfer of 128 KiB then 64 KiB.
- A second Chromium check against the actual evidence exercised the monitor filters, ledger comparison, five-customer scenario, Qwen selection and mobile width. Local Qwen selected the expected facts for sharing, payment and fault questions.
- Property tests cover conservation, stable rounding, order, time and replay. Fault tests cover partial outbox work, expiry, interrupted settlement rollback, duplicate and out-of-order delivery and failed webhook retrieval. Retried stale private uploads are rejected before metering.

## What remains

The limited claimable credential returned permission errors for Billing Meter creation and Credit Notes. Native usage prices, native subscription, Meter Events and usage preview reconciliation remain unverified. Their local tests use stubs. The temporary sandbox expires December 20, 2026 unless claimed. Dashboard deep links require access to that sandbox. Follow STRIPE_INTEGRATION.md for the remaining checks.

Commercial assumptions are illustrative. The auditor only ranks validated evidence. The demonstration uses one service process, one subscription period, operator-triggered retries and on-demand scans. Production operations, automated tax, prepaid credits, Test Clocks and automatic backup recovery are outside this build. No repository has been published.
