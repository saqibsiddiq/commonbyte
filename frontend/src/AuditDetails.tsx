import { useState } from "react";
import { money, StripeLink, Table, Tag, Tabs } from "./ui";

export const topics = ["Compare", "Exceptions", "Savings", "Forecast"];
export const topicFor = (key: string) =>
  ({
    comparison: 0,
    anomalies: 1,
    pending: 1,
    sharing: 2,
    optimization: 2,
    eligibility: 2,
    forecast: 3,
  })[key];
const categories = {
  shared: "Public storage",
  private: "Private storage",
  transfer: "Transfer",
  sla: "Integrity credits",
};
const delta = (n: number) => (n > 0 ? "+" : "") + money(n);

function WindowDetails({ item }) {
  return (
    <details className="auditWindow">
      <summary>
        Window {item.w} · {item.entries.length} signed entries · {item.status}
      </summary>
      <p>
        {item.invoice && <StripeLink id={item.invoice} />}{" "}
        {item.verified != null && (
          <> Last verified net {money(item.verified)}</>
        )}
      </p>
      {item.intervals.map((s) => (
        <p key={s.start}>
          {s.start}–{s.end}% · {s.chunks} public chunks{" "}
          {s.chunks > 0 && " · owners per chunk " + s.owners.join(", ")}
        </p>
      ))}
      <Table
        head={["Receipt ID", "Category", "Amount"]}
        rows={item.entries.map((e) => [
          <code>{e.id}</code>,
          categories[e.kind],
          money(e.cents),
        ])}
      />
    </details>
  );
}
function Compare({ r, selected }) {
  if (!r.comparison) return <p>{r.facts.comparison}</p>;
  const { previous: a, selected: b } = r.comparison;
  return (
    <>
      {selected !== "comparison" && <p>{r.facts.comparison}</p>}
      <Table
        head={["Signed charges", "Window " + a.w, "Window " + b.w, "Change"]}
        rows={[
          ...Object.entries(categories).map(([k, label]) => [
            label,
            money(a.totals[k]),
            money(b.totals[k]),
            delta(b.totals[k] - a.totals[k]),
          ]),
          [
            <b>Ledger net</b>,
            <b>{money(a.net)}</b>,
            <b>{money(b.net)}</b>,
            <b>{delta(r.comparison.delta)}</b>,
          ],
        ]}
      />
      <WindowDetails item={b} />
      <WindowDetails item={a} />
    </>
  );
}
function Savings({ r, selected }) {
  const [n, setN] = useState((r.additional ?? 1) - 1);
  const scenario = r.scenario;
  if (!scenario)
    return (
      <>
        <Tag warn>Estimate unavailable</Tag>
        <p>
          {selected === "eligibility"
            ? "Only healthy, approved public blocks qualify. Private uploads are always excluded."
            : r.facts.eligibility}
        </p>
      </>
    );
  const option = scenario.options[n];
  return (
    <>
      <div className="actions">
        <b>Additional Orion owners</b>
        {scenario.options.map((o, j) => (
          <button
            key={j}
            aria-pressed={j === n}
            className={j === n ? "primary" : ""}
            onClick={() => setN(j)}
          >
            +{o.additional}
          </button>
        ))}
      </div>
      <div className="auditFigures" aria-live="polite">
        <div>
          <small>Current allocation</small>
          <strong>{money(scenario.current)}</strong>
        </div>
        <div>
          <small>With sharing</small>
          <strong>{money(option.future)}</strong>
        </div>
        <div>
          <small>Potential savings</small>
          <strong>{money(option.savings)}</strong>
        </div>
      </div>
      <p>
        All six public blocks and the Orion manifest passed hash checks. This
        full-window estimate assumes additional owners join. Private files stay
        isolated. Membership and transfer are separate.
      </p>
      <details>
        <summary>Verified public SHA-256</summary>
        <code>{scenario.digest}</code>
      </details>
    </>
  );
}
function Forecast({ r }) {
  const f = r.forecast;
  return (
    <>
      <div className="auditFigures">
        <div>
          <small>
            Open window {f.w} · {f.elapsed}% elapsed
          </small>
          <strong>{money(f.current)}</strong>
        </div>
        <div>
          <small>Next window</small>
          <strong>{money(f.future)}</strong>
        </div>
        <div>
          <small>Estimated change</small>
          <strong>{delta(f.future - f.current)}</strong>
        </div>
      </div>
      <Table
        head={["Resource", "Open estimate", "Next estimate"]}
        rows={[
          ["Storage", money(f.storage), money(f.baseline)],
          ["Transfer", money(f.incurred), money(f.typical)],
        ]}
      />
      <p>
        Open storage includes elapsed usage and current ownership for the
        remaining time. Transfer includes bytes received so far. Next-window
        transfer uses{" "}
        {f.samples
          ? "the mean of " + f.samples + " recent billed windows"
          : "zero because there is no history"}
        . Membership and future credits are excluded.
      </p>
    </>
  );
}
export function AuditDetails({ report: r, tab, choose, selected }) {
  return (
    <section className="auditDetails">
      <Tabs
        values={topics}
        value={topics[tab]}
        choose={(v) => choose(topics.indexOf(v))}
      />
      <div className="auditBody">
        {tab === 0 ? (
          <Compare r={r} selected={selected} />
        ) : tab === 1 ? (
          <>
            <small>Window {r.w} and account-level subscription checks</small>
            {r.issues.length ? (
              r.issues.map((x, j) => (
                <div key={j} className="issue">
                  <Tag warn={x.state !== "Recovered"}>{x.state}</Tag>
                  <div>
                    {x.detail}
                    {x.ref && (
                      <div>
                        <StripeLink id={x.ref} />
                      </div>
                    )}
                  </div>
                </div>
              ))
            ) : (
              <p>{r.facts.anomalies}</p>
            )}
          </>
        ) : tab === 2 ? (
          <Savings key={r.at} r={r} selected={selected} />
        ) : (
          <Forecast r={r} />
        )}
      </div>
    </section>
  );
}
