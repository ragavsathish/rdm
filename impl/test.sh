#!/bin/sh
# Two-entry-point gate contract: run RDM's full verification suite and warm the
# read-only RDF graph store so impl/start.sh answers inside verify.sh's 10s boot budget.
set -eu

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
STORE="${RDM_VERIFY_STORE:-/tmp/rdm-verify-graph}"
cd "$ROOT"

echo "=== [1/6] INV-2 spec firewall & Allium isolation ==="
"$ROOT/harness/project/rdm/check-firewall.sh"

echo "=== [2/6] ruff check ==="
uv run ruff check .

echo "=== [3/6] pytest (unit tests + acceptance suite with Allure evidence) ==="
uv run pytest tests --ignore=tests/acceptance
uv run pytest tests/acceptance --clean-alluredir --alluredir=dhf/allure-results

echo "=== [4/6] rdm story verify & release-gate ==="
uv run rdm story verify --dhf dhf --allure-results dhf/allure-results -o dhf/data/verification.yml
uv run rdm story release-gate --dhf dhf --allure-results dhf/allure-results

echo "=== [5/6] rdm graph validate (SHACL + Part 11 + CSV checklists) ==="
uv run rdm graph validate --dhf dhf --allure-results dhf/allure-results \
  --checklist part11_document_control --checklist csv_tool_validation

echo "=== [6/6] pre-build read-only RDF store for start.sh ($STORE) ==="
rm -rf "$STORE"
uv run rdm graph build --dhf dhf --allure-results dhf/allure-results --store "$STORE" \
  --checklist part11_document_control --checklist csv_tool_validation
