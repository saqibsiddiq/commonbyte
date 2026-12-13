import base64
import binascii
import json
import secrets
import sqlite3
import threading
from contextlib import asynccontextmanager
from fractions import Fraction as F

from cryptography.hazmat.primitives import serialization
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from backend import db as cfg
from backend.db import (
    S,
    add_org,
    check,
    db,
    demo,
    env,
    init,
    log,
    one,
    rate,
    rows,
    sha,
    transfer,
    uid,
)
from backend.economy import advance, allocate, clock, owners, projection, settle, valid
from backend.storage import corrupt, gc, missing, reconstruct, save, seed_org, sweep

from . import payments as pay
from .intelligence import evidence, model_status, rank, stage_ai, warm_auditor

init()

warming = threading.Event()


def preflight():
    try:
        ready = warm_auditor()
        print(
            "Local AI preflight passed"
            if ready
            else "Local AI unavailable. Billing evidence remains available.",
            flush=True,
        )
    except Exception:
        print("Local AI preflight failed. Run make warm-ai to retry.", flush=True)
    finally:
        warming.clear()


@asynccontextmanager
async def lifespan(app):
    if stage_ai():
        warming.set()
        threading.Thread(target=preflight, daemon=True).start()
    yield


app = FastAPI(docs_url=None, redoc_url=None, lifespan=lifespan)
lock = threading.RLock()


@app.middleware("http")
async def guard(request: Request, call_next):
    if request.url.path != "/api/webhook" and request.client.host not in (
        "127.0.0.1",
        "::1",
        "testclient",
    ):
        return Response(status_code=403)
    if request.method == "POST":
        if "transfer-encoding" in request.headers:
            return Response(status_code=413)
        size = request.headers.get("content-length", "")
        if not size.isdigit() or int(size) > 24 * 1024**2:
            return Response(status_code=413)
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'"
    )
    return resp


@app.exception_handler(pay.stripe.StripeError)
async def stripe_error(req, exc):
    return JSONResponse(
        {"detail": type(exc).__name__ + " · check Stripe sandbox request logs"}, 502
    )


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/key")
def key():
    return Response(
        cfg.signer.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        ),
        "application/x-pem-file",
    )


def auth(d, token, i=None):
    if token.isascii() and secrets.compare_digest(token, cfg.operator):
        return True
    check(
        i
        and rows(
            d, "select id from org where id=? and token=?", i, sha(token.encode())
        ),
        "Access denied",
        403,
    )
    return False


@app.get("/api/state")
def state(x_token: str = Header("")):
    with lock, db() as d:
        auth(d, x_token)
        chunks = owners(d)
        current = allocate([(100, chunks)])[0]
        forecast = projection(d)[0]
        orgs = rows(
            d,
            "select id,name,country,customer,session,mode,sub,status from org order by rowid",
        )
        files = rows(d, "select * from file order by org,name")
        for f in files:
            f["manifest"] = json.loads(f["manifest"])
        for o in orgs:
            i = o["id"]
            logical = sum(f["size"] for f in files if f["org"] == i)
            o.update(
                logical=logical,
                standard=int(F(logical * rate, S) + F(1, 2)),
                allocated=current.get(i, 0),
                projected=forecast.get(i, 0),
            )
        ledger = rows(d, "select * from ledger order by rowid desc")
        for e in ledger:
            e["receipt"] = json.loads(e["receipt"])
            e["valid"] = valid(e["receipt"], e["sig"])
        windows = rows(d, "select * from closed order by w desc")
        for w in windows:
            w["allocated"] = sum(
                x["cents"]
                for x in ledger
                if x["w"] == w["w"] and x["kind"] in ("shared", "private")
            )
        return dict(
            orgs=orgs,
            files=files,
            chunks=chunks,
            clock=clock(d),
            ledger=ledger,
            windows=windows,
            bills=rows(d, "select * from bill order by w desc,org"),
            jobs=rows(
                d, "select id,state,result,error,started from job order by rowid desc"
            ),
            incidents=rows(d, "select * from incident order by rowid desc"),
            hooks=rows(
                d,
                "select h.*,v.object_id,v.invoice,v.created,v.remote_status,v.paid from hook h left join delivery v using(id) order by h.rowid desc limit 120",
            ),
            checks=rows(d, "select * from observation order by rowid desc limit 100"),
            activity=rows(d, "select * from activity order by rowid desc limit 40"),
            segments=rows(d, "select * from segment order by w desc,start"),
            demo=demo,
            stageAI=stage_ai(),
            rate=rate,
            transfer=transfer,
            chunkSize=S,
            ingress=one(d, "select coalesce(sum(bytes),0) n from movement")["n"],
            stripe=bool(env("STRIPE_SECRET_KEY")),
            restricted=(env("STRIPE_SECRET_KEY") or "").startswith("rkcs_test_"),
            payments=rows(
                d,
                "select h.id,h.at,v.invoice,v.paid,v.remote_status from hook h join delivery v using(id) where h.type='invoice.paid' and v.invoice is not null order by h.rowid desc",
            ),
            listener=bool(env("STRIPE_WEBHOOK_SECRET")),
        )


