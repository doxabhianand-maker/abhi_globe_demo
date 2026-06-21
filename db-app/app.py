"""DB-backed web microservice using only the Python standard library.

Talks to PostgreSQL via the bundled `psql` client (subprocess) so no
third-party driver / pip install is required -- ideal for locked-down
clusters with no PyPI access.

All DB connection details come from standard PG* environment variables
(PGHOST, PGPORT, PGDATABASE, PGUSER, PGPASSWORD), so the service can be
pointed at any PostgreSQL instance purely via config (ConfigMap/Secret).
"""
import html
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

PORT = int(os.environ.get("PORT", "8080"))
ROW_SEP = "\x1e"   # record separator
COL_SEP = "\x1f"   # unit separator


def sql_literal(value):
    """Safely turn a Python string into a single-quoted SQL string literal.

    Doubles embedded single quotes and drops NUL bytes. Used instead of
    psql client-side variables (which aren't interpolated in -c mode).
    """
    return "'" + str(value).replace("\x00", "").replace("'", "''") + "'"


def _psql(sql):
    """Run a SQL statement via psql, returning (ok, rows_or_error).

    rows is a list of lists (strings). Uses control-char field/record
    separators so ordinary data never collides with the delimiter.
    """
    cmd = [
        "psql",
        "--no-align",
        "--tuples-only",
        "--quiet",
        "--field-separator", COL_SEP,
        "--record-separator", ROW_SEP,
        "-v", "ON_ERROR_STOP=1",
        "-c", sql,
    ]
    try:
        out = subprocess.run(
            cmd, capture_output=True, text=True, timeout=15
        )
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)
    if out.returncode != 0:
        return False, (out.stderr or out.stdout).strip()
    raw = out.stdout.strip(ROW_SEP + "\n")
    if not raw:
        return True, []
    rows = [r.split(COL_SEP) for r in raw.split(ROW_SEP) if r != ""]
    return True, rows


def ensure_seed():
    """Create the demo table and seed rows if empty (idempotent)."""
    ddl = (
        "CREATE TABLE IF NOT EXISTS items ("
        "  id SERIAL PRIMARY KEY,"
        "  name TEXT NOT NULL,"
        "  category TEXT NOT NULL,"
        "  price NUMERIC(10,2) NOT NULL,"
        "  created_at TIMESTAMPTZ NOT NULL DEFAULT now()"
        ");"
        "INSERT INTO items (name, category, price)"
        "  SELECT * FROM (VALUES"
        "    ('Wireless Mouse','peripherals',24.99),"
        "    ('Mechanical Keyboard','peripherals',89.50),"
        "    ('USB-C Hub','accessories',39.00),"
        "    ('27\" Monitor','displays',219.99),"
        "    ('Laptop Stand','accessories',32.75)"
        "  ) AS v(name,category,price)"
        "  WHERE NOT EXISTS (SELECT 1 FROM items);"
    )
    for attempt in range(1, 31):
        ok, err = _psql(ddl)
        if ok:
            print("DB seed/verify OK", flush=True)
            return True
        print(f"DB not ready (attempt {attempt}/30): {err}", flush=True)
        time.sleep(2)
    print("WARNING: could not seed DB after retries", flush=True)
    return False


def conn_info():
    return {
        "host": os.environ.get("PGHOST", "(unset)"),
        "port": os.environ.get("PGPORT", "5432"),
        "database": os.environ.get("PGDATABASE", "(unset)"),
        "user": os.environ.get("PGUSER", "(unset)"),
        # password intentionally never exposed
    }


