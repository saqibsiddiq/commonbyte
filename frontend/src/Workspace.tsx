import { useState } from "react";
import {
  FileBox,
  Search,
  Download,
  Trash2,
  LockKeyhole,
  Globe,
  ChevronRight,
  Upload,
  ArrowUpDown,
  ArrowRight,
  ArrowLeft,
} from "lucide-react";
import {
  Card,
  Modal,
  Tag,
  Timeline,
  Org,
  Table,
  Select,
  Tabs,
  bytes,
  money,
  sum,
  facts,
  StripeLink,
} from "./ui";
import { download, upload } from "./api";
import { Economics } from "./Economics";
import { PaymentEvidence } from "./Extras";
import { InvoiceList } from "./Finance";

export function Storage({ d, act, run, go }) {
  const [term, search] = useState(""),
    [scope, filter] = useState("All files"),
    [order, sort] = useState("name"),
    [asc, reverse] = useState(true),
    [id, open] = useState(""),
    [owner, pick] = useState("");
  const org = (f) => d.orgs.find((o) => o.id === f.org);
  const chunks = (f) =>
    f.manifest.map((h) =>
      d.chunks.find((c) => c.h === h && c.scope === f.scope),
    );
  const healthy = (f) => chunks(f).every((c) => c?.healthy);
  const list = d.files.filter(
    (f) =>
      (!owner || owner === f.org) &&
      (scope === "All files" ||
        (scope === "Public") === (f.scope === "public")) &&
      [f.name, f.hash, org(f).name, ...f.manifest]
        .join(" ")
        .toLowerCase()
        .includes(term.toLowerCase()),
  );
  const key = (f) =>
    order === "org"
      ? org(f).name
      : order === "chunks"
        ? f.manifest.length
        : f[order];
  list.sort(
    (a, b) =>
      String(key(a)).localeCompare(String(key(b)), undefined, {
        numeric: true,
      }) * (asc ? 1 : -1),
  );
  const selected = d.files.find((f) => f.id === id);
  const actions = (f) => (
    <div className="actions">
      <button
        className="icon"
        aria-label="Download"
        title="Download verified file"
        onClick={() => run(() => download(f))}
      >
        <Download />
      </button>
      <button
        className="icon"
        aria-label="Delete"
        title="Remove this reference"
        onClick={() => {
          open("");
          act("delete", { org: f.org, id: f.id, name: f.name });
        }}
      >
        <Trash2 />
      </button>
    </div>
  );
  return (
    <>
      <section>
        <header>
          <Tabs
            values={["All files", "Public", "Private"]}
            value={scope}
            choose={filter}
          />
          <button onClick={() => go(1)}>
            <Upload />
            Sync a file
          </button>
        </header>
        <div className="toolbar">
          <label className="search">
            <Search />
            <input
              aria-label="Search files"
              placeholder="Name, organization or hash"
              value={term}
              onChange={(e) => search(e.target.value)}
            />
          </label>
          <Select
            label="Filter organization"
            value={owner}
            change={pick}
            options={[
              ["", "All organizations"],
              ...d.orgs.map((o) => [o.id, o.name]),
            ]}
          />
          <Select
            label="Sort files"
            value={order}
            change={sort}
            options={[
              ["name", "File name"],
              ["org", "Organization"],
              ["size", "File size"],
              ["chunks", "Chunks"],
            ]}
          />
          <button
            className="icon"
            aria-label="Reverse order"
            title={asc ? "Ascending" : "Descending"}
            onClick={() => reverse(!asc)}
          >
            <ArrowUpDown />
          </button>
        </div>
        <Table
          head={[
            "File",
            "Organization",
            "Namespace",
            "Size",
            "Chunks",
            "Integrity",
            "Actions",
          ]}
          empty={
            term || scope !== "All files" || owner
              ? "No matches. Try a different name or scope."
              : "No files yet. Sync a private file or join Orion-6."
          }
          rows={list.map((f) => [
            <button className="file" onClick={() => open(f.id)}>
              <FileBox />
              {f.name}
              <ChevronRight />
            </button>,
            <Org o={org(f)} />,
            <span className="inline">
              {f.scope === "public" ? (
                <>
                  <Globe />
                  Public
                </>
              ) : (
                <>
                  <LockKeyhole />
                  Private
                </>
              )}
            </span>,
            bytes(f.size),
            f.manifest.length,
            <Tag tone={healthy(f) ? "" : "error"}>
              {healthy(f) ? "No known faults" : "Corrupt"}
            </Tag>,
            actions(f),
          ])}
        />
        <footer>
          {list.length} of {d.files.length} files · {bytes(d.ingress)}{" "}
          incremental transfer received
        </footer>
      </section>
      <details className="fold">
        <summary>Physical chunks · {d.chunks.length}</summary>
        <Table
          head={["Scope", "SHA-256", "Size", "Owners", "Health"]}
          rows={d.chunks.map((c) => [
            c.scope,
            <code>{c.h}</code>,
            bytes(c.size),
            c.owners.join(", "),
            c.healthy ? "Healthy" : "Corrupt",
          ])}
        />
      </details>
      {selected && (
        <Modal sheet close={() => open("")} title={selected.name}>
          <div className="sheetBody">
            <Org o={org(selected)} />
            <p>
              {selected.scope === "public"
                ? "Public dataset"
                : "Private namespace"}{" "}
              · {bytes(selected.size)}
            </p>
            <h3>File SHA-256</h3>
            <code>{selected.hash}</code>
            <h3>Ordered manifest</h3>
            <p>
              Chunks are read in this order to reconstruct the file. Owners
              count distinct organizations.
            </p>
            {chunks(selected).map((c, j) => (
              <details key={j}>
                <summary>
                  #{j + 1} · {bytes(c.size)} · {c.owners.length} owners ·{" "}
                  {c.healthy ? "Healthy" : "Corrupt"}
                </summary>
                <code>{c.h}</code>
                <p>
                  {c.owners
                    .map((i) => d.orgs.find((o) => o.id === i).name)
                    .join(", ")}
                </p>
              </details>
            ))}
            {actions(selected)}
          </div>
        </Modal>
      )}
    </>
  );
}

