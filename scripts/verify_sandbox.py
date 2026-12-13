"""Independent readback of confirmed sandbox payments and route separation."""

import json
import stripe
from backend import db as cfg, payments as p
from backend.db import db, check, one, rows


def verify_payment(c, d, invoice):
    iid = invoice["id"]
    check(
        invoice["livemode"] is False
        and invoice["currency"] == "usd"
        and invoice["status"] == "paid"
        and invoice["amount_remaining"] == 0,
        "Unpaid or invalid sandbox invoice",
    )
    h = one(
        d,
        "select * from delivery join hook using(id) where invoice=? and type='invoice.paid'",
        iid,
    )
    check(h["paid"] == invoice["amount_paid"], "Signed amount mismatch")
    payments = p.obj(c.invoice_payments.list({"invoice": iid, "status": "paid"}))
    check(
        len(payments["data"]) == 1 and not payments["has_more"],
        "Expected one successful payment",
    )
    pi = p.obj(
        c.payment_intents.retrieve(
            payments["data"][0]["payment"]["payment_intent"],
            {"expand": ["latest_charge"]},
        )
    )
    check(
        pi["status"] == "succeeded"
        and pi["customer"] == invoice["customer"]
        and pi["amount_received"] == h["paid"]
        and pi["latest_charge"]["payment_method_details"]["type"] == "card",
        "Card settlement mismatch",
    )
    print(
        iid,
        pi["id"],
        h["id"],
        h["at"],
        h["paid"],
        "USD cents · card confirmed",
        flush=True,
    )


def run():
    cfg.init()
    c = p.client()
    with db() as d:
        for b in rows(
            d,
            "select b.*,o.customer,o.mode from bill b join org o on o.id=b.org where invoice is not null",
        ):
            check(b["mode"] == "controlled", "Cross-route invoice")
            inv = p.obj(c.invoices.retrieve(b["invoice"]))
            check(inv["customer"] == b["customer"], "Customer mismatch")
            if inv["status"] != "paid":
                continue
            verify_payment(c, d, inv)
            expected = p.expected_lines(d, b["org"], b["w"])
            actual = {
                line["metadata"]["cb_line"]: line["amount"]
                for line in inv["lines"]["data"]
            }
            check(
                len(actual) == len(inv["lines"]["data"])
                and not inv["lines"]["has_more"],
                "Duplicate or paged lines",
            )
            pending = 0
            for key, a in expected.items():
                if a < 0 and key not in actual:
                    if not rows(
                        d,
                        "select id from job where id=? and result is not null",
                        "note/" + key,
                    ):
                        pending += a
                else:
                    check(actual.get(key) == a, "Ledger line mismatch")
            net = (
                inv["total"]
                - inv["pre_payment_credit_notes_amount"]
                - inv["post_payment_credit_notes_amount"]
            )
            check(
                net + pending == sum(expected.values()), "Ledger reconciliation failed"
            )
            print(
                "Stripe net",
                net,
                "pending adjustment",
                pending,
                "ledger",
                sum(expected.values()),
                flush=True,
            )
        member = json.loads(
            one(d, "select result from job where id='catalog/membership/price'")[
                "result"
            ]
        )["id"]
        price = p.obj(c.prices.retrieve(member))
        product = p.obj(c.products.retrieve(price["product"]))
        check(
            price["unit_amount"] == 1900
            and price["recurring"]["interval"] == "month"
            and product["active"],
            "Membership mismatch",
        )
        print("Membership", product["id"], member)
        for org in rows(d, "select * from org where sub is not null"):
            sub = p.obj(c.subscriptions.retrieve(org["sub"]))
            check(sub["customer"] == org["customer"], "Subscription mismatch")
            ids = [x["price"]["id"] for x in sub["items"]["data"]]
            if org["mode"] == "controlled":
                check(
                    ids == [member]
                    and not rows(
                        d, "select id from job where id like ?", f"meter/{org['id']}/%"
                    ),
                    "Double billing risk",
                )
            else:
                check(
                    not rows(
                        d,
                        "select invoice from bill where org=? and invoice is not null",
                        org["id"],
                    ),
                    "Dual route",
                )
            print(sub["id"], org["mode"], ids)
            verify_payment(c, d, p.obj(c.invoices.retrieve(sub["latest_invoice"])))
        check(
            not rows(
                d,
                "select j.id from job j join org o on j.id like 'meter/'||o.id||'/%' where o.mode!='native'",
            ),
            "Misrouted meter job",
        )
        print("No cross-route submissions detected")


if __name__ == "__main__":
    try:
        run()
    except stripe.StripeError as exc:
        raise SystemExit(f"{type(exc).__name__} {exc.code} {exc.request_id}")
