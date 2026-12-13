import { AuditDetails, topicFor } from "./AuditDetails";
import { reconciliation } from "./reconciliation";
import { useState, useEffect } from "react";
import { RefreshCw, ShieldCheck, Activity, Coins } from "lucide-react";
import { request } from "./api";
import { sum, money, time, Tag, Table, Metrics, Card, StripeLink } from "./ui";
export { Monitor, Auditor, EconomicsModel };
function Monitor({ d, go }) {
  const [filter, setFilter] = useState(""),
    [tab, setTab] = useState("API operations");
  const {
    jobs,
    unresolved,
    history: checks,
    current,
    matched,
    pending,
    credits,
  } = reconciliation(d);
  const matches = (...args) =>
    args.join(" ").toLowerCase().includes(filter.trim().toLowerCase());

  const settled = d.payments.filter((h) =>
    d.bills.some((b) => b.invoice === h.invoice),
  );
  const paid = [
    ...new Map<string, any>(settled.map((h) => [h.invoice, h])).values(),
  ];

  const labels = ["API operations", "Signed events", "Reconciliation"];
  return (
    <>
      <div className="strip monitorStatus">
        <Activity />
        {d.restricted
          ? "Claimable sandbox · claim for Dashboard access"
          : d.stripe
            ? "Sandbox key configured"
            : "Sandbox key missing"}
        <span />
        {d.hooks.length
          ? "Last signed delivery " + stamp(d.hooks[0].at)
          : "No signed events received"}
      </div>
      <Metrics
        data={[
          [
            "Controlled payments",
            money(sum(paid, "paid")),
            paid.length + " distinct paid invoices",
            Coins,
          ],
          [
            "Reconciliation",
            current.length ? matched + " / " + current.length : "—",
            "Latest check per invoice or preview",
            ShieldCheck,
          ],
          [
            "Signed deliveries",
            d.hooks.length,
            "Latest 120 unique events",
            Activity,
          ],
          [
            "API issues",
            String(unresolved.length),
            "Unresolved API operations",
            RefreshCw,
          ],
        ]}
      />
      <section className="reviewSummary">
        <div>
          <div>
            <b>Outstanding statements</b>
            <p>
              {pending.length - credits.length} awaiting settlement or
              verification · {credits.length} pending{" "}
              {credits.length === 1 ? "credit" : "credits"}
            </p>
          </div>
          <button onClick={() => go(4)}>Review billing</button>
        </div>
        {jobs
          .filter((j) => j.recovery)
          .map((j) => (
            <div key={j.id}>
              <div>
                <b>{j.recovery}</b>
                <p>
                  Earlier attempt · {j.error || j.state} · {stamp(j.started)}{" "}
                  UTC
                </p>
              </div>
              <Tag>Recovered</Tag>
            </div>
          ))}
        {checks
          .filter((c) => c.recovered)
          .map((c) => (
            <div key={c.at + c.ref}>
              <div>
                <b>
                  {d.orgs.find((o) => o.id === c.org)?.name || c.org} · {c.kind}{" "}
                  mismatch resolved
                </b>
                <p>
                  Earlier check · Stripe{" "}
                  {c.remote == null ? "unavailable" : money(c.remote)} vs ledger{" "}
                  {money(c.local)}. Latest check matched.
                </p>
              </div>
              <Tag>Recovered</Tag>
            </div>
          ))}
      </section>
      {paid.map((h) => {
        const b = d.bills.find((b) => b.invoice === h.invoice);
        if (
          !b ||
          !(b.status === "credit pending" || b.status === "needs attention")
        )
          return null;
        const net = sum(
          d.ledger.filter((e) => e.w === b.w && e.org === b.org),
          "cents",
        );
        return (
          <div className="strip" key={h.id}>
            <Tag warn>Review</Tag>
            <StripeLink id={h.invoice} /> · {money(h.paid)} paid · {money(net)}{" "}
            ledger net · {b.status}
          </div>
        );
      })}
      <PaymentEvidence d={d} />
      <Card
        title="Integration activity"
        right={
          <input
            aria-label="Filter evidence"
            value={filter}
            placeholder="Filter by ID, event or state"
            onChange={(e) => setFilter(e.target.value)}
          />
        }
      >
        <div className="tabs">
          {labels.map((t) => (
            <button key={t} aria-pressed={tab === t} onClick={() => setTab(t)}>
              {t}
            </button>
          ))}
        </div>
        {tab === labels[0] ? (
          <Table
            head={[
              "Started UTC",
              "Operation",
              "Result",
              "Stripe object",
              "Detail",
            ]}
            rows={jobs
              .filter((j) =>
                matches(
                  j.id,
                  j.obj.id,
                  j.obj.identifier,
                  j.state,
                  j.error,
                  j.recovery && "recovered " + j.recovery,
                ),
              )
              .map((j) => [
                stamp(j.started),
                <code>{j.id.replace(/pm_card_\w+/, "fixture")}</code>,
                <Tag warn={unresolved.includes(j)}>
                  {j.recovery ? "Recovered" : j.state}
                </Tag>,
                <StripeLink id={j.obj.id || j.obj.identifier} />,
                j.recovery
                  ? (j.error || j.state) + " · " + j.recovery
                  : j.error || j.obj.status || "—",
              ])}
          />
        ) : tab === labels[1] ? (
          <Table
            head={[
              "Received UTC",
              "Event",
              "Object",
              "Snapshot state",
              "Delivery ID",
            ]}
            rows={d.hooks
              .filter((h) =>
                matches(h.type, h.id, h.object_id, h.remote_status),
              )
              .map((h) => [
                stamp(h.at),
                h.type,
                <StripeLink id={h.object_id} />,
                h.remote_status || "—",
                <StripeLink id={h.id} />,
              ])}
          />
        ) : (
          <Table
            head={[
              "Checked UTC",
              "Source",
              "Reference",
              "Ledger",
              "Stripe",
              "Result",
            ]}
            rows={checks
              .filter((c) =>
                matches(
                  c.kind,
                  c.org,
                  c.ref,
                  c.matched
                    ? "matched"
                    : c.recovered
                      ? "mismatch recovered"
                      : "mismatch",
                ),
              )
              .map((c) => [
                stamp(c.at),
                c.kind + " · " + c.org,
                <StripeLink id={c.ref} />,
                money(c.local),
                c.remote == null ? "—" : money(c.remote),
                <Tag warn={!c.matched && c.latest}>
                  {c.matched
                    ? "Matched"
                    : c.recovered
                      ? "Mismatch · recovered"
                      : "Mismatch"}
                </Tag>,
              ])}
          />
        )}
        <footer>
          The summary uses the latest result per reference in the last 100
          checks. History includes earlier mismatches. See Billing for
          outstanding credits. A submitted meter event can still be awaiting
          aggregation.
        </footer>
      </Card>
    </>
  );
}

