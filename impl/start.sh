#!/bin/sh
# Two-entry-point gate contract: serve RDM's read-only HTTP surface in the foreground
# on 127.0.0.1:PORT within verify.sh's 10-second boot budget.
#
#   GET /          read-only JSON summary of the projected design record
#   GET/POST /sparql  delegates directly to rdm.graph.endpoint.answer (read-only;
#                     refuses SPARQL Update with 403 and SERVICE calls with 400)
set -eu

PORT="${1:-8905}"
ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
STORE="${RDM_VERIFY_STORE:-/tmp/rdm-verify-graph}"
cd "$ROOT"

if [ ! -d "$STORE" ]; then
  uv run rdm graph build --dhf dhf --store "$STORE" \
    --checklist part11_document_control --checklist csv_tool_validation
fi

exec uv run python - "$STORE" "$PORT" <<'PY'
import json
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from rdm.graph.endpoint import answer
from rdm.graph.ns import ReadOnlyError

store = Path(sys.argv[1])
port = int(sys.argv[2])


class GateSurfaceHandler(BaseHTTPRequestHandler):
    def _send(self, status: int, media: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", media)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _handle_sparql(self, fields: dict, body: str = "") -> None:
        if "update" in fields:
            return self._send(403, "text/plain", b"SPARQL Update is not accepted: the graph is read-only.\n")
        sparql = (fields.get("query") or [body])[0]
        if not sparql.strip():
            return self._send(400, "text/plain", b"no query given\n")
        try:
            media, payload = answer(store, sparql, self.headers.get("Accept", ""))
        except ReadOnlyError as error:
            status = 403 if "Update" in str(error) else 400
            return self._send(status, "text/plain", f"{error}\n".encode())
        self._send(200, media, payload)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        fields = urllib.parse.parse_qs(parsed.query)
        if parsed.path.rstrip("/") == "/sparql" or "query" in fields or "update" in fields:
            return self._handle_sparql(fields)
        if parsed.path in ("/", "/healthz"):
            body = json.dumps({"service": "rdm", "mode": "read-only", "sparql": "/sparql"}).encode()
            return self._send(200, "application/json", body)
        self._send(404, "text/plain", b"not found\n")

    def do_POST(self) -> None:
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode("utf-8", "replace")
        kind = self.headers.get("Content-Type", "").split(";")[0].strip().lower()
        if kind == "application/sparql-query":
            return self._handle_sparql({}, raw)
        if kind == "application/sparql-update":
            return self._handle_sparql({"update": [raw]})
        fields = urllib.parse.parse_qs(raw)
        if urllib.parse.urlsplit(self.path).path.rstrip("/").endswith("update"):
            fields.setdefault("update", [""])
        self._handle_sparql(fields)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Accept")
        self.end_headers()

    def log_message(self, *args) -> None:
        pass


ThreadingHTTPServer(("127.0.0.1", port), GateSurfaceHandler).serve_forever()
PY
