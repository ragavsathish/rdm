#!/usr/bin/env bash
# INV-2 Spec Firewall & Allium Acyclicity Enforcer for RDM.
#
# Checks:
#   1. Zero stack/vendor leaks in .pi/spec/*/spec.feature (What vs. How).
#   2. Zero cross-context "../" Allium citations in .pi/spec/*/spec.feature.
#   3. Every bounded context under .pi/spec/* has its own event-model/area.edn.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
fails=0

echo "=== [1/3] INV-2 stack/vendor firewall on .pi/spec/*/spec.feature ==="
if hits="$(grep -rnE '\b(pytest|allure-pytest|Python|GitHub Actions|AWS Graph Explorer|Jinja2|Makefile|Dockerfile|copied wheel|reference\.docx|invert_dependencies|join_to|md_indent|typst|node_modules|__pycache__|src/app\.py|a\.py|b\.py)\b' "$ROOT"/.pi/spec/*/spec.feature)"; then
  echo "FAIL: stack/vendor vocabulary found in spec.feature:"
  echo "$hits"
  fails=$((fails + 1))
else
  echo "  ok    0 stack/vendor leaks across .pi/spec/*/spec.feature"
fi

echo "=== [2/3] Allium bounded-context isolation (zero cross-context ../ citations) ==="
if leaks="$(grep -rnE '#[[:space:]]*\.\./' "$ROOT"/.pi/spec/*/spec.feature)"; then
  echo "FAIL: cross-context Allium citation found:"
  echo "$leaks"
  fails=$((fails + 1))
else
  echo "  ok    0 cross-context Allium citations"
fi

echo "=== [3/3] Every bounded context owns an event-model/area.edn ==="
for d in "$ROOT"/.pi/spec/*/; do
  ctx="$(basename "$d")"
  if [[ ! -f "$d/event-model/area.edn" ]]; then
    echo "FAIL: $ctx is missing event-model/area.edn"
    fails=$((fails + 1))
  fi
done
(( fails == 0 )) && echo "  ok    all 7 bounded contexts own event-model/area.edn"

if (( fails > 0 )); then
  echo "firewall FAILED ($fails check(s))"
  exit 1
fi
echo "firewall OK"
