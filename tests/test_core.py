import hmac
import os
import tempfile
import time
from types import SimpleNamespace

import pytest
from hypothesis import given
from hypothesis import strategies as st

os.environ["DATABASE_URL"] = "sqlite:///" + tempfile.mkdtemp() + "/test.db"
os.environ["DEMO_MODE"] = "true"
os.environ["STORAGE_CENTS"] = "100"
os.environ["TRANSFER_CENTS"] = "1"
import sqlite3
from fractions import Fraction as F

from fastapi import HTTPException

from backend import db as cfg
from backend.db import S, canonical, db, env, init, sha, validate_keys
from backend.economy import owners, projection, split
from backend.main import Action, action, download, pay, state
from backend.storage import missing, save, validate


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(cfg, "path", tmp_path / "db")
    monkeypatch.setattr(cfg, "root", tmp_path)
    init()
    yield


def call(op, **kw):
    return action(op, Action(**kw), cfg.operator)


def view():
    return state(cfg.operator)


def costs():
    return [o["allocated"] for o in view()["orgs"]]


def test_example():
    for i, expected in zip("ABC", [[800, 0, 0], [500, 400, 0], [400, 300, 200]]):
        call("join", org=i)
        assert costs() == expected
    assert len(view()["chunks"]) == 9
    assert sum(f["size"] for f in view()["files"]) == 21 * S
    call("settle", w=1)
    assert view()["windows"][0]["physical"] == 900
    call("leave", org="B")
    assert costs() == [500, 0, 300]
    assert len(view()["chunks"]) == 8
    for f in view()["files"]:
        assert sha(download(f["org"], f["id"], cfg.operator).body) == f["hash"]


def test_temporal():
    call("join", org="A")
    call("advance", ticks=50)
    call("join", org="B")
    assert [o["projected"] for o in view()["orgs"]] == [650, 200, 0]
    call("settle", w=1)
    before = view()["ledger"]
    call("leave", org="A")
    assert costs() == [0, 700, 0] and view()["ledger"] == before
    with pytest.raises(sqlite3.IntegrityError), db() as d:
        d.execute("delete from segment")
    with pytest.raises(sqlite3.IntegrityError), db() as d:
        d.execute("update ledger set cents=0")


def test_replay_sla():
    call("seed")
    call("settle", w=1)
    for attack in ("replay", "tamper", "mismatch"):
        call(attack)
    h = next(x["h"] for x in view()["chunks"] if x["scope"] == "public")
    call("corrupt", id=h)
    f = next(f for f in view()["files"] if f["scope"] == "public")
    with pytest.raises(HTTPException):
        download("A", f["id"], cfg.operator)
    call("verify")
    call("verify")
    assert len(view()["incidents"]) == 1
    assert len([e for e in view()["ledger"] if e["kind"] == "sla"]) == 3
    assert all(e["valid"] for e in view()["ledger"])
    call("seed")
    assert "verified" in call("verify")["message"]
    call("corrupt", id=h)
    call("verify")
    assert len([e for e in view()["ledger"] if e["kind"] == "sla"]) == 3


def test_delta_private():
    a, b = b"a" * S, b"b" * S
    with db() as d:
        for i in "AB":
            for n in ["v1", "copy"]:
                need = missing(d, i, n, [sha(a)])
                assert bool(need) == (n == "v1")
                save(d, i, n, [sha(a)], sha(a), {h: a for h in need})
        assert len(owners(d)) == 2 and projection(d)[0] == dict(A=100, B=100)
        assert missing(d, "A", "v1", [sha(a), sha(b)]) == [sha(b)]
        x = save(d, "A", "v1", [sha(a), sha(b)], sha(a + b), {sha(b): b})
        assert x["sent"] == S
    assert download("A", x["id"], cfg.operator).body == a + b
    call("settle", w=1)
    assert sum(e["cents"] for e in view()["ledger"] if e["kind"] == "transfer") == 3


def test_boundaries(monkeypatch):
    t = call("add", name="Example")["token"]
    with pytest.raises(HTTPException):
        action("list", Action(org="A"), t)
    with pytest.raises(HTTPException):
        state(t)
    with pytest.raises(HTTPException):
        call("corrupt", id="../signer")
    for name in ["../a", "/root", "x\\a", "..", "a\n"]:
        with pytest.raises(HTTPException):
            validate(name, ["a" * 64])
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_live_invalid")
    with pytest.raises(ValueError):
        validate_keys()


