# RDM Löyly Harness

RDM adopts the **11 byte-identical `SHARED` Löyly harness files** (`stamp_item_ids.clj`,
`gen_checklist.clj`, `score.clj`, `scoreboard.clj`, `hjson.clj`, `spec.feature`,
`oracle.sh`, `fence.sh`, `verify.sh`, `check.sh`, `modules.sh`) with zero forks.

## Single Source of Truth for the Spec

RDM's spec lives in `.pi/spec/<context>/` (7 bounded contexts, **50 stamped `@item-NN-SSS`
scenarios**, 14 user needs across all 7 contexts, Allium models, Grain event models, and
`.pi/spec/event-storm.edn`). `docs/plan/01-specification` .. `07-publishing` symlink
directly to `../../.pi/spec/*` (excluded from MkDocs in `mkdocs.yml`) so **one copy of
every scenario** serves both RDM's own dogfood gates and Löyly's checklist oracle
(`harness/oracle/checklist.golden.json`).

### Golden Checklist History
- **48 items (Cycles 01–05):** Initial Löyly adoption + 5 *Simple Made Easy* de-complections.
- **50 items (Cycle 06+):** Added `@item-05-005` (declarative checklist tailoring profiles with mandatory rationale and parameter binding) and `@item-05-006` (controlled document structure governance for required frontmatter and code-fence-aware ATX headings) to `05-compliance`; re-recorded `harness/oracle/checklist.golden.json` (`scoreboard-01.golden` unchanged).

## Layout

| Path | Role |
|---|---|
| `harness/{stamp_item_ids,gen_checklist,score,scoreboard,hjson}.clj` + `*.sh` + `spec.feature` | The 11 `SHARED` Löyly harness files (byte-identical to `ragavsathish/loyly`) |
| `harness/config.sh` | Per-repo configuration (`APP_DIR=impl`, `PORT=8905`, `PLAN_DIR=docs/plan`, `FENCED_PATHS="impl rdm tests harness/cycles"`) |
| `harness/probe.sh` | Real domain identity probe: queries live `/sparql` for `>= 48` projected requirements (`item-01-001`..`item-07-010`) and proves SPARQL Update is refused `403` |
| `harness/oracle/checklist.golden.json` & `scoreboard-01.golden` | Recorded 48-item golden checklist across Slices `01..07` and Cycle 01 scoreboard golden |
| `harness/project/rdm/model.json` | C4 container/component plates (`record`, `gates`, `graph`, `publishing` → 7 slices, 48 items) for `loyly-posterior` (Stan NUTS) and C4 modeling |
| `harness/project/rdm/rdm.panel.json` | Full 48-item grading panel plan (`loyly.grading-panel-plan.v1`) |
| `harness/project/rdm/lanes/python.md` | Python/vendor stack bindings separated out of `.pi/spec/` (INV-2) |
| `harness/project/rdm/check-firewall.sh` | Automated enforcer for INV-2 stack-free specs, zero cross-context Allium leaks, and per-context `event-model/area.edn` ownership |
| `harness/project/rdm/allure-to-verdicts.clj` | Pure Babashka bridge turning `dhf/allure-results/` + `checklist.golden.json` into `verdicts.json` for `bb harness/score.clj` |
| `impl/test.sh` & `impl/start.sh` | Two-entry-point gate contract delegating to firewall, ruff, pytest/Allure, release gate, SHACL validation, and live read-only SPARQL surface |

## Quick Commands

```sh
./harness/check.sh --local                         # 117/117 oracle + config check (0 skipped)
./harness/modules.sh --siblings ../loyly           # verify zero fork against upstream Löyly
./harness/project/rdm/check-firewall.sh            # INV-2 stack-free spec & Allium isolation check
./harness/verify.sh                                # full suite + boot inside 10s + live SPARQL probe
./harness/fence.sh /tmp/rdm-clean-room             # build & prove a clean-room clone (deletes impl/, rdm/, tests/, harness/cycles/)
bb harness/project/rdm/allure-to-verdicts.clj \
  --results dhf/allure-results \
  --checklist harness/oracle/checklist.golden.json \
  --out /tmp/rdm-verdicts.json                     # derive Löyly verdicts from Allure results
bb harness/score.clj 01 --verdicts /tmp/rdm-verdicts.json
bb harness/scoreboard.clj 01
```

## Simple Made Easy De-complections Applied

All five architectural & spec complections identified during adoption are resolved in this PR:

1. **What vs. How (`INV-2`):** Stack/vendor details (`rdm.pytest_plugin`, GitHub Actions, Jinja2 filter names, `typst`, AWS Graph Explorer, `Makefile`/`Dockerfile`/wheel) moved out of `.pi/spec/*/spec.feature` into `harness/project/rdm/lanes/python.md`, enforced by `harness/project/rdm/check-firewall.sh`.
2. **Coarse mega-scenarios split (`44 → 48` items):** Split plain Gherkin discovery (`@item-01-006`), risk classification/STRIDE/link/policy scoring (`@item-02-004`), nested verification step failures & orphan tags (`@item-03-004`), and cross-repository verification report provenance (`@item-07-010`), each backed by dedicated `@allure.tag` acceptance tests.
3. **Single declarative release-gate engine:** Unified `rdm/release/gate.py` (`evaluate_policy` → `GateFinding`) and `rdm/graph/shapes.ttl` (`rdm:GateFindingShape` over `rdm:finding`) so `rdm story release-gate` and `rdm graph validate` execute one rule source and agree by construction.
4. **Zero cross-context Allium leaks:** Every bounded context now owns its own Allium surface(s) and `event-model/area.edn` (added `ReadSpecification` / `:specification/read-specification` and `CollectTestEvidence` / `:test_evidence/collect-evidence`; relocated `GatesReusableInCi`, `RisksProjectedWithShapes`, `DmrIndexFromFrontmatter`, and `VerificationReportForAReviewer` into their owning contexts), enforced by `check-firewall.sh`.
5. **Deterministic self-contained acceptance checks:** Replaced the ambient `when present` `loyly/` submodule assertion in `@item-01-001`/`@item-01-005` with deterministic checks against RDM's own committed `.pi/plan` and `checklist.golden.json` (keeping the external submodule check isolated in an optional non-gating test).
