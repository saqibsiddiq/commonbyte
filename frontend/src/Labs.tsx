import { useRef, useState } from "react";
import proof from "./proof.json";
import { bytes, money } from "./ui";
import {
  ShieldCheck,
  HardDrive,
  CircleDollarSign,
  PlayCircle,
} from "lucide-react";

const hex = (s: string) =>
  Uint8Array.from(s.match(/../g)!, (v) => parseInt(v, 16));
const digest = async (b: Uint8Array<ArrayBuffer>) =>
  Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", b)), (n) =>
    n.toString(16).padStart(2, "0"),
  ).join("");
const size = 65536;
const fixture = () =>
  Uint8Array.from(
    { length: size * 6 },
    (_, i) => ((i % 251) + Math.floor(i / size)) % 256,
  );

export function StorageLab() {
  const [busy, setBusy] = useState(false),
    [info, show] = useState<any>(null),
    [error, fail] = useState("");
  const store = useRef(new Map<string, Uint8Array<ArrayBuffer>>());
  const source = useRef(new Uint8Array(0));
  const manifest = useRef<string[]>([]);
  async function run(mode: string, file?: File) {
    if (busy) return;
    setBusy(true);
    fail("");
    try {
      if (mode === "load") {
        if (file && (!file.size || file.size > 16 * 1024 ** 2))
          throw Error("Choose a nonempty file up to 16 MiB.");
        const data = file
          ? new Uint8Array(await file.arrayBuffer())
          : fixture();
        const map = new Map(),
          ids: string[] = [];
        for (let i = 0; i < data.length; i += size) {
          const block = data.slice(i, i + size),
            id = await digest(block);
          ids.push(id);
          if (!map.has(id)) map.set(id, block);
        }
        source.current = data;
        store.current = map;
        manifest.current = ids;
      }
      const id = manifest.current[0],
        map = store.current;
      if (mode === "break") map.get(id)![0] ^= 1;
      if (mode === "restore") map.set(id, source.current.slice(0, size));
      const blocks = manifest.current.map((h) => map.get(h)!);
      const valid = (
        await Promise.all(
          blocks.map(async (b, i) => (await digest(b)) === manifest.current[i]),
        )
      ).every(Boolean);
      const copies =
        mode === "load" ? 1 : info.copies + (mode === "copy" ? 1 : 0);
      show({
        name: mode === "load" ? file?.name || "Sample dataset" : info.name,
        valid,
        copies,
        logical: source.current.length * copies,
        physical: [...map.values()].reduce((sum, b) => sum + b.length, 0),
        count: map.size,
        id,
      });
    } catch (e) {
      fail(
        e instanceof Error ? e.message : "Verification failed. Please retry.",
      );
      show(null);
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="demoLab">
      <h2>
        <HardDrive />
        Test storage in your browser
      </h2>
      <p>
        Use a sample or choose a file up to 16 MiB. This isolated experiment
        keeps bytes in memory on your device. Reset clears the experiment.
      </p>
      <div className="labActions">
        <button disabled={busy} className="primary" onClick={() => run("load")}>
          Load sample
        </button>
        <label>
          Choose local file{" "}
          <input
            type="file"
            disabled={busy}
            onChange={(e) => {
              const f = e.target.files?.[0];
              e.target.value = "";
              if (f) run("load", f);
            }}
          />
        </label>
      </div>
      {error && <p role="alert">{error}</p>}
      {info && (
        <>
          <div className="labStats">
            <div>
              Logical size<b>{bytes(info.logical)}</b>
            </div>
            <div>
              Unique payload<b>{bytes(info.physical)}</b>
            </div>
            <div>
              Bytes avoided<b>{bytes(info.logical - info.physical)}</b>
            </div>
          </div>
          <p>
            {info.name} · {info.copies} references · {info.count} unique blocks
            · First SHA-256 prefix <code>{info.id.slice(0, 12)}</code>
          </p>
          <p role="status" className={info.valid ? "pass" : "fail"}>
            {info.valid
              ? "Verified · All blocks match their manifest."
              : "Hash mismatch · All references to the damaged block are affected."}
          </p>
          <div className="labActions">
            <button
              className="primary"
              disabled={busy || !info.valid}
              onClick={() => run("copy")}
            >
              Add duplicate
            </button>
            <button
              disabled={busy}
              onClick={() => run(info.valid ? "break" : "restore")}
            >
              {info.valid ? "Corrupt one byte" : "Restore and verify"}
            </button>
          </div>
        </>
      )}
      <p>
        Each copy references the same 64 KiB blocks. Try adding a duplicate,
        changing one byte, then restoring it. These figures exclude the original
        file kept for recovery.
      </p>
    </section>
  );
}

export function ReceiptLab() {
  const [status, set] = useState(""),
    [busy, working] = useState(false);
  const seen = useRef(new Set<string>());
  const receipt = JSON.parse(proof.message);
  async function verify(tamper: boolean) {
    working(true);
    try {
      const key = await crypto.subtle.importKey(
        "raw",
        hex(proof.key),
        "Ed25519",
        false,
        ["verify"],
      );
      const message = tamper
        ? JSON.stringify({ ...receipt, cents: receipt.cents + 1 })
        : proof.message;
      const ok = await crypto.subtle.verify(
        "Ed25519",
        key,
        hex(proof.signature),
        new TextEncoder().encode(message),
      );
      if (!ok) set("Rejected · The signed amount does not match.");
      else if (seen.current.has(receipt.id))
        set("Replay rejected · This receipt was already counted in this tab.");
      else {
        seen.current.add(receipt.id);
        set(
          "Verified · Receipt counted once. Try verifying again to test replay protection.",
        );
      }
    } catch {
      set(
        "This browser could not verify Ed25519. Try a recent Chrome, Firefox or Safari.",
      );
    } finally {
      working(false);
    }
  }
  const [half, change] = useState(50);
  return (
    <section className="demoLab">
      <h2>
        <ShieldCheck />
        Verify a signed charge
      </h2>
      <p>
        CommonByte signed this sample receipt for one shared block using a
        disposable Ed25519 key. Your browser verifies the signature locally. Try
        adding one cent or submitting the same receipt twice.
      </p>
      <div className="labStats">
        <div>
          Atlas AI · Window 1<b>{money(receipt.cents)}</b>
        </div>
        <div>
          Public block<b>{receipt.resource.slice(7, 19)}</b>
        </div>
        <div>
          Receipt ID<b>{receipt.id.slice(0, 12)}</b>
        </div>
      </div>
      <div className="labActions">
        <button
          disabled={busy}
          className="primary"
          onClick={() => verify(false)}
        >
          Verify receipt
        </button>
        <button disabled={busy} onClick={() => verify(true)}>
          Add 1¢ and verify
        </button>
      </div>
      <p
        role="status"
        className={status.startsWith("Verified") ? "pass" : "fail"}
      >
        {status}
      </p>
      <hr />
      <h2>When did the third team join?</h2>
      <p>
        Atlas pays the $5 rate until Cirrus joins and the $4 rate afterward.
        Move the slider to change the timing in this separate sample window.
      </p>
      <label>
        Cirrus joins at {half}%{" "}
        <input
          aria-label="Join time"
          type="range"
          value={half}
          onChange={(e) => change(+e.target.value)}
        />
      </label>
      <p>
        Atlas pays <strong>{money(400 + half)}</strong> for this window. Earlier
        usage keeps its original price.
      </p>
    </section>
  );
}

export function Settlement() {
  const video = useRef<HTMLVideoElement>(null);
  const [problem, warn] = useState(false);
  function jump(t: number) {
    const v = video.current!;
    v.currentTime = t;
    v.play().catch(() => warn(true));
  }
  return (
    <section className="demoLab">
      <h2>
        <CircleDollarSign />
        Stripe sandbox results
      </h2>
      <p>
        Recorded test payments from the full application. No payment is
        initiated here. Select a chapter to see the workflow.
      </p>
      <div className="labStats">
        <div>
          Atlas · Paid after retry<b>$4.00</b>
        </div>
        <div>
          Credit Note · Balance credit<b>−$0.34</b>
        </div>
        <div>
          Atlas · Net cost<b>$3.66</b>
        </div>
      </div>
      <div className="film">
        <video
          controls
          playsInline
          preload="metadata"
          ref={video}
          src="./demo.mp4"
          onError={() => warn(true)}
        />
        <div>
          {[
            [0, "Full walkthrough"],
            [106, "Invoice reconciliation"],
            [112.5, "Decline and retry"],
            [118.5, "Corruption and credit"],
            [143.2, "Metered renewal preview"],
            [150, "AI billing auditor"],
          ].map(([t, s]) => (
            <button key={t} onClick={() => jump(Number(t))}>
              <PlayCircle />
              {s}
            </button>
          ))}
        </div>
      </div>
      {problem && <a href="./demo.mp4">Open video directly</a>}
      <p>
        Signed webhook events confirmed payments. Boreal paid $2.66 after a
        draft adjustment. A separate native subscription recorded 150 shared
        units and a $20.50 renewal preview. That renewal was never collected.
      </p>
    </section>
  );
}
