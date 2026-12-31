# Stack Lane: Babashka / Clojure (`babashka-clj`)

> Lives strictly outside `.pi/spec/` and `docs/plan/` (INV-2: What vs. How).
> Every implementation, runtime, HTTP server, serialization, and verification binding
> for the pure-Babashka clean-room regeneration lives here rather than inside the
> Gherkin specification so RDM's spec remains stack-independent.

## 1. Runtime, Tooling & Namespace Layout

| Domain Capability | Concrete Babashka / Clojure Stack Binding |
|---|---|
| **Runtime & dependency model** | Pure Babashka (`bb`, offline-safe `impl/bb.edn` = `{:paths ["src" "test" "resources"]}`, zero external dependency downloads) |
| **CLI & composition root** | `rdm.main` (`impl/src/rdm/main.clj`), invoked via `bb --config impl/bb.edn -m rdm.main ...` |
| **Shared kernel (Layer 0)** | `rdm.kernel.{util,frontmatter,edn,git,ids}` using built-in `clj-yaml.core`, `clojure.edn`, `babashka.fs`, `babashka.process`, `java.security.MessageDigest` |
| **Risk & Compliance leaves (Layer 1)** | `rdm.risk.*` (frontmatter risk policy & register evaluator), `rdm.compliance.*` (gap/coverage analyzer + 18 plain-text checklists in `impl/resources/checklists/`) |
| **Specification core (Layer 2)** | `rdm.specification.{gherkin,loyly,spec,init,adopt,validation}` (pure-Clojure Gherkin parser, Löyly slice/Allium/event-model adapter, offline project templates) |
| **Test-runner evidence (`03-002`, `03-003`, Layer 3)** | `rdm.evidence.{allure,runner}` (`clojure.test` runner emitting Allure `*-result.json`, `executor.json`, `environment.properties` via `cheshire.core`) |
| **Release gate & verification (Layer 4)** | `rdm.release.{verify,gate,bundle}` (`clj-yaml.core` verification data, release gate decision, clean-copy evidence bundle) |
| **RDF projection, SPARQL, SHACL & MCP (`06-*`, Layer 5)** | `rdm.graph.{project,sparql,validate,endpoint,explorer,mcp}` — pure-Clojure quad projection & sorted N-Quads store, read-only SPARQL 1.1 evaluator, SHACL shape validator, `org.httpkit.server` HTTP endpoint (`/` + `/sparql`, CORS, 403 on Update/`SERVICE`/`FROM`), Graph Explorer JSON export (`cheshire.core`), 4-tool read-only MCP stdio server |
| **Document rendering & PDF (`07-*`, Layer 5)** | `rdm.publishing.{render,postprocess,snippets,dmr,report,ifu}` — pure-Clojure Jinja-compatible renderer & traceability filters, code-aware Markdown post-processor, `RDOC`/`ENDRDOC` snippet collector, DMR generator, Typst CLI (`typst`) verification report PDF, `pandoc` for DOCX where invoked |
| **Code health & layer enforcement** | Simple Made Easy design (plain Clojure maps, `<= 4` args per function, flat low-complexity functions targeting CodeScene `10.00/10.00`) + `impl/test/rdm/architecture_test.clj` enforcing the acyclic Layer 0–5 DAG |

## 2. Two-Entry-Point Gate Contract (`impl/test.sh` & `impl/start.sh`)

- **`impl/test.sh`**: Runs the acyclic layer-DAG test and all unit + acceptance suites via `bb` (`clojure.test`), emits Allure results into `dhf/allure-results/`, runs `rdm story verify`, `rdm story release-gate`, and `rdm graph validate` (`part11_document_control` + `csv_tool_validation`), and warms the read-only N-Quads graph store at `${RDM_VERIFY_STORE:-/tmp/rdm-verify-graph}`.
- **`impl/start.sh PORT`**: Launches `org.httpkit.server` via `bb -m rdm.main graph serve` serving `/` (status JSON carrying `rdm`) and `/sparql` (read-only union default graph, 403 on SPARQL Update & `SERVICE`) well within `harness/verify.sh`'s 10-second boot budget.

