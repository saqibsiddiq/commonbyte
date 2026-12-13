# CommonByte

**Share the infrastructure. Share the savings. Verify every cent.**

CommonByte splits each approved public chunk's storage charge among distinct organizations. Private uploads stay in per-tenant namespaces. The operator can change ownership, advance time, verify signed usage, introduce real disk corruption and settle through a Stripe sandbox.

[Watch the animated demo (2 min 59 sec)](https://raw.githubusercontent.com/saqibsiddiq/commonbyte/main/demo/CommonByte-Animated.mp4) · [Captions](demo/CommonByte-Animated.srt) · [Product guide](demo/CommonByte-guide.pdf)

![Three customers sharing six public chunks](design-review/after/1-cooperative-economics-1440.png)

The [readiness report](PROGRESS.md) records three confirmed sandbox payments, including a decline followed by success and a storage integrity credit applied before finalization. Start with [the three-minute demo](DEMO.md).

## Local quick start

Run from the directory containing this Makefile. Tested with Python 3.14.10, Node 26.14, npm 12, GNU Make and Linux Chromium. Install Python with SQLite and venv support. A clean checkout creates .venv here. The Makefile reuses ../.venv when present. Override with VENV=.venv if desired.

```sh
git clone https://github.com/saqibsiddiq/commonbyte.git
cd commonbyte
make install
make start
```

Open the private URL printed in the terminal. The fragment authenticates the local operator and is removed from the address bar. Treat the link like a password. When the server is already running, use a second terminal.

```sh
cd commonbyte
make link
curl -fsS http://127.0.0.1:5173/api/health
make seed
```

The operator UI and API share port 5173. The first boot creates three empty organizations. Join individually in Cooperative economics for the incremental story or use make seed to load all three. Re-seeding restores sample bytes without changing closed windows. Use a fresh dedicated directory such as DATABASE_URL=sqlite:///data/rehearsal/common.db for another run. Set the same environment in every terminal. Never reuse a data directory with a different database, rate policy or Stripe account.

## Playwright browser testing

See [the design audit and screenshot matrix](DESIGN.md). Overview opens first. Choose **Explore economics** to change sample ownership or **Demo control room → Present demo** for the ten-step guide. Escape exits presentation mode.

Run these from commonbyte after make install. The Python Playwright version is pinned in backend/requirements.txt. Use system Chromium on PATH or run make browser-install once. The isolated runner uses a local socket on Linux.

| Command | Purpose |
|---|---|
| `make smoke` | Build the frontend, launch an isolated FastAPI server and headless Chromium, test the app, save screenshots and a trace, then stop both processes. |
| `make inspect` | Launch the same scenario with a visible browser and pause at the three-owner view in Playwright Inspector. Use Pick Locator or explore manually. Restore the three-owner view before resuming the remaining tests. |
| `make trace` | Open the latest trace locally to inspect actions, DOM snapshots, requests and console output. |
| `STRIPE_SECRET_KEY='' make test` | Run the backend suite offline. With a configured sandbox key, make test also creates an actual Stripe test customer and draft. |

The browser suite disables Stripe credentials, uses an ephemeral loopback port and a temporary database, and leaves the normal workspace untouched. It checks operator access, ownership costs, selection, presentation mode, mobile navigation, integrity, settlement, replay protection, sync and exact downloaded bytes. Console errors, failed HTTP responses and viewport overflow fail the run.

Inspect artifacts/playwright/ for the desktop, laptop, tablet and phone PNGs, trace.zip and a failure.png if a test fails. Traces may contain temporary operator tokens. The directory is Git-ignored. Use make showcase only for the separate read-only check against the configured rehearsal server.

## Configure Stripe

Install [Stripe CLI](https://docs.stripe.com/stripe-cli) on PATH or inside the Python environment. In a clean checkout, run the following.

```sh
cp -n .env.example .env
```

Set STRIPE_SECRET_KEY to a sandbox secret in .env. Keep it private. In terminal one run make listen. It writes the CLI webhook signing secret privately and forwards snapshot events. Start make start in terminal two after the listener reports ready. Use make seed in terminal three. Do not run two listeners or two servers on the same port.

The current rehearsal already has a temporary sandbox, server and listener. Use make link. Claim the sandbox before expiration with make claim, then follow [the Stripe runbook](STRIPE_INTEGRATION.md). Do not point an existing ledger at a different Stripe account.

For the optional auditor, run Ollama locally on port 11434 with qwen2.5:7b-instruct installed. The auditor shows deterministic evidence even when inference is unavailable. No external model API is used.

## Guide

- [Complete feature guide and auditor walkthrough](docs/FEATURE_GUIDE.md)

- [Demo and pitch](DEMO.md)
- [Hackathon submission and judge questions](docs/SUBMISSION.md)
- [Architecture, arithmetic and security](ARCHITECTURE.md)
- [Status and evidence](PROGRESS.md)

This is a single-process local prototype. Do not expose it publicly or use actual customer data. No live payment keys are accepted.

### Separate hackathon sandbox

For the configured rehearsal workspace, run `make hackathon-listen` first. Once ready, run `make hackathon` in another terminal. Use `make hackathon-link` to retrieve the private operator link for port 5188. Keep it off camera. The original `make start` workspace remains separate.

This profile uses Git-ignored `data/hackathon.env` with its own test secret, webhook secret and `DATABASE_URL=sqlite:///data/hackathon/common.db`. Keep each ledger paired with its original Stripe account. Check Billing → Atlas AI → Window 1 for the issued Credit Note. The native subscription preview models a renewal with cancellation disabled for the preview only.

### Local AI before a presentation

With Ollama running locally and `qwen2.5:7b-instruct` installed, `make hackathon` warms the model in the background using Atlas AI evidence from the latest closed window (Window 1 on a fresh workspace). The server starts immediately. The warm-up discards the response and never changes invoices, payments or ledger entries. The hackathon profile requests one hour of model residency after warm-up and after each question. Ordinary startup keeps Ollama's default behavior.

Check **Billing auditor → Qwen loaded** before presenting. The indicator reads Ollama's local model list. It does not guarantee response latency. If the model is unloaded or the laptop has been asleep, run `make warm-ai` from a second terminal in the project directory. This verifies a real structured model response without restarting CommonByte. Monitor memory usage, since other models or a runtime restart can cause early unloading.

For the verified credit example, choose **Atlas AI → Window 1 → Why was I credited? → Ask local AI**. If the model is unavailable, show the Integrity evidence and open the corresponding statement in Billing. Only describe a result as AI-selected when the selection label appears.
