import hashlib
import json
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from dotenv import load_dotenv
from fastapi import HTTPException

load_dotenv(".env")
env = os.getenv
demo = env("DEMO_MODE", "true") == "true"
base = env("APP_BASE_URL", "http://localhost:5173")
if not (env("DATABASE_URL") or "sqlite:///data/common.db").startswith("sqlite:///"):
    raise ValueError("SQLite required")
path = Path((env("DATABASE_URL") or "sqlite:///data/common.db")[10:])
root = path.parent
S = 65536
rate = int(env("STORAGE_CENTS", "100"))
transfer = int(env("TRANSFER_CENTS", "1"))
policy = f"v1-{rate}-{transfer}"
if rate <= 0 or transfer < 0 or env("STRIPE_CURRENCY", "usd") != "usd":
    raise ValueError("Invalid pricing")


def validate_keys():
    for name, prefix in [
        ("SECRET", ("sk_test_", "rkcs_test_", "rk_test_")),
        ("PUBLISHABLE", "pk_test_"),
    ]:
        key = env("STRIPE_" + name + "_KEY")
        if key and not key.startswith(prefix):
            raise ValueError("Sandbox keys only")


validate_keys()


def check(condition, msg, status=400):
    if not condition:
        raise HTTPException(status, msg)


def now():
    return datetime.now(timezone.utc).isoformat()


def uid():
    return secrets.token_hex(16)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def rows(d, q, *a):
    return [dict(r) for r in d.execute(q, a)]


def one(d, q, *a):
    found = rows(d, q, *a)
    check(found, "Record unavailable", 404)
    return found[0]


def log(d, msg):
    d.execute("insert into activity values(?,?)", (now(), msg))


@contextmanager
def db():
    d = sqlite3.connect(path, timeout=30)
    d.row_factory = sqlite3.Row
    try:
        with d:
            d.execute("begin immediate")
            yield d
    finally:
        d.close()


def secret(name):
    f = root / name
    if not f.exists():
        with open(f, "xb") as out:
            f.chmod(0o600)
            out.write(secrets.token_bytes(32))
    return f.read_bytes()


def init():
    global operator, signer
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    operator = secret("operator").hex()
    signer = Ed25519PrivateKey.from_private_bytes(secret("signer"))
    with db() as d:
        d.commit()
        d.execute("pragma journal_mode=wal")
        d.executescript("""
        create table if not exists org(id text primary key,name text unique,token text,mode text,country text,customer text unique,session text,sub text,status text);
        create trigger if not exists permanent_route before update of mode on org
          when new.mode != old.mode begin select raise(abort,'immutable settlement route'); end;
        create table if not exists file(id text primary key,org text,name text,hash text,size integer,scope text,manifest text,seed integer,unique(org,name));
        create table if not exists chunk(scope text,h text,size integer,healthy integer,primary key(scope,h));
        create table if not exists clock(w integer,t integer,policy text);
        create table if not exists segment(w integer,start integer,end integer,snapshot text,policy text,at text,primary key(w,start));
        create table if not exists movement(w integer,org text,bytes integer,hash text,at text);
        create table if not exists closed(w integer primary key,physical integer,at text);
        create table if not exists ledger(id text primary key,w integer,org text,kind text,resource text,cents integer,receipt text,sig text,unique(w,org,kind,resource));
        create table if not exists bill(w integer,org text,invoice text unique,status text,url text,verified integer,primary key(w,org));
        create table if not exists incident(id text primary key,scope text,h text,files text,at text);
        create table if not exists job(id text primary key,params text,state text,result text,started integer,error text);
        create table if not exists delivery(id text primary key,object_id text,invoice text,created integer,remote_status text,paid integer);
        create table if not exists observation(at text,org text,kind text,ref text,local integer,remote integer,matched integer);
        create table if not exists hook(id text primary key,type text,at text);
        create table if not exists activity(at text,msg text);
        """)
        for table in [
            "ledger",
            "segment",
            "closed",
            "movement",
            "hook",
            "delivery",
            "observation",
            "incident",
        ]:
            for verb in ["update", "delete"]:
                d.execute(
                    f"create trigger if not exists protect_{table}_{verb} before {verb} on {table} begin select raise(abort,'immutable'); end"
                )
        if not rows(d, "select * from clock"):
            d.execute("insert into clock values(1,0,?)", (policy,))
            for i, n, c in zip(
                "ABC", ["Atlas AI", "Boreal Labs", "Cirrus Compute"], ["US", "CA", "GB"]
            ):
                add_org(d, i, n, c, "controlled")
        check(
            one(d, "select * from clock")["policy"] == policy,
            "Use a fresh database for a new policy",
        )


def add_org(d, i, n, c, m):
    check(
        c in ["US", "CA", "GB", "DE", "FR", "SG", "AU"]
        and m in ["controlled", "native"]
        and 1 <= len(n.strip()) <= 60,
        "Invalid organization",
    )
    check(not rows(d, "select id from org where name=?", n), "Name already exists")
    token = uid() + uid()
    d.execute(
        "insert into org(id,name,token,mode,country) values(?,?,?,?,?)",
        (i, n, sha(token.encode()), m, c),
    )
    log(d, n + " registered")
    return token
