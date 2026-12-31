# Compliance

Slice 05. Gap analysis of a document set against the checklist of a standard, the coverage
report, and the checklists RDM ships.

- `spec.feature`: the accepted scenarios (`@item-05-001` to `@item-05-006`).
- `allium/compliance.allium`: rules `Gap`, `Coverage`, `TailorProfile`, and
  `CheckDocumentStructure`; surface `GapAnalysis`, the need this context is home to.
- `event-model/area.edn`: screen `gap-analysis`.
- `event-model/compliance.edn`: commands `gap`, `coverage`, `tailor-profile`, and
  `check-document-structure` and their events.