export function Organizations({ d, join, btn, run }) {
  return (
    <Card
      title="Customer directory"
      right={<small>{d.orgs.length} organizations</small>}
    >
      {d.orgs.map((o) => (
        <div className="directory" key={o.id}>
          <div>
            <Org o={o} />
            <small>
              {o.country} · {o.mode} billing
            </small>
          </div>
          <div>
            <b>{money(o.projected)}</b>
            <small>{bytes(o.logical)} · projected storage</small>
          </div>
          <div>
            {o.customer ? <StripeLink id={o.customer} /> : "No Stripe customer"}
            <small>
              {o.status || "No subscription"}{" "}
              {o.sub && <StripeLink id={o.sub} />}
            </small>
          </div>
          <div className="actions">
            {d.demo && join(o)}
            <label className="button upload">
              <Upload /> Private sync
              <input
                type="file"
                aria-label={"Upload to " + o.name}
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) run(() => upload(o.id, f, d.chunkSize));
                  e.target.value = "";
                }}
              />
            </label>
            {!o.customer && btn("Link Stripe", "customer", { org: o.id })}
            {o.sub
              ? btn("Preview", "preview", { org: o.id })
              : btn("Checkout", "checkout", { org: o.id })}
          </div>
        </div>
      ))}
      <footer>
        Private sync replaces the file with the same name. Only missing chunks
        are uploaded. Limit 16 MiB.
      </footer>
    </Card>
  );
}
const chapters = [
  "Start with one customer",
  "Share the dataset",
  "Inspect deduplication",
  "Compare storage charges",
  "Check the storage budget",
  "Reject a duplicate",
  "Detect a damaged chunk",
  "Review compensation",
  "Settle through Stripe",
  "Confirm the payment",
];
export function Guide({ d, act, attacks, controls, verify, go, display }) {
  const [step, move] = useState(0),
    [block, choose] = useState("");
  const { pub, standard, cost, physical, logical, bad } = facts(d);
  const w = d.windows[0],
    credits = d.ledger.filter((e) => e.kind === "sla" && e.w === w?.w);
  const prompts = [
    "Select Atlas AI alone. Sample membership changes only future storage costs.",
    "Add Boreal Labs, then Cirrus Compute. Each organization keeps its own private adapter, if present.",
    bytes(logical) +
      " logical storage occupies " +
      bytes(physical) +
      " on disk. Inspect any public block.",
    money(standard) +
      " conventional storage becomes " +
      money(cost) +
      " at current ownership.",
    "Settle once to freeze the current window, then inspect the closed totals.",
    "Replay an accepted entry. A uniqueness constraint should reject it.",
    "Choose a sample block, inject a fault, then verify all files.",
    "Inspect bounded ledger credits. Restore samples and verify the files again.",
    "Open a statement, create a draft, check its net, then finalize and use the hosted sandbox page.",
    "Confirm the signed payment event for the matching invoice in Stripe monitor.",
  ];
  const jump = (i) => {
    move(i);
    window.scrollTo(0, 0);
  };
  return (
    <>
      <section className="guide">
        <header>
          <small>Step {step + 1} of 10</small>
          <div className="actions">
            <button disabled={!step} onClick={() => jump(step - 1)}>
              <ArrowLeft />
              Back
            </button>
            <button className="primary" onClick={() => jump((step + 1) % 10)}>
              {step === 9 ? "Restart guide" : "Next"}
              <ArrowRight />
            </button>
          </div>
        </header>
        <div className="steps">
          {chapters.map((title, j) => (
            <button
              key={j}
              title={title}
              aria-label={title}
              aria-current={j === step ? "step" : undefined}
              onClick={() => jump(j)}
            />
          ))}
        </div>
        <h2>{chapters[step]}</h2>
        <p>{prompts[step]}</p>
      </section>
      {step < 4 ? (
        <Economics d={d} act={act} />
      ) : step === 4 ? (
        <Card title="Conservation" right={controls}>
          <div className="pad">
            {w
              ? "Window " +
                w.w +
                " · " +
                money(w.physical) +
                " physical · " +
                money(w.allocated) +
                " allocated"
              : "No closed windows yet"}
          </div>
        </Card>
      ) : step === 5 ? (
        <div>{attacks}</div>
      ) : step === 6 || step === 7 ? (
        <Card title={step === 6 ? "Reconstruction" : "Local credits"}>
          <div className="pad">
            <b>
              {bad.length} unhealthy chunks · {money(-sum(credits, "cents"))}{" "}
              ledger credits in latest closed window
            </b>
            <div className="actions">
              {step === 6 ? (
                <>
                  <Select
                    label="Sample chunk"
                    value={block}
                    change={choose}
                    options={[
                      ["", "Choose sample chunk"],
                      ...pub.map((c) => [c.h, c.h.slice(0, 16)]),
                    ]}
                  />
                  <button
                    disabled={!block}
                    onClick={() => act("corrupt", { id: block })}
                  >
                    Inject corruption
                  </button>
                </>
              ) : (
                <button onClick={() => act("seed")}>Seed all</button>
              )}
              {verify}
            </div>
          </div>
        </Card>
      ) : step === 9 ? (
        <PaymentEvidence d={d} />
      ) : (
        <InvoiceList d={d} act={act} />
      )}
      <Card
        title="Financial timeline"
        right={
          <button
            className="link"
            onClick={() => {
              display(false);
              go(7);
            }}
          >
            Stripe monitor <ArrowRight />
          </button>
        }
      >
        <Timeline d={d} financial />
      </Card>
    </>
  );
}
