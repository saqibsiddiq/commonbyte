"""Preflight the local auditor ahead of a stage demonstration."""

from backend import db
from backend.intelligence import warm_auditor

if __name__ == "__main__":
    db.init()
    if not db.demo:
        raise SystemExit("AI preflight requires a demo workspace.")
    if not warm_auditor():
        raise SystemExit(
            "No verified model response. Check Ollama and qwen2.5:7b-instruct."
        )
    print("Qwen answered the demo preflight. Requested one hour of model residency.")
