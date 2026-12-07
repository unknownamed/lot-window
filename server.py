import csv
import io
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


sys.path.insert(0, "/app")

BASE = Path("/app")

from inventory import catalog, report


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, mime="application/json; charset=utf-8", filename=None):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
        )
        if filename:
            self.send_header(
                "Content-Disposition", 'attachment; filename="' + filename + '"'
            )
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlsplit(self.path)
        try:
            if u.path in ("/", "/style.css", "/ui.js"):
                name, mime = {
                    "/": ("index.html", "text/html"),
                    "/style.css": ("style.css", "text/css"),
                    "/ui.js": ("ui.js", "text/javascript"),
                }[u.path]
                return self.reply(
                    200, (BASE / name).read_bytes(), mime + "; charset=utf-8"
                )
            if u.path == "/api/items":
                return self.reply(200, catalog())
            if u.path not in ("/api/plan", "/api/pick.csv"):
                return self.reply(404, {"error": "Route not found."})
            raw = parse_qs(u.query, keep_blank_values=True, max_num_fields=5)
            if set(raw) != {"item", "ship", "units"} or any(
                len(v) != 1 for v in raw.values()
            ):
                raise ValueError(
                    "Supply the item, ship and units parameters exactly once."
                )
            r = report({k: v[0] for k, v in raw.items()})
            if u.path == "/api/plan":
                return self.reply(200, r)
            stream = io.StringIO(newline="")
            writer = csv.writer(stream)
            writer.writerow(
                [
                    "item",
                    "ship_date",
                    "requested",
                    "filled",
                    "shortage",
                    "line_type",
                    "lot",
                    "expires",
                    "units",
                    "reason",
                ]
            )
            for group in ("picks", "holds"):
                for line in r[group]:
                    writer.writerow(
                        [
                            r["item"],
                            r["ship"],
                            r["requested"],
                            r["filled"],
                            r["shortage"],
                            group,
                            line["lot"],
                            line["expires"],
                            line["units"],
                            line.get("reason", ""),
                        ]
                    )
            if not r["picks"] and not r["holds"]:
                writer.writerow(
                    [
                        r["item"],
                        r["ship"],
                        r["requested"],
                        r["filled"],
                        r["shortage"],
                        "empty",
                        "",
                        "",
                        0,
                        "No available units",
                    ]
                )
            self.reply(
                200,
                stream.getvalue().encode(),
                "text/csv; charset=utf-8",
                f"lot-window-{r['item']}-{r['ship']}.csv",
            )
        except ValueError as exc:
            self.reply(400, {"error": str(exc)})
        except LookupError as exc:
            self.reply(404, {"error": str(exc)})
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception:
            print("Request failed while reading inventory", file=sys.stderr)
            self.reply(
                503, {"error": "Inventory is temporarily unavailable. Try again."}
            )


HTTPServer(("0.0.0.0", 8040), Handler).serve_forever()
