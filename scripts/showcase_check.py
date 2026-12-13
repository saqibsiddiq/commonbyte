"""Read-only browser checks against the seeded demo after real sandbox settlement."""

import shutil

from playwright.sync_api import expect, sync_playwright

from backend import db

db.init()
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    p = browser.new_page(viewport={"width": 1440, "height": 1000})
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.goto("http://127.0.0.1:5173")
    p.evaluate("t=>sessionStorage.setItem('cb',t)", db.operator)
    p.reload()
    p.set_default_timeout(6000)

    def click(name):
        p.get_by_role("button", name=name, exact=True).click()

    click("Cooperative economics")
    p.locator(".model summary").click()
    p.get_by_label("Organizations", exact=True).fill("5")
    expect(p.locator(".model")).to_contain_text("$41.00")
    click("Stripe monitor")
    expect(p.get_by_text("$6.66", exact=True)).to_be_visible()
    p.screenshot(path="/tmp/cb-monitor.png")
    click("Signed events")
    p.get_by_label("Filter evidence").fill("invoice.payment_failed")
    expect(p.get_by_text("invoice.payment_failed", exact=True).first).to_be_visible()
    p.get_by_label("Filter evidence").fill("")
    click("Reconciliation")
    expect(p.get_by_text("Matched", exact=True).first).to_be_visible()
    click("Billing auditor")
    expect(p.locator(".finding").first).to_be_visible()
    click("Ask local AI")
    expect(p.locator(".auditAnswer")).to_contain_text("saving $0.50", timeout=55000)
    expect(p.get_by_role("alert")).to_have_count(0)
    p.screenshot(path="/tmp/cb-audit.png")
    p.set_viewport_size({"width": 390, "height": 844})
    assert p.evaluate("document.body.scrollWidth") <= 390
    assert not errors, errors
    print("Live evidence, reconciliation, AI and scenario checks passed")
    browser.close()
