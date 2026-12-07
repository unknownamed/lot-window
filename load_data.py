"""Run from a fresh, dedicated SCO contest instance in the SC namespace."""

import csv
import hashlib
import io
from decimal import Decimal
from pathlib import Path
import iris

origin = Path("/tmp/lotwindow")
hashes = {
    "products.csv": "f94d761d56e7a3d0efee4edc5bdb36565413592c5e1f941d370077978b98de52",
    "productInventory.csv": "18791bc28acfb60d9817953a66834a31b1417be0d794702c0a09ca5274315104",
}


def rows(file):
    raw = (origin / file).read_bytes()
    if hashlib.sha256(raw).hexdigest() != hashes[file]:
        raise ValueError("Source version mismatch: " + file)
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


products, inventory = rows("products.csv"), rows("productInventory.csv")
if iris.system.Process.NameSpace() != "SC":
    raise RuntimeError("Expected a dedicated SC namespace")
iris.tstart()
try:
    for r in products:
        iris.sql.exec(
            "INSERT OR UPDATE INTO SC_Data.Product (uid,productNumber,name,productCategory,dataSource) VALUES (?,?,?,?,?)",
            "LW-" + r["ID"],
            r["ID"],
            r["Name"],
            r["Category"],
            "LotWindowContest",
        )
    for r in inventory:
        iris.sql.exec(
            "INSERT OR UPDATE INTO SC_Data.ProductInventory (uid,productId,siteLocationId,lotNumber,quantity,quantityUom,expirationDate) VALUES (?,?,?,?,?,?,?)",
            "LW-" + r["id"],
            r["ProductId"],
            r["LocationId"],
            r["id"],
            str(Decimal(r["Quantity"])),
            r["UoM"],
            r["ExpirationDate"] or None,
        )
    count = list(
        iris.sql.exec(
            "SELECT COUNT(*) FROM SC_Data.ProductInventory WHERE uid LIKE 'LW-%'"
        )
    )[0][0]
    if count != len(inventory):
        raise RuntimeError("Loaded an unexpected number of contest inventory rows")
    iris.tcommit()
    print("LOTWINDOW_LOADED", len(products), "products;", count, "lots")
except Exception:
    iris.trollback()
    raise
