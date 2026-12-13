"""Reproduce design snapshots from an isolated local workspace."""

import shutil
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from scripts.smoke import application

pages = [
    "Overview",
    "Cooperative economics",
    "Billing",
    "Storage explorer",
    "Organizations",
    "Trust center",
    "Demo control room",
    "Stripe monitor",
    "Billing auditor",
]
sizes = [(1440, 900), (1366, 768), (1920, 1080), (768, 1024), (390, 844)]


extra_sizes = [
    (320, 568),
    (360, 800),
    (412, 915),
    (568, 320),
    (844, 390),
    (1024, 768),
    (1050, 600),
    (1051, 600),
    (1280, 720),
    (2560, 1080),
    (3440, 1440),
]


def review(stage):
    if stage not in ("before", "pass-1", "pass-2", "after", "responsive"):
        raise ValueError("Unknown review stage")
    extended = stage == "responsive"
    out = Path("artifacts" if extended else "design-review") / stage
    out.mkdir(parents=True, exist_ok=True)
    with application() as (base, key), sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        p = browser.new_page(reduced_motion="reduce")
        p.set_default_timeout(4500)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        headers = {"X-Token": key}

        def act(op, **data):
            r = p.request.post(base + "/api/action/" + op, headers=headers, data=data)
            assert r.ok, r.status

        act("seed")
        act("settle", w=1)
        chunks = p.request.get(base + "/api/state", headers=headers).json()["chunks"]
        act("corrupt", id=next(x["h"] for x in chunks if x["scope"] == "public"))
        act("verify")
        act("seed")
        act("verify")
        p.goto(base)
        p.evaluate("t=>sessionStorage.setItem('cb',t)", key)
        p.reload()
        for idx, page in enumerate(pages):
            p.set_viewport_size({"width": 1440, "height": 900})
            p.locator("aside").get_by_role("button", name=page, exact=True).click()
            expect(p.locator("h1")).to_have_text(page)
            if idx == 8:
                expect(p.locator(".finding").first).to_be_visible()
            p.evaluate("document.fonts.ready")
            for w, h in sizes + (extra_sizes if extended else []):
                p.set_viewport_size({"width": w, "height": h})
                p.evaluate("window.scrollTo(0,0)")
                issues = p.locator(
                    "section, .toolbar, .tabs, aside, nav, .statement, .title"
                ).evaluate_all(
                    "els => els.filter(el=>el.clientWidth && el.scrollWidth>el.clientWidth+1).map(el=>el.className || el.tagName)"
                )
                if issues:
                    errors.append(f"{page} {w} clipped elements {issues}")
                if not extended or issues or w == 320:
                    p.screenshot(
                        path=out / f"{idx}-{page.lower().replace(' ', '-')}-{w}.png",
                        animations="disabled",
                    )
                if p.evaluate("document.documentElement.scrollWidth>innerWidth"):
                    errors.append(f"{page} {w} overflow")
                if not p.locator(".scroll").evaluate_all(
                    "els=>els.every(el=>el.scrollWidth<=el.clientWidth+1)"
                ):
                    errors.append(f"{page} {w} table overflow")
            print(page, flush=True)
        browser.close()
        assert not errors, errors


if __name__ == "__main__":
    review(sys.argv[1])