class Handler(BaseHTTPRequestHandler):
    def _json(self, code, payload):
        body = json.dumps(payload, indent=2, default=str).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _html(self, code, body_str):
        body = body_str.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        if path == "/healthz":
            ok, _ = _psql("SELECT 1;")
            self._json(200 if ok else 503, {"status": "ok" if ok else "db-unavailable"})
            return

        if path == "/api/items":
            name_filter = query.get("q", [""])[0]
            if name_filter:
                ok, rows = _psql(
                    "SELECT id,name,category,price,created_at FROM items "
                    "WHERE name ILIKE '%' || " + sql_literal(name_filter)
                    + " || '%' ORDER BY id;"
                )
            else:
                ok, rows = _psql(
                    "SELECT id,name,category,price,created_at FROM items ORDER BY id;"
                )
            if not ok:
                self._json(500, {"error": rows})
                return
            items = [
                {
                    "id": int(r[0]),
                    "name": r[1],
                    "category": r[2],
                    "price": float(r[3]),
                    "created_at": r[4],
                }
                for r in rows
            ]
            self._json(200, {"count": len(items), "connection": conn_info(), "items": items})
            return

        if path == "/" or path == "/index.html":
            self._html(200, self._render_page(query.get("q", [""])[0]))
            return

        self._json(404, {"error": "not found", "path": path})

    def _render_page(self, name_filter):
        info = conn_info()
        ok, rows = _psql("SELECT 1;")
        db_status = "connected" if ok else "unavailable"
        if name_filter:
            okq, data = _psql(
                "SELECT id,name,category,price,created_at FROM items "
                "WHERE name ILIKE '%' || " + sql_literal(name_filter)
                + " || '%' ORDER BY id;"
            )
        else:
            okq, data = _psql(
                "SELECT id,name,category,price,created_at FROM items ORDER BY id;"
            )
        if not okq:
            data = []
        trs = "".join(
            "<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r) + "</tr>"
            for r in data
        )
        badge_color = "#16a34a" if ok else "#dc2626"
        return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>int-tks-demo &middot; DB microservice</title>
<style>
  body {{ font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
         margin: 0; background: #0f172a; color: #e2e8f0; }}
  .wrap {{ max-width: 880px; margin: 0 auto; padding: 32px 20px; }}
  h1 {{ font-size: 22px; margin: 0 0 4px; }}
  .sub {{ color: #94a3b8; margin: 0 0 24px; }}
  .card {{ background: #1e293b; border: 1px solid #334155; border-radius: 12px;
          padding: 18px 20px; margin-bottom: 20px; }}
  .grid {{ display: grid; grid-template-columns: 140px 1fr; row-gap: 6px; column-gap: 12px; }}
  .k {{ color: #94a3b8; }}
  .badge {{ display:inline-block; padding:2px 10px; border-radius:999px;
           color:#fff; font-size:12px; background:{badge_color}; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
  th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid #334155; }}
  th {{ color: #94a3b8; font-weight: 600; }}
  input {{ background:#0f172a; border:1px solid #334155; color:#e2e8f0;
          padding:8px 10px; border-radius:8px; width:240px; }}
  button {{ background:#2563eb; color:#fff; border:0; padding:8px 14px;
           border-radius:8px; cursor:pointer; }}
  code {{ color:#fbbf24; }}
</style></head>
<body><div class="wrap">
  <h1>int-tks-demo</h1>
  <p class="sub">A Python microservice talking to PostgreSQL on OpenShift.</p>

  <div class="card">
    <div class="grid">
      <div class="k">DB status</div><div><span class="badge">{db_status}</span></div>
      <div class="k">Host</div><div><code>{html.escape(info['host'])}</code></div>
      <div class="k">Port</div><div><code>{html.escape(info['port'])}</code></div>
      <div class="k">Database</div><div><code>{html.escape(info['database'])}</code></div>
      <div class="k">User</div><div><code>{html.escape(info['user'])}</code></div>
    </div>
  </div>

  <div class="card">
    <form method="get" action="/" style="margin-bottom:14px;">
      <input type="text" name="q" placeholder="Filter by name..." value="{html.escape(name_filter)}">
      <button type="submit">Search</button>
    </form>
    <table>
      <thead><tr><th>ID</th><th>Name</th><th>Category</th><th>Price</th><th>Created</th></tr></thead>
      <tbody>{trs or '<tr><td colspan=5>No rows</td></tr>'}</tbody>
    </table>
  </div>

  <p class="sub">JSON API: <code>/api/items</code> &middot; <code>/api/items?q=mouse</code> &middot; health: <code>/healthz</code></p>
  <p class="sub">Rendered at {datetime.now(timezone.utc).isoformat()}</p>
</div></body></html>"""

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)


if __name__ == "__main__":
    print(f"int-tks-demo DB service starting on :{PORT}", flush=True)
    print(f"connection target: {conn_info()}", flush=True)
    ensure_seed()
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
