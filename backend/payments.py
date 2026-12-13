"""Operator-driven outbox. Each POST is durably reserved before dispatch."""

import json
import time
from collections import defaultdict
from decimal import Decimal

import stripe
from fastapi import HTTPException

from backend import db as cfg
from backend.db import (
    base,
    canonical,
    check,
    env,
    log,
    now,
    one,
    rows,
    sha,
    validate_keys,
)
from backend.economy import valid


def client():
    validate_keys()
    check(env("STRIPE_SECRET_KEY"), "Stripe sandbox key missing", 503)
    return stripe.StripeClient(env("STRIPE_SECRET_KEY"), max_network_retries=1).v1


def obj(x):
    data = x.to_dict(for_json=True)
    check(not data.get("livemode"), "Live Stripe object refused")
    return data


def flush(d):
    d.commit()
    d.execute("begin immediate")


def send(d, key, method, params):
    raw = canonical(params).decode()
    d.execute(
        "insert or ignore into job values(?,?,'pending',null,?,null)",
        (key, raw, int(time.time())),
    )
    job = one(d, "select * from job where id=?", key)
    check(job["params"] == raw, "Reserved operation differs. Needs attention", 409)
    if job["result"]:
        return json.loads(job["result"])
    flush(d)
    check(
        time.time() - job["started"] < 23 * 3600,
        "Expired retry window. Reconcile in Stripe first",
        409,
    )
    try:
        result = obj(
            method(
                params,
                options={
                    "idempotency_key": sha(
                        cfg.signer.public_key().public_bytes_raw() + key.encode()
                    )
                },
            )
        )
    except stripe.StripeError as exc:
        d.execute(
            "update job set state='needs attention',error=? where id=?",
            (type(exc).__name__, key),
        )
        flush(d)
        raise
    keep = {
        k: result[k]
        for k in (
            "id",
            "url",
            "identifier",
            "created",
            "amount",
            "amount_paid",
            "invoice",
            "status",
            "hosted_invoice_url",
            "total",
            "customer",
        )
        if k in result
    }
    d.execute(
        "update job set state='submitted',result=?,error=null where id=?",
        (json.dumps(keep), key),
    )
    flush(d)
    return keep


def customer(d, i):
    org = one(d, "select * from org where id=?", i)
    if not org["customer"]:
        params = dict(
            name=org["name"],
            email=f"commonbyte-{i.lower()}@example.com",
            address=dict(line1="10 Example Road", country=org["country"]),
            metadata={"commonbyte": i},
        )
        org["customer"] = send(d, "customer/" + i, client().customers.create, params)[
            "id"
        ]
        d.execute("update org set customer=? where id=?", (org["customer"], i))
        flush(d)
    return org


def verify(inv, cust, expected):
    def require(ok):
        check(ok, "Invoice mismatch · finalization blocked", 409)

    require(
        inv["customer"] == cust
        and inv["currency"] == "usd"
        and inv["status"] == "draft"
        and inv["auto_advance"] is False
    )
    require(
        inv["total"] == inv["subtotal"] == inv["amount_due"] == sum(expected.values())
        and not inv["lines"]["has_more"]
    )
    seen = {}
    for line in inv["lines"]["data"]:
        k = line["metadata"].get("cb_line")
        require(k in expected and k not in seen and line["currency"] == "usd")
        a = expected[k]
        require(line["amount"] == a and line["quantity"] == (a if a > 0 else 1))
        price = (line.get("pricing") or {}).get("unit_amount_decimal")
        require(price is not None and Decimal(price) == (1 if a > 0 else a))
        seen[k] = a
    require(seen == expected)
    return inv["total"]


def expected_lines(d, i, w):
    amounts = defaultdict(int)
    for e in rows(d, "select * from ledger where org=? and w=?", i, w):
        receipt = json.loads(e["receipt"])
        check(
            valid(receipt, e["sig"])
            and receipt["window"] == w
            and all(
                receipt[k] == e[k] for k in ("org", "id", "kind", "resource", "cents")
            ),
            "Invalid ledger signature",
        )
        if e["cents"]:
            amounts[e["id"] if e["kind"] == "sla" else e["kind"]] += e["cents"]
    return dict(amounts)