## 3. CLI, CI-Workflow & Interop Bindings (Cycle 02 → Cycle 03 Refinements)

Concrete CLI and platform contracts derived from `docs/reference/cli.md`, `.github/workflows/gates.yml`, and Cycle 02 black-box grading:

- **`rdm adopt [TARGET]` CI workflow (`01-003`, `04-004`)**: Writes `.github/workflows/design-controls.yml` calling RDM's reusable (`workflow_call`) workflow `uses: scope-impact/rdm/.github/workflows/gates.yml@v<version>` (single `v` prefix matching installed RDM version) with `with:` inputs `rdm-ref: v<version>` and `dhf: dhf`. Never references the non-reusable `design-controls.yml`.
- **`rdm story dmr [DOCS_DIR] -o FILE` (`07-008`)**: Accepts positional `DOCS_DIR` (per `docs/reference/cli.md`) as well as `--dhf DIR` fallback, and **always** reports every skipped uncontrolled Markdown file (e.g., `notes.md` lacking frontmatter) on stderr/stdout — both when controlled documents are indexed (exit `0`) and when none are indexed (exit `1`).
- **`dhf/config.yml` `spec:` forms (`01-001`, `01-006`, `06-016`, `07-010`)**: Accepts all three documented forms — string path (`spec: ../.pi/plan`), map (`spec: {path: ...}`), and plain Gherkin config (`spec: {features: [...], exclude: [...], id_pattern: ...}`).
- **Universal `--help` / `-h`**: Top-level `rdm`, `rdm <command>`, `rdm story <subcommand>`, and `rdm graph <subcommand>` all accept `--help` / `-h` and exit `0` with concise usage.
- **Template, bundle, explorer & renderer hygiene**:
  - `invert_dependencies`: supports 1-arg (`items | invert_dependencies`), 2-arg (`items | invert_dependencies("depends_on")`), and 3-arg (`items | invert_dependencies("deps", "code")` for custom id field, default `"id"`) without throwing unhandled exceptions.
  - `rdm story evidence-bundle`: copies executed Allure result JSONs, containers, and attachments referenced by results, steps, and container `befores`/`afters` fixtures (never unreferenced stray files).
  - `rdm graph explorer-file`: defaults `connection.url` to `http://localhost:7878/sparql` and derives `connection.name` consistently from the project name.
  - `rdm story evidence-report`: resolves external `typst` strictly via `PATH` (no hardcoded `/opt/homebrew/bin/typst` fallback when absent from `PATH`), reporting missing-renderer cleanly.
  - `rdm.evidence.runner`: reads requirement tags from `:rdm/tags`, `:rdm/item`, `:tag`, `:tags`, or `:allure/tags` var metadata.

## 4. Cycle 03 → Cycle 04 Refinements (`rdm init` & Spec/Graph Polish)

- **`rdm init [-o DIR]` (`01-002`)**:
  - The scaffolded `<target>/config.yml` **MUST** include `spec: .pi/plan` so reading the initialized project with `--dhf <target>` (or `--dhf .` inside `<target>`) immediately discovers `<target>/.pi/plan/01-core -> ../spec/core` and resolves the user need `core/desk` (surface `Desk`, 0 requirements yet).
  - The scaffolded `reference.docx` **MUST** be a valid non-empty OOXML `.docx` ZIP archive (never 0 bytes), generated offline via `java.util.zip.ZipOutputStream` (or `pandoc`) with valid `[Content_Types].xml`, `_rels/.rels`, and `word/document.xml`.
- **RDF/MCP `rdm:source` formatting (`01-001`, `01-006`, `06-001`)**: Never append `:line` a second time when `source` already carries a `:line` suffix (emit `path:5`, never `path:5:5`).
- **Event-model keyword matching (`01-005`)**: Match command `:produces` keywords against event-storm `:id` keywords by unqualified `(name kw)` as well as exact keyword equality (so `:desk/checklist-derived` matches `:checklist-derived`).

