from __future__ import annotations

import json
from pathlib import Path


def write_task(backlog_dir: Path, relative_path: str, content: str) -> Path:
    path = backlog_dir / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return path


def test_parse_task_file_reads_frontmatter_and_acceptance_criteria(tmp_path: Path) -> None:
    from rdm.backlog_adapter import parse_task_file

    task_path = write_task(
        tmp_path,
        "backlog/tasks/hhllm-001 - Gate unsafe output.md",
        """---
id: HHLLM-001
title: Gate unsafe output
status: In Progress
labels:
  - hh-llm
dependencies:
  - HHLLM-000
documentation:
  - rdm/dhf/design/HHLLM-001-design.md
---

## Description

Implement the gate.

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Unsafe recommendation is blocked
- [x] #2 Block reason is auditable
<!-- AC:END -->
""",
    )

    task = parse_task_file(task_path, root=tmp_path)

    assert task.id == "HHLLM-001"
    assert task.status == "In Progress"
    assert task.labels == ["hh-llm"]
    assert task.dependencies == ["HHLLM-000"]
    assert task.documentation == ["rdm/dhf/design/HHLLM-001-design.md"]
    assert [ac.id for ac in task.acceptance_criteria] == ["HHLLM-001:#1", "HHLLM-001:#2"]
    assert task.acceptance_criteria[1].checked is True


def test_validate_backlog_detects_duplicate_task_ids(tmp_path: Path) -> None:
    from rdm.backlog_adapter import validate_backlog

    write_task(tmp_path, "backlog/tasks/a.md", "---\nid: HHLLM-001\ntitle: A\n---\n")
    write_task(tmp_path, "backlog/completed/b.md", "---\nid: HHLLM-001\ntitle: B\n---\n")

    result = validate_backlog(tmp_path / "backlog")

    assert any("duplicate task id HHLLM-001" in error for error in result.errors)


def test_backlog_parse_command_outputs_json(tmp_path: Path, capsys) -> None:
    from rdm.backlog_adapter import backlog_parse_command

    write_task(
        tmp_path,
        "backlog/tasks/hhllm-001.md",
        """---
id: HHLLM-001
title: Gate unsafe output
status: To Do
---

## Acceptance Criteria
- [ ] #1 Unsafe recommendation is blocked
""",
    )

    assert backlog_parse_command(tmp_path / "backlog", output_format="json") == 0
    data = json.loads(capsys.readouterr().out)

    assert data["contract"] == "rdm-backlog-adapter/v1"
    assert data["tasks"][0]["id"] == "HHLLM-001"
    assert data["tasks"][0]["acceptance_criteria"][0]["id"] == "HHLLM-001:#1"


def test_validate_backlog_references_passes_known_task_and_ac_refs(tmp_path: Path) -> None:
    from rdm.backlog_adapter import validate_backlog_references

    write_task(
        tmp_path,
        "backlog/tasks/hhllm-001.md",
        """---
id: HHLLM-001
title: Gate unsafe output
---

## Acceptance Criteria
- [ ] #1 Unsafe recommendation is blocked
""",
    )
    source_path = tmp_path / "src" / "feature.ts"
    source_path.parent.mkdir(parents=True)
    source_path.write_text('allure.story("HHLLM-001");\nallure.tag("HHLLM-001:#1");\n')

    result = validate_backlog_references(tmp_path / "backlog", tmp_path)

    assert result.errors == []


def test_validate_backlog_references_fails_unknown_task_ref(tmp_path: Path) -> None:
    from rdm.backlog_adapter import validate_backlog_references

    write_task(tmp_path, "backlog/tasks/hhllm-001.md", "---\nid: HHLLM-001\ntitle: A\n---\n")
    source_path = tmp_path / "src" / "feature.ts"
    source_path.parent.mkdir(parents=True)
    source_path.write_text('allure.story("HHLLM-999");\n')

    result = validate_backlog_references(tmp_path / "backlog", tmp_path)

    assert any("unknown task reference HHLLM-999" in error for error in result.errors)


def test_validate_backlog_references_fails_unknown_ac_ref(tmp_path: Path) -> None:
    from rdm.backlog_adapter import validate_backlog_references

    write_task(
        tmp_path,
        "backlog/tasks/hhllm-001.md",
        """---
id: HHLLM-001
title: Gate unsafe output
---

## Acceptance Criteria
- [ ] #1 Unsafe recommendation is blocked
""",
    )
    doc_path = tmp_path / "rdm" / "dhf" / "design.md"
    doc_path.parent.mkdir(parents=True)
    doc_path.write_text("Evidence: HHLLM-001:#2\n")

    result = validate_backlog_references(tmp_path / "backlog", tmp_path)

    assert any("unknown acceptance criterion reference HHLLM-001:#2" in error for error in result.errors)


def test_backlog_validate_command_checks_refs_when_enabled(tmp_path: Path, capsys) -> None:
    from rdm.backlog_adapter import backlog_validate_command

    write_task(
        tmp_path,
        "backlog/tasks/hhllm-001.md",
        """---
id: HHLLM-001
title: Gate unsafe output
---

## Acceptance Criteria
- [ ] #1 Unsafe recommendation is blocked
""",
    )
    source_path = tmp_path / "tests" / "feature_test.ts"
    source_path.parent.mkdir(parents=True)
    source_path.write_text('allure.tag("HHLLM-001:#1");\n')

    assert backlog_validate_command(
        tmp_path / "backlog",
        check_refs=True,
        repo_root=tmp_path,
    ) == 0
    assert "tasks and references" in capsys.readouterr().out
