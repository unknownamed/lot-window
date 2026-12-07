"""Start a dedicated SCO instance, validate the fixture, then serve the embedded API."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parent
PIN = "90f15b90705043aab2cd79092db925acc3604a62"
FILES = {
    "products.csv": "f94d761d56e7a3d0efee4edc5bdb36565413592c5e1f941d370077978b98de52",
    "productInventory.csv": "18791bc28acfb60d9817953a66834a31b1417be0d794702c0a09ca5274315104",
}
BASE = (
    "https://raw.githubusercontent.com/isc-chlangle/sc-developer-contest-setup/"
    + PIN
    + "/dataset/"
)
PORT = int(os.environ.get("LOT_WINDOW_PORT", "18437"))
URL = f"http://127.0.0.1:{PORT}"


def docker(*args, **kwargs):
    return subprocess.run(
        ["docker", "compose", "--project-name", "lot-window", *args],
        cwd=ROOT,
        check=kwargs.pop("check", True),
        **kwargs,
    )


def ready():
    try:
        with urllib.request.urlopen(URL + "/api/items", timeout=2) as res:
            return len(json.load(res)) > 0
    except (OSError, ValueError):
        return False


def run():
    if sys.argv[1:] == ["down"]:
        docker("down")
        return
    if sys.argv[1:]:
        raise SystemExit("Usage: python start.py [down]")
    fixture = ROOT / ".fixture"
    fixture.mkdir(exist_ok=True)
    for name, expected in FILES.items():
        dest = fixture / name
        if (
            not dest.exists()
            or hashlib.sha256(dest.read_bytes()).hexdigest() != expected
        ):
            with urllib.request.urlopen(BASE + name, timeout=30) as response:
                data = response.read()
            if hashlib.sha256(data).hexdigest() != expected:
                raise SystemExit("Official fixture hash mismatch for " + name)
            dest.write_bytes(data)
    docker("up", "-d")
    if ready():
        print("Lot Window is ready at " + URL)
        return
    for _ in range(60):
        res = (
            docker(
                "exec",
                "-T",
                "sco",
                "iris",
                "session",
                "IRIS",
                "-U",
                "SC",
                input='write "SCO_READY",!\nhalt\n',
                text=True,
                capture_output=True,
                check=False,
            )
            if _ > 1
            else None
        )
        if res and "SCO_READY" in res.stdout:
            break
        time.sleep(1)
    else:
        raise RuntimeError(
            "SCO did not become ready. Run docker compose --project-name lot-window logs sco."
        )
    res = docker(
        "exec",
        "-T",
        "sco",
        "sh",
        "-c",
        "iris session IRIS -U SC </app/import.isc",
        capture_output=True,
        text=True,
    )
    if "LOTWINDOW_LOADED" not in res.stdout:
        raise RuntimeError("Inventory load failed: " + res.stdout[-800:])
    print("Verified the official 24 products and 120 lots.")
    docker(
        "exec",
        "-d",
        "sco",
        "sh",
        "-c",
        "iris session IRIS -U SC </app/start.isc >/tmp/lotwindow.log 2>&1",
    )
    for _ in range(20):
        if ready():
            print("Lot Window is ready at " + URL)
            return
        time.sleep(0.5)
    raise RuntimeError(
        "API did not start. See docker compose --project-name lot-window exec sco cat /tmp/lotwindow.log."
    )


if __name__ == "__main__":
    run()
