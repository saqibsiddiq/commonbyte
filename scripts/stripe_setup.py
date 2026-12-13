"""Configure forwarding without putting secrets in arguments or output."""

import os, subprocess, sys, tomllib, re
from pathlib import Path
from dotenv import load_dotenv, set_key


def setup():
    hackathon = "--hackathon" in sys.argv
    path = Path("data/hackathon.env" if hackathon else ".env")
    load_dotenv(path, override=hackathon)
    if hackathon and not os.getenv("STRIPE_SECRET_KEY", "").startswith("sk_test_"):
        raise SystemExit("Set the hackathon sandbox key first")
    cli = Path(sys.executable).parent / "stripe"
    if not cli.exists():
        cli = "stripe"
    config = "data/hackathon.toml" if hackathon else "data/stripe.toml"
    args = [str(cli), "listen", "--config", str(Path(config).resolve())]

    path.touch(mode=0o600, exist_ok=True)
    path.chmod(0o600)
    key = os.getenv("STRIPE_SECRET_KEY")
    if not key:

        def find(d):
            if "test_mode_api_key" in d:
                yield d
            for v in d.values():
                if isinstance(v, dict):
                    yield from find(v)

        profiles = list(find(tomllib.loads(Path("data/stripe.toml").read_text())))
        if len(profiles) != 1:
            raise SystemExit("Select a sandbox in .env")
        key = profiles[0]["test_mode_api_key"]
        if not key.startswith(("sk_test_", "rk_test_", "rkcs_test_")):
            raise SystemExit("Unknown test credential format")
        set_key(".env", "STRIPE_SECRET_KEY", key)
        set_key(".env", "STRIPE_PUBLISHABLE_KEY", profiles[0]["test_mode_pub_key"])
    if not key.startswith(("sk_test_", "rk_test_", "rkcs_test_")):
        raise SystemExit("Sandbox required")
    env = dict(os.environ, STRIPE_API_KEY=key)
    result = subprocess.run(
        args + ["--print-secret"], capture_output=True, env=env, timeout=35
    )
    secret = re.search(rb"whsec_[A-Za-z0-9]+", result.stdout)
    if not secret or result.returncode:
        raise SystemExit("Listener authorization failed")
    set_key(path, "STRIPE_WEBHOOK_SECRET", secret[0].decode())
    print("Webhook secret configured", flush=True)
    if "--listen" in sys.argv:
        with subprocess.Popen(
            args
            + [
                "--all-snapshot",
                "--forward-to",
                f"127.0.0.1:{5188 if hackathon else 5173}/api/webhook",
            ],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        ) as proc:
            for line in proc.stdout:
                if "Ready" in line:
                    print("Listener ready", flush=True)
                if "ERROR" in line or "Failed" in line:
                    print("Listener error", flush=True)
            raise SystemExit(proc.wait())


if __name__ == "__main__":
    setup()
