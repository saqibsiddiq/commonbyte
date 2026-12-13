"""Narrow, sandbox-only acceptance checks for the three seeded organizations."""

import sys, time
import httpx, stripe
from backend import db as cfg, payments as pay
from backend.db import db, check

cfg.init()
client = pay.client()
http = httpx.Client(
    base_url="http://127.0.0.1:5173/api/",
    headers={"X-Token": cfg.operator},
    timeout=90,
    trust_env=False,
)


def state():
    return http.get("state").raise_for_status().json()


def act(op, **params):
    r = http.post("action/" + op, json=params)
    if r.is_error:
        raise SystemExit(op + " failed: " + str(r.json()["detail"]))
    return r.json()


def bill(org="A"):
    return next(b for b in state()["bills"] if b["org"] == org and b["w"] == 1)


def wait(test, seconds=40):
    for _ in range(seconds):
        if test():
            return
        time.sleep(1)
    raise SystemExit("Timed out waiting for Stripe confirmation")


def attach(customer, method):
    with db() as d:
        return pay.send(
            d,
            "acceptance/" + customer + "/" + method,
            lambda p, options: client.payment_methods.attach(
                method, p, options=options
            ),
            dict(customer=customer),
        )["id"]


def attempt(decline, org="A", amount=400):
    b = bill(org)
    iid = b["invoice"]
    inv = pay.obj(client.invoices.retrieve(iid))
    check(
        b["verified"] == amount
        and inv["total"] == amount
        and inv["status"] == "open"
        and inv["customer"]
        == next(o for o in state()["orgs"] if o["id"] == org)["customer"],
        "Expected verified sandbox demo invoice",
    )
    method = attach(
        inv["customer"], "pm_card_chargeCustomerFail" if decline else "pm_card_visa"
    )
    try:
        with db() as d:
            pay.send(
                d,
                "acceptance/" + iid + "/" + method,
                lambda p, options: client.invoices.pay(iid, p, options=options),
                dict(payment_method=method),
            )
    except stripe.CardError as exc:
        if not decline or exc.code != "card_declined":
            raise
        print("Stripe declined payment", exc.code, exc.request_id)
        with db() as d:
            d.execute(
                "update job set state='declined',error=? where id=?",
                (exc.code, "acceptance/" + iid + "/" + method),
            )
    else:
        if decline:
            raise SystemExit("Expected decline did not occur")
    expected = "invoice.payment_failed" if decline else "invoice.paid"
    wait(
        lambda: any(
            h["type"] == expected and h["invoice"] == iid for h in state()["hooks"]
        )
    )
    live = pay.obj(client.invoices.retrieve(iid))
    check(
        bill(org)["status"] == live["status"] == ("open" if decline else "paid"),
        "State disagreement",
    )
    print(iid, expected, live["status"], live["amount_paid"])


def run(stage):
    s = state()
    check(
        s["stripe"] and s["listener"] and s["demo"],
        "Start the configured sandbox server and listener",
    )
    if stage == "draft":
        if s["clock"]["w"] == 1:
            check(
                [o["projected"] for o in s["orgs"]] == [400, 300, 200]
                and not s["ingress"],
                "Seed a clean demo first",
            )
            act("settle", w=1)
        print(act("invoice", org="A", w=1)["invoice"], bill()["verified"])
    elif stage == "finalize":
        check(bill()["verified"] == 400, "Check Atlas draft")
        obj = act("finalize", org="A", w=1)
        print(
            obj["invoice"], bill()["status"], "hosted URL available", bool(obj["url"])
        )
    elif stage in ("decline", "pay"):
        attempt(stage == "decline")
    elif stage == "adjusted":
        check(len(s["incidents"]) == 1, "Verify one fault first")
        if bill("B")["status"] == "paid":
            print("Already settled", bill("B")["invoice"])
            return
        act("invoice", org="B", w=1)
        amount = bill("B")["verified"]
        check(amount in (266, 267), "Expected one draft credit")
        act("finalize", org="B", w=1)
        attempt(False, "B", amount)
    elif stage == "credit":
        check(
            bill()["status"] in ("paid", "credit pending", "needs attention")
            and any(
                h["type"] == "invoice.paid" and h["invoice"] == bill()["invoice"]
                for h in s["hooks"]
            )
            and s["clock"]["w"] == 2,
            "Requires paid window 1",
        )
        if not s["incidents"]:
            h = next(x["h"] for x in s["chunks"] if x["scope"] == "public")
            act("corrupt", id=h)
            print(act("verify")["message"])
        check(len(state()["incidents"]) == 1, "No incident")
        act("invoice", org="A", w=1)
        wait(
            lambda: any(
                h["type"] == "credit_note.created" and h["invoice"] == bill()["invoice"]
                for h in state()["hooks"]
            )
        )
        print("Verified net cents", bill()["verified"])
        act("seed")
        print(act("verify")["message"])
    else:
        raise SystemExit("Choose draft, finalize, decline, pay, adjusted or credit")


if __name__ == "__main__":
    try:
        run(sys.argv[1])
    except stripe.StripeError as exc:
        raise SystemExit(
            f"{type(exc).__name__} {exc.code} {getattr(exc, 'param', None)} {exc.request_id}"
        )
