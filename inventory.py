import re
from datetime import date
import iris
from lot_window import SNAPSHOT, plan


def catalog():
    query = """SELECT p.productNumber,p.name,p.productCategory,COUNT(i.ID)
    FROM SC_Data.Product p JOIN SC_Data.ProductInventory i ON p.productNumber=i.productId
    WHERE p.dataSource='LotWindowContest' AND i.uid LIKE 'LW-%'
    GROUP BY p.productNumber,p.name,p.productCategory ORDER BY p.name"""
    return [
        dict(code=r[0], name=r[1], category=r[2], lots=int(r[3]))
        for r in iris.sql.exec(query)
    ]


def report(q):
    code = q.get("item", "")
    if not re.fullmatch("[A-Z]{4}[0-9]{3}", code):
        raise ValueError("Choose an item from the catalogue.")
    try:
        ship = date.fromisoformat(q.get("ship", ""))
    except ValueError:
        raise ValueError("Enter a ship date in YYYY-MM-DD format.") from None
    try:
        units = int(q.get("units", ""))
    except ValueError:
        raise ValueError(
            "Enter a whole number between 1 and 1,000,000 units."
        ) from None
    rows = iris.sql.exec(
        """SELECT lotNumber,TO_CHAR(expirationDate,'YYYY-MM-DD'),quantity,COALESCE(quantityReserved,0)
                        FROM SC_Data.ProductInventory WHERE uid LIKE 'LW-%' AND productId=? AND siteLocationId=?""",
        code,
        "LOC-WARE-001",
    )
    lots = [
        dict(lot=r[0], expires=r[1] or None, on_hand=int(r[2]), reserved=int(r[3]))
        for r in rows
    ]
    if not lots:
        raise LookupError("No snapshot inventory for that item.")
    return dict(item=code, snapshot=SNAPSHOT.isoformat(), **plan(lots, ship, units))
