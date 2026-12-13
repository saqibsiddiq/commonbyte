"""Create a separate test subscription, then submit and reconcile its settled usage."""

from scripts.rehearse import (
    act,
    attach,
    client,
    db,
    check,
    pay,
    state,
    wait,
    stripe,
    sys,
)


def run(stage):
    name = "Northstar Research"
    if not any(o["name"] == name for o in state()["orgs"]):
        act("add", name=name, mode="native", country="GB")
    org = next(o for o in state()["orgs"] if o["name"] == name)
    i = org["id"]
    check(org["mode"] == "native", "Requires dedicated native customer")
    if stage == "subscribe":
        with db() as d:
            prices = pay.catalog(d)
            cust = pay.customer(d, i)["customer"]
        method = attach(cust, "pm_card_visa")
        with db() as d:
            check(not org["session"], "Checkout already started")
            sub = pay.send(
                d,
                "subscription/" + i,
                client.subscriptions.create,
                dict(
                    customer=cust,
                    default_payment_method=method,
                    items=[{"price": v} for v in prices.values()],
                    metadata={"commonbyte": i},
                    payment_behavior="error_if_incomplete",
                    cancel_at_period_end=True,
                ),
            )
        print("Subscription", sub["id"], sub["status"], flush=True)
        wait(
            lambda: any(
                o["id"] == i and o["status"] == "active" and o["sub"] == sub["id"]
                for o in state()["orgs"]
            )
        )
        print("Subscription webhook confirmed")
    elif stage == "meter":
        check(org["status"] == "active", "No confirmed active subscription")
        if state()["clock"]["w"] == 2:
            act("join", org=i)
            act("settle", w=2)
        print(act("meter", org=i, w=2))
    elif stage == "preview":
        print(act("preview", org=i))
    else:
        raise SystemExit("Choose subscribe, meter or preview")


if __name__ == "__main__":
    try:
        run(sys.argv[1])
    except stripe.StripeError as exc:
        raise SystemExit(
            f"{type(exc).__name__} {exc.code} {getattr(exc, 'param', None)} {exc.request_id}"
        )