@app.get("/api/file/{i}/{ident}")
def download(i: str, ident: str, x_token: str = Header("")):
    with lock, db() as d:
        auth(d, x_token, i)
        f = one(d, "select * from file where org=? and id=?", i, ident)
        content = reconstruct(d, f)
    check(content is not None, "Corrupt content blocked", 409)
    return Response(content, media_type="application/octet-stream")


class PriorQuestion(BaseModel):
    org: str = Field(max_length=64)
    w: int
    question: str = Field(min_length=1, max_length=400)
    focus: str = Field(max_length=40)


class Audit(BaseModel):
    history: list[PriorQuestion] = Field(default_factory=list, max_length=4)
    org: str
    w: int
    question: str = Field(min_length=1, max_length=400)


@app.get("/api/evidence/{org}/{w}")
def facts(org: str, w: int, x_token: str = Header("")):
    with lock, db() as d:
        auth(d, x_token)
        return evidence(d, org, w)


@app.get("/api/ai-status")
def ai_status(x_token: str = Header("")):
    with db() as d:
        auth(d, x_token)
    if not stage_ai():
        return {"status": "disabled"}
    return {"status": "warming" if warming.is_set() else model_status()}


@app.post("/api/audit")
def audit(x: Audit, x_token: str = Header("")):
    with lock, db() as d:
        auth(d, x_token)
        report = evidence(d, x.org, x.w)
    result = rank(report, x.question, history=x.history, starting=warming.is_set())
    # The model runs outside the database lock. Never return a superseded quote.
    with lock, db() as d:
        latest = evidence(d, x.org, x.w)
    for field in ("facts", "scenario", "issues", "comparison", "forecast"):
        check(
            report[field] == latest[field],
            "Evidence changed during review. Please ask again.",
            409,
        )
    return result


class Action(BaseModel):
    org: str = ""
    id: str = ""
    name: str = ""
    country: str = "US"
    mode: str = "controlled"
    ticks: int = 25
    w: int = 0
    manifest: list[str] = Field(default_factory=list, max_length=256)
    payload: dict[str, str] = Field(default_factory=dict, max_length=256)
    digest: str = ""


