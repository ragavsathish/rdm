# Gap analysis — check documents against a standard

`rdm gap` checks that your documents reference every clause a standard's
checklist lists. A reference is a `[[KEY]]` block in a document, such as
`[[62304:5.1.1]]` or `[[This section fulfills X-1 and X-2]]`; the checklist
maps keys to the standard's clauses. Only text inside `[[ … ]]` counts, and a
dotted descendant covers its parent. The exact reading and matching rules are
the [compliance design](../dhf/documents/design/compliance.md#design-outputs).

```bash
rdm gap --list                                          # the built-in checklists
rdm gap 62304_2015_class_b documents/*.md               # exit 0 = covered; 3 = gaps, listed
rdm gap --coverage 62304_2015_class_b FDA-SW_2021_basic documents/*.md   # one row per checklist
rdm gap --coverage -v 62304_2015_class_b documents/*.md # …and name the missing clauses
```

Both exit 3 when a clause is missing, and 2 when nothing could be checked: a
checklist with no clauses, or a checklist, include or document that cannot be read. A
document that still holds a `TODO` placeholder is named in a warning: a fresh
`rdm init` project references every clause from templates that say nothing
yet, so its coverage means nothing until they are written.

The built-ins cover IEC 62304, ISO 14971, the FDA software, cybersecurity and
human-factors guidances, `part11_document_control`: the 21 CFR Part 11
controls for document control in git, and `csv_tool_validation`: computer
software validation of a tool used in production or the quality system (after
FDA's Computer Software Assurance guidance and ISO 13485 4.1.6 and 7.5.6). Each
item of these two names its source PDF, section and page. Audit your own
document-control procedure and tool validation against them:

```bash
rdm gap part11_document_control dhf/documents/document_control.md
rdm gap csv_tool_validation dhf/documents/tool_validation.md
```

RDM holds [its own document control](../dhf/documents/document_control.md) and
[its own tool validation](../dhf/documents/tool_validation.md) to them, and so
does the [worked example](../reference/worked-example.md), for Löyly's pi
harness.

## Your own checklists

A checklist is a plain text file. Each line is a clause key followed by its
description; `#` starts a comment; `include <name>` pulls in a built-in
checklist by name or another file, relative to the including one:

```
include 62304_2015_class_b
QMS-1 our additional internal requirement
```

## Tailoring profiles (`@item-05-005`)

When a standard clause does not apply to a product, do not silently edit a
copied checklist. Write a declarative YAML tailoring profile that points to
the base checklist, binds any `{{ param }}` values, and excludes clauses only
with an explicit rationale:

```yaml
base: part11_document_control
parameters:
  retention_years: "7"
exclusions:
  - clause: P11:11.30
    rationale: "Closed local system; no open-system transmission."
```

Pass the profile anywhere a checklist is accepted (`rdm gap tailored.yml …`,
`rdm gap -c tailored.yml …`, `rdm graph build|validate --checklist tailored.yml`).
Excluding a clause without a non-blank rationale, or naming a clause not in
`base`, is refused with exit 2; valid exclusions are disclosed with their
rationale in gap reports, coverage tables, and the projected RDF graph.

## Controlled document structure (`@item-05-006`)

To enforce required YAML frontmatter fields and required Markdown ATX headings
per document type (ignoring headings inside fenced code blocks), declare
`doc_types:` in `dhf/config.yml` or a standalone rules YAML file:

```yaml
doc_types:
  sop:
    required_frontmatter: [id, revision, owner]
    required_headings: [Purpose, Scope, Procedure]
```

Run `rdm gap --structure rules.yml dhf/documents/*.md` (exit 0 clean, exit 3
on violations, exit 2 on invalid rules or unknown `type`), or let
`rdm graph validate` and `rdm story release-gate` enforce `dhf/config.yml`'s
`doc_types:` automatically. Documents with no `type` are unaffected.

## In CI

Run gap analysis as a required check, so a document set cannot merge with a
clause no document references:

```yaml
- run: rdm gap 62304_2015_class_b dhf/documents/*.md
```
