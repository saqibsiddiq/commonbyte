import { useState, useEffect, useRef, useId } from "react";
import { X, ArrowDownRight, ChevronDown } from "lucide-react";
export {
  colors,
  money,
  bytes,
  sum,
  time,
  Tag,
  Empty,
  Card,
  Table,
  Metrics,
  Org,
  StripeLink,
};
const colors = ["var(--blue)", "var(--teal)", "var(--copper)", "var(--slate)"];
const money = (n: number) =>
  (n < 0 ? "−" : "") +
  "$" +
  Math.floor(Math.abs(n) / 100) +
  "." +
  String(Math.abs(n) % 100).padStart(2, "0");
const bytes = (n) =>
  n >= 1024
    ? (n / 1024).toLocaleString("en-US", { maximumFractionDigits: 2 }) + " KiB"
    : n + " B";
const sum = (xs, k) => xs.reduce((a, b) => a + b[k], 0);
const time = (t) => t.slice(11, 19) + " UTC";
function Tag({ children, warn = false, tone = "" }) {
  return <span className={"tag " + (warn ? "warn" : tone)}>{children}</span>;
}
function Empty({ children }) {
  return <p className="empty">{children}</p>;
}
function Card({ title, children, right = null as any, cls = "" }) {
  return (
    <section className={cls}>
      <header>
        <h2>{title}</h2>
        {right}
      </header>
      {children}
    </section>
  );
}
function Table({ head, rows, empty = "No records yet" }) {
  return rows.length ? (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {head.map((h) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, j) => (
            <tr key={j}>
              {r.map((v, k) => (
                <td key={k} data-label={head[k]}>
                  <div>{v}</div>
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  ) : (
    <Empty>{empty}</Empty>
  );
}
function Metrics({ data }) {
  return (
    <div className="metrics">
      {data.map(([title, value, sub, Icon]) => (
        <section key={title}>
          <div>
            <Icon size={16} />
            {title}
          </div>
          <strong>{value}</strong>
          <small>{sub}</small>
        </section>
      ))}
    </div>
  );
}
function Org({ o }) {
  return (
    <span className="org">
      <b
        style={{
          background: "color-mix(in srgb," + o.color + " 10%,white)",
          color: o.color,
        }}
      >
        {o.name[0]}
      </b>
      {o.name}
    </span>
  );
}
function StripeLink({ id }) {
  if (!id) return <>—</>;
  const category = {
    cus: "customers",
    in: "invoices",
    sub: "subscriptions",
    prod: "products",
    price: "prices",
    evt: "events",
    pi: "payments",
    ch: "payments",
    bmet: "billing/meters",
    cn: "credit_notes",
    cs: "checkout/sessions",
  }[id.split("_")[0]];
  const label = (
    <code title={id}>
      {id.length > 26 ? id.slice(0, 13) + "…" + id.slice(-7) : id}
    </code>
  );
  return category ? (
    <a
      href={
        "https://dashboard.stripe.com/test/" +
        category +
        "/" +
        encodeURIComponent(id)
      }
      target="_blank"
      rel="noreferrer"
    >
      {label} ↗
    </a>
  ) : (
    label
  );
}

export function Modal({ title, close, children, sheet = false }) {
  const ref = useRef<HTMLDialogElement>(null),
    id = useId();
  useEffect(() => {
    const el = ref.current!,
      trigger = document.activeElement as HTMLElement;
    el.showModal();
    return () => {
      el.close();
      trigger?.focus();
    };
  }, []);
  return (
    <dialog
      ref={ref}
      aria-labelledby={id}
      className={sheet ? "sheet" : ""}
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <div className="dialogInner">
        <header>
          <h2 id={id}>{title}</h2>
          <button className="icon" aria-label="Close dialog" onClick={close}>
            <X />
          </button>
        </header>
        {children}
      </div>
    </dialog>
  );
}

export function Amount({ value }: { value: number }) {
  const [display, set] = useState(value);
  useEffect(() => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
      set(value);
      return;
    }
    const from = display,
      start = performance.now();
    let id = 0;
    function frame(t: number) {
      const elapsed = Math.min(1, Math.max(0, (t - start) / 350));
      set(Math.round(from + (value - from) * (1 - (1 - elapsed) ** 3)));
      if (elapsed < 1) id = requestAnimationFrame(frame);
    }
    id = requestAnimationFrame(frame);
    return () => cancelAnimationFrame(id);
  }, [value]);
  return <span aria-label={money(value)}>{money(display)}</span>;
}
export function Savings({ standard, cost }) {
  return (
    <div className="savings">
      <strong>
        <Amount value={standard - cost} />
      </strong>
      {standard > 0 && (
        <span className="delta">
          <ArrowDownRight />
          {(((standard - cost) * 100) / standard).toFixed(1)}%
        </span>
      )}
    </div>
  );
}
export function Stats({ items }) {
  return (
    <div className="stats">
      {items.map(([name, value, note]) => (
        <div key={name}>
          <small>{name}</small>
          <strong>{value}</strong>
          {note && <small>{note}</small>}
        </div>
      ))}
    </div>
  );
}
export function Tabs({ values, value, choose }) {
  return (
    <div className="tabs">
      {values.map((t) => (
        <button key={t} aria-pressed={value === t} onClick={() => choose(t)}>
          {t}
        </button>
      ))}
    </div>
  );
}
export function Select({ label, value, change, options }) {
  return (
    <label className="select">
      <select
        aria-label={label}
        value={value}
        onChange={(e) => change(e.target.value)}
      >
        {options.map(([k, v]) => (
          <option key={k} value={k}>
            {v}
          </option>
        ))}
      </select>
      <ChevronDown />
    </label>
  );
}
export function facts(d) {
  const active = d.orgs.filter((o) => o.logical),
    pub = d.chunks.filter((x) => x.scope === "public");
  const logical = sum(active, "logical"),
    physical = sum(d.chunks, "size");
  const standard = sum(active, "standard"),
    cost = sum(active, "allocated");
  return {
    active,
    pub,
    logical,
    physical,
    standard,
    cost,
    shared: pub.filter((x) => x.owners.length > 1),
    bad: d.chunks.filter((c) => !c.healthy),
  };
}
export function Timeline({ d, financial = false }) {
  const entries = financial
    ? [
        ...d.activity.filter(
          (a) =>
            /settled|credit|Stripe|rejected|Integrity/i.test(a.msg) &&
            !a.msg.startsWith("Stripe · "),
        ),
        ...d.hooks.map((h) => ({ msg: h.type, at: h.at })),
      ].sort((a, b) => b.at.localeCompare(a.at))
    : d.activity;
  return (
    <div className="timeline">
      {entries.slice(0, 7).map((a, j) => (
        <div key={j}>
          <i />
          {a.msg}
          <small>{time(a.at)}</small>
        </div>
      ))}
      {!entries.length && (
        <Empty>Events appear here after the first settlement.</Empty>
      )}
    </div>
  );
}
