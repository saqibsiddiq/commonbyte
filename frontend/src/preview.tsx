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

function Preview() {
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
            reset((n) => n + 1);
          }}
        >
          <RotateCcw />
          Reset
        </button>
      </div>
      <div className="previewLead">
        <small>Interactive demo · Sample data</small>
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
      <div className="previewNote">
        <p>
          These sample projections use $1 per 64 KiB chunk per window. Changes
          stay in this tab. The full walkthrough covers uploads, local AI and
          Stripe sandbox payments.
        </p>
        <a className="button" href="./demo.mp4">
          <PlayCircle />
          Watch demo · 2:59
        </a>
      </div>
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<Preview />);
