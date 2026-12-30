# RDM Löyly Harness

RDM adopts the **11 byte-identical `SHARED` Löyly harness files** (`stamp_item_ids.clj`,
`gen_checklist.clj`, `score.clj`, `scoreboard.clj`, `hjson.clj`, `spec.feature`,
`oracle.sh`, `fence.sh`, `verify.sh`, `check.sh`, `modules.sh`) with zero forks.

## Single Source of Truth for the Spec

RDM's spec lives in `.pi/spec/<context>/` (7 bounded contexts, 44 stamped `@item-NN-SSS`
scenarios, Allium models, Grain event models, and `.pi/spec/event-storm.edn`).
`docs/plan/01-specification` .. `07-publishing` symlink directly to `../../.pi/spec/*`
(excluded from MkDocs in `mkdocs.yml`) so **one copy of every scenario** serves both
RDM's own dogfood gates and Löyly's checklist oracle (`harness/oracle/checklist.golden.json`).

## Layout

| Path | Role |
|---|---|
| `harness/{stamp_item_ids,gen_checklist,score,scoreboard,hjson}.clj` + `*.sh` + `spec.feature` | The 11 `SHARED` Löyly harness files (byte-identical to `ragavsathish/loyly`) |
| `harness/config.sh` | Per-repo configuration (`APP_DIR=impl`, `PORT=8905`, `PLAN_DIR=docs/plan`, `FENCED_PATHS="impl rdm tests harness/cycles"`) |
| `harness/probe.sh` | Real domain identity probe: queries live `/sparql` for `>= 44` projected requirements (`item-01-001`..`item-07-009`) and proves SPARQL Update is refused `403` |
| `harness/oracle/checklist.golden.json` | Recorded 44-item golden checklist across Slices `01..07` |
| `harness/project/rdm/model.json` | C4 container/component plates (`record`, `gates`, `graph`, `publishing` → 7 slices) for `loyly-posterior` (Stan NUTS) and C4 modeling |
| `harness/project/rdm/rdm.panel.json` | Full 44-item grading panel plan (`loyly.grading-panel-plan.v1`) |
| `harness/project/rdm/allure-to-verdicts.clj` | Pure Babashka bridge turning `dhf/allure-results/` + `checklist.golden.json` into `verdicts.json` for `bb harness/score.clj` |
| `impl/test.sh` & `impl/start.sh` | Two-entry-point gate contract delegating to RDM's suite, release gate, SHACL validation, and live read-only SPARQL surface |

## Quick Commands

```sh
./harness/check.sh --local                         # 114/114 oracle + config check
./harness/modules.sh --siblings ../loyly           # verify zero fork against upstream Löyly
./harness/verify.sh                                # full suite + boot inside 10s + live SPARQL probe
./harness/fence.sh /tmp/rdm-clean-room             # build & prove a clean-room clone (deletes impl/, rdm/, tests/, harness/cycles/)
bb harness/project/rdm/allure-to-verdicts.clj \
  --results dhf/allure-results \
  --checklist harness/oracle/checklist.golden.json \
  --out /tmp/rdm-verdicts.json                     # derive Löyly verdicts from Allure results
bb harness/score.clj 01 --verdicts /tmp/rdm-verdicts.json
```

## Simple Made Easy Review Notes (Context & Spec De-complection Roadmap)

Reviewing RDM's 7 bounded contexts and 44 scenarios through Rich Hickey's *Simple Made Easy* lens:

- **Strengths to preserve:** Immutable git design record; stateless read-only projections rebuilt on demand (`GraphStore.replaced`); ADR 0002 separation of spec authorship vs. audit; acyclic layer DAG enforced by `tests/dependency_rule_test.py`; data-driven risk policies and composable checklists.
- **Complections to untangle incrementally across cycles:**
  1. *What vs. How in `spec.feature` (INV-2):* ~15 scenarios hardcode stack/vendor details (`rdm.pytest_plugin`, GitHub Actions YAML, Jinja2 filter names, `typst`, `mike`, AWS Graph Explorer envelope, `Dockerfile`/wheel). Moving stack bindings into lane briefs lets RDM regenerate cleanly across stacks.
  2. *Coarse mega-scenarios:* `@item-01-001`, `@item-02-002` (32 Examples rows), `@item-03-001`, and `@item-07-009` bundle 10–32 distinct invariants under single IDs, reducing diagnostic resolution in cycle scoreboards and Bayesian posteriors.
  3. *Dual release-gate engines:* `rdm/release/gate.py` (imperative Python) and `rdm/graph/shapes.ttl` (declarative SHACL) implement the same policy twice (`@item-06-004`, `@item-06-008`). Consolidating onto one declarative rule source prevents policy drift.
  4. *Cross-context Allium leaks:* Unlike the acyclic Python layers, Allium `@guarantee` tags cross-link bidirectionally (`specification` ↔ `publishing`, `specification` ↔ `release`, `test_evidence` has no own surface).
  5. *Ambient submodule dependency:* `@item-01-001`/`@item-01-005` conditionally check `loyly/` (`when present`), coupling acceptance determinism to external submodule checkout state.
