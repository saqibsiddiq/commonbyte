# Three-minute showcase

## Hackathon workspace on port 5188

Start `make hackathon-listen` and then `make hackathon` in a separate terminal. Allow at least a minute before presenting. The local AI warms in the background. If the server is already running, `make warm-ai` repeats the preflight without restarting it. Keep the operator link from `make hackathon-link` off camera.

Open **Billing auditor** and wait for **Qwen loaded**. Select **Atlas AI** and **Window 1**. Choose **Why was I credited?** and click **Ask local AI**. While it responds, explain that the ledger calculates the credit. Show the selected integrity evidence and the issued $0.34 Credit Note in the matching statement. If Qwen is unavailable, use the same evidence directly and skip the AI claim. The three-customer rehearsal below uses a different workspace.

## Original three-customer rehearsal on port 5173

For guided navigation, open **Demo control room → Present demo**. Next changes the explanation only. Use the on-screen controls for each operation. Press Escape to return to the workspace. For a rehearsal with prior payments, keep the settled windows intact and inspect their statements in steps 9 and 10.

Use make link off camera. Keep window 2 open to preserve the first settlement for the pending Credit Note. Start with Atlas alone by removing Cirrus and Boreal from the sample in Cooperative economics. These controls change only current fixture references. The rehearsal below uses live computations and the actual Stripe transaction history. Describe historical payments as already completed.

| Time | Action and narration |
|---|---|
| 0:00–0:25 | Atlas holds six public chunks and two private ones. Show $8. Join Boreal and show $5 for Atlas. Join Cirrus and show $4. |
| 0:25–0:50 | Select a public hash to trace its three owners. Point to $21 conventional, $9 physically allocated and $12 saved. Each private adapter stays inside its own namespace. |
| 0:50–1:12 | Remove Cirrus and advance twice from 0% to 50%. Rejoin it. Show Atlas at $4.50 projected for this window and $4 at current ownership. The prior window remains closed at $9. |
| 1:12–1:30 | In Demo control room replay an entry and run the one-cent mismatch test. Show the actual rejection messages. The one-cent probe is local. |
| 1:30–1:58 | Select the **first** public hash already demonstrated in the rehearsal. Inject corruption and verify. Three reconstructions fail. The existing credit is capped and cannot be duplicated. Click Seed all and verify again. |
| 1:58–2:34 | Open Billing and Stripe monitor. Show Boreal's $3 storage bill, its 34¢ negative draft line in the signed ledger and the verified $2.66 payment. Show the $19 membership separately. Filter Signed events for Atlas's invoice ID to reveal the decline and subsequent payment. The post-payment Atlas credit remains pending until Stripe grants permission. |
| 2:34–3:00 | In Billing auditor ask about storage savings. The verified six-chunk scenario projects $3.50 with one more owner. The facts are available immediately while local Qwen selects an answer. Close on the ownership graph. |

For the one-time live transaction version on a fresh database, use the acceptance commands in STRIPE_INTEGRATION.md. Keep the alternate recorded-payment path ready when network latency or permissions threaten the three-minute limit. The cost model below the allocation table can demonstrate membership and provider contribution separately. Never advertise a completed Credit Note until Stripe confirms it.

## 90-second pitch

An AI company stores public model weights and a private adapter. A second company stores the same weights. If the provider keeps only one copy, who benefits?

CommonByte gives the savings back to the customers. Every approved public chunk has one physical price. We divide it among the organizations using it, with private bytes isolated. Watch Atlas go from eight dollars to five and then four. Three companies now reference twenty-one chunks. We store nine and allocate exactly nine dollars. If someone joins halfway through, only future usage gets cheaper.

The hard part is making that bill trustworthy. We preserve ownership over time, settle fractions to the cent and sign every entry. Replaying a charge fails. Changing the signed amount fails. We can even flip a byte on disk. Reconstruction catches it and the ledger compensates affected customers exactly once.

Our controlled Stripe path checks the invoice against that ledger before the app finalizes it. A separate subscription path uses allocated charge units. Our business earns recurring membership and transfer fees while customers share storage savings.

We are starting with public datasets and model weights for international businesses. The same principle could extend to package registries and shared caches. When infrastructure gets more efficient, customers should be able to see it on their bill.
