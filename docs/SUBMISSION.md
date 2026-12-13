# CommonByte | Stripe Make it Count

**Share the infrastructure. Share the savings. Verify every cent.**

AI startups, research labs and model hosts often need identical public artifacts. A provider can deduplicate the underlying bytes while charging every customer for a full logical copy. CommonByte makes the savings observable and attributable to each organization.

Our prototype stores real files as ordered SHA-256 chunks. Only approved public content is eligible for cross-organization sharing. Private uploads use tenant-specific storage. A manifest-first protocol sends just the missing private chunks when a file changes.

The economic experiment uses three fictional international customers. One starts with eight chunks. When two more organizations subscribe to the same public dataset, its projected charge falls from $8 to $4. Across all three, $21 of logical usage becomes $9 of allocated physical charges. These are accelerated demonstration rates. Each owner's history is preserved when another organization arrives or leaves.

CommonByte calculates exact usage locally because one customer's share depends on the other owners. Stripe integration code supports controlled invoices and an exclusive native subscription mode. MeterProof signs the resulting ledger entries. The application compares the actual draft against signed charges before authorizing finalization. RecoveryProof detects damaged bytes and creates an adjustment bounded by the affected charge. In Stripe’s sandbox, a declined $4 invoice recovered on retry. Another customer paid $2.66 after a verified 34¢ integrity adjustment. Signed webhooks confirmed both payments.

An Indian software provider could earn recurring membership and incremental transfer revenue from international businesses. Illustrative pricing is $19 per month plus $0.10 per allocated GB-month and $0.03 per incremental GB. Customer demand, provider margins and operational costs still need validation.

## Judge questions

**Why equal division?** For an additive resource cost that is incurred once whenever at least one owner exists, every distinct owner has the same probability of being first in a random ordering. That yields cost divided by owner count.

**Who absorbs rounding?** The window target is rounded once. The biggest fractional remainders get the leftover cents. Stable IDs resolve ties.

**Can someone copy a manifest to get private data?** The server resolves private hashes only within the authenticated scope. Cross-customer sharing is confined to a curated fixture.

**What does a signature prove?** It proves the provider signed that record. Measurement accuracy and completeness still require trust in the provider.

**Can Stripe bill twice?** A customer has one resource settlement mode. Jobs use stable keys and persisted results. Ambiguous stale attempts require reconciliation. An independent privileged actor could still create unrelated invoices.

**What happens after a fault?** Each eligible owner gets at most the latest closed window's allocation for the damaged chunk. The operator synchronizes the bill. A finalized controlled invoice uses a Credit Note.

**Where does it break at scale?** The demo scans manifests, keeps whole snapshots and serializes work. Production would need indexed ownership intervals, replicated storage, independent audit evidence and asynchronous settlement workers.

**What has actually run?** The local storage, accounting, fault injection, receipt checks and browser flow. Stripe sandbox payments, signed webhook delivery, a recurring membership and a real draft adjustment were verified. The limited sandbox key blocked native meters and post-payment Credit Notes.
