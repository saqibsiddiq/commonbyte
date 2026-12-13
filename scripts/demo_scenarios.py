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
            DEMO_MODE="true", STORAGE_CENTS="100", TRANSFER_CENTS="1",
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
            scenarios.append({
                "rate": view["rate"],
                "orgs": [
                    {key: org[key] for key in ("id", "name", "logical", "standard", "allocated")}
                    for org in view["orgs"]
                ],
                "chunks": [
                    dict(scope=c["scope"], size=c["size"], healthy=bool(c["healthy"]),
                         owners=c["owners"], h=c["h"][:12] if c["scope"] == "public" else "")
                    for c in view["chunks"]
                ],
            })
            for org in "ABC":
                if any(f["org"] == org for f in view["files"]):
                    action("leave", Action(org=org), db.operator)
        assert [o["allocated"] for o in scenarios[7]["orgs"]] == [400, 300, 200]
        output.write_text(json.dumps(scenarios, indent=2) + "\n")


if __name__ == "__main__":
    generate()