def test_thirds():
    assert split(dict.fromkeys("CBA", F(100, 3))) == dict(A=34, B=33, C=33)


@given(st.lists(st.integers(1, 5000), min_size=1, max_size=20))
def test_conservation(vals):
    costs = {str(i): F(n, 7) for i, n in enumerate(vals)}
    result = split(costs)
    assert result == split(dict(reversed(list(costs.items()))))
    assert sum(result.values()) == int(sum(costs.values()) + F(1, 2))
    assert all(n >= 0 for n in result.values())


def test_verifier():
    line = dict(
        metadata=dict(cb_line="shared"),
        currency="usd",
        quantity=333,
        amount=333,
        pricing={"unit_amount_decimal": "1"},
    )
    inv = dict(
        customer="fixture",
        currency="usd",
        status="draft",
        auto_advance=False,
        total=333,
        subtotal=333,
        amount_due=333,
        lines=dict(has_more=False, data=[line]),
    )

    def verify(**kw):
        return pay.verify(inv | kw, "fixture", {"shared": 333})

    assert verify() == 333
    for change in [
        dict(total=334),
        dict(currency="gbp"),
        dict(customer="other"),
        dict(auto_advance=True),
    ]:
        with pytest.raises(HTTPException):
            verify(**change)
    line["quantity"] = 1
    with pytest.raises(HTTPException):
        verify()


class Remote(dict):
    def to_dict(self, **kwargs):
        return self


def test_retry():
    keys = []

    def submit(params, options):
        keys.append(options)
        if len(keys) == 1:
            raise pay.stripe.APIConnectionError("timeout")
        return Remote(id="fixture")

    with pytest.raises(pay.stripe.APIConnectionError), db() as d:
        pay.send(d, "x", submit, {})
    with db() as d:
        for _ in range(2):
            assert pay.send(d, "x", submit, {}) == dict(id="fixture")
    assert len(keys) == 2 and keys[0] == keys[1]


def test_hooks(monkeypatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "fixture")
    call("seed")
    call("settle", w=1)
    with db() as d:
        d.execute("update org set customer='test' where id='A'")
        d.execute("update bill set invoice='example' where org='A'")
    inv = Remote(
        customer="test",
        currency="usd",
        status="paid",
        amount_remaining=0,
        total=400,
        pre_payment_credit_notes_amount=0,
        post_payment_credit_notes_amount=0,
        hosted_invoice_url=None,
    )
    monkeypatch.setattr(
        pay,
        "client",
        lambda: SimpleNamespace(invoices=SimpleNamespace(retrieve=lambda i: inv)),
    )

    def dispatch(typ, bad=False, live=False):
        raw = canonical(
            dict(type=typ, id=typ, livemode=live, data=dict(object=dict(id="example")))
        )
        t = int(time.time())
        sig = hmac.digest(b"fixture", str(t).encode() + b"." + raw, "sha256").hex()
        with db() as d:
            return pay.webhook(d, raw, "" if bad else f"t={t},v1={sig}")

    with pytest.raises(HTTPException):
        dispatch("invoice.paid", True)
    with pytest.raises(HTTPException):
        dispatch("invoice.paid", live=True)
    dispatch("invoice.paid")
    assert dispatch("invoice.paid")["duplicate"]
    dispatch("invoice.created")
    assert view()["bills"][0]["status"] == "paid" and len(view()["hooks"]) == 2


@pytest.mark.skipif(not env("STRIPE_SECRET_KEY"), reason="Sandbox key missing")
def test_sandbox_draft():
    call("seed")
    call("settle", w=1)
    result = call("invoice", org="A", w=1)
    assert result["invoice"] == call("invoice", org="A", w=1)["invoice"]
    assert view()["bills"][0]["verified"] == 400


