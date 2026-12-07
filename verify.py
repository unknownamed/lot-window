"""Integration check against a running Lot Window service and unmodified CSVs."""

import csv, json, sys
from datetime import date, timedelta
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen


def main():
    url = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:18437"
    root = Path(__file__).parent / ".fixture"
    inv = list(
        csv.DictReader((root / "productInventory.csv").open(encoding="utf-8-sig"))
    )
    cat = json.load(urlopen(url + "/api/items"))
    assert set(x["code"] for x in cat) == {r["ProductId"] for r in inv}
    tests = 0
    for item in cat:
        lots = [r for r in inv if r["ProductId"] == item["code"]]
        for ship in ("2026-12-11", "2026-12-22", "2027-01-31"):
            cutoff = (date.fromisoformat(ship) + timedelta(days=21)).isoformat()
            elig = sorted(
                [
                    r
                    for r in lots
                    if r["ExpirationDate"][:10] > cutoff and float(r["Quantity"]) > 0
                ],
                key=lambda r: (r["ExpirationDate"][:10], r["id"]),
            )
            for units in (1, 100, 1000000):
                expected = []
                left = units
                for r in elig:
                    qty = min(left, int(float(r["Quantity"])))
                    if qty:
                        expected.append((r["id"], qty))
                    left -= qty
                args = urlencode(dict(item=item["code"], ship=ship, units=units))
                j = json.load(urlopen(url + "/api/plan?" + args))
                assert [(v["lot"], v["units"]) for v in j["picks"]] == expected
                assert j["filled"] + left == units and j["shortage"] == left
                assert j["held"] == sum(
                    int(float(r["Quantity"]))
                    for r in lots
                    if not r["ExpirationDate"] or r["ExpirationDate"][:10] <= cutoff
                )
                tests += 1
    for suffix, expected in [
        ("item=PART004&units=-1&ship=2026-12-11", 400),
        ("item=PART004&units=1&ship=2026-12-10", 400),
        ("item=PART999&units=1&ship=2026-12-11", 404),
        ("item=PART004&ship=2026-12-11", 400),
    ]:
        try:
            urlopen(url + "/api/plan?" + suffix)
            raise AssertionError("Invalid arguments accepted")
        except HTTPError as e:
            assert e.code == expected and json.load(e)["error"]
    link = url + "/api/pick.csv?item=PART004&units=100&ship=2026-12-11"
    with urlopen(link) as r:
        assert r.headers.get("Content-Disposition", "").endswith('.csv"')
        sheet = list(csv.DictReader(r.read().decode().splitlines()))
    assert sum(int(v["units"]) for v in sheet if v["line_type"] == "picks") == 100
    print(
        f"{tests} plans from {len(cat)} stocked items matched independent CSV calculations; four invalid requests and CSV export passed."
    )


if __name__ == "__main__":
    main()