@app.post("/api/action/{op}")
def action(op: str, x: Action, x_token: str = Header("")):
    i = x.org
    with lock:
        with db() as d:
            operator = auth(d, x_token, i)
            check(
                operator or op in ("missing", "save", "delete", "list"),
                "Operator only",
                403,
            )
            if i:
                one(d, "select id from org where id=?", i)
            if op == "list":
                return rows(d, "select * from file where org=?", i)
            if op == "missing":
                return missing(d, i, x.name, x.manifest)
            if op == "save":
                check(i, "Organization required")
                try:
                    payload = {
                        h: base64.b64decode(b, validate=True)
                        for h, b in x.payload.items()
                    }
                except (ValueError, binascii.Error):
                    raise HTTPException(400, "Invalid encoding")
                result = save(d, i, x.name, x.manifest, x.digest, payload)
            elif op == "delete":
                f = one(d, "select * from file where id=? and org=?", x.id, i)
                check(not f["seed"] or (demo and operator), "Protected fixture", 403)
                d.execute("delete from file where id=?", (x.id,))
                gc(d)
                log(d, i + " · deleted " + f["name"])
                result = {"message": "Reference removed"}
            elif op == "add":
                return {"token": add_org(d, uid()[:8], x.name, x.country, x.mode)}
            elif op == "settle":
                check(x.w == clock(d)["w"], "Window already settled or stale", 409)
                settle(d)
                return {"message": "Window settled and signed"}
            elif op == "verify":
                failed = sum(
                    reconstruct(d, f) is None for f in rows(d, "select * from file")
                )
                msg = (
                    f"{failed} files failed full reconstruction"
                    if failed
                    else "All files reconstructed and verified"
                )
                log(d, msg)
                return {"message": msg}
            elif op == "checkout":
                return pay.checkout(d, i)
            elif op == "customer":
                return {"customer": pay.customer(d, i)["customer"]}
            elif op in ("invoice", "finalize"):
                return pay.invoice(d, i, x.w, op == "finalize")
            elif op == "meter":
                return pay.native(d, i, x.w)
            elif op == "preview":
                return pay.preview(d, i)
            else:
                check(demo, "Demo disabled", 403)
                if op == "join":
                    seed_org(d, i)
                elif op == "seed":
                    for org in "ABC":
                        seed_org(d, org)
                elif op == "leave":
                    d.execute("delete from file where org=? and seed=1", (i,))
                    gc(d)
                    log(d, i + " · sample references removed")
                elif op == "advance":
                    advance(d, x.ticks)
                elif op == "corrupt":
                    corrupt(d, x.id)
                elif op in ("replay", "tamper", "mismatch"):
                    e = one(d, "select * from ledger order by rowid desc limit 1")
                    if op == "replay":
                        try:
                            d.execute(
                                "insert into ledger select * from ledger where id=?",
                                (e["id"],),
                            )
                        except sqlite3.IntegrityError:
                            msg = "Duplicate rejected by ledger"
                        else:
                            raise RuntimeError("Replay accepted")
                    elif op == "tamper":
                        r = json.loads(e["receipt"])
                        r["cents"] += 1
                        check(not valid(r, e["sig"]), "Tamper detection failed")
                        msg = "Modified receipt rejected"
                    else:
                        amounts = pay.expected_lines(d, e["org"], e["w"])
                        total = sum(amounts.values())
                        probe = dict(
                            customer=e["org"],
                            currency="usd",
                            status="draft",
                            auto_advance=False,
                            total=total + 1,
                            subtotal=total,
                            amount_due=total,
                        )
                        try:
                            pay.verify(probe, e["org"], amounts)
                        except HTTPException as exc:
                            msg = "Local +1¢ test · " + exc.detail
                        else:
                            raise RuntimeError("Mismatch accepted")
                    log(d, msg)
                    return {"message": msg}
                else:
                    raise HTTPException(404, "Unknown action")
                result = {
                    "message": one(
                        d, "select msg from activity order by rowid desc limit 1"
                    )["msg"]
                }
        sweep()
        return result


@app.post("/api/webhook")
async def receive(request: Request):
    raw = await request.body()

    def handle():
        with lock, db() as d:
            return pay.webhook(d, raw, request.headers.get("stripe-signature", ""))

    return await run_in_threadpool(handle)


app.mount(
    "/", StaticFiles(directory="frontend/dist", html=True, check_dir=False), name="ui"
)
