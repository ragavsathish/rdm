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