def invoice(d, i, w, final=False):
    one(d, "select * from bill where org=? and w=?", i, w)
    check(
        one(d, "select mode from org where id=?", i)["mode"] == "controlled",
        "Native settlement only",
    )
    c = client()
    cust = customer(d, i)["customer"]
    prefix = f"bill/{i}/{w}/"
    amounts = expected_lines(d, i, w)
    check(amounts, "No billable usage")
    meta = {"commonbyte": i, "window": str(w)}
    iid = send(
        d,
        prefix + "invoice",
        c.invoices.create,
        dict(
            customer=cust,
            currency="usd",
            auto_advance=False,
            collection_method="send_invoice",
            days_until_due=14,
            pending_invoice_items_behavior="exclude",
            metadata=meta,
            description=f"CommonByte storage services · window {w}",
        ),
    )["id"]
    d.execute("update bill set invoice=? where org=? and w=?", (iid, i, w))
    flush(d)
    inv = obj(c.invoices.retrieve(iid))
    check(
        inv["customer"] == cust and inv["currency"] == "usd",
        "Invoice ownership mismatch",
    )
    if inv["status"] == "draft":
        for k, a in amounts.items():
            params = dict(
                invoice=iid,
                customer=cust,
                currency="usd",
                discountable=False,
                metadata={"cb_line": k},
                description=f"{k.title()} charge units"
                if a > 0
                else "Storage integrity SLA credit",
            )
            if a > 0:
                params.update(quantity=a, unit_amount_decimal="1")
            else:
                params.update(quantity=1, unit_amount_decimal=str(a))
            send(d, prefix + k, c.invoice_items.create, params)
        inv = obj(c.invoices.retrieve(iid))
        try:
            total = verify(inv, cust, amounts)
        except HTTPException:
            d.execute(
                "insert into observation values(?,?,?,?,?,?,?)",
                (now(), i, "draft", iid, sum(amounts.values()), inv.get("total"), 0),
            )
            d.execute(
                "update bill set status='needs attention',verified=null where invoice=?",
                (iid,),
            )
            flush(d)
            raise
        d.execute(
            "update bill set verified=?,status='verified draft' where invoice=?",
            (total, iid),
        )
        if final:
            send(
                d,
                prefix + "finalize",
                lambda p, options: c.invoices.finalize_invoice(iid, p, options=options),
                {"auto_advance": False},
            )
            inv = obj(c.invoices.retrieve(iid))
            check(inv["total"] == total, "Final total changed")
    if inv["status"] in ["open", "paid"]:
        for k, a in amounts.items():
            if a >= 0 or rows(
                d, "select id from job where id=? and result is not null", prefix + k
            ):
                continue
            check(
                not rows(d, "select id from job where id=?", prefix + k),
                "Uncertain draft credit. Reconcile first",
            )
            job = rows(d, "select * from job where id=?", "note/" + k)
            if job:
                params = json.loads(job[0]["params"])
            else:
                current = obj(c.invoices.retrieve(iid))
                params = dict(
                    invoice=iid,
                    amount=-a,
                    metadata={"receipt": k},
                    memo="CommonByte integrity SLA",
                )
                excess = -a - current["amount_remaining"]
                if excess > 0:
                    params["credit_amount"] = excess
            send(d, "note/" + k, c.credit_notes.create, params)
        inv = obj(c.invoices.retrieve(iid))
        check(
            inv["total"]
            - inv["pre_payment_credit_notes_amount"]
            - inv["post_payment_credit_notes_amount"]
            == sum(amounts.values()),
            "Credit reconciliation failed",
        )
        d.execute(
            "update bill set url=?,verified=?,status=case when status='paid' then status else ? end where invoice=?",
            (
                inv["hosted_invoice_url"],
                sum(amounts.values()),
                "awaiting webhook" if inv["status"] == "paid" else "open",
                iid,
            ),
        )
    else:
        check(inv["status"] == "draft", "Unexpected invoice state")
    d.execute(
        "insert into observation values(?,?,?,?,?,?,?)",
        (
            now(),
            i,
            inv["status"],
            iid,
            sum(amounts.values()),
            inv["total"]
            - (inv.get("pre_payment_credit_notes_amount") or 0)
            - (inv.get("post_payment_credit_notes_amount") or 0),
            1,
        ),
    )
    log(d, f"{i} · Stripe invoice checked · {iid}")
    return {"invoice": iid, "url": inv.get("hosted_invoice_url")}


categories = ("shared", "private", "transfer")


