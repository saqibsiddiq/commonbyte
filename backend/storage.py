import hashlib
import json
import re

from backend import db as cfg
from backend.db import S, check, db, demo, log, now, rows, sha, uid
from backend.economy import clock, incident

LIMIT = 16 * 1024 * 1024


def location(scope, h):
    return cfg.root / "chunks" / scope / h


def read(scope, h):
    try:
        data = location(scope, h).read_bytes()
    except FileNotFoundError:
        return None
    return data if sha(data) == h else None


def validate(name, manifest):
    check(
        re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_ .-]{0,119}", name) and ".." not in name,
        "Unsafe filename",
    )
    check(
        0 < len(manifest) <= LIMIT // S
        and all(re.fullmatch("[a-f0-9]{64}", h) for h in manifest),
        "Invalid manifest or size",
    )


def missing(d, i, name, manifest):
    validate(name, manifest)
    need = []
    for h in dict.fromkeys(manifest):
        if not rows(d, "select h from chunk where scope=? and h=?", i, h):
            need.append(h)
        elif read(i, h) is None:
            incident(d, i, h)
            need.append(h)
    return need


def gc(d):
    for x in rows(
        d,
        "select * from chunk c where not exists(select 1 from file f where f.scope=c.scope and instr(f.manifest,c.h))",
    ):
        d.execute("delete from chunk where scope=? and h=?", (x["scope"], x["h"]))


def sweep():
    with db() as d:
        for f in (cfg.root / "chunks").glob("*/*"):
            if not rows(
                d, "select h from chunk where scope=? and h=?", f.parent.name, f.name
            ):
                f.unlink()


def save(d, i, name, manifest, digest, payload, seed=False, public=False):
    validate(name, manifest)
    scope = "public" if public else i
    old = rows(d, "select * from file where org=? and name=?", i, name)
    check(not old or old[0]["seed"] == seed, "Protected filename")
    check(
        set(payload) <= set(manifest)
        and all(0 < len(b) <= S and sha(b) == h for h, b in payload.items()),
        "Invalid chunk",
    )
    if not seed:
        check(
            set(payload) == set(missing(d, i, name, manifest)),
            "Stale or repeated upload. Refresh the manifest",
            409,
        )
    parts = [
        payload[h]
        if h in payload
        else read(scope, h)
        if rows(d, "select h from chunk where scope=? and h=?", scope, h)
        else None
        for h in manifest
    ]
    check(
        all(parts) and all(len(b) == S for b in parts[:-1]),
        "Missing chunks. Retry sync",
    )
    data = b"".join(parts)
    check(sha(data) == digest, "File hash mismatch")
    for h, b in payload.items():
        if read(scope, h) is None:
            p = location(scope, h)
            p.parent.mkdir(exist_ok=True, parents=True)
            temp = p.with_name(uid())
            temp.write_bytes(b)
            temp.replace(p)
        d.execute("insert or replace into chunk values(?,?,?,1)", (scope, h, len(b)))
    ident = old[0]["id"] if old else uid()
    d.execute(
        "insert or replace into file values(?,?,?,?,?,?,?,?)",
        (ident, i, name, digest, len(data), scope, json.dumps(manifest), seed),
    )
    gc(d)
    sent = sum(map(len, payload.values())) if not seed else 0
    if sent:
        d.execute(
            "insert into movement values(?,?,?,?,?)",
            (clock(d)["w"], i, sent, digest, now()),
        )
    log(d, f"{i} · {name} stored · {sent} ingress bytes")
    return dict(id=ident, sent=sent)


def seed_org(d, i):
    check(i and rows(d, "select id from org where id=?", i), "Unknown organization")
    for public, n in [(True, 6), (False, dict(A=2, B=1, C=0).get(i, 0))]:
        if not n:
            continue
        blocks = [
            hashlib.shake_256(f"commonbyte-{j}-{'' if public else i}".encode()).digest(
                S
            )
            for j in range(n)
        ]
        save(
            d,
            i,
            "Orion-6.bin" if public else "adapter.bin",
            list(map(sha, blocks)),
            sha(b"".join(blocks)),
            {sha(b): b for b in blocks},
            True,
            public,
        )


def reconstruct(d, f):
    parts = []
    for h in json.loads(f["manifest"]):
        b = read(f["scope"], h)
        if b is None:
            incident(d, f["scope"], h)
        else:
            parts.append(b)
    data = b"".join(parts)
    return data if sha(data) == f["hash"] else None


def corrupt(d, h):
    check(
        demo
        and rows(
            d,
            "select id from file where scope='public' and seed=1 and instr(manifest,?)",
            h,
        )
        and re.fullmatch("[0-9a-f]{64}", h),
        "Seeded public chunks only",
    )
    b = read("public", h)
    check(b, "Already damaged")
    location("public", h).write_bytes(bytes([b[0] ^ 1]) + b[1:])
    log(d, "Demo fault injected · " + h[:12])
