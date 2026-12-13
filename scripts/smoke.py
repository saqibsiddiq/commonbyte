"""Isolated browser exercise and visual review. No calls to Stripe."""

import argparse
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from contextlib import contextmanager
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

OUTPUT = Path("artifacts/playwright")
DESKTOP = {"width": 1440, "height": 1000}
MOBILE = {"width": 390, "height": 844}


@contextmanager
def application():
    # Pass the bound socket to Uvicorn to avoid collisions with other test runs.
    with tempfile.TemporaryDirectory() as directory, socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        base = f"http://127.0.0.1:{listener.getsockname()[1]}"
        root = Path(directory)
        server = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "backend.main:app",
                "--fd",
                str(listener.fileno()),
                "--no-proxy-headers",
                "--log-level",
                "warning",
            ],
            pass_fds=(listener.fileno(),),
            env={
                **os.environ,
                "DATABASE_URL": "sqlite:///" + str(root / "db"),
                "STRIPE_SECRET_KEY": "",
                "STRIPE_PUBLISHABLE_KEY": "",
                "STRIPE_WEBHOOK_SECRET": "",
                "STRIPE_CURRENCY": "usd",
                "DEMO_MODE": "true",
                "STORAGE_CENTS": "100",
                "TRANSFER_CENTS": "1",
                "APP_BASE_URL": base,
            },
        )
        try:
            for _ in range(100):
                if server.poll() is not None:
                    raise RuntimeError("Test server exited during startup")
                try:
                    with urllib.request.urlopen(
                        base + "/api/health", timeout=1
                    ) as health:
                        if health.status == 200:
                            break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError("Timed out waiting for CommonByte")
            yield base, (root / "operator").read_bytes().hex()
        finally:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


