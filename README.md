# Lot Window

**TL;DR** — Give the Harrisburg warehouse an item, a ship date and a quantity. Lot Window reads CrunchCo inventory from InterSystems Supply Chain Orchestrator, returns a first-expiry-first-out pick sheet, and explains every expiry hold and shortage. Run `python start.py` with Docker running, then open <http://127.0.0.1:18437>.

![Pick sheet for a hundred units of gingerbread cookies, with eligible and held lots](pick-sheet.png)

## Try the warehouse task

1. Keep **Gingerbread Cookies (PART004)** selected. Plan 100 units for December 11, 2026. Of the 233 eligible units, the sheet takes 93 from the January 4 lot and 7 from the January 14 lot.
2. Open **Held lots**. The January 1 lot has 70 units, exactly 21 days of life after the ship date. It remains on hold under the stated inclusive rule. The expired November lot is listed separately.
3. Request **1,000** units. The sheet selects all 233 eligible units and reports a shortage of 767. Download the CSV to see the precise lot IDs, the exceptions and the unfilled quantity.
4. Change the ship date. The prior sheet disappears immediately, so a picker cannot mistakenly export a sheet for the previous date.

The dashboard is a read-only plan against the December 11 snapshot. Future dates model shelf-life changes using the same stock balances. No orders, shipments, stock reservations or live warehouse readings are invented.

## Install and run

You need Python 3.10+ and Docker with Compose v2 and Linux-container support. No Python packages, vendor password, cloud service or API key is needed. The first startup requires internet access for the official SCO Community Edition image and two pinned CSVs.

```sh
git clone https://github.com/unknownamed/lot-window.git
cd lot-window
python start.py
```

When the script reports ready, browse <http://127.0.0.1:18437>. Use `python3` if your system calls Python 3 by that name. Windows PowerShell and Linux/macOS shells can use the same commands. A working Docker engine with Compose permissions is a prerequisite. The local demo binds only to the loopback interface and caps the container at two CPU cores and 1.8 GB RAM. To use another port set the environment variable `LOT_WINDOW_PORT` before starting.

```sh
python -m unittest -v test_planner
python verify.py
python start.py down
```

The last command stops this project's container and network. A fresh start reimports the snapshot. If you use another port, pass its base URL to the check, e.g. `python verify.py http://127.0.0.1:18438`.

## Integrate the planner

This developer toolkit ships a standalone planning function, an HTTP API running inside an IRIS process, and the reference pick-sheet application. It addresses the next-expiring-lot task in the Holiday Rush Supply Chain contest.

| GET | Result |
| --- | --- |
| `/api/items` | Catalogue of products with snapshot inventory |
| `/api/plan?item=PART004&ship=2026-12-11&units=100` | Ordered picks, holds, eligible units and shortage |
| `/api/pick.csv?item=PART004&ship=2026-12-11&units=100` | Downloadable picks and hold reasons |

A request for one unit returns the first eligible lot in `picks[0]` when one exists. A product with no eligible units returns HTTP 200 with an empty pick list and an explicit shortage. Unknown inventory products return 404. Invalid dates, nonpositive quantities and duplicate query fields return 400. The date range is December 11, 2026 through January 31, 2027. Quantities are positive whole units.

The engine reads native `SC_Data.ProductInventory` and `SC_Data.Product` rows in the SC namespace through InterSystems embedded Python. Bound parameters scope the item and warehouse. The read-only HTTP adapter uses the Python standard library inside that process. Other apps can import `lot_window.plan(lots, ship_date, units)` without importing the database adapter. Each lot record has `lot`, `expires`, `on_hand` and `reserved` values. The example data uses integral units. The adapter selects only the contest fixture.

## Allocation and evidence

- Available units = max(0, on hand minus reserved). Reservations are never used to make a plan appear complete.
- Ship-date expiry and every expiry through ship date + 21 days are held. Missing expiry is held for review. Older dates are labelled expired.
- Among eligible lots, earlier expiry wins. Full lot ID breaks ties. A partial draw never exceeds the balance.
- Each plan has an auditable conservation check: requested = picked + short. Held stock is excluded from eligible totals.

`start.py` downloads and verifies the byte-level SHA-256 of each file from the [official contest dataset](https://github.com/isc-chlangle/sc-developer-contest-setup/tree/90f15b90705043aab2cd79092db925acc3604a62/dataset) before starting the service. The loader maps 24 product records and 120 original inventory lots into native SCO tables in one transaction. Sixteen products have inventory. The reference CSVs are not redistributed in this repository.

Five unit tests cover shelf-life boundaries, missing values, reserved inventory, ordering and validation. An independent integration check derives 144 expected plans directly from the organizer CSVs, compares them with the live IRIS API, then checks four error cases and CSV output. Browser testing covered desktop and 390-pixel mobile layouts, keyboard entry, held-lot disclosure, invalid zero quantity, recovery and CSV download.

## Technology bonuses

| Feature | Evidence |
| --- | --- |
| Embedded Python | `inventory.py`, `load_data.py` and `server.py` execute in the SCO instance |
| Reproducible Docker setup | `compose.yaml` and `start.py` bootstrap the required SCO image, fixture and loopback service |

The table documents implemented features. Bonus eligibility and scoring are determined by the organizers.

## Production disclosure

The entrant supplied a principle for shared resources: preserve another person's existing claim even when that limits one's own work. The AI assistant selected the warehouse use case, designed the allocation and interface, wrote the implementation and documentation, and executed the verification. The official warehouse case and sample data come from InterSystems. Code is released under the MIT licence.
