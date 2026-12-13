"""Validate the separate recurring fee for a controlled-mode customer."""

from scripts.rehearse import pay, db, check, client, attach, state, act, wait, stripe


def run():
    i = "B"
    with db() as d:
        org = pay.customer(d, i)
        check(
            org["mode"] == "controlled" and not org["session"],
            "Requires a separate membership customer",
        )
        price = pay.catalog(d, False)["membership"]
    method = attach(org["customer"], "pm_card_visa")
    with db() as d:
        sub = pay.send(
            d,
            "subscription/" + i,
            client.subscriptions.create,
            dict(
                customer=org["customer"],
                default_payment_method=method,
                items=[{"price": price}],
                metadata={"commonbyte": i},
                payment_behavior="error_if_incomplete",
                cancel_at_period_end=True,
            ),
        )
    print("Membership", sub["id"], sub["status"], flush=True)
    wait(
        lambda: any(
            o["id"] == i and o["status"] == "active" and o["sub"] == sub["id"]
            for o in state()["orgs"]
        )
    )
    print(act("preview", org=i))


if __name__ == "__main__":
    try:
        run()
    except stripe.StripeError as exc:
        raise SystemExit(f"{type(exc).__name__} {exc.code} {exc.request_id}")
