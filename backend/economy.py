import json
from collections import defaultdict
from fractions import Fraction as F

from cryptography.exceptions import InvalidSignature

from backend.db import (
    S,
    canonical,
    check,
    log,
    now,
    one,
    policy,
    rate,
    rows,
    transfer,
    uid,
)

from . import db as cfg


def owners(d):
    refs = {}
    for f in rows(d, "select * from file order by org"):
        for h in set(json.loads(f["manifest"])):
            refs.setdefault((f["scope"], h), set()).add(f["org"])
    return [
        dict(x, owners=sorted(refs[(x["scope"], x["h"])]))
        for x in rows(d, "select * from chunk order by scope,h")
        if (x["scope"], x["h"]) in refs
    ]


def clock(d):
    return one(d, "select * from clock")


def advance(d, ticks):
    c = clock(d)
    end = c["t"] + ticks
    check(0 < ticks and end <= 100, "Advance within this window")
    d.execute(
        "insert into segment values(?,?,?,?,?,?)",
        (c["w"], c["t"], end, json.dumps(owners(d)), policy, now()),
    )
    d.execute("update clock set t=?", (end,))
    log(d, f"Window {c['w']} advanced to {end}%")


def split(costs, target=None):
    result = {k: int(v) for k, v in costs.items()}
    if target is None:
        target = int(sum(costs.values()) + F(1, 2))
    left = target - sum(result.values())
    check(0 <= left <= len(costs), "Invalid settlement target", 409)
    for k in sorted(costs, key=lambda k: (result[k] - costs[k], k))[:left]:
        result[k] += 1
    return result


def allocate(parts):
    by = defaultdict(lambda: defaultdict(F))
    physical = F()
    for ticks, chunks in parts:
        if ticks == 0:
            continue
        for x in chunks:
            value = F(x["size"] * rate * ticks, S * 100)
            physical += value
            for org in x["owners"]:
                by[org][x["scope"] + "/" + x["h"]] += value / len(x["owners"])
    total = split({i: sum(v.values()) for i, v in by.items()})
    check(sum(total.values()) == int(physical + F(1, 2)), "Budget imbalance", 409)
    return total, sorted(
        [
            (i, r, v, a)
            for i, cost in by.items()
            for r, a in split(cost, total[i]).items()
            for v in [cost[r]]
        ]
    )


def projection(d):
    c = clock(d)
    parts = [
        (s["end"] - s["start"], json.loads(s["snapshot"]))
        for s in rows(d, "select * from segment where w=?", c["w"])
    ]
    return allocate(parts + [(100 - c["t"], owners(d))])


def valid(receipt, sig):
    try:
        cfg.signer.public_key().verify(bytes.fromhex(sig), canonical(receipt))
        return True
    except (InvalidSignature, ValueError):
        return False


def record(d, w, i, kind, r, exact, cents, evidence, ident=None):
    ident = ident or uid()
    receipt = dict(
        id=ident,
        org=i,
        kind=kind,
        window=w,
        resource=r,
        exact_charge_units=str(exact),
        cents=cents,
        policy=policy,
        evidence=evidence,
        at=now(),
    )
    sig = cfg.signer.sign(canonical(receipt)).hex()
    d.execute(
        "insert into ledger values(?,?,?,?,?,?,?,?)",
        (ident, w, i, kind, r, cents, canonical(receipt).decode(), sig),
    )
    return ident


def settle(d):
    c = clock(d)
    w = c["w"]
    if c["t"] < 100:
        advance(d, 100 - c["t"])
    total, lines = projection(d)
    for i, r, v, a in lines:
        record(
            d,
            w,
            i,
            "shared" if r.startswith("public/") else "private",
            r,
            v,
            a,
            f"segments/{w}",
        )
    for x in rows(
        d, "select org,sum(bytes) as n from movement where w=? group by org", w
    ):
        v = F(x["n"] * transfer, S)
        record(
            d,
            w,
            x["org"],
            "transfer",
            "ingress",
            v,
            int(v + F(1, 2)),
            dict(bytes=x["n"]),
        )
    for x in rows(d, "select distinct org from ledger where w=?", w):
        d.execute("insert into bill(w,org,status) values(?,?,'pending')", (w, x["org"]))
    d.execute("insert into closed values(?,?,?)", (w, sum(total.values()), now()))
    d.execute("update clock set t=0,w=w+1")
    log(d, f"Window {w} settled · {sum(total.values())}¢ storage")


def incident(d, scope, h):
    if not d.execute(
        "update chunk set healthy=0 where scope=? and h=? and healthy=1", (scope, h)
    ).rowcount:
        return
    files = rows(
        d, "select id,name,org from file where scope=? and instr(manifest,?)", scope, h
    )
    ident = uid()
    d.execute(
        "insert into incident values(?,?,?,?,?)",
        (ident, scope, h, json.dumps(files), now()),
    )
    log(d, "Integrity failure · " + h[:12])
    for f in files:
        x = rows(
            d,
            "select * from ledger where w=(select max(w) from closed) and org=? and resource=? and kind in ('shared','private')",
            f["org"],
            scope + "/" + h,
        )
        if (
            x
            and x[0]["cents"]
            and not rows(
                d, "select id from ledger where kind='sla' and resource=?", x[0]["id"]
            )
        ):
            e = x[0]
            d.execute(
                "update bill set status='credit pending',verified=null where w=? and org=?",
                (e["w"], e["org"]),
            )
            record(d, e["w"], e["org"], "sla", e["id"], -e["cents"], -e["cents"], ident)
            log(d, f"{e['org']} · SLA credit {e['cents']}¢")