def exercise(p, base, operator, inspect):
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    # Unauthorized API checks use the request context, outside the browser page.
    assert p.request.get(base + "/api/state").status == 403
    assert p.request.post(base + "/api/action/seed", data={}).status == 403
    p.on(
        "console",
        lambda m: (
            errors.append(str(m.location) + " " + m.text) if m.type == "error" else None
        ),
    )
    p.on(
        "response",
        lambda r: errors.append(f"{r.status} {r.url}") if r.status >= 400 else None,
    )

    def click(label):
        p.get_by_role("button", name=label, exact=True).click()

    def see(label):
        expect(p.get_by_text(label, exact=True).first).to_be_visible()

    def capture(name):
        p.evaluate("document.fonts.ready")
        p.evaluate("window.scrollTo(0,0)")
        overflow = p.evaluate(
            "document.documentElement.scrollWidth - window.innerWidth"
        )
        assert overflow <= 0, f"{name} overflows viewport by {overflow}px"
        if p.viewport_size["width"] <= 640:
            assert p.locator(".scroll").evaluate_all(
                "els=>els.every(el=>el.scrollWidth<=el.clientWidth+1)"
            ), f"Clipped table on {name}"
        p.screenshot(path=OUTPUT / (name + ".png"), animations="disabled")

    p.goto(base)
    expect(p.locator("h1")).to_have_text("CommonByte")
    capture("login")
    p.get_by_placeholder("Operator token").fill(operator)
    click("Open dashboard")
    expect(p.locator("h1")).to_have_text("Overview")
    # Simulate a transport error without interrupting the temporary server.
    p.evaluate("""() => {
      window.originalFetch = window.fetch
      window.fetch = () => Promise.reject(new TypeError("Offline"))
    }""")
    click("Refresh")
    see("Retry")
    expect(p.locator(".notice")).to_have_count(0)
    p.evaluate("() => { window.fetch = window.originalFetch }")
    click("Retry")
    expect(p.get_by_text("Retry", exact=True)).to_have_count(0)
    click("Explore economics")
    expect(p.locator("h1")).to_have_text("Cooperative economics")
    capture("empty")
    # Start tracing after login to keep the credential field out of DOM snapshots.
    p.context.tracing.start(screenshots=True, snapshots=True, sources=False)
    for name, amount in [
        ("Atlas AI", "$8.00"),
        ("Boreal Labs", "$5.00"),
        ("Cirrus Compute", "$4.00"),
    ]:
        click("+ Join " + name)
        expect(p.locator(".barList .bars").first.locator(".bar").last).to_contain_text(
            amount
        )
    p.locator(".notice").click()
    expect(p.locator(".costImpact")).to_contain_text("$12.00 saved")
    expect(p.locator(".footprint")).to_contain_text("9 unique chunks")
    capture("economics")
    if inspect:
        print(
            "Playwright Inspector ready. Resume to finish the automated flow.",
            flush=True,
        )
        p.pause()
    p.locator(".graph g[role=button]").first.focus()
    p.keyboard.press("Enter")
    expect(p.locator(".ownership footer")).to_contain_text("owners A, B, C")
    capture("selected-chunk")
    click("Clear selection")
    click("Presentation view")
    expect(p.locator("aside")).to_be_hidden()
    capture("presentation")
    p.keyboard.press("Escape")
    expect(p.locator("aside")).to_be_visible()
    p.locator(".model summary").click()
    p.get_by_label("Organizations", exact=True).fill("5")
    expect(p.locator(".model")).to_contain_text("$41.00")
    p.locator(".model summary").click()
    for name, width, height in [
        ("laptop", 1280, 800),
        ("tablet", 900, 920),
        ("mobile", 390, 844),
    ]:
        p.set_viewport_size({"width": width, "height": height})
        capture(name)
    for width, height in [(320, 568), (844, 390), (1050, 700)]:
        p.set_viewport_size({"width": width, "height": height})
        click("Toggle navigation")
        drawer = p.get_by_role("dialog", name="Navigation")
        expect(drawer).to_be_visible()
        drawer.evaluate("el => Promise.all(el.getAnimations().map(a => a.finished))")
        bounds = drawer.bounding_box()
        assert bounds["x"] == bounds["y"] == 0 and bounds["height"] == height
        assert bounds["width"] < width and drawer.evaluate(
            "el => el.scrollWidth <= el.clientWidth"
        )
        capture(f"navigation-{width}")
        if width == 1050:
            p.set_viewport_size({"width": 1051, "height": height})
            expect(p.locator("aside")).to_be_visible()
        else:
            p.keyboard.press("Escape")
            expect(p.get_by_role("button", name="Toggle navigation")).to_be_focused()
        expect(drawer).to_have_count(0)
    p.set_viewport_size(MOBILE)
    click("Toggle navigation")
    click("Storage explorer")
    expect(p.locator("h1")).to_have_text("Storage explorer")
    capture("mobile-storage")
    click("Toggle navigation")
    click("Cooperative economics")
    p.set_viewport_size(DESKTOP)
    click("Advance 25%")
    expect(p.locator(".strip")).to_contain_text("25% elapsed")
    click("Settle window")
    expect(p.get_by_role("dialog")).to_be_visible()
    p.keyboard.press("Escape")
    expect(p.get_by_role("dialog")).to_have_count(0)
    expect(p.get_by_role("button", name="Settle window")).to_be_focused()
    p.keyboard.press("Enter")
    click("Confirm")
    see("Window settled and signed ×")
    click("Demo control room")
    click("Replay usage")
    see("Duplicate rejected by ledger ×")
    click("Tamper receipt")
    see("Modified receipt rejected ×")
    click("Test +1¢ mismatch")
    see("Local +1¢ test · Invoice mismatch · finalization blocked ×")
    p.locator("select").select_option(index=1)
    click("Inject corruption")
    click("Confirm")
    expect(p.locator(".notice")).to_contain_text("Demo fault injected")
    click("Verify all files")
    see("3 files failed full reconstruction ×")
    capture("incident")
    click("Seed all")
    click("Verify all files")
    see("All files reconstructed and verified ×")
    click("Present demo")
    for idx in range(1, 11):
        see(f"Step {idx} of 10")
        if idx in (1, 5, 7, 10):
            capture(f"guide-{idx}")
        if idx < 10:
            click("Next")
    p.keyboard.press("Escape")
    for source in ["Overview", "Stripe monitor"]:
        p.locator("aside").get_by_role("button", name=source, exact=True).click()
        click("Review billing")
        expect(p.locator("h1")).to_have_text("Billing")
    p.locator(".statement").first.click()
    p.get_by_role("dialog").locator(".entries summary").first.click()
    capture("statement")
    p.keyboard.press("Escape")
    expect(p.get_by_role("dialog")).to_have_count(0)
    click("Organizations")
    click("Add organization")
    p.keyboard.press("Escape")
    for b, n in [(b"b", 128), (b"c", 64)]:
        p.locator("input[type=file]").first.set_input_files(
            {
                "name": "payload.bin",
                "mimeType": "application/octet-stream",
                "buffer": b"a" * 65536 + b * 65536,
            }
        )
        see(f"{n} KiB payload uploaded ×")
    for name in [
        "Billing auditor",
        "Stripe monitor",
        "Overview",
        "Storage explorer",
        "Billing",
        "Trust center",
        "Organizations",
        "Demo control room",
        "Cooperative economics",
    ]:
        click(name)
        expect(p.locator("h1")).to_have_text(name)
        if name == "Billing auditor":
            expect(p.locator(".finding").first).to_be_visible()
            click("Savings")
            click("+2")
            expect(p.locator(".auditFigures")).to_contain_text("$0.80")
            p.get_by_label("Billing question").fill("What if two owners join?")
            click("Ask local AI")
            expect(p.locator(".auditAnswer")).to_contain_text("2 additional")
            p.get_by_label("Billing question").fill("What about three more?")
            click("Ask local AI")
            expect(p.locator(".auditAnswer")).to_contain_text("3 additional")
            expect(p.locator(".auditAnswer")).to_contain_text("Earlier questions")
            click("Clear conversation")
            expect(p.locator(".auditAnswer")).to_have_count(0)
            click("Forecast")
            expect(p.locator(".auditFigures")).to_contain_text("Next window")
            click("Exceptions")
            expect(p.locator(".issue").first).to_be_visible()
            click("Compare")
            expect(p.locator(".auditBody")).to_contain_text("earlier statement")
            click("Savings")
        if name == "Storage explorer":
            p.get_by_label("Search files").fill("no-such-file")
            expect(p.locator(".empty").first).to_contain_text("No matches")
            p.get_by_label("Search files").fill("payload")
            p.get_by_label("Sort files").select_option("size")
            click("Reverse order")
            click("payload.bin")
            expect(p.get_by_role("dialog")).to_contain_text("Ordered manifest")
            capture("inspector")
            p.keyboard.press("Escape")
            p.get_by_label("Search files").clear()
            row = p.get_by_role("row").filter(has_text="payload.bin")
            with p.expect_download() as dl:
                row.get_by_role("button", name="Download").click()
            assert dl.value.path().read_bytes() == b"a" * 65536 + b"c" * 65536
        for device, viewport in [("desktop", DESKTOP), ("phone", MOBILE)]:
            p.set_viewport_size(viewport)
            capture(device + "-" + name.lower().replace(" ", "-"))
        p.set_viewport_size(DESKTOP)
    assert not errors, errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--inspect",
        action="store_true",
        help="Open Chromium and pause at the seeded economics view",
    )
    args = parser.parse_args()
    OUTPUT.mkdir(parents=True, exist_ok=True, mode=0o700)
    (OUTPUT / "failure.png").unlink(missing_ok=True)
    with application() as (base, operator), sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=shutil.which("chromium"),
            headless=not args.inspect,
            args=["--disable-dev-shm-usage"],
        )
        context = browser.new_context(viewport=DESKTOP, reduced_motion="reduce")
        p = context.new_page()
        p.set_default_timeout(7000)
        try:
            exercise(p, base, operator, args.inspect)
        except Exception:
            if not p.is_closed():
                p.screenshot(
                    path=OUTPUT / "failure.png",
                    mask=[p.locator("input[type=password]")],
                )
            raise
        finally:
            context.tracing.stop(path=OUTPUT / "trace.zip")
            browser.close()
    print(f"Browser smoke passed · screenshots and trace in {OUTPUT}")


if __name__ == "__main__":
    main()
