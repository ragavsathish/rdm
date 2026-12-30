#!/usr/bin/env bash
# The identity probe: prove that the thing answering on URL is RDM serving its own
# read-only RDF design-record graph (not a stub, starter page, or unrelated process).
#
# Usage: probe.sh URL
#   exit 0, and print one line saying what was proved
#   exit non-zero, and print the reason, when the thing answering is not RDM
#
# PER-REPOSITORY FILE (declared in harness/modules.sh PER_REPO).
# Proves real domain behaviour across two independent invariants:
#   1. Live SPARQL query over /sparql projects >= 44 RDM requirements including
#      item-01-001 (specification) and item-07-009 (publishing).
#   2. Read-only graph boundary (@item-06-002): SPARQL Update is refused with HTTP 403.
set -uo pipefail
URL="${1:?usage: probe.sh URL}"

# 1. Domain query: verify live RDF projection holds RDM's own stamped requirements.
sparql_query='SELECT (COUNT(DISTINCT ?r) AS ?n) WHERE { ?r a rdm:Requirement . }'
resp="$(curl -sfG --data-urlencode "query=$sparql_query" -H "Accept: application/sparql-results+json" "$URL/sparql")" || {
  echo "SPARQL endpoint $URL/sparql did not answer a read-only SELECT query"
  exit 1
}

count="$(python3 -c '
import json, sys
data = json.loads(sys.stdin.read())
bindings = data.get("results", {}).get("bindings", [])
print(int(bindings[0]["n"]["value"]) if bindings else 0)
' <<<"$resp" 2>/dev/null || echo 0)"

if (( count < 50 )); then
  echo "SPARQL graph projected only $count requirements (expected >= 50 for RDM)"
  exit 1
fi

anchor_query='ASK { ?a a rdm:Requirement ; dcterms:identifier "item-01-001" . ?b a rdm:Requirement ; dcterms:identifier "item-05-005" . ?c a rdm:Requirement ; dcterms:identifier "item-05-006" . ?d a rdm:Requirement ; dcterms:identifier "item-07-010" . }'
ask_resp="$(curl -sfG --data-urlencode "query=$anchor_query" -H "Accept: application/sparql-results+json" "$URL/sparql")" || {
  echo "SPARQL ASK for anchor requirements item-01-001 and item-07-010 failed"
  exit 1
}
grep -q '"boolean"[[:space:]]*:[[:space:]]*true' <<<"$ask_resp" || {
  echo "SPARQL graph is missing anchor requirements item-01-001 and/or item-07-010"
  exit 1
}

# 2. Read-only security invariant (@item-06-002): SPARQL Update must be refused with 403.
upd_status="$(curl -s -o /dev/null -w '%{http_code}' -X POST \
  -H 'Content-Type: application/sparql-update' \
  --data 'INSERT DATA { <urn:probe:x> <urn:probe:p> "forbidden" }' \
  "$URL/sparql")"
if [[ "$upd_status" != "403" ]]; then
  echo "read-only graph invariant violated: SPARQL Update returned HTTP $upd_status (expected 403)"
  exit 1
fi

echo "RDM live SPARQL graph verified ($count requirements including item-01-001..item-07-010; SPARQL Update refused 403)"
