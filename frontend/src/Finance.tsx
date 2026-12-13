import { reconciliation } from "./reconciliation";
import { useState } from "react";
import { ChevronRight, Download } from "lucide-react";
import {
  Card,
  Empty,
  Modal,
  Org,
  StripeLink,
  Table,
  Tag,
  Tabs,
  facts,
  money,
  sum,
  time,
} from "./ui";

const kinds = {
  shared: "Public storage",
  private: "Private storage",
  transfer: "Incremental transfer",
  sla: "Integrity credit",
};
function Entries({ entries }) {
  return (
    <div className="entries">
      {Object.entries(kinds).map(([k, label]) => {
        const lines = entries.filter((e) => e.kind === k);
        if (!lines.length) return null;
        return (
          <details key={k}>
            <summary>
              <b>{label}</b>
              <span>{money(sum(lines, "cents"))}</span>
            </summary>
            <p>
              {
                {
                  shared:
                    "Each public chunk is divided among its distinct owners for the time they held it.",
                  private:
                    "Only this organization pays for its private chunks.",
                  transfer: "Only newly accepted file payload is billed.",
                  sla: "The ledger reverses the last eligible charge for each affected chunk.",
                }[k]
              }
            </p>
            {lines.map((e) => (
              <details key={e.id}>
                <summary>
                  <code>{e.resource.slice(0, 18)}</code> · {money(e.cents)} ·{" "}
                  {e.valid ? "Signature valid" : "Invalid signature"}
                </summary>
                <pre>
                  {JSON.stringify(
                    { receipt: e.receipt, signature: e.sig },
                    null,
                    2,
                  )}
                </pre>
              </details>
            ))}
          </details>
        );
      })}
    </div>
  );
}
function statement(d, b) {
  const org = d.orgs.find((o) => o.id === b.org);
  const entries = d.ledger.filter((e) => e.w === b.w && e.org === b.org);
  const paid = b.invoice
    ? d.payments.find((p) => p.invoice === b.invoice)
    : null;
  const notes = entries
    .filter((e) => e.kind === "sla")
    .map((e) => d.jobs.find((j) => j.id === "note/" + e.id && j.result))
    .filter(Boolean);
  const net = sum(entries, "cents");
  return { org, entries, paid, net, notes };
}
export function InvoiceList({ d, act }) {
  const [selected, open] = useState("");
  const id = (b) => b.org + "/" + b.w;
  const b = d.bills.find((b) => id(b) === selected);
  const detail = b ? statement(d, b) : null;
  const actFor = (op) => {
    open("");
    act(op, { org: b.org, w: b.w });
  };
  return (
    <Card
      title="Resource statements"
      right={<small>USD · settled windows</small>}
    >
      {d.bills.length ? (
        <div className="statements">
          {d.bills.map((b) => {
            const { org, net, paid, entries } = statement(d, b);
            const credit = -sum(
              entries.filter((e) => e.kind === "sla"),
              "cents",
            );
            return (
              <button
                className="statement"
                key={id(b)}
                onClick={() => open(id(b))}
              >
                <div>
                  <Org o={org} />
                  <small>
                    Window {b.w} · {org.mode}
                  </small>
                </div>
                <div>
                  <small>Ledger net</small>
                  <b>{money(net)}</b>
                </div>
                <div>
                  <small>Local credit</small>
                  {credit ? money(credit) : "—"}
                </div>
                <div>
                  <small>Stripe paid</small>
                  {paid?.paid != null ? money(paid.paid) : "—"}
                </div>
                <Tag
                  tone={
                    /pending|attention|awaiting/.test(b.status)
                      ? "warn"
                      : paid
                        ? "good"
                        : ""
                  }
                >
                  {b.status}
                </Tag>
                <ChevronRight />
              </button>
            );
          })}
        </div>
      ) : (
        <Empty>
          Settle a window to inspect the signed charges before sending anything
          to Stripe.
        </Empty>
      )}
      {detail && (
        <Modal sheet title={detail.org.name} close={() => open("")}>
          <div className="sheetBody">
            <small>
              Window {b.w} · {detail.org.mode} billing
            </small>
            <strong>{money(detail.net)}</strong>
            <p>Net resource charges in the signed ledger</p>
            <Entries entries={detail.entries} />
            {detail.entries.some((e) => e.kind === "sla") && (
              <p className="creditDetail">
                {detail.notes.length
                  ? detail.notes.length + " Stripe Credit Note(s) recorded."
                  : b.invoice && b.verified === detail.net
                    ? "Adjustment included in the verified invoice."
                    : "Ledger credit recorded. Stripe adjustment unconfirmed."}
              </p>
            )}
            <h3>Stripe settlement</h3>
            {b.status === "open" && b.verified != null && (
              <p>
                Verified invoice total {money(b.verified)}. Use the hosted page
                for the exact balance due.
              </p>
            )}
            <dl>
              <dt>Customer</dt>
              <dd>
                <StripeLink id={detail.org.customer} />
              </dd>
              <dt>Invoice</dt>
              <dd>
                <StripeLink id={b.invoice} />
              </dd>
              <dt>Last verified net</dt>
              <dd>{b.verified != null ? money(b.verified) : "Unverified"}</dd>
              <dt>Gross paid</dt>
              <dd>
                {detail.paid?.paid != null
                  ? money(detail.paid.paid)
                  : "No confirmation"}
              </dd>
              <dt>Payment event</dt>
              <dd>
                <StripeLink id={detail.paid?.id} />
              </dd>
              {detail.notes.map((n) => (
                <div className="dlpair" key={n.id}>
                  <dt>Credit Note</dt>
                  <dd>
                    <StripeLink id={JSON.parse(n.result).id} />
                  </dd>
                </div>
              ))}
            </dl>
            <Tag warn={/pending|attention/.test(b.status)}>{b.status}</Tag>
            {b.status === "credit pending" && (
              <p>The local adjustment still needs Stripe reconciliation.</p>
            )}
            <p>
              {b.status === "paid"
                ? "Payment confirmed by a signed event."
                : b.status === "open"
                  ? "Check the hosted page for the current balance due."
                  : "A local net amount does not confirm an outstanding Stripe balance."}
            </p>
            <div className="actions">
              {detail.org.mode === "native" ? (
                <button onClick={() => actFor("meter")}>Send meters</button>
              ) : (
                <>
                  <button onClick={() => actFor("invoice")}>
                    {b.invoice ? "Sync & check" : "Create draft"}
                  </button>
                  {b.status === "verified draft" && (
                    <button
                      className="primary"
                      onClick={() => actFor("finalize")}
                    >
                      Finalize
                    </button>
                  )}
                  {b.url && (
                    <a href={b.url} target="_blank" rel="noreferrer">
                      Hosted invoice ↗
                    </a>
                  )}
                </>
              )}
            </div>
          </div>
        </Modal>
      )}
    </Card>
  );
}
export function Billing({ d, act, go, controls, ledger }) {
  const [tab, select] = useState("Statements");
  const { standard, cost } = facts(d);
  const openInvoices = d.bills.filter((b) => b.status === "open");
  const paid = d.bills
    .map((b) => statement(d, b).paid)
    .filter((p) => p?.paid != null);
  return (
    <>
      <section className="billLead">
        <div>
          <small>Projected storage · window {d.clock.w}</small>
          <strong>{money(sum(d.orgs, "projected"))} </strong>
          <p>
            Includes elapsed time and current owners for the remaining window.
          </p>
        </div>
        <div>
          <small>Full-window savings now</small>
          <strong>{money(standard - cost)}</strong>
        </div>
        <div>
          <small>Confirmed resource payments</small>
          <strong>{paid.length ? money(sum(paid, "paid")) : "—"}</strong>
          <small>{paid.length} paid invoices · gross</small>
        </div>
      </section>
      {openInvoices.length > 0 && (
        <div className="alert">
          <b>
            {openInvoices.length} open ·{" "}
            {openInvoices.every((b) => b.verified != null)
              ? money(sum(openInvoices, "verified")) + " last verified total"
              : "Invoice totals awaiting verification"}
          </b>{" "}
          Open each hosted invoice for the current balance due.
        </div>
      )}
      <Tabs
        values={["Statements", "Subscriptions", "Signed ledger"]}
        value={tab}
        choose={select}
      />
      {tab === "Statements" ? (
        <>
          <InvoiceList d={d} act={act} />
          <div className="actions">{controls}</div>
        </>
      ) : tab === "Subscriptions" ? (
        <Card
          title="Platform membership"
          right={<button onClick={() => go(1)}>Manage</button>}
        >
          <Table
            head={[
              "Organization",
              "Customer",
              "Subscription",
              "State",
              "Resources",
            ]}
            rows={d.orgs.map((o) => [
              o.name,
              <StripeLink id={o.customer} />,
              <StripeLink id={o.sub} />,
              o.status || "Inactive",
              o.mode,
            ])}
          />
          <footer>
            $19 per month · membership is separate from controlled invoices.
            Prepaid credits unavailable.
          </footer>
        </Card>
      ) : (
        ledger
      )}
    </>
  );
}
export function Trust({ d, attacks, ledger }) {
  const { bad } = facts(d),
    balanced = d.windows.every((w) => w.allocated === w.physical);
  const valid = d.ledger.filter((e) => e.valid).length;
  const replay = d.activity.find((a) => a.msg.includes("Duplicate rejected"));
  const { current, matched, pending, credits, unresolved } = reconciliation(d);
  const report = [
    [
      "Budget balance",
      d.windows.length
        ? d.windows.length +
          " closed windows compared with physical storage charges."
        : "Settle the first accounting window to compare totals.",
      !d.windows.length ? 0 : balanced ? 1 : -1,
    ],
    [
      "Receipt authenticity",
      valid + " of " + d.ledger.length + " Ed25519 signatures verified.",
      !d.ledger.length ? 0 : valid === d.ledger.length ? 1 : -1,
    ],
    [
      "Replay protection",
      replay
        ? "Duplicate rejected by the ledger at " + time(replay.at)
        : "Run a replay test to confirm duplicate rejection.",
      replay ? 1 : 0,
    ],
    [
      "Storage integrity",
      bad.length
        ? bad.length + " damaged chunks require attention."
        : d.chunks.length
          ? d.chunks.length +
            " chunks with no known faults. Verify files to check again."
          : "No files stored.",
      bad.length ? -1 : 0,
    ],
    [
      "Stripe reconciliation",
      (current.length
        ? matched + " of " + current.length + " latest checks matched"
        : "No Stripe checks yet") +
        " · " +
        pending.length +
        " outstanding statements (" +
        credits.length +
        (credits.length === 1
          ? " credit pending) · "
          : " credits pending) · ") +
        unresolved.length +
        " unresolved API operations.",
      matched < current.length
        ? -1
        : pending.length || unresolved.length
          ? 2
          : current.length
            ? 1
            : 0,
    ],
  ];
  return (
    <>
      <Card
        title="Verification report"
        right={
          <a href="/api/key">
            <Download /> Public key
          </a>
        }
      >
        {report.map(([name, desc, status]) => (
          <div className="report" key={String(name)}>
            <b>{name}</b>
            <p>{desc}</p>
            <Tag
              tone={
                status === 1
                  ? "good"
                  : status === 2
                    ? "warn"
                    : status === -1
                      ? "error"
                      : ""
              }
            >
              {status === 1
                ? "Passed"
                : status === 2
                  ? "Review"
                  : status === -1
                    ? "Failed"
                    : name === "Storage integrity" && d.chunks.length
                      ? "Last known"
                      : "Unchecked"}
            </Tag>
          </div>
        ))}
        {d.demo && <footer>{attacks}</footer>}
      </Card>
      <Card
        title="Integrity incidents"
        right={
          <small>
            {money(
              -sum(
                d.ledger.filter((e) => e.kind === "sla"),
                "cents",
              ),
            )}{" "}
            in local credits
          </small>
        }
      >
        <Table
          head={[
            "Detected UTC",
            "Chunk",
            "Affected references",
            "Local compensation",
          ]}
          empty="No recorded integrity incidents."
          rows={d.incidents.map((x) => [
            x.at.slice(0, 19).replace("T", " "),
            <code>{x.h.slice(0, 14)}</code>,
            JSON.parse(x.files)
              .map((f) => f.org + " / " + f.name)
              .join(", "),
            money(
              -sum(
                d.ledger.filter(
                  (e) => e.kind === "sla" && e.receipt.evidence === x.id,
                ),
                "cents",
              ),
            ),
          ])}
        />
      </Card>
      {ledger}
    </>
  );
}