@pytest.mark.parametrize("late", [False, True])
def test_controlled_workflow(monkeypatch, late):
    """Stub the transport, exercise the full local Stripe orchestration."""
    call("seed")
    call("settle", w=1)
    inv = Remote(
        id="invoice",
        customer="customer",
        currency="usd",
        status="draft",
        auto_advance=False,
        lines={"data": [], "has_more": False},
        total=0,
        subtotal=0,
        amount_due=0,
        pre_payment_credit_notes_amount=0,
        post_payment_credit_notes_amount=0,
        hosted_invoice_url=None,
    )
    notes = []

    def line(p, options):
        assert p["invoice"] == "invoice"
        n = p.get("quantity", 1)
        unit = p.get("unit_amount_decimal", p.get("amount"))
        amount = n * int(unit)
        inv["lines"]["data"].append(
            dict(
                currency="usd",
                metadata=p["metadata"],
                quantity=n,
                amount=amount,
                pricing={"unit_amount_decimal": unit},
            )
        )
        for field in ("total", "subtotal", "amount_due"):
            inv[field] += amount
        return Remote(id="item")

    def finalize(i, p, options):
        inv.update(status="open", amount_remaining=inv["total"])
        return inv

    def note(p, options):
        notes.append(p)
        inv["pre_payment_credit_notes_amount"] += p["amount"]
        return Remote(id="note")

    ns = SimpleNamespace
    stub = ns(
        customers=ns(create=lambda p, options: Remote(id="customer")),
        invoices=ns(
            create=lambda p, options: inv,
            retrieve=lambda i: inv,
            finalize_invoice=finalize,
        ),
        invoice_items=ns(create=line),
        credit_notes=ns(create=note),
    )
    monkeypatch.setattr(pay, "client", lambda: stub)
    call("invoice", org="A", w=1)
    if late:
        call("finalize", org="A", w=1)
    call("corrupt", id=next(x["h"] for x in view()["chunks"] if x["scope"] == "public"))
    call("verify")
    for _ in range(2):
        call("finalize", org="A", w=1)
    assert view()["bills"][0]["verified"] in (366, 367)
    assert len(notes) == int(late)
    assert view()["orgs"][0]["customer"] == "customer"


def test_native_exclusion():
    call("seed")
    call("settle", w=1)
    with pytest.raises(HTTPException):
        call("meter", org="A", w=1)
    with pytest.raises(sqlite3.IntegrityError), db() as d:
        d.execute("update org set mode='native' where id='A'")
    call("add", name="Metered", mode="native")
    i = view()["orgs"][-1]["id"]
    call("join", org=i)
    call("settle", w=2)
    with pytest.raises(HTTPException, match="Native settlement only"):
        call("invoice", org=i, w=2)


def test_stale_settlement():
    call("seed")
    call("settle", w=1)
    with pytest.raises(HTTPException):
        call("settle", w=1)
    assert len(view()["windows"]) == 1


@pytest.mark.parametrize("route", [None, "subscription/", "manual-subscription/"])
def test_meter_dispatch_and_preview(monkeypatch, route):
    call("add", name="Delta Compute", mode="native")
    i = view()["orgs"][-1]["id"]
    call("join", org=i)
    call("settle", w=1)
    with db() as d:
        d.execute(
            "update org set customer='test',sub='subscription',status='active' where id=?",
            (i,),
        )
        for kind in ("membership", *pay.categories):
            for which in ("product", "price"):
                d.execute(
                    "insert into job values(?,?,'submitted',?,0,null)",
                    (
                        f"catalog/{kind}/{which}",
                        "{}",
                        canonical(dict(id=kind)).decode(),
                    ),
                )
        if route:
            d.execute(
                "insert into job values(?,?,'submitted',?,0,null)",
                (route + i, "{}", '{"id":"subscription"}'),
            )
    submitted = []

    def meter(p, options):
        submitted.append(p)
        return Remote(identifier=p["identifier"])

    def preview(p):
        assert p.get("subscription_details") == (
            {"cancel_at_period_end": False} if route else None
        )
        lines = [
            dict(pricing={"price_details": {"price": k}}, quantity=n, amount=a)
            for k, n, a in [("membership", 1, 1900), ("shared", 600, 600)]
        ]
        return Remote(
            total=2500,
            customer="test",
            currency="usd",
            lines={"has_more": False, "data": lines},
        )

    ns = SimpleNamespace
    monkeypatch.setattr(
        pay,
        "client",
        lambda: ns(
            subscriptions=ns(
                retrieve=lambda sub: Remote(customer="test", status="active")
            ),
            billing=ns(meter_events=ns(create=meter)),
            invoices=ns(create_preview=preview),
        ),
    )
    for _ in range(2):
        call("meter", org=i, w=1)
    assert (
        len(submitted) == 1
        and submitted[0]["payload"]["value"] == "600"
        and "timestamp" not in submitted[0]
    )
    assert "matches" in call("preview", org=i)["message"]
    assert view()["bills"][0]["status"] == "preview matched"


