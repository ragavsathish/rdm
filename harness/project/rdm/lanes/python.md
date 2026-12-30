# Stack Lane: Python 3.12+ (`python-rdm`)

> Lives strictly outside `.pi/spec/` and `docs/plan/` (INV-2: What vs. How).
> Every implementation, vendor, template-engine, and CI binding lives here rather than
> inside the Gherkin specification so RDM's spec remains stack-independent.

## 1. Runtime, Tooling & Package Layout

| Domain Capability | Concrete Python Stack Binding |
|---|---|
| **CLI & composition root** | `rdm/main.py` (`argparse`, `pyproject.toml` `[project.scripts] rdm = "rdm.main:main"`) via `uv` |
| **Gherkin & EDN reading** | `gherkin-official` (`rdm/specification/gherkin.py`) + pure-Python EDN reader (`rdm/kernel/edn.py`) |
| **Test-runner evidence plugin (`03-002`, `03-003`)** | `rdm.pytest_plugin` (`pytest`, `allure-pytest`, `executor.json`, `environment.properties`, GitHub Actions env vars `GITHUB_*`) |
| **Reusable CI automation (`04-004`)** | `.github/workflows/gates.yml`, `.github/workflows/design-controls.yml`, `actions/gates/action.yml`, `action.yml` |
| **RDF store, SHACL & MCP (`06-*`)** | `pyoxigraph` embedded store, `pyshacl` over `rdm/graph/shapes.ttl`, stdlib `ThreadingHTTPServer` (`rdm/graph/endpoint.py`), `mcp` stdio server (`rdm/graph/agent.py`), AWS Graph Explorer JSON envelope (`rdm/graph/explorer.py`) |
| **Document rendering & PDF (`07-*`)** | `Jinja2` filters (`invert_dependencies`, `join_to`, `md_indent`, `glob`, `include`, `gherkin`), `typst` Python package with fallback to `typst` CLI executable, Pandoc (`Makefile`, `reference.docx`, `Dockerfile`), `mkdocs` + `mkdocs-material` + `mike` (`Docs` tab) |
| **Static quality & layer enforcement** | `ruff check .` (line-length 120, E/W/F) and `tests/dependency_rule_test.py` enforcing the acyclic layer DAG declared in `dhf/documents/architecture.md` |

## 2. Two-Entry-Point Gate Contract (`impl/test.sh` & `impl/start.sh`)

- **`impl/test.sh`**: Runs `ruff`, `pytest` (unit + acceptance into `dhf/allure-results/`), `rdm story verify`, `rdm story release-gate`, `rdm graph validate` (`part11_document_control` + `csv_tool_validation`), and warms the read-only Oxigraph store at `${RDM_VERIFY_STORE:-/tmp/rdm-verify-graph}`.
- **`impl/start.sh PORT`**: Serves `/` (read-only status JSON) and `/sparql` (delegating to `rdm.graph.endpoint.answer`) within `harness/verify.sh`'s 10-second boot budget.
