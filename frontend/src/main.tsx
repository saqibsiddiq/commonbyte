import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  LayoutDashboard,
  Building2,
  HardDrive,
  Network,
  ReceiptText,
  ShieldCheck,
  SlidersHorizontal,
  ChevronRight,
  Plus,
  ArrowUpRight,
  Clock3,
  PanelLeft,
  ArrowRight,
  Activity,
  LockKeyhole,
  Maximize2,
  Minimize2,
  Play,
  X,
  LoaderCircle,
  RefreshCw,
  ChartNoAxesCombined,
} from "lucide-react";
import "@fontsource-variable/inter";
import "./style.css";
import "./economics.css";
import { Economics, Overview, Switches } from "./Economics";
import { token, request, post } from "./api";

const pages = [
  "Overview",
  "Organizations",
  "Storage explorer",
  "Cooperative economics",
  "Billing",
  "Trust center",
  "Demo control room",
  "Stripe monitor",
  "Billing auditor",
];
const icons = [
  LayoutDashboard,
  Building2,
  HardDrive,
  Network,
  ReceiptText,
  ShieldCheck,
  SlidersHorizontal,
  Activity,
  ChartNoAxesCombined,
];

import {
  Modal,
  colors,
  Table,
  Card,
  Org,
  Empty,
  money,
  sum,
  bytes,
  Tag,
  Timeline,
  Select,
} from "./ui";
import { Billing, Trust, InvoiceList } from "./Finance";
import { Storage, Organizations, Guide } from "./Workspace";
import { Monitor, Auditor, EconomicsModel } from "./Extras";
function App() {
  const [d, set] = useState<any>(),
    [page, setPage] = useState(0),
    [busy, work] = useState(false),
    [notice, tell] = useState(""),
    [menu, toggle] = useState(false),
    [confirming, confirmAction] = useState<any>(),
    [error, fail] = useState(""),
    [connection, disconnected] = useState(""),
    [ready, mark] = useState(!token() && !location.hash),
    [present, display] = useState(false),
    [block, choose] = useState(""),
    [added, show] = useState(false),
    [secret, showSecret] = useState("");
  function go(next: number) {
    setPage(next);
    toggle(false);
    tell("");
    fail("");
    window.scrollTo(0, 0);
    requestAnimationFrame(() => document.querySelector("h1")?.focus());
  }
  useEffect(() => {
    if (!notice) return;
    const id = setTimeout(() => tell(""), 6000);
    return () => clearTimeout(id);
  }, [notice]);
  async function refresh() {
    try {
      set(await request());
      disconnected("");
      return true;
    } catch (e: any) {
      disconnected(e.message);
    } finally {
      mark(true);
    }
  }
  useEffect(() => {
    const close = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !document.querySelector("dialog[open]")) {
        display(false);
        toggle(false);
      }
    };
    window.addEventListener("keydown", close);
    const compact = matchMedia("(max-width: 1050px)");
    const closeDrawer = () => toggle(false);
    compact.addEventListener("change", closeDrawer);
    const t = location.hash.slice(1);
    if (t) {
      sessionStorage.setItem("cb", t);
      history.replaceState(null, "", "/");
    }
    if (token()) refresh();
    const timer = setInterval(() => token() && refresh(), 6000);
    return () => {
      compact.removeEventListener("change", closeDrawer);
      clearInterval(timer);
      window.removeEventListener("keydown", close);
    };
  }, []);
  async function run(fn) {
    work(true);
    fail("");
    tell("");
    try {
      const r = await fn();
      if (r?.token) {
        show(false);
        showSecret(r.token);
      }
      if (r?.url?.startsWith("https://checkout.stripe.com/"))
        location.assign(r.url);
      tell(
        r?.message ??
          (r?.sent != null
            ? bytes(r.sent) + " payload uploaded"
            : "Operation complete"),
      );
    } catch (e: any) {
      fail(e.message);
    } finally {
      await refresh();
      work(false);
    }
  }
  const execute = (op, x) =>
    run(async () => {
      const r = await post(op, x);
      if (op === "join" || op === "leave")
        r.message =
          (d.orgs.find((o) => o.id === x.org)?.name || x.org) +
          (op === "join" ? " joined Orion-6" : " left Orion-6");
      return r;
    });
  function act(op: string, x: any = {}) {
    const name = d.orgs.find((o) => o.id === x.org)?.name;
    const prompts = {
      settle: [
        "Settle window " + x.w + "?",
        "This closes the remaining interval and permanently signs its charges. Stripe synchronization is separate.",
      ],
      corrupt: [
        "Damage sample storage?",
        "This changes one public block on disk. Verification can create permanent ledger credits.",
      ],
      delete: [
        "Remove " + x.name + "?",
        "This removes the reference for " +
          name +
          " and discards unreferenced chunks.",
      ],
      finalize: [
        "Finalize invoice?",
        "Stripe will finalize the verified draft for " +
          name +
          " in sandbox mode.",
      ],
      invoice: [
        "Synchronize statement?",
        "This can create a sandbox invoice, adjustment or Credit Note for " +
          name +
          " in window " +
          x.w +
          ".",
      ],
      meter: [
        "Submit metered usage?",
        "Send settled resource quantities to Stripe for " + name + ".",
      ],
      checkout: [
        "Open Stripe Checkout?",
        "Continue to sandbox Checkout for " + name + ".",
      ],
      customer: [
        "Create Stripe customer?",
        "Link " + name + " to a new sandbox customer.",
      ],
    }[op];
    if (prompts) {
      confirmAction({ op, x, prompts });
      return;
    }
    return execute(op, x);
  }
  if (!ready)
    return (
      <div role="status" className="loading">
        Opening workspace…
      </div>
    );
  if (!d)
    return (
      <form
        className="login"
        onSubmit={(e) => {
          e.preventDefault();
          sessionStorage.setItem(
            "cb",
            String(new FormData(e.currentTarget).get("token")),
          );
          fail("");
          refresh();
        }}
      >
        <img src="/icon.svg" width="40" alt="" />
        <h1>CommonByte</h1>
        <p>Local operator access</p>
        <input
          type="password"
          name="token"
          placeholder="Operator token"
          required
        />
        <button className="primary">
          Open dashboard <ArrowRight />
        </button>
        <small>Use the local link from make start.</small>
        {connection && <p role="alert">{connection}</p>}
      </form>
    );
  const orgs = d.orgs.map((o, i) => ({ ...o, color: colors[i % 4] })),
    org = (i) => orgs.find((o) => o.id === i);
  const data = { ...d, orgs },
    c = d.clock,
    pub = d.chunks.filter((x) => x.scope === "public");
  const balanced = d.windows.every((w) => w.physical === w.allocated);
  const btn = (label, op, x = {}, primary = false) => (
    <button
      className={primary ? "primary" : ""}
      disabled={busy}
      onClick={() => act(op, x)}
    >
      {label}
    </button>
  );
  const advance = btn("Advance " + Math.min(25, 100 - c.t) + "%", "advance", {
    ticks: Math.min(25, 100 - c.t),
  });
  const settle = btn("Settle window", "settle", { w: c.w }, true);
  const controls = (
    <div className="actions">
      {d.demo && c.t < 100 && advance}
      {settle}
    </div>
  );
  const join = (o) => {
    const on = d.files.some((f) => f.org === o.id && f.scope === "public");
    return (
      <button
        key={o.id}
        onClick={() => act(on ? "leave" : "join", { org: o.id })}
      >
        {on ? "− Remove" : "+ Join"} {o.name}
      </button>
    );
  };
  const historyPanel = (
    <Card
      title="Settled windows"
      right={
        d.windows.length > 0 && (
          <Tag warn={!balanced}>{balanced ? "Balanced" : "Mismatch"}</Tag>
        )
      }
    >
      <Table
        head={[
          "Window",
          "Closed UTC",
          "Physical cost",
          "Allocated",
          "Segments",
        ]}
        rows={d.windows.map((w) => [
          "#" + w.w,
          w.at.slice(0, 19),
          money(w.physical),
          money(w.allocated),
          <details>
            <summary>Inspect</summary>
            {d.segments
              .filter((s) => s.w === w.w)
              .map((s) => (
                <div key={s.start}>
                  {s.start}–{s.end}% · {JSON.parse(s.snapshot).length} chunks ·{" "}
                  {Array.from(
                    new Set(JSON.parse(s.snapshot).flatMap((x) => x.owners)),
                  ).join(", ")}
                </div>
              ))}
          </details>,
        ])}
      />
    </Card>
  );
  const ledger = (
    <Card title="Signed ledger" right={<a href="/api/key">Public key ↓</a>}>
      <Table
        head={[
          "Window",
          "Customer",
          "Entry",
          "Resource",
          "Amount",
          "MeterProof",
        ]}
        rows={d.ledger.map((e) => [
          "#" + e.w,
          org(e.org).name,
          e.kind,
          <code>{e.resource.slice(0, 17)}</code>,
          money(e.cents),
          <details>
            <summary>{e.valid ? "✓ Valid receipt" : "Invalid"}</summary>
            <pre>
              {JSON.stringify(
                { receipt: e.receipt, signature: e.sig },
                null,
                2,
              )}
            </pre>
          </details>,
        ])}
      />
    </Card>
  );
  const attacks = (
    <div className="actions">
      {btn("Replay usage", "replay")}
      {btn("Tamper receipt", "tamper")}
      {btn("Test +1¢ mismatch", "mismatch")}
    </div>
  );
  const verify = btn("Verify all files", "verify");
  const addForm = added && (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        act("add", Object.fromEntries(new FormData(e.currentTarget)));
      }}
    >
      <input
        aria-label="Organization name"
        maxLength={60}
        name="name"
        required
        placeholder="Company name"
      />
      <label>
        Country
        <select aria-label="Country" name="country">
          {"US CA GB DE FR SG AU".split(" ").map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
      </label>
      <label>
        Settlement mode
        <select aria-label="Settlement mode" name="mode">
          <option value="controlled">Controlled invoices</option>
          <option value="native">Native subscription</option>
        </select>
      </label>
      <button disabled={busy} className="primary">
        Create
      </button>
    </form>
  );

  const sidebar = (
    <>
      <div className="brand">
        <img src="/icon.svg" alt="" width="30" />
        CommonByte
      </div>
      {[0, 3, 1, 2, 4, 7, 8, 5, 6].map((i) => {
        const Icon = icons[i];
        return (
          <React.Fragment key={i}>
            {i === 0 && <label>Workspace</label>}
            {i === 4 && <label>Finance & trust</label>}
            {i === 6 && <hr />}
            <button
              aria-current={page === i ? "page" : undefined}
              onClick={() => go(i)}
              className={page === i ? "active" : ""}
            >
              <Icon />
              {pages[i]}
            </button>
          </React.Fragment>
        );
      })}
      <div className="bottom">
        <button
          onClick={() => {
            sessionStorage.removeItem("cb");
            location.reload();
          }}
          title="Lock workspace"
        >
          <span>CB</span>
          <div>
            Local operator
            <small>{d.demo ? "Demo workspace" : "Local workspace"}</small>
          </div>
          <LockKeyhole />
        </button>
      </div>
    </>
  );
  return (
    <div className={"shell " + (present ? "present " : "") + "page" + page}>
      <aside>{sidebar}</aside>
      {menu && (
        <Modal title="Navigation" close={() => toggle(false)}>
          <div className="drawer">{sidebar}</div>
        </Modal>
      )}
      <main>
        <nav>
          <button
            className="mobile icon"
            aria-label="Toggle navigation"
            aria-expanded={menu}
            onClick={() => toggle(true)}
          >
            <PanelLeft />
          </button>
          <div className="navTitle">
            {present ? "CommonByte" : d.demo ? "Demo workspace" : "Workspace"}
          </div>
          <ChevronRight />
          <span>Window {c.w}</span>
          <span className="spacer" />
          <Tag>{d.stripe ? "Stripe sandbox" : "Stripe offline"}</Tag>
          <button
            className="icon presentToggle"
            aria-label={present ? "Exit presentation" : "Presentation view"}
            title={present ? "Exit presentation (Esc)" : "Presentation view"}
            onClick={() => display(!present)}
          >
            {present ? <Minimize2 /> : <Maximize2 />}
          </button>
          <button
            className="icon"
            aria-label="Refresh"
            title="Refresh data"
            onClick={async () => {
              fail("");
              if (await refresh()) tell("Refresh complete");
            }}
          >
            <RefreshCw />
          </button>
        </nav>
        <article>
          <div className="title">
            <h1 tabIndex={-1}>{pages[page]}</h1>
            {page === 0 ? (
              <button className="primary" onClick={() => go(3)}>
                Explore economics <ArrowRight />
              </button>
            ) : page === 1 ? (
              <button className="primary" onClick={() => show(true)}>
                <Plus />
                Add organization
              </button>
            ) : page === 2 || page === 5 ? (
              verify
            ) : page === 3 ? (
              controls
            ) : page === 4 ? (
              <button onClick={() => go(7)}>
                Stripe monitor <ArrowUpRight />
              </button>
            ) : page === 6 && d.demo ? (
              <button onClick={() => display(!present)}>
                {present ? (
                  "Exit guide"
                ) : (
                  <>
                    <Play />
                    Present demo
                  </>
                )}
              </button>
            ) : null}
          </div>
          {notice && (
            <button
              aria-live="polite"
              className="notice"
              onClick={() => tell("")}
            >
              {notice} ×
            </button>
          )}
          {connection && (
            <div className="alert" role="alert">
              Showing the last loaded workspace. Refresh failed ({connection}).{" "}
              <button onClick={refresh}>Retry</button>
            </div>
          )}
          {error && !added && (
            <div className="alert" role="alert">
              {error}
              <button
                className="icon"
                aria-label="Dismiss error"
                onClick={() => fail("")}
              >
                <X />
              </button>
            </div>
          )}
          <fieldset disabled={busy} aria-busy={busy}>
            {busy && (
              <div className="loading" role="status">
                <LoaderCircle />
                Processing…
              </div>
            )}
            {page === 0 && (
              <Overview d={data} go={go} historyPanel={historyPanel} />
            )}
            {page === 1 && (
              <Organizations d={data} run={run} btn={btn} join={join} />
            )}
            {page === 2 && <Storage d={data} act={act} run={run} go={go} />}
            {page === 3 && (
              <>
                <div className="strip window">
                  <Clock3 /> Demo window #{c.w}
                  <progress aria-label="Elapsed window" value={c.t} max="100" />
                  {c.t}% elapsed
                  <small>{money(d.rate)} per 64 KiB · full-window rates</small>
                </div>
                <Economics d={data} act={act} />
                <Card
                  title="Allocation breakdown"
                  right={<small>Storage only · USD</small>}
                >
                  <Table
                    head={[
                      "Organization",
                      "Conventional",
                      "Allocated",
                      "Savings",
                      "This window estimate",
                      "Public / private chunks",
                    ]}
                    rows={orgs.map((o) => [
                      <Org o={o} />,
                      money(o.standard),
                      <b>{money(o.allocated)}</b>,
                      money(o.standard - o.allocated),
                      money(o.projected),
                      [
                        pub.filter((x) => x.owners.includes(o.id)).length,
                        d.chunks.filter((x) => x.scope === o.id).length,
                      ].join(" / "),
                    ])}
                  />
                  <footer>
                    Storage only · {money(sum(orgs, "allocated"))} allocated
                    across {d.chunks.length} chunks · {money(d.rate)} per 64 KiB
                  </footer>
                </Card>
                <EconomicsModel />
                {historyPanel}
              </>
            )}

            {page === 4 && (
              <Billing
                d={data}
                act={act}
                controls={controls}
                ledger={ledger}
                go={go}
              />
            )}
            {page === 5 && <Trust d={data} ledger={ledger} attacks={attacks} />}
            {page === 7 && <Monitor d={data} go={go} />}
            {page === 8 && <Auditor d={data} />}
            {page === 6 &&
              (!d.demo ? (
                <Empty>Demo disabled</Empty>
              ) : present ? (
                <Guide
                  d={data}
                  act={act}
                  display={display}
                  controls={controls}
                  verify={verify}
                  attacks={attacks}
                  go={go}
                />
              ) : (
                <>
                  <section className="demoPanel">
                    <header>
                      <h2>
                        Window {c.w} · {c.t}% elapsed
                      </h2>
                      {controls}
                    </header>
                    <div className="lab">
                      <h3>Sample ownership</h3>
                      <div className="actions">
                        <button onClick={() => act("seed")}>Seed all</button>
                        <Switches d={data} act={act} />
                      </div>
                    </div>
                    <div className="lab">
                      <h3>Challenge settlement</h3>
                      {attacks}
                    </div>
                    <div className="lab">
                      <h3>Storage integrity</h3>
                      <div className="actions">
                        <Select
                          label="Sample chunk"
                          value={block}
                          change={choose}
                          options={[
                            ["", "Choose sample chunk"],
                            ...pub.map((x) => [x.h, x.h.slice(0, 16)]),
                          ]}
                        />
                        <button
                          disabled={!block}
                          onClick={() => act("corrupt", { id: block })}
                        >
                          Inject corruption
                        </button>
                        {verify}
                      </div>
                    </div>
                    <footer>
                      Verification applies eligible ledger credits. Seed all
                      restores sample bytes. Stripe timestamps use real time.
                    </footer>
                  </section>
                  <Card
                    title="Financial timeline"
                    right={
                      <button className="link" onClick={() => go(7)}>
                        Webhook events <ArrowRight />
                      </button>
                    }
                  >
                    <Timeline d={d} financial />
                  </Card>
                  <InvoiceList d={data} act={act} />
                </>
              ))}
          </fieldset>
        </article>
      </main>
      {added && (
        <Modal
          title="Add organization"
          close={() => {
            show(false);
            fail("");
          }}
        >
          <div className="pad">
            <p>The settlement mode is permanent for this organization.</p>
            {addForm}
            {error && <p role="alert">{error}</p>}
          </div>
        </Modal>
      )}
      {secret && (
        <Modal title="Save your tenant token" close={() => showSecret("")}>
          <div className="pad">
            <p>This access token is shown only once. Store it privately.</p>
            <pre>{secret}</pre>
          </div>
        </Modal>
      )}
      {confirming && (
        <Modal title={confirming.prompts[0]} close={() => confirmAction(null)}>
          <div className="pad">
            <p>{confirming.prompts[1]}</p>
            <div className="actions">
              <button onClick={() => confirmAction(null)}>Cancel</button>
              <button
                className="primary"
                onClick={() => {
                  execute(confirming.op, confirming.x);
                  confirmAction(null);
                }}
              >
                Confirm
              </button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