## 5. Cycle 04 → Cycle 05 Refinements (`evidence-report` & SPARQL Polish)

- **`rdm story evidence-report` (`07-009`)**:
  - Every failed or broken run in the rendered Typst PDF **MUST** display both `statusDetails.message` AND `statusDetails.trace` (verbatim, safely Typst-escaped), verified via `pdftotext` in acceptance tests.
  - Suppress both synthetic (`"captured output"`, `"requirement copy"`) and standard Allure capture attachment names (`"stdout"`, `"stderr"`, `"log"`, `"Captured stdout call"`, `"Captured stderr call"`, `"Captured log call"`, `"requirement.feature"`) to SHA-256-only rather than inlining their text.
- **SPARQL & Graph polish (`06-003`)**:
  - Support `GROUP BY`, `COUNT(...)`, and `GROUP_CONCAT(...)` over both CLI `rdm graph query` and live HTTP `/sparql` (never HTTP 400).
  - Emit `rdf:type skos:Collection` alongside `rdf:type rdm:Checklist` on projected checklists so direct `?chk a skos:Collection` queries match without requiring RDFS inference.

## 6. Cycle 05 → Cycle 06 Refinements (Option 2 Governance & Git Merge Landing)

- **Checklist Tailoring / Profiles (`05-005`)**:
  - A `.yml` / `.yaml` profile passed to `rdm gap [PROFILE] [FILES...]` (including `-c` / `-v`) or `rdm graph build|validate --checklist PROFILE` is recognized as a declarative tailoring profile:
    ```yaml
    base: base.txt          # built-in checklist name or relative/absolute path
    parameters:
      retention_years: "7"  # substitutes {{ retention_years }} in clause descriptions
    exclusions:
      - clause: C-3
        rationale: "Offline tool; no remote transfer"
    ```
  - Fail-closed validation (exit `2`): missing/unreadable `base`, empty base checklist, exclusion with missing/blank `rationale` (naming the clause), or exclusion naming a clause not in `base` (naming the unknown clause).
  - Active clauses = base clauses minus validly excluded clauses; `rdm gap` exits `0` when all active clauses are referenced, prints parameter-bound descriptions where displayed, and discloses every tailored exclusion with its rationale (both in default gap output and `-c` coverage summary, where active total / missing / covered / percent count active clauses).
  - In `rdm graph build|validate --checklist PROFILE`: excluded clauses do NOT produce gap violations and are projected with `rdm:tailoredClause` / `rdm:exclusionRationale` (plus `rdfs:comment` / `dcterms:description`) so SPARQL queries can audit every waiver and its rationale.