def catalog(d, include_usage=True):
    c = client()
    prices = {}
    for k in ("membership", *categories) if include_usage else ("membership",):
        key = "catalog/" + k + "/"
        name = "CommonByte " + k + (" charge units" if k != "membership" else "")
        product = send(d, key + "product", c.products.create, dict(name=name))
        recurring = {"interval": "month"}
        if k != "membership":
            meter = send(
                d,
                key + "meter",
                c.billing.meters.create,
                dict(
                    display_name=name,
                    event_name="cb_" + k + "_" + product["id"],
                    default_aggregation={"formula": "sum"},
                    customer_mapping=dict(
                        type="by_id", event_payload_key="stripe_customer_id"
                    ),
                    value_settings=dict(event_payload_key="value"),
                ),
            )
            recurring.update(usage_type="metered", meter=meter["id"])
        prices[k] = send(
            d,
            key + "price",
            c.prices.create,
            dict(
                product=product["id"],
                currency="usd",
                unit_amount=1900 if k == "membership" else 1,
                recurring=recurring,
            ),
        )["id"]
    return prices


def checkout(d, i):
    org = customer(d, i)
    check(not org["sub"], "Existing subscription")
    c = client()
    if org["session"]:
        s = obj(c.checkout.sessions.retrieve(org["session"]))
        if s["status"] == "open":
            return {"url": s["url"]}
        check(s["status"] == "expired", "Waiting for verified webhook")
    prices = catalog(d, org["mode"] == "native")
    lines = [dict(price=prices["membership"], quantity=1)]
    if org["mode"] == "native":
        lines.extend(dict(price=prices[k]) for k in categories)
    result = send(
        d,
        f"checkout/{i}/{org['session']}",
        c.checkout.sessions.create,
        dict(
            mode="subscription",
            customer=org["customer"],
            line_items=lines,
            success_url=base + "/?checkout=return",
            cancel_url=base + "/?checkout=cancel",
            client_reference_id=i,
            subscription_data={"metadata": {"commonbyte": i}},
        ),
    )
    d.execute("update org set session=? where id=?", (result["id"], i))
    return result


def native(d, i, w):
    org = one(d, "select * from org where id=?", i)
    check(
        org["mode"] == "native" and org["status"] == "active",
        "Active native subscription required",
    )
    bill = one(d, "select * from bill where w=? and org=?", w, i)
    check(not bill["invoice"], "Already invoiced", 409)
    sub = obj(client().subscriptions.retrieve(org["sub"]))
    check(
        sub["customer"] == org["customer"] and sub["status"] == "active",
        "Inactive subscription",
    )
    c = client()
    amounts = expected_lines(d, i, w)
    check(
        amounts and set(amounts) <= set(categories),
        "No usage or manual SLA review required",
    )
    for k, a in amounts.items():
        product = json.loads(
            one(d, "select result from job where id=?", "catalog/" + k + "/product")[
                "result"
            ]
        )["id"]
        key = f"meter/{i}/{w}/{k}"
        send(
            d,
            key,
            c.billing.meter_events.create,
            dict(
                event_name="cb_" + k + "_" + product,
                identifier=sha((org["customer"] + key).encode()),
                payload={"stripe_customer_id": org["customer"], "value": str(a)},
            ),
        )
    d.execute(
        "update bill set status='submitted' where org=? and w=? and status='pending'",
        (i, w),
    )
    return {"message": "Submitted · aggregation asynchronous"}


