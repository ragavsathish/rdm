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
