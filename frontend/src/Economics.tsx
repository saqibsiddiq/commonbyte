import { reconciliation } from "./reconciliation";
import { useState } from "react";
import {
  ArrowRight,
  Check,
  Plus,
  LockKeyhole,
  Box,
  ChevronRight,
  Users,
  MousePointerClick,
} from "lucide-react";
import {
  Amount,
  bytes,
  Card,
  Empty,
  Org,
  Table,
  Tag,
  money,
  Savings,
  facts,
  Stats,
  Timeline,
} from "./ui";

// Each tile is one stored chunk. Use a bounded sample for larger namespaces.
function Tile({
  x,
  y,
  privateBlock = false,
  depth = 27,
  scale = 1,
  broken = false,
}) {
  return (
    <g
      transform={`translate(${x} ${y}) scale(${scale})`}
      className={broken ? "tile bad" : privateBlock ? "tile private" : "tile"}
    >
      <path
        d={`M-32 0 0 17 32 0v${depth}L0 ${17 + depth}l-32 -17Z`}
        fill="var(--left)"
      />
      <path d={`M0 17 32 0v${depth}L0 ${17 + depth}Z`} fill="var(--right)" />
      <path d="M-32 0 0 -17 32 0 0 17Z" fill="var(--top)" />
      <path
        d="M-31 0 0 16.5 31 0"
        fill="none"
        stroke="white"
        strokeOpacity=".5"
      />
    </g>
  );
}
function Sculpture({ chunks }) {
  const sorted = [...chunks]
    .sort((a, b) => Number(a.scope !== "public") - Number(b.scope !== "public"))
    .slice(0, 27);
  return (
    <svg
      className="sculpture"
      viewBox="0 0 278 210"
      role="img"
      aria-label={`Showing ${sorted.length} of ${chunks.length} physical chunks. Public in blue, private in slate.`}
    >
      <path
        d="M21 121 139 59 257 121 139 185Z"
        fill="var(--ghost)"
        transform="translate(0 10)"
      />
      {sorted.map((c, i) => {
        const a = i % 3,
          b = Math.floor(i / 3) % 3;
        return (
          <Tile
            key={c.scope + c.h}
            x={139 + (a - b) * 39}
            y={65 + (a + b) * 21 - Math.floor(i / 9) * 22}
            privateBlock={c.scope !== "public"}
            broken={!c.healthy}
            depth={32}
          />
        );
      })}
    </svg>
  );
}
export function Overview({ d, go, historyPanel }) {
  const { active, pub, logical, physical, standard, cost, shared, bad } =
    facts(d);
  const { pending, credits } = reconciliation(d);
  const rows = active.map((o) => [
    <Org o={o} />,
    bytes(o.logical),
    money(o.standard),
    <b>{money(o.allocated)}</b>,
    <span className="positive">{money(o.standard - o.allocated)}</span>,
  ]);
  return (
    <>
      <section className="summaryHero">
        <div className="overviewCost">
          <h2>Cooperative savings</h2>
          <Savings standard={standard} cost={cost} />
          {standard ? (
            <>
              {[
                ["Conventional", standard],
                ["CommonByte", cost],
              ].map(([label, value]: any) => (
                <div className="priceRail" key={label}>
                  <div>
                    {label}
                    <b>{money(value)}</b>
                  </div>
                  <div className="track">
                    <i style={{ width: (value / standard) * 100 + "%" }} />
                  </div>
                </div>
              ))}
              <small>
                Projected savings for a full window with current owners
              </small>
            </>
          ) : (
            <p>Join a sample dataset in Economics to compare storage costs.</p>
          )}
        </div>
        <div className="capacity">
          <div className="sculptureWrap">
            {d.chunks.length ? <Sculpture chunks={d.chunks} /> : <Box />}
            <div className="tileLegend">
              <span>{pub.length} public</span>
              <span>{d.chunks.length - pub.length} private</span>
            </div>
          </div>
          <div>
            <h2>Storage footprint</h2>
            <div className="sizePair">
              <small>Logical storage</small>
              <strong>{bytes(logical)}</strong>
              <small>Physical payload</small>
              <strong>{bytes(physical)}</strong>
              {logical > physical && (
                <small className="avoided">
                  {bytes(logical - physical)} avoided
                </small>
              )}
            </div>
            <small>
              {physical
                ? (logical / physical).toFixed(2) + "× deduplication"
                : "No stored chunks"}
            </small>
          </div>
        </div>
      </section>
      {bad.length > 0 && (
        <div className="alert" role="alert">
          {bad.length} damaged chunks. Downloads are blocked for affected files.
          <button onClick={() => go(5)}>Review incident</button>
        </div>
      )}
      <Stats
        items={[
          ["Active organizations", active.length],
          ["Shared public chunks", shared.length + " / " + pub.length],
          ["Outstanding statements", pending.length],
          [
            "Membership MRR",
            money(1900 * d.orgs.filter((o) => o.status === "active").length),
          ],
        ]}
      />
      {credits.length > 0 && (
        <div className="strip">
          <Tag warn>
            {credits.length} pending{" "}
            {credits.length === 1 ? "credit" : "credits"}
          </Tag>
          Included in outstanding statements
          <span />
          <button className="link" onClick={() => go(4)}>
            Review billing <ChevronRight />
          </button>
        </div>
      )}
      <Card
        title="Organization costs"
        right={
          <button className="link" onClick={() => go(1)}>
            Manage organizations <ArrowRight />
          </button>
        }
      >
        <Table
          head={[
            "Organization",
            "Logical size",
            "Conventional",
            "Allocated",
            "Savings",
          ]}
          rows={rows}
          empty="Add an organization’s sample files to see its costs."
        />
      </Card>
      <div className="pair">
        <Card
          title="Storage integrity"
          right={
            <button className="link" onClick={() => go(5)}>
              Trust center <ChevronRight />
            </button>
          }
        >
          <div className="pad">
            <Tag tone={bad.length ? "error" : ""}>
              {bad.length
                ? bad.length + " damaged chunks"
                : d.chunks.length
                  ? "No known faults"
                  : "No data"}
            </Tag>
            <p>
              {d.incidents.length
                ? d.incidents.length +
                  " recorded · Last detected " +
                  d.incidents[0].at.slice(0, 16).replace("T", " ") +
                  " UTC"
                : "No recorded integrity incidents"}
            </p>
          </div>
        </Card>
        <Card
          title="Settlement activity"
          right={
            <button className="link" onClick={() => go(4)}>
              Billing <ChevronRight />
            </button>
          }
        >
          <Timeline d={d} financial />
        </Card>
      </div>
      <Card title="Recent activity">
        <Timeline d={d} />
      </Card>
      {historyPanel}
    </>
  );
}