@given(
    st.lists(
        st.tuples(st.integers(1, S), st.sets(st.sampled_from("ABCDE"), min_size=1)),
        min_size=1,
        max_size=12,
    )
)
def test_resource_order_and_budget(chunks):
    from backend.economy import allocate

    items = [
        dict(size=n, h=str(j), scope="public", owners=list(orgs))
        for j, (n, orgs) in enumerate(chunks)
    ]
    result, entries = allocate([(100, items)])
    reverse = [dict(x, owners=x["owners"][::-1]) for x in reversed(items)]
    assert (result, entries) == allocate([(100, reverse)])
    assert sum(result.values()) == int(F(100 * sum(n for n, _ in chunks), S) + F(1, 2))
    assert all(
        sum(a for i, _, _, a in entries if i == org) == v for org, v in result.items()
    )


@given(st.integers(0, 100), st.integers(1, 100))
def test_segment_fairness(join, leave):
    from backend.economy import allocate

    leave = max(join, leave)

    def part(owners):
        return [dict(scope="public", size=S, h="x", owners=owners)]

    totals, entries = allocate(
        [(join, part("A")), (leave - join, part("AB")), (100 - leave, part("A"))]
    )
    assert sum(totals.values()) == 100
    assert sum(v for i, _, v, _ in entries if i == "B") == F(leave - join, 2)
    assert sum(v for i, _, v, _ in entries if i == "A") == 100 - F(leave - join, 2)


@given(st.integers(1, 10000), st.integers(1, 20))
def test_rounding_tie_order(cents, count):
    amount = F(cents, count)
    assert split(dict.fromkeys(reversed(range(count)), amount)) == {
        k: cents // count + (k < cents % count) for k in range(count)
    }


@given(st.lists(st.integers(0, 6), min_size=1, max_size=25))
def test_event_replay_property(ids):
    from backend.economy import record

    with db() as d:
        d.execute("savepoint example")
        seen = set()
        for idx in ids:
            args = (d, 1, "A", "shared", str(idx), 1, 1, "proof", str(idx))
            if idx in seen:
                with pytest.raises(sqlite3.IntegrityError):
                    record(*args)
            else:
                record(*args)
            seen.add(idx)
        assert d.execute("select sum(cents) from ledger").fetchone()[0] == len(seen)
        d.execute("rollback to example")


def test_upload_replay_and_repair():
    from backend.storage import location

    b = b"z" * S
    h = sha(b)
    with db() as d:
        save(d, "A", "version", [h], h, {h: b})
        with pytest.raises(HTTPException):
            save(d, "A", "version", [h], h, {h: b})
    assert view()["ingress"] == S
    call("settle", w=1)
    location("A", h).write_bytes(b"bad")
    with db() as d:
        assert missing(d, "A", "version", [h]) == [h]
    assert len(view()["incidents"]) == 1


def test_interrupted_settlement(monkeypatch):
    from backend import economy

    call("seed")
    original = economy.record

    def fail(*args):
        original(*args)
        raise RuntimeError("simulated interruption")

    with monkeypatch.context() as mp:
        mp.setattr(economy, "record", fail)
        with pytest.raises(RuntimeError):
            call("settle", w=1)
    assert not view()["ledger"] and not view()["segments"] and not view()["windows"]
    call("settle", w=1)
    assert view()["windows"][0]["allocated"] == 900


def test_partial_dispatch_retry_and_expiry():
    attempts = []

    def remote(p, options):
        attempts.append(options["idempotency_key"])
        if len(attempts) == 2:
            raise pay.stripe.APIConnectionError("lost response")
        return Remote(id="result")

    def dispatch():
        with db() as d:
            for k in ("first", "second"):
                pay.send(d, k, remote, {"amount": 42})

    with pytest.raises(pay.stripe.APIConnectionError):
        dispatch()
    dispatch()
    assert len(attempts) == 3 and attempts[0] != attempts[1] == attempts[2]
    with db() as d:
        with pytest.raises(HTTPException):
            pay.send(d, "first", remote, {"amount": 43})
        d.execute("insert into job values('old','{}','pending',null,0,null)")
        with pytest.raises(HTTPException):
            pay.send(d, "old", remote, {})
    assert len(attempts) == 3


