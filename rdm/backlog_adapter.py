"""Backlog.md markdown adapter.

RDM owns this adapter so Backlog.md can remain upstream-clean. The adapter is
purposefully narrow: it parses Backlog.md task frontmatter and structured
Acceptance Criteria checklists into a stable RDM-facing shape.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


AC_SECTION_PATTERN = re.compile(
    r"^##\s+Acceptance Criteria\s*\n(?P<body>.*?)(?=^##\s+|\Z)",
    re.IGNORECASE | re.MULTILINE | re.DOTALL,
)
AC_LINE_PATTERN = re.compile(r"^-\s+\[(?P<checked>[ xX])\]\s+(?P<body>.+?)\s*$")
AC_KEY_PATTERN = re.compile(r"^(?P<key>#\d+)\s+(?P<text>.+)$")
TASK_REF_PATTERN = re.compile(r"\b(?P<task>[A-Z][A-Z0-9]*-\d+(?:\.\d+)?)\b")
AC_REF_PATTERN = re.compile(r"\b(?P<task>[A-Z][A-Z0-9]*-\d+(?:\.\d+)?):(?P<key>#\d+)\b")

REFERENCE_SCAN_DIRS = ("rdm", "dhf", "docs", "src", "test", "tests", "v2")
REFERENCE_SCAN_SUFFIXES = {
    ".feature",
    ".js",
    ".jsx",
    ".json",
    ".md",
    ".py",
    ".ts",
    ".tsx",
    ".txt",
    ".yaml",
    ".yml",
}
REFERENCE_SCAN_EXCLUDE_DIRS = {
    ".git",
    ".mypy_cache",
    ".pytest_cache",
    ".venv",
    "__pycache__",
    "dist",
    "node_modules",
}


@dataclass
class BacklogAcceptanceCriterion:
    """A parsed Backlog.md acceptance criterion."""

    id: str
    index: int
    text: str
    checked: bool
    key: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "index": self.index,
            "key": self.key,
            "text": self.text,
            "checked": self.checked,
        }


@dataclass
class BacklogTask:
    """A parsed Backlog.md task."""

    id: str
    title: str
    status: str
    path: str
    labels: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    documentation: list[str] = field(default_factory=list)
    acceptance_criteria: list[BacklogAcceptanceCriterion] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "status": self.status,
            "path": self.path,
            "labels": self.labels,
            "dependencies": self.dependencies,
            "documentation": self.documentation,
            "acceptance_criteria": [ac.to_dict() for ac in self.acceptance_criteria],
        }


@dataclass
class BacklogParseResult:
    """Parsed Backlog.md task graph."""

    contract: str = "rdm-backlog-adapter/v1"
    tasks: list[BacklogTask] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "contract": self.contract,
            "tasks": [task.to_dict() for task in self.tasks],
            "errors": self.errors,
        }


def split_frontmatter(content: str) -> tuple[dict[str, Any], str]:
    """Split YAML frontmatter from markdown body."""
    normalized = content.replace("\r\n", "\n")
    if not normalized.startswith("---\n"):
        return {}, normalized.strip()

    end = normalized.find("\n---", 4)
    if end == -1:
        return {}, normalized.strip()

    raw_frontmatter = normalized[4:end]
    body = normalized[end + len("\n---") :].strip()
    data = yaml.safe_load(raw_frontmatter) or {}
    if not isinstance(data, dict):
        return {}, body
    return data, body


def _as_string_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item) for item in value if str(item).strip()]
    if str(value).strip():
        return [str(value)]
    return []


def _normalize_ac_key(raw_key: str, fallback_index: int) -> str:
    key = raw_key.strip()
    if key.startswith("#"):
        key = key[1:]
    if key.isdigit():
        return f"#{key}"
    return f"#{fallback_index}"


def _compose_ac_id(task_id: str, key: str) -> str:
    return f"{task_id}:{key}"


def parse_acceptance_criteria(task_id: str, body: str) -> list[BacklogAcceptanceCriterion]:
    """Parse the Backlog.md Acceptance Criteria section."""
    match = AC_SECTION_PATTERN.search(body.replace("\r\n", "\n"))
    if not match:
        return []

    criteria: list[BacklogAcceptanceCriterion] = []
    fallback_index = 1
    for line in match.group("body").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("<!--"):
            continue

        checkbox = AC_LINE_PATTERN.match(stripped)
        if not checkbox:
            continue

        checked = checkbox.group("checked").lower() == "x"
        raw_body = checkbox.group("body").strip()
        key_match = AC_KEY_PATTERN.match(raw_body)
        if key_match:
            key = _normalize_ac_key(key_match.group("key"), fallback_index)
            text = key_match.group("text").strip()
        else:
            key = f"#{fallback_index}"
            text = raw_body

        criteria.append(
            BacklogAcceptanceCriterion(
                id=_compose_ac_id(task_id, key),
                index=fallback_index,
                key=key,
                text=text,
                checked=checked,
            )
        )
        fallback_index += 1

    return criteria


def parse_task_file(task_path: Path, root: Path | None = None) -> BacklogTask:
    """Parse one Backlog.md task file."""
    content = task_path.read_text()
    frontmatter, body = split_frontmatter(content)
    task_id = str(frontmatter.get("id", "")).strip()
    if not task_id:
        raise ValueError(f"{task_path}: missing task id")

    path = str(task_path if root is None else task_path.relative_to(root))
    return BacklogTask(
        id=task_id,
        title=str(frontmatter.get("title", "")).strip(),
        status=str(frontmatter.get("status", "")).strip(),
        path=path,
        labels=_as_string_list(frontmatter.get("labels")),
        dependencies=_as_string_list(frontmatter.get("dependencies")),
        documentation=_as_string_list(frontmatter.get("documentation")),
        acceptance_criteria=parse_acceptance_criteria(task_id, body),
    )


def iter_task_files(backlog_dir: Path) -> list[Path]:
    """Return active and completed Backlog.md task files."""
    files: list[Path] = []
    for subdir in ("tasks", "completed"):
        task_dir = backlog_dir / subdir
        if task_dir.exists():
            files.extend(sorted(task_dir.glob("*.md")))
    return files


def parse_backlog(backlog_dir: Path) -> BacklogParseResult:
    """Parse a Backlog.md directory."""
    result = BacklogParseResult()
    for task_path in iter_task_files(backlog_dir):
        try:
            result.tasks.append(parse_task_file(task_path, root=backlog_dir.parent))
        except Exception as error:
            result.errors.append(f"{task_path}: {error}")
    return result


def validate_backlog(backlog_dir: Path) -> BacklogParseResult:
    """Parse and validate Backlog.md task IDs and AC IDs."""
    result = parse_backlog(backlog_dir)
    task_ids: dict[str, str] = {}
    ac_ids: dict[str, str] = {}

    for task in result.tasks:
        if task.id in task_ids:
            result.errors.append(f"duplicate task id {task.id}: {task_ids[task.id]} and {task.path}")
        task_ids[task.id] = task.path

        for ac in task.acceptance_criteria:
            if ac.id in ac_ids:
                result.errors.append(f"duplicate acceptance criterion id {ac.id}: {ac_ids[ac.id]} and {task.path}")
            ac_ids[ac.id] = task.path

    return result


def _task_prefix(task_id: str) -> str:
    return task_id.split("-", 1)[0]


def _is_relative_to(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def iter_reference_files(repo_root: Path, backlog_dir: Path) -> list[Path]:
    """Return text files that may carry RDM/Allure references to Backlog IDs."""
    files: list[Path] = []
    resolved_backlog_dir = backlog_dir.resolve()
    for dirname in REFERENCE_SCAN_DIRS:
        root = repo_root / dirname
        if not root.exists():
            continue
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            if path.suffix.lower() not in REFERENCE_SCAN_SUFFIXES:
                continue
            if any(part in REFERENCE_SCAN_EXCLUDE_DIRS for part in path.parts):
                continue
            if _is_relative_to(path.resolve(), resolved_backlog_dir):
                continue
            files.append(path)
    return files


def validate_backlog_references(backlog_dir: Path, repo_root: Path) -> BacklogParseResult:
    """Validate RDM/docs/source references against parsed Backlog.md IDs."""
    result = validate_backlog(backlog_dir)
    task_ids = {task.id for task in result.tasks}
    ac_ids = {ac.id for task in result.tasks for ac in task.acceptance_criteria}
    task_prefixes = {_task_prefix(task_id) for task_id in task_ids}

    if not task_ids:
        return result

    for path in iter_reference_files(repo_root, backlog_dir):
        try:
            content = path.read_text(errors="replace")
        except OSError:
            continue

        relative_path = path.relative_to(repo_root)
        for match in AC_REF_PATTERN.finditer(content):
            task_id = match.group("task")
            ac_id = f"{task_id}:{match.group('key')}"
            if _task_prefix(task_id) in task_prefixes and ac_id not in ac_ids:
                result.errors.append(f"unknown acceptance criterion reference {ac_id}: {relative_path}")

        for match in TASK_REF_PATTERN.finditer(content):
            task_id = match.group("task")
            if _task_prefix(task_id) in task_prefixes and task_id not in task_ids:
                result.errors.append(f"unknown task reference {task_id}: {relative_path}")

    return result


def backlog_parse_command(backlog_dir: Path, output_format: str = "json") -> int:
    """CLI entrypoint for parsing Backlog.md."""
    result = parse_backlog(backlog_dir)
    if output_format == "json":
        print(json.dumps(result.to_dict(), indent=2, sort_keys=True))
    else:
        for task in result.tasks:
            print(f"{task.id} {task.status} {task.title}")
            for ac in task.acceptance_criteria:
                print(f"  {ac.id} {'[x]' if ac.checked else '[ ]'} {ac.text}")
        for error in result.errors:
            print(f"ERROR: {error}")
    return 1 if result.errors else 0


def backlog_validate_command(
    backlog_dir: Path,
    output_format: str = "text",
    check_refs: bool = False,
    repo_root: Path = Path("."),
) -> int:
    """CLI entrypoint for validating Backlog.md adapter parsing."""
    result = (
        validate_backlog_references(backlog_dir=backlog_dir, repo_root=repo_root)
        if check_refs
        else validate_backlog(backlog_dir)
    )
    if output_format == "json":
        print(json.dumps(result.to_dict(), indent=2, sort_keys=True))
    elif result.errors:
        print("Backlog validation failed:")
        for error in result.errors:
            print(f"- {error}")
    else:
        scope = "tasks and references" if check_refs else "tasks"
        print(f"Backlog validation passed: {len(result.tasks)} {scope}")
    return 1 if result.errors else 0
