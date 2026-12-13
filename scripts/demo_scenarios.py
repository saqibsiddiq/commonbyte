"""Generate public sample projections without loading operator credentials."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory


def generate():
    output = Path("frontend/src/scenarios.json").resolve()
    with TemporaryDirectory() as temp:
        os.environ.update(
            DATABASE_URL="sqlite:///" + temp + "/sample.db",
            DEMO_MODE="true",
            STORAGE_CENTS="100",
            TRANSFER_CENTS="1",
            PYTHON_DOTENV_DISABLED="1",
        )
        from backend import db
        from backend.main import Action, action, state

        db.init()
        scenarios = []
        for mask in range(8):
            for bit, org in enumerate("ABC"):
                if mask & (1 << bit):
                    action("join", Action(org=org), db.operator)
            view = state(db.operator)
            scenarios.append(
                {
                    "rate": view["rate"],
                    "orgs": [
                        {
                            key: org[key]
                            for key in (
                                "id",
                                "name",
                                "logical",
                                "standard",
                                "allocated",
                            )
                        }
                        for org in view["orgs"]
                    ],
                    "chunks": [
                        dict(
                            scope=c["scope"],
                            size=c["size"],
                            healthy=bool(c["healthy"]),
                            owners=c["owners"],
                            h=c["h"][:12] if c["scope"] == "public" else "",
                        )
                        for c in view["chunks"]
                    ],
                }
            )
            for org in "ABC":
                if any(f["org"] == org for f in view["files"]):
                    action("leave", Action(org=org), db.operator)
        assert [o["allocated"] for o in scenarios[7]["orgs"]] == [400, 300, 200]
        # Sign a synthetic public record in a disposable workspace. Publish only
        # the public key and a single shared line, never the signer or tenant data.
        action("seed", Action(), db.operator)
        action("settle", Action(w=1), db.operator)
        row = next(
            r
            for r in state(db.operator)["ledger"]
            if r["kind"] == "shared" and r["org"] == "A" and r["cents"] == 34
        )
        output.with_name("proof.json").write_text(
            json.dumps(
                {
                    "key": db.signer.public_key().public_bytes_raw().hex(),
                    "message": db.canonical(row["receipt"]).decode(),
                    "signature": row["sig"],
                },
                indent=2,
            )
            + "\n"
        )
        output.write_text(json.dumps(scenarios, indent=2) + "\n")


if __name__ == "__main__":
    generate()