export function Switches({ d, act }) {
  return d.demo ? (
    <div className="switches" role="group" aria-label="Sample dataset owners">
      {d.orgs.map((o) => {
        const on = d.files.some((f) => f.org === o.id && f.scope === "public");
        return (
          <button
            key={o.id}
            aria-label={(on ? "− Remove " : "+ Join ") + o.name}
            aria-pressed={on}
            onClick={() => act(on ? "leave" : "join", { org: o.id })}
          >
            <span>{on ? <Check /> : <Plus />}</span>
            {o.name}
          </button>
        );
      })}
    </div>
  ) : null;
}
function Ownership({ d }) {
  const { pub } = facts(d);
  const owners = d.orgs.filter((o) => pub.some((c) => c.owners.includes(o.id)));
  const [key, pick] = useState("");
  const selected = pub.find((c) => c.h === key);
  const height = Math.max(296, owners.length * 78);
  const y = (i, n) => (height * (i + 0.5)) / n;
  return (
    <section className="ownership">
      <header>
        <h2>Shared ownership</h2>
        <small>
          <Users /> {owners.length} {owners.length === 1 ? "owner" : "owners"}
        </small>
      </header>
      {pub.length ? (
        <>
          <div className="graph">
            <svg
              role="group"
              aria-label="Orion-6.bin public chunk owners"
              viewBox={`0 0 540 ${height}`}
            >
              {pub.map((c, j) =>
                owners.map(
                  (o, i) =>
                    c.owners.includes(o.id) && (
                      <path
                        className="wire"
                        pathLength={1}
                        key={o.id + c.h}
                        d={`M197 ${y(i, owners.length)} C285 ${y(i, owners.length)},280 ${y(j, pub.length)}, 370 ${y(j, pub.length)}`}
                        stroke={o.color}
                        strokeWidth={selected === c ? 3 : 1.7}
                        opacity={selected ? (selected === c ? 1 : 0.08) : 0.55}
                        fill="none"
                      />
                    ),
                ),
              )}
              {owners.map((o, i) => {
                const privateCount = d.chunks.filter(
                  (c) => c.scope === o.id,
                ).length;
                return (
                  <g
                    key={o.id}
                    transform={`translate(3 ${y(i, owners.length) - 30})`}
                  >
                    <title>
                      {o.name} · {money(o.allocated)}
                    </title>
                    <rect
                      width="194"
                      height="60"
                      rx="10"
                      fill="var(--surface)"
                      stroke="var(--line)"
                    />
                    <rect
                      x="12"
                      y="13"
                      width="34"
                      height="34"
                      rx="9"
                      fill={o.color}
                    />
                    <text
                      x="29"
                      y="35"
                      textAnchor="middle"
                      fill="white"
                      fontSize="16"
                      fontWeight="600"
                    >
                      {o.name[0]}
                    </text>
                    <text
                      x="56"
                      y="26"
                      fontSize="15"
                      fontWeight="600"
                      fill="var(--ink)"
                    >
                      {o.name.length > 15 ? o.name.slice(0, 14) + "…" : o.name}
                    </text>
                    <text x="56" y="44" fontSize="13" fill="var(--muted)">
                      {privateCount} private
                    </text>
                    <circle
                      cx="194"
                      cy="30"
                      r="5"
                      fill={o.color}
                      stroke="white"
                      strokeWidth="2"
                    />
                  </g>
                );
              })}
              {pub.map((c, j) => {
                const toggle = () => pick(selected === c ? "" : c.h);
                return (
                  <g
                    className="node"
                    key={c.h}
                    role="button"
                    aria-label={"Inspect chunk " + c.h.slice(0, 8)}
                    tabIndex={0}
                    aria-pressed={selected === c}
                    onClick={toggle}
                    onKeyDown={(e) => {
                      if (e.key === " " || e.key === "Enter") {
                        e.preventDefault();
                        toggle();
                      }
                    }}
                    transform={`translate(370 ${y(j, pub.length)})`}
                  >
                    <rect width="166" y="-21" height="42" rx="9" />
                    <Tile x={21} y={-5} scale={0.47} broken={!c.healthy} />
                    <text
                      x="48"
                      y="5"
                      fontFamily="monospace"
                      fontSize="15"
                      fill="var(--ink)"
                    >
                      {c.h.slice(0, 8)}
                    </text>
                    <text x="135" y="5" fill="var(--blue)" fontSize="14">
                      {c.owners.length}×
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>
          <footer aria-live="polite">
            {selected ? (
              <>
                <code>{selected.h.slice(0, 12)}</code> · {bytes(selected.size)}{" "}
                · owners {selected.owners.join(", ")} ·{" "}
                {selected.healthy
                  ? money((d.rate * selected.size) / 65536) +
                    " per window before sharing"
                  : "Corrupt"}
                <button
                  className="link"
                  aria-label="Clear selection"
                  onClick={() => pick("")}
                >
                  Clear
                </button>
              </>
            ) : (
              <>
                <MousePointerClick />
                Select a blue chunk to inspect its owners and rate.
              </>
            )}
          </footer>
        </>
      ) : (
        <Empty>Choose an owner above to load Orion-6.bin.</Empty>
      )}
    </section>
  );
}
export function Economics({ d, act }) {
  const { active, standard, cost, logical, physical } = facts(d);
  const max = Math.max(1, ...active.map((o) => o.standard));
  return (
    <>
      <section className="econTop">
        <div className="costImpact">
          <small>Full-window savings</small>
          <Savings standard={standard} cost={cost} />
          <span className="sr">{money(standard - cost)} saved</span>
        </div>
        <div>
          <small>Conventional</small>
          <strong>
            <Amount value={standard} />
          </strong>
        </div>
        <ArrowRight />
        <div>
          <small>Allocated</small>
          <strong>
            <Amount value={cost} />
          </strong>
        </div>
        <div className="footprint">
          <small>{bytes(logical)} logical</small>
          <b>{bytes(physical)} physical</b>
          <small>{d.chunks.length} unique chunks</small>
        </div>
      </section>
      <Switches d={d} act={act} />
      <div className="pair visual">
        <Ownership d={d} />
        <section className="compare">
          <header>
            <h2>Cost per organization</h2>
          </header>
          <div className="legend">
            <span>Conventional</span>
            <span>CommonByte</span>
          </div>
          <div className="barList">
            {active.map((o) => (
              <div key={o.id} className="bars">
                <div className="barTitle">
                  <b>{o.name}</b>
                  <small>{money(o.standard - o.allocated)} saved</small>
                </div>
                {[o.standard, o.allocated].map((value, i) => (
                  <div className="bar" key={i}>
                    <div className="track">
                      <i style={{ width: (value * 100) / max + "%" }} />
                    </div>
                    <Amount value={value} />
                  </div>
                ))}
              </div>
            ))}
            {!active.length && <Empty>No storage charges yet.</Empty>}
          </div>
          <footer>
            <LockKeyhole />
            Private chunks stay in each owner’s namespace.
          </footer>
        </section>
      </div>
    </>
  );
}
