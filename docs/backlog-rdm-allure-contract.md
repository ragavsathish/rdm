# Backlog, RDM, and Allure Contract

This contract keeps Backlog.md, RDM, and test evidence complementary without
forking Backlog.md.

## Ownership

GitHub Issues own PM identity:

- user requirement issues, labeled `type:user-requirement`
- feature issues, labeled `type:feature`
- PM issue number and URL
- business-facing feature intent and requirement relationships, for example
  `Satisfies: #124`

Use the bundled GitHub issue forms in `.github/ISSUE_TEMPLATE/` so these labels
and fields are captured consistently.

Backlog.md owns work identity:

- task IDs, for example `HHLLM-001`
- subtask IDs, for example `HHLLM-001.01`
- acceptance criterion order and numeric AC keys, for example `#1`
- task state, title, labels, dependencies, and work-level notes

RDM owns controlled documentation:

- DHF documents and design decisions
- requirement origin and source backlinks
- risk controls and controlled traceability records
- story audit, sync, gap analysis, and document projections

Allure owns execution evidence:

- test result files
- test-to-task evidence tags
- test-to-acceptance-criterion evidence tags

Git owns provenance:

- staged changed files
- commit author, timestamp, and diff
- the deterministic `Backlog-RDM:` commit-message block

## ID Shape

Use GitHub issue IDs for PM requirements/features. Use Backlog.md task IDs for
implementation work. Do not mint parallel `UR-*`, `FEAT-*`, or RDM-only AC IDs.

```text
User requirement:  #124
Feature:           #238
Project issue id:  HH-238        optional display id from config
Task:       HHLLM-001
Subtask:    HHLLM-001.01
AC:         HHLLM-001:#1
Docs:       rdm/dhf/design/HHLLM-001-design.md
```

Do not create a second RDM-only AC namespace such as `AC-001` for Backlog.md
acceptance criteria. Backlog.md serializes ACs as numeric `#N` entries, so RDM
uses `TASK-ID:#N` when a globally unique AC reference is needed.

## Data Flow

```text
GitHub issue
  #124 type:user-requirement
  #238 type:feature
       Satisfies: #124
      |
      v
RDM GitHub pull projection
  pm_issues:
    id: "238"
    issue_ref: "#238"
    project_issue_id: HH-238
    pm_type: feature
    satisfies: ["124"]
      |
      v
RDM/DHF refinement
  preserves PM issue id + URL
  records implementation slice decision
      |
      v
Backlog.md task
  id: HHLLM-001
  docs/refinement: rdm/dhf/refinement/feature-238.md
  AC: #1
      |
      v
RDM adapter
  task: HHLLM-001
  ac:   HHLLM-001:#1
      |
      +--------------------+
      |                    |
      v                    v
RDM docs / risk controls   Allure tests
  ac_refs:                 allure.story("HHLLM-001")
    - HHLLM-001:#1         allure.tag("HHLLM-001:#1")
      |                    |
      +---------+----------+
                v
Git commit hook
  Backlog-RDM:
    Tasks:
      HHLLM-001
    AC:
      HHLLM-001:#1
    Docs:
      rdm/dhf/design/HHLLM-001-design.md
    Audit: full-story-audit passed
```

## Required Tags

Use the Backlog task ID for story-level evidence:

```ts
allure.story("HHLLM-001")
```

Use the Backlog task ID plus numeric AC key for AC-level evidence:

```ts
allure.tag("HHLLM-001:#1")
```

RDM no longer requires a separate `@trace` marker when the test framework can
carry the evidence tag.

## Commands

Parse Backlog.md into the RDM-facing shape:

```bash
rdm backlog parse --backlog-dir backlog --format json
```

Validate the Backlog.md task graph as seen by RDM:

```bash
rdm backlog validate --backlog-dir backlog
```

Validate RDM docs and Allure/source tags against Backlog.md IDs:

```bash
rdm backlog validate --backlog-dir backlog --check-refs --repo-root .
```

Pull GitHub Issues/PRs into release history plus PM issue projection:

```bash
rdm pull dhf/config.yml
```

Feature and user requirement issues are included in `pm_issues` when labeled
`type:feature` or `type:user-requirement`.

Preview the commit-message evidence block:

```bash
rdm commit summary
```

Install hooks that add and validate the deterministic commit block:

```bash
rdm hooks
```

## Change Rules

- Do not edit Backlog.md internals to satisfy RDM.
- If Backlog.md renumbers ACs, update RDM `ac_refs` and Allure tags in the same
  change.
- Prefer appending ACs after evidence exists. Deleting or reordering ACs changes
  `#N` references and must be treated as a traceability update.
- Store controlled document decisions in RDM/DHF, not in Backlog.md task prose.
- Commit hooks prove linkage and provenance only. Human review still decides
  whether the requirement, control, and evidence are adequate.
