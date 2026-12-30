# RDM Gate Adapter (`impl/`)

Track notes for the two-entry-point Löyly gate contract (`impl/test.sh` and `impl/start.sh`)
wrapping RDM's Python implementation (`rdm/`, `tests/`), citing `.pi/spec/` and
`dhf/documents/architecture.md` (never the reverse).

- **`impl/test.sh`:** Runs `ruff`, `pytest tests` (emitting Allure evidence into
  `dhf/allure-results/`), `rdm story verify`, `rdm story release-gate`, `rdm graph validate`
  (Part 11 + CSV checklists), and warms the read-only Oxigraph store at
  `${RDM_VERIFY_STORE:-/tmp/rdm-verify-graph}`.
- **`impl/start.sh PORT`:** Serves `/` (read-only status) and `/sparql` (delegating to
  `rdm.graph.endpoint.answer`, enforcing the read-only `403` boundary of `@item-06-002`)
  within `harness/verify.sh`'s 10-second boot budget.
- **Clean-room fencing:** `harness/config.sh` fences `impl rdm tests harness/cycles` so
  `harness/fence.sh` removes both this adapter and the prior Python implementation when
  cutting a clean-room regeneration workspace.
