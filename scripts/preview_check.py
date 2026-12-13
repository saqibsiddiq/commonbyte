"""Smoke test the deployed interactive demo or a supplied preview URL."""

import shutil
import sys
from playwright.sync_api import sync_playwright, expect

url = sys.argv[1] if len(sys.argv) > 1 else "https://saqibsiddiq.github.io/commonbyte/"
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=shutil.which("chromium"))
    for width in [1366, 390, 320]:
        page = b.new_page(viewport=dict(width=width, height=900))
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda e: print(e.text[:120]) if e.type == "error" else None)
        print(page.goto(url).status, errors)
        page.set_default_timeout(4000)
        gate = page.get_by_role("button", name="Okay, continue to browser demo")
        expect(gate).to_be_visible()
        expect(page.locator(".gateProof li")).to_have_count(7)
        expect(page.locator(".previewLead")).to_have_count(0)
        expect(page.locator(".gateProof")).to_contain_text("$0.34 Stripe Credit Note")
        assert page.evaluate("document.documentElement.scrollWidth") <= width
        gate.click()
        page.locator(".previewLead").wait_for()
        assert "$4.00" in page.locator(".previewLead").inner_text()
        for i, amt in [(2, "$5.00"), (1, "$8.00"), (2, "$5.00"), (1, "$4.00")]:
            page.locator(".switches button").nth(i).click()
            assert amt in page.locator(".previewLead").inner_text()
        page.locator(".node").first.click()
        assert "A, B, C" in page.locator(".ownership footer").inner_text()
        page.locator("summary").click()
        page.locator("input").first.fill("4")
        assert "$44.00" in page.locator(".model").inner_text()
        assert page.evaluate("document.documentElement.scrollWidth") <= width
        page.get_by_text("Reset", exact=True).click()
        assert "$4.00" in page.locator(".previewLead").inner_text()

        def click(t):
            page.get_by_role("button", name=t, exact=True).click()

        def fit():
            assert page.evaluate("document.documentElement.scrollWidth") <= width

        click("Storage")
        click("Load sample")
        click("Add duplicate")
        page.get_by_text("768 KiB", exact=True).first.wait_for()
        click("Corrupt one byte")
        page.get_by_text("Hash mismatch", exact=False).wait_for()
        click("Restore and verify")
        page.get_by_text("Verified · All", exact=False).wait_for()
        page.locator("input[type=file]").set_input_files(
            dict(
                name="test.bin",
                mimeType="application/octet-stream",
                buffer=b"a" * 131072,
            )
        )
        page.get_by_text("test.bin", exact=False).wait_for()
        assert "64 KiB" in page.locator(".labStats").first.inner_text()
        fit()
        click("Receipts")
        click("Add 1¢ and verify")
        page.get_by_text("Rejected · The", exact=False).wait_for()
        click("Verify receipt")
        page.get_by_text("Verified · Receipt", exact=False).wait_for()
        click("Verify receipt")
        page.get_by_text("Replay rejected", exact=False).wait_for()
        page.get_by_role("slider").press("End")
        assert "$5.00" in page.locator(".demoLab").nth(1).inner_text()
        fit()
        click("Stripe & AI")
        expect(page.locator("video")).not_to_have_js_property(
            "readyState", 0, timeout=15000
        )
        click("Decline and retry")
        fit()
        if url.startswith("https"):
            expect(page.locator("video")).to_have_js_property(
                "paused", False, timeout=10000
            )
            assert page.locator("video").evaluate("v=>v.currentTime") > 112
        click("Reset")
        page.reload()
        expect(gate).to_be_visible()
        assert not errors, errors
        print(width, "ok")
    b.close()
