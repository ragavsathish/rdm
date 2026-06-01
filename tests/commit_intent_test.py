from __future__ import annotations

import subprocess
from pathlib import Path


def init_repo(path: Path) -> None:
    subprocess.check_call(["git", "init"], cwd=path, stdout=subprocess.DEVNULL)
    subprocess.check_call(["git", "config", "user.email", "test@example.com"], cwd=path)
    subprocess.check_call(["git", "config", "user.name", "Test User"], cwd=path)


def stage_file(repo: Path, relative_path: str, content: str) -> None:
    file_path = repo / relative_path
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(content)
    subprocess.check_call(["git", "add", relative_path], cwd=repo)


def test_build_intent_extracts_staged_task_ac_and_docs(tmp_path: Path) -> None:
    from rdm.commit_intent import build_intent

    init_repo(tmp_path)
    stage_file(
        tmp_path,
        "backlog/tasks/hhllm-001 - Gate unsafe output.md",
        """---
id: HHLLM-001
title: Gate unsafe output
---

## Acceptance Criteria
- [ ] #1 Unsafe recommendation is blocked
""",
    )
    stage_file(tmp_path, "rdm/dhf/design/HHLLM-001-design.md", "# Design\n\nHHLLM-001")

    intent = build_intent(repo=tmp_path)

    assert "HHLLM-001" in intent.tasks
    assert "HHLLM-001:#1" in intent.acceptance_criteria
    assert intent.docs == ["rdm/dhf/design/HHLLM-001-design.md"]
    assert "backlog/tasks/hhllm-001 - Gate unsafe output.md" in intent.changed_files


def test_prepare_and_validate_commit_message(tmp_path: Path) -> None:
    from rdm.commit_intent import prepare_commit_message, validate_commit_message

    init_repo(tmp_path)
    stage_file(tmp_path, "src/feature.ts", 'allure.story("HHLLM-001"); allure.tag("HHLLM-001:#1");')
    msg_file = tmp_path / "COMMIT_EDITMSG"
    msg_file.write_text("Implement safety gate\n")

    assert prepare_commit_message(msg_file, repo=tmp_path) == 0
    message = msg_file.read_text()
    assert "Backlog-RDM:" in message
    assert "HHLLM-001" in message
    assert "HHLLM-001:#1" in message
    assert validate_commit_message(msg_file, repo=tmp_path) == 0


def test_validate_commit_message_fails_when_block_is_stale(tmp_path: Path) -> None:
    from rdm.commit_intent import validate_commit_message

    init_repo(tmp_path)
    stage_file(tmp_path, "src/feature.ts", 'allure.tag("HHLLM-001:#1");')
    msg_file = tmp_path / "COMMIT_EDITMSG"
    msg_file.write_text(
        """Implement safety gate

Backlog-RDM:
  Contract: backlog-rdm-commit-intent/v1
  Tasks:
    HHLLM-999
"""
    )

    assert validate_commit_message(msg_file, repo=tmp_path) == 1


def test_validate_commit_message_passes_without_relevant_staged_files(tmp_path: Path) -> None:
    from rdm.commit_intent import validate_commit_message

    init_repo(tmp_path)
    stage_file(tmp_path, "README.md", "# Readme")
    msg_file = tmp_path / "COMMIT_EDITMSG"
    msg_file.write_text("Update readme\n")

    assert validate_commit_message(msg_file, repo=tmp_path) == 0