def preview(d, i):
    org = one(d, "select * from org where id=?", i)
    check(org["sub"], "Subscription required")
    params = dict(customer=org["customer"], subscription=org["sub"])
    demo_renewal = bool(
        rows(
            d,
            "select id from job where id in (?,?) and result is not null",
            "subscription/" + i,
            "manual-subscription/" + i,
        )
    )
    if demo_renewal:
        params["subscription_details"] = {"cancel_at_period_end": False}
    p = obj(client().invoices.create_preview(params))
    check(
        p["customer"] == org["customer"] and p["currency"] == "usd",
        "Preview identity mismatch",
    )
    usage = defaultdict(int)
    native_mode = org["mode"] == "native"
    if native_mode:
        for entry in rows(d, "select * from ledger where org=?", i):
            usage[entry["kind"]] += entry["cents"]
    local = 1900 + sum(usage.values())
    # A demo spans one subscription period. Require matching price IDs and quantities.
    expected = {}
    for k in ("membership", *categories) if native_mode else ("membership",):
        price = json.loads(
            one(d, "select result from job where id=?", f"catalog/{k}/price")["result"]
        )["id"]
        expected[price] = (1, 1900) if k == "membership" else (usage[k], usage[k])
    actual = {}
    matched = not p["lines"]["has_more"] and local == p["total"] and not usage["sla"]
    for line in p["lines"]["data"]:
        price = ((line.get("pricing") or {}).get("price_details") or {}).get("price")
        if price in actual or price not in expected:
            matched = False
        actual[price] = (line.get("quantity"), line["amount"])
    matched = matched and all(
        actual.get(price, (0, 0)) == pair for price, pair in expected.items()
    )
    if (
        native_mode
        and matched
        and not rows(
            d,
            "select org from bill where org=? and status not in ('submitted','preview matched')",
            i,
        )
    ):
        d.execute("update bill set status='preview matched' where org=?", (i,))
        d.execute(
            "update job set state='preview matched' where id like ? and result is not null",
            (f"meter/{i}/%",),
        )
    d.execute(
        "insert into observation values(?,?,?,?,?,?,?)",
        (now(), i, "preview", org["sub"], local, p["total"], matched),
    )
    label = "Preview matches" if matched else "Pending aggregation or mismatch"
    if demo_renewal:
        label += " · hypothetical renewal"
    return {
        "message": f"{label} · Stripe {p['total']}¢ · local {local}¢ · difference {p['total'] - local}¢ (single subscription period estimate)"
    }


def webhook(d, raw, sig):
    secret = env("STRIPE_WEBHOOK_SECRET")
    check(secret, "Webhook secret missing", 503)
    try:
        stripe.WebhookSignature.verify_header(raw.decode(), sig, secret, tolerance=300)
        event = json.loads(raw)
    except (ValueError, stripe.SignatureVerificationError):
        raise HTTPException(400, "Invalid webhook")
    check(event["livemode"] is False, "Live event refused")
    typ = event["type"]
    if not d.execute(
        "insert or ignore into hook values(?,?,?)", (event["id"], typ, now())
    ).rowcount:
        return {"duplicate": True}
    x = event["data"]["object"]
    invoice_id = (
        x.get("invoice")
        if typ == "credit_note.created"
        else x["id"]
        if typ.startswith("invoice.")
        else None
    )
    d.execute(
        "insert into delivery values(?,?,?,?,?,?)",
        (
            event["id"],
            x.get("id"),
            invoice_id,
            event.get("created"),
            x.get("status"),
            x.get("amount_paid"),
        ),
    )
    if invoice_id and rows(d, "select invoice from bill where invoice=?", invoice_id):
        inv = obj(client().invoices.retrieve(invoice_id))
        b = one(
            d,
            "select b.*,o.customer from bill b join org o on b.org=o.id where invoice=?",
            invoice_id,
        )
        check(
            inv["customer"] == b["customer"] and inv["currency"] == "usd",
            "Invoice mismatch",
        )
        status = inv["status"]
        if status == "paid" and (
            inv["amount_remaining"]
            or inv["total"]
            - inv["pre_payment_credit_notes_amount"]
            - inv["post_payment_credit_notes_amount"]
            != sum(expected_lines(d, b["org"], b["w"]).values())
        ):
            status = "needs attention"
        if status in ("paid", "needs attention"):
            local = sum(expected_lines(d, b["org"], b["w"]).values())
            actual = (
                inv["total"]
                - inv["pre_payment_credit_notes_amount"]
                - inv["post_payment_credit_notes_amount"]
            )
            d.execute(
                "insert into observation values(?,?,?,?,?,?,?)",
                (
                    now(),
                    b["org"],
                    "webhook",
                    invoice_id,
                    local,
                    actual,
                    status == "paid",
                ),
            )
        if status != "draft":
            d.execute(
                "update bill set status=?,url=? where invoice=?",
                (status, inv["hosted_invoice_url"], invoice_id),
            )
    if typ.startswith("checkout.session.") or typ.startswith("customer.subscription."):
        if typ.startswith("checkout."):
            if not rows(d, "select id from org where session=?", x["id"]):
                return {}
            x = obj(client().checkout.sessions.retrieve(x["id"]))
            sub = x["subscription"]
        else:
            sub = x["id"]
        if sub:
            s = obj(client().subscriptions.retrieve(sub))
            d.execute(
                "update org set sub=?,status=? where customer=? and id=? and (sub is null or sub=?)",
                (sub, s["status"], s["customer"], s["metadata"].get("commonbyte"), sub),
            )
    log(d, "Stripe · " + typ)
    return {"received": True}