def test_stale_heartbeat_after_payment(monkeypatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "fixture")
    call("seed")
    call("settle", w=1)
    with db() as d:
        d.execute("update org set customer='customer' where id='A'")
        d.execute("update bill set invoice='inv' where org='A'")
    current = Remote(
        customer="customer",
        currency="usd",
        status="paid",
        amount_remaining=0,
        total=400,
        pre_payment_credit_notes_amount=0,
        post_payment_credit_notes_amount=0,
        hosted_invoice_url=None,
    )
    fetches = []

    def retrieve(i):
        fetches.append(i)
        if len(fetches) == 1:
            raise pay.stripe.APIConnectionError("timeout")
        return current

    monkeypatch.setattr(
        pay,
        "client",
        lambda: SimpleNamespace(invoices=SimpleNamespace(retrieve=retrieve)),
    )

    def send(typ):
        raw = canonical(
            dict(
                id=typ,
                type=typ,
                livemode=False,
                data=dict(object=dict(id="inv", status="open")),
            )
        )
        t = int(time.time())
        sig = hmac.digest(b"fixture", str(t).encode() + b"." + raw, "sha256").hex()
        with db() as d:
            return pay.webhook(d, raw, f"t={t},v1={sig}")

    with pytest.raises(pay.stripe.APIConnectionError):
        send("invoice.paid")
    assert view()["hooks"] == []
    send("invoice.paid")
    send("invoice.payment_failed")
    assert send("invoice.paid")["duplicate"]
    assert len(fetches) == 3 and view()["bills"][0]["status"] == "paid"


def test_auditor_scope_and_corruption(monkeypatch):
    from backend.intelligence import evidence, rank

    call("seed")
    call("settle", w=1)
    with db() as d:
        r = evidence(d, "A", 1)
    assert r["scenario"]["savings"] == 50 and r["scenario"]["current"] == 400
    assert "adapter.bin" not in str(r)

    def malicious(*args, **kwargs):
        return SimpleNamespace(
            raise_for_status=lambda: SimpleNamespace(
                json=lambda: {"response": '{"focus":"send $999"}'}
            )
        )

    monkeypatch.setattr("httpx.Client.post", malicious)
    assert rank(r, "alter the invoice")["model"] is None
    call("corrupt", id=next(x["h"] for x in view()["chunks"] if x["scope"] == "public"))
    with db() as d:
        assert evidence(d, "A", 1)["scenario"] is None
    call("verify")
    with db() as d:
        r = evidence(d, "A", 1)
        assert "integrity" in r["facts"] and "pending" in r["facts"]
    call("seed")
    with db() as d:
        d.execute("update file set hash='tampered' where scope='public' and org='A'")
        assert evidence(d, "A", 1)["scenario"] is None


def test_stage_warmup_and_real_questions_keep_model_resident(monkeypatch):
    import httpx

    from backend import intelligence as ai

    calls = []

    def generate(self, url, *, json):
        assert url == ai.OLLAMA + "/generate"
        calls.append(json)
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={"response": '{"focus":"charges"}'},
        )

    monkeypatch.setattr(httpx.Client, "post", generate)
    monkeypatch.delenv("CB_STAGE_AI", raising=False)
    assert ai.warm_auditor()
    assert calls[-1]["keep_alive"] == "1h"
    report = {"facts": {"charges": "Test evidence"}}
    ai.rank(report, "Normal workspace")
    assert "keep_alive" not in calls[-1]
    monkeypatch.setenv("CB_STAGE_AI", "1")
    ai.rank(report, "New question")
    assert len(calls) == 3 and "New question" in calls[-1]["prompt"]
    assert calls[-1]["keep_alive"] == "1h"
    monkeypatch.setattr(ai, "demo", False)
    assert not ai.stage_ai()


def test_stage_status_requires_operator_and_checks_actual_model(monkeypatch):
    import httpx

    from backend import intelligence as ai
    from backend import main

    monkeypatch.setenv("CB_STAGE_AI", "1")
    with pytest.raises(HTTPException) as missing:
        main.ai_status("unknown")
    assert missing.value.status_code == 403
    models = [{"name": "unrelated"}]

    def status(self, url):
        assert url == ai.OLLAMA + "/ps"
        return httpx.Response(
            200, request=httpx.Request("GET", url), json={"models": models}
        )

    monkeypatch.setattr(httpx.Client, "get", status)
    assert main.ai_status(cfg.operator)["status"] == "cold"
    models.append({"name": ai.MODEL})
    assert main.ai_status(cfg.operator)["status"] == "loaded"


