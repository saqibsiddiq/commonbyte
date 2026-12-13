import { useState } from "react";
import { createRoot } from "react-dom/client";
import { RotateCcw, PlayCircle } from "lucide-react";
import "@fontsource-variable/inter";
import "./style.css";
import "./economics.css";
import "./preview.css";
import { Economics } from "./Economics";
import { EconomicsModel } from "./Extras";
import { colors, money } from "./ui";
import scenarios from "./scenarios.json";

import { StorageLab, ReceiptLab, Settlement } from "./Labs";
const pages = ["Pricing", "Storage", "Receipts", "Stripe & AI"];
function Welcome() {
  const [entered, enter] = useState(false);
  if (entered) return <Preview />;
  return (
    <main className="gate">
      <div className="gateBrand">
        <img src="./icon.svg" width="36" height="36" alt="" />
        CommonByte
      </div>
      <div className="gatePaper">
        <div className="gateLabel">Live browser demo</div>
        <h1>Before you explore CommonByte</h1>
        <p>
          Try shared pricing, deduplicate a file and verify a signed receipt
          right in your browser. Your files stay on this device. The Stripe and
          AI walkthrough shows recorded results.
        </p>
        <div className="gateProof">
          <h2>The full application runs locally</h2>
          <ul>
            <li>Real file storage and deduplication</li>
            <li>Dynamic usage-based pricing</li>
            <li>Stripe sandbox payments and subscriptions</li>
            <li>Payment failure recovery and credit notes</li>
            <li>Signed webhook verification</li>
            <li>Storage corruption detection and compensation</li>
            <li>AI-powered billing analysis</li>
          </ul>
          <p>
            In our Stripe sandbox, a declined <b>$4.00</b> payment succeeded on
            retry. A signed webhook confirmed payment. After we damaged one
            shared block, CommonByte blocked three downloads and issued a{" "}
            <b>$0.34 Stripe Credit Note</b> for Atlas.
          </p>
          <p>
            We also reconciled <b>150 metered units</b> with a{" "}
            <b>$20.50 renewal preview</b> including membership.
          </p>
        </div>
        <div className="gateChoices">
          <button
            className="primary"
            onClick={() => {
              window.scrollTo(0, 0);
              enter(true);
            }}
          >
            Okay, continue to browser demo
          </button>
          <a
            href="https://github.com/saqibsiddiq/commonbyte#local-quick-start"
            target="_blank"
            rel="noopener noreferrer"
          >
            Run the full app locally ↗
          </a>
        </div>
      </div>
    </main>
  );
}

function Preview() {
  const [tab, choose] = useState(0);
  const [mask, setMask] = useState(7);
  const [revision, reset] = useState(0);
  const sample = scenarios[mask];
  const orgs = sample.orgs.map((org, i) => ({ ...org, color: colors[i] }));
  const files = orgs
    .filter((o) => o.logical)
    .map((o) => ({ org: o.id, scope: "public" }));
  const data = { ...sample, orgs, files, demo: true };
  function toggle(op, { org }) {
    const bit = 1 << orgs.findIndex((o) => o.id === org);
    setMask((m) => (op === "join" ? m | bit : m & ~bit));
  }
  return (
    <main className="preview page3">
      <div className="previewNav">
        <b>
          <img src="./icon.svg" alt="" width="32" />
          CommonByte
        </b>
        <a href="https://github.com/saqibsiddiq/commonbyte">GitHub</a>
        <button
          onClick={() => {
            setMask(7);
            choose(0);
            reset((n) => n + 1);
          }}
        >
          <RotateCcw />
          Reset
        </button>
      </div>
      <div className="labNav" role="group" aria-label="Explore CommonByte">
        {pages.map((s, n) => (
          <button key={s} aria-pressed={tab === n} onClick={() => choose(n)}>
            {s}
          </button>
        ))}
      </div>
      <div key={revision}>
        <div hidden={tab !== 0}>
          <div className="previewLead">
            <small>
              Interactive demo · $1 per 64 KiB block per sample window
            </small>
            <h1>Share the dataset. Split the cost.</h1>
            <p aria-live="polite">
              {mask & 1 ? (
                <>
                  Atlas AI pays <b>{money(orgs[0].allocated)}</b> per window.{" "}
                  {mask === 7
                    ? "Select Cirrus Compute below to see what happens when a team leaves."
                    : "Add " +
                      (!(mask & 2) ? "Boreal Labs" : "Cirrus Compute") +
                      " below to lower Atlas’s share."}
                </>
              ) : (
                "Select Atlas AI below to see its share of the storage bill."
              )}
            </p>
          </div>
          <fieldset key={revision} aria-label="Explore cooperative pricing">
            <Economics d={data} act={toggle} />
            <EconomicsModel />
          </fieldset>
        </div>
        <div hidden={tab !== 1}>
          <StorageLab />
        </div>
        <div hidden={tab !== 2}>
          <ReceiptLab />
        </div>
        {tab === 3 && <Settlement />}
      </div>
      <div className="previewNote">
        <p>
          Sample pricing and local browser experiments. See Stripe & AI for
          recorded sandbox results.
        </p>
        <a className="button" href="./demo.mp4">
          <PlayCircle />
          Watch demo · 2:59
        </a>
      </div>
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<Welcome />);