function ModelStatus() {
  const [status, setStatus] = useState("checking");
  useEffect(() => {
    let active = true;
    let timer: number;
    async function check() {
      const next = await request("ai-status")
        .then((r) => r.status)
        .catch(() => "unavailable");
      if (!active) return;
      setStatus(next);
      timer = window.setTimeout(check, next === "warming" ? 2000 : 10000);
    }
    check();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, []);
  const labels = {
    checking: "Checking Qwen…",
    warming: "Warming up Qwen…",
    loaded: "Qwen loaded",
    cold: "Qwen unloaded · first answer may be slow",
    unavailable: "Qwen status unavailable",
    disabled: "On demand",
  };
  return (
    <span role="status">
      <Tag warn={status === "cold" || status === "unavailable"}>
        {labels[status]}
      </Tag>
    </span>
  );
}

function Auditor({ d }) {
  const [org, select] = useState("A"),
    [w, windowId] = useState(d.windows[0]?.w || d.clock.w);
  const fingerprint = JSON.stringify([
    org,
    w,
    d.clock,
    d.ledger.length,
    d.activity[0]?.at,
    d.hooks[0]?.id,
    d.checks[0]?.at,
    d.jobs.map((j) => [j.id, j.state]),
  ]);
  return (
    <AuditSession key={fingerprint} {...{ d, org, select, w, windowId }} />
  );
}
function AuditSession({ d, org, select, w, windowId }) {
  const [report, show] = useState<any>(),
    [turns, remember] = useState<any[]>([]),
    [tab, choose] = useState(0),
    [question, ask] = useState("What could reduce my storage bill?"),
    [loading, wait] = useState(false),
    [error, fail] = useState("");
  const latest = turns.at(-1);
  const selected = latest?.focus;
  useEffect(() => {
    let active = true;
    request("evidence/" + org + "/" + w)
      .then((r) => {
        if (active) {
          show(r);
          choose(r.comparison ? 0 : r.issues.length ? 1 : 2);
        }
      })
      .catch((e) => active && fail(e.message));
    return () => {
      active = false;
    };
  }, [org, w]);
  return (
    <>
      <Card
        title="Ask about a bill"
        right={
          <div className="actions">
            {d.stageAI && <ModelStatus />}
            <Tag>Read only</Tag>
          </div>
        }
      >
        <form
          className="auditor"
          onSubmit={async (e) => {
            e.preventDefault();
            wait(true);
            fail("");
            try {
              const history = turns
                .slice(-4)
                .map(({ org, w, question, focus }) => ({
                  org,
                  w,
                  question,
                  focus,
                }));
              const result = await request("audit", {
                org,
                w,
                question: question.trim(),
                history,
              });
              show(result);
              const next = topicFor(result.focus);
              if (next !== undefined) choose(next);
              remember((t) => [
                ...t.slice(-3),
                {
                  org,
                  w,
                  question,
                  focus: result.focus,
                  text: result.facts[result.focus],
                  model: result.model,
                  source: result.source,
                },
              ]);
              ask("");
            } catch (e: any) {
              fail(e.message);
            } finally {
              wait(false);
            }
          }}
        >
          <select
            aria-label="Audit organization"
            value={org}
            onChange={(e) => select(e.target.value)}
          >
            {d.orgs.map((o) => (
              <option value={o.id} key={o.id}>
                {o.name}
              </option>
            ))}
          </select>
          <select
            aria-label="Audit window"
            value={w}
            onChange={(e) => windowId(Number(e.target.value))}
          >
            {(d.windows.length ? d.windows : [d.clock]).map((x) => (
              <option key={x.w} value={x.w}>
                Window {x.w}
              </option>
            ))}
          </select>
          <input
            value={question}
            maxLength={400}
            required
            placeholder={latest ? "Ask a follow-up…" : "Ask about this bill…"}
            aria-label="Billing question"
            onChange={(e) => {
              ask(e.target.value);
            }}
            disabled={loading}
          />
          <button
            className="primary"
            disabled={loading || !question.trim() || !report}
          >
            {loading ? "Reviewing…" : "Ask local AI"}
          </button>
        </form>
        <footer>
          <div className="actions">
            {[
              "Why did my bill change?",
              "Investigate failures",
              "Forecast next window",
              "Explain my charges",
              "What could I save?",
              "Why was I credited?",
            ].map((q) => (
              <button
                key={q}
                disabled={loading}
                onClick={() => {
                  ask(q);
                }}
              >
                {q}
              </button>
            ))}
          </div>
          <p>
            Qwen selects evidence locally. Only CommonByte calculates amounts.
          </p>
          {error && <p role="alert">{error}</p>}
        </footer>
        {latest && (
          <div className="auditAnswer" aria-live="polite">
            <div className="actions">
              <b>{latest.question}</b>
              <button
                className="link"
                disabled={loading}
                onClick={() => {
                  remember([]);
                  ask("");
                }}
              >
                Clear conversation
              </button>
            </div>
            <p>{latest.text}</p>
            <small>
              {latest.model
                ? "Selected by local Qwen"
                : latest.source ||
                  "Model unavailable · rule-based selection"}{" "}
              · {latest.focus}
            </small>
            {turns.length > 1 && (
              <details>
                <summary>Earlier questions ({turns.length - 1})</summary>
                <ol>
                  {turns.slice(0, -1).map((t, j) => (
                    <li key={j}>
                      <b>{t.question}</b>
                      <p>{t.text}</p>
                    </li>
                  ))}
                </ol>
              </details>
            )}
          </div>
        )}
      </Card>
      {report && (
        <AuditDetails
          report={report}
          selected={selected}
          tab={tab}
          choose={choose}
        />
      )}
      {report && (
        <Card
          title="Additional evidence"
          right={<span className="light">{time(report.at)} snapshot</span>}
        >
          {Object.keys(report.facts)
            .filter((k) => k !== selected && topicFor(k) !== tab)
            .map((k) => (
              <div className="finding" key={k}>
                <b>{k[0].toUpperCase() + k.slice(1)}</b>

                <p>{report.facts[k]}</p>
              </div>
            ))}
          {report.scenario && (
            <footer>
              Approved Orion-6 SHA-256 · <code>{report.scenario.digest}</code>
            </footer>
          )}
        </Card>
      )}
    </>
  );
}
function EconomicsModel() {
  const [v, change] = useState([3, 600, 100, 10, 6, 1900]);
  const [n, shared, privateGB, rate, cost, fee] = v;
  const physical = shared + n * privateGB,
    retail = (shared + privateGB) * rate * n,
    storage = physical * rate;
  const revenue = storage + n * fee,
    expense = physical * cost;
  const floor = Math.floor(storage / n),
    ceil = Math.ceil(storage / n);
  return (
    <section>
      <details className="model">
        <summary>
          Model customer and provider economics{" "}
          <small>Illustrative monthly scenario · independent of billing</small>
        </summary>
        <div className="inputs">
          {[
            "Organizations",
            "Shared GB",
            "Private GB each",
            "Price ¢ / GB",
            "Provider cost ¢ / GB",
            "Membership ¢ each",
          ].map((title, i) => (
            <label key={i}>
              {title}
              <input
                type="number"
                step="1"
                min={i === 0 ? 1 : 0}
                max={i === 0 ? 1000 : 100000}
                value={v[i]}
                onChange={(e) =>
                  change(
                    v.map((x, j) =>
                      i === j
                        ? Math.max(
                            i === 0 ? 1 : 0,
                            Math.min(
                              i === 0 ? 1000 : 100000,
                              Math.trunc(Number(e.target.value)),
                            ),
                          )
                        : x,
                    ),
                  )
                }
              />
            </label>
          ))}
        </div>
        <div className="pair">
          <div>
            <b>Customer monthly bill</b>
            <strong>
              {money(floor + fee)}
              {floor !== ceil ? " – " + money(ceil + fee) : ""}
            </strong>
            <p>
              {money((shared + privateGB) * rate + fee)} conventional, including
              the same membership. All customers save {money(retail - storage)}{" "}
              combined.
            </p>
          </div>
          <div>
            <b>Provider contribution</b>
            <strong>{money(revenue - expense)}</strong>
            <p>
              {money(revenue)} revenue less {money(expense)} physical storage
              cost. Excludes transfer, taxes, processing and overhead.
            </p>
          </div>
        </div>
        <footer>
          Each organization references the full shared dataset. Private sizes
          are equal. A one-cent range shows largest-remainder rounding.
        </footer>
      </details>
    </section>
  );
}

const stamp = (t) =>
  typeof t === "number"
    ? new Date(t * 1000).toISOString().slice(0, 19).replace("T", " ")
    : t.slice(0, 19).replace("T", " ");
export function PaymentEvidence({ d }) {
  return (
    <Card
      title="Payment confirmations"
      right={
        <span className="light">Gross sandbox amounts · invoice.paid</span>
      }
    >
      <Table
        empty="Payment confirmations appear after a signed invoice.paid event."
        head={["Received UTC", "Invoice", "Source", "Paid", "Event"]}
        rows={d.payments.map((h) => [
          stamp(h.at),
          <StripeLink id={h.invoice} />,
          d.bills.find((b) => b.invoice === h.invoice)?.org
            ? "Controlled · " +
              d.orgs.find(
                (o) =>
                  o.id === d.bills.find((b) => b.invoice === h.invoice).org,
              ).name
            : "Other sandbox invoice",
          h.paid == null ? "—" : money(h.paid),
          <StripeLink id={h.id} />,
        ])}
      />
    </Card>
  );
}