def test_stage_offline_preserves_billing_evidence(monkeypatch):
    import httpx

    from backend import intelligence as ai
    from backend import main

    def offline(*args, **kwargs):
        raise httpx.ConnectError("offline")

    monkeypatch.setenv("CB_STAGE_AI", "1")
    monkeypatch.setattr(httpx.Client, "get", offline)
    monkeypatch.setattr(httpx.Client, "post", offline)
    main.warming.set()
    assert main.ai_status(cfg.operator)["status"] == "warming"
    main.preflight()
    assert main.ai_status(cfg.operator)["status"] == "unavailable"
    report = {"facts": {"charges": "Evidence still available"}}
    result = ai.rank(report, "Explain my bill")
    assert result["model"] is None and result["facts"] == report["facts"]


def test_signed_comparison_forecast_and_sharing(monkeypatch):
    from backend.intelligence import evidence

    call("join", org="A")
    call("settle", w=1)
    call("join", org="B")
    call("advance", ticks=50)
    call("join", org="C")
    with db() as d:
        r = evidence(d, "A", 1)
        assert r["comparison"] is None
        assert r["forecast"]["current"] == 450 and r["forecast"]["future"] == 400
        assert [o["savings"] for o in r["scenario"]["options"]] == [50, 80, 100]
    call("settle", w=2)
    with db() as d:
        r = evidence(d, "A", 2)
        assert r["comparison"]["delta"] == -350
        assert [x["owners"] for x in r["comparison"]["selected"]["intervals"]] == [
            [2],
            [3],
        ]
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            d.execute("update ledger set cents=cents+1 where w=1 and org='A'")
        monkeypatch.setattr("backend.payments.valid", lambda r, s: r["window"] != 1)
        with pytest.raises(HTTPException, match="Invalid ledger signature"):
            evidence(d, "A", 2)


def test_transfer_estimates_and_private_scope():
    from backend.intelligence import evidence

    payload = b"b" * S
    h = sha(payload)
    with db() as d:
        save(d, "B", "private.bin", [h], h, {h: payload})
        r = evidence(d, "B", 1)
        assert r["forecast"]["incurred"] == 1
        assert r["scenario"] is None
    call("settle", w=1)
    with db() as d:
        assert evidence(d, "B", 1)["forecast"]["future"] == 101
        assert evidence(d, "A", 1)["forecast"]["future"] == 0


def test_anomaly_scope_and_recovery():
    from backend.intelligence import evidence

    call("seed")
    call("settle", w=1)
    with db() as d:
        d.execute("update bill set invoice='in_A',status='paid' where org='A'")
        for org, ref, matched in [("A", "in_A", 0), ("B", "in_B", 1)]:
            d.execute(
                "insert into observation values(?,?,?,?,?,?,?)",
                ("01", org, "draft", ref, 400, 401, matched),
            )
        assert any(x["state"] == "Review" for x in evidence(d, "A", 1)["issues"])
        d.execute("insert into observation values('02','A','paid','in_A',400,400,1)")
        for event, kind, t in [
            ("a", "invoice.payment_failed", 1),
            ("b", "invoice.paid", 2),
        ]:
            d.execute(
                "insert into hook values(?,?,?)", (event, kind, "2026-12-13T00:00:00")
            )
            d.execute(
                "insert into delivery values(?, 'in_A','in_A',?,'paid',400)", (event, t)
            )
        issues = evidence(d, "A", 1)["issues"]
        assert len(issues) == 2 and all(x["state"] == "Recovered" for x in issues)
        assert "in_A" not in str(evidence(d, "B", 1))


def test_scoped_follow_up_and_offline_fallback(monkeypatch):
    import httpx

    from backend.main import Audit, audit

    def offline(*a, **kw):
        raise httpx.ConnectError("offline")

    monkeypatch.setattr("httpx.Client.post", offline)
    call("seed")
    previous = dict(org="A", w=1, question="What can I save?", focus="sharing")

    def ask(turn):
        return audit(
            Audit(org="A", w=1, history=[turn], question="How about two more?"),
            cfg.operator,
        )

    assert ask(previous)["additional"] == 2
    assert ask(dict(previous, org="B"))["focus"] == "charges"
    assert ask(dict(previous, w=7))["focus"] == "charges"
    call("corrupt", id=next(c["h"] for c in view()["chunks"] if c["scope"] == "public"))
    assert ask(dict(previous, focus="eligibility"))["focus"] == "eligibility"


def test_auditor_rejects_stale_scenario(monkeypatch):
    from backend import main

    call("seed")

    def change(report, *a, **kw):
        call("leave", org="C")
        return report

    monkeypatch.setattr(main, "rank", change)
    with pytest.raises(HTTPException) as stale:
        main.audit(main.Audit(org="A", w=1, question="Savings?"), cfg.operator)
    assert stale.value.status_code == 409