- **Controlled Document Structure Governance (`05-006`)**:
  - Declarative structure rules live either in a standalone YAML file (`rdm gap --structure RULES_YML [FILES...]`) or under `doc_types:` in `dhf/config.yml` (evaluated automatically by `rdm graph validate` and `rdm story release-gate`):
    ```yaml
    doc_types:
      sop:
        required_frontmatter: [id, revision, owner]
        required_headings: [Purpose, Scope, Procedure]
    ```
    (Standalone `RULES_YML` accepts either top-level `doc_types: {...}` or direct `{sop: {...}}` map.)
  - For each controlled document declaring frontmatter `type: <t>`:
    - If `<t>` is unknown (not in `doc_types`), fail cleanly (`exit 2` in `rdm gap --structure`, `exit 1` violation in `rdm graph validate`) naming `<t>` and the document.
    - Check every field in `required_frontmatter` is present and non-blank in YAML frontmatter.
    - Check every heading in `required_headings` appears as a real Markdown ATX heading (`#`..`######` followed by whitespace and matching title, trimmed) **strictly outside fenced code blocks** (backtick ```` ``` ```` or tilde `~~~`, including inside blockquotes/lists).
    - Documents with no `type` declared (and no `default` rule) pass with zero structure violations.
    - Violations exit `3` in `rdm gap --structure` (exit `0` when clean) and exit `1` in `rdm graph validate`, naming the document path/ID, every missing frontmatter field, and every missing heading.
- **Git Multi-Commit Branch Merge Landing (`06-011`)**:
  - `rdm.kernel.git/landing-info` **MUST** resolve the landing merge commit on the default branch for ANY commit on a merged feature branch — even when the feature branch has additional commits after the document edit before `git merge --no-ff`!
  - Algorithm: compute `first-parent-set` = `git rev-list --first-parent HEAD` and `ancestry-path` = `git rev-list --ancestry-path --reverse <commit>..HEAD`; if `<commit>` is already in `first-parent-set`, it landed directly (`<commit>`), else the landing commit is the **first** SHA in `ancestry-path` that is a member of `first-parent-set` (NEVER inspect only direct merge second-parent `M^2`!). Test explicitly with a multi-commit feature branch in both `core_test.clj` and `graph_test.clj`.

## 7. Cycle 06 → Cycle 07 Refinements (`explorer-file` Subtree Pruning & Polish)

- **Graph Explorer `--exclude` Cascade (`06-005`)**:
  - When excluding classes (e.g., `--exclude TestRun`), cascade removal transitively to **all** dependent subtrees hanging exclusively from excluded nodes (e.g., outer `TestStep` → nested child `TestStep`s → step `Attachment`s → `TestParameter`s). Never rely on single-pass `degree == 0` pruning, which leaves mutually connected nested subtrees as disconnected floating islands!
  - Algorithm: track excluded node IDs `E`; iteratively add any node `v` whose **all** incoming parent edges (e.g. `rdm:step`, `rdm:attachment`, `rdm:parameter` or any edge whose source is in `E`) come solely from `E` (or prune connected components containing only dependent classes with zero edges to kept non-dependent nodes) until fixpoint. Explicitly test nested child `TestStep`s + step `Attachment` under `--exclude TestRun` in `graph_test.clj`!
- **Option 2 & Publishing Polish**:
  - `05-005` tailoring profiles accept both `clause:` and `clause_key:` on `exclusions` entries.
  - `07-009` Typst verification report disables smartquotes (`#set smartquote(enabled: false)`) so ASCII `"` in failure messages and stack traces renders verbatim.
  - `07-004` `rdm collect` strips only `min(marker-col, leading-spaces-of-line)` so column-0 body lines under an indented `# RDOC` marker are never truncated.

## 8. Cycle 08 → Cycle 09 Refinements (Strict Cross-Model Codex Edge Cases)

- **`01-001` Skipped slices surfaced:** Emit skipped `planned` / `backlog` slice names and statuses in CLI `verify` / `release-gate` / `graph build` output and `:skipped_slices` in `verification.yml`.
- **`02-004` Single finding on probability-only residual:** When a risk has probability without severity (unknown severity), emit **one** risk finding for that residual defect (never duplicate findings).
- **`03-004` Orphan / mistyped tag warnings:** Warn explicitly naming each unrecognized/mistyped requirement tag and test run (while passing release if all declared requirements pass).
- **`04-004` Phased adoption with gates off:** In `rdm adopt`, set `acceptance-tests: false`, `release-gate: false`, and `graph-validate: false` in the starter `.github/workflows/design-controls.yml` (and in `gates.yml` / `actions/gates/action.yml` verification, confirm no gate runs when `release-gate` is off and no results exist).
- **`07-002` Scenario card need chips:** Render `"need <NeedTitle>"` coverage tags on `gherkin` scenario cards by mapping each scenario's requirement ID through `verification.yml`'s user-need groups alongside `@allium-*` chips.
- **`07-009` Corrupt byte-readable result files:** Keep byte-readable corrupt `*-result.json` files (non-symlinks) in the evidence bundle and hash them into the verification report's every-result-file SHA-256 appendix while still listing them as unreadable in anomalies/manifest.
