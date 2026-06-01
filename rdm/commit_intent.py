"""Commit intent capture for Backlog/RDM traceability.

This module is intentionally deterministic. It does not infer intent from a
diff with an LLM; it extracts staged files and trace IDs so git hooks can add
and validate a structured commit-message body.
"""

from __future__ import annotations

import json
import re
import subprocess
from contextlib import redirect_stdout
from dataclasses import dataclass, field
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path


CONTRACT = "backlog-rdm-commit-intent/v1"
BLOCK_HEADER = "Backlog-RDM:"

TASK_ID_PATTERN = re.compile(r"\b[A-Z][A-Z0-9]*-\d+(?:\.\d+)?\b")
AC_ID_PATTERN = re.compile(r"\b([A-Z][A-Z0-9]*-\d+(?:\.\d+)?):(#[0-9]+)\b")

RELEVANT_PREFIXES = (
    "backlog/",
    "rdm/",
    "dhf/",
    "docs/",
    "src/",
    "test/",
    "tests/",
    "v2/",
)

DOC_PREFIXES = (
    "rdm/dhf/",
    "dhf/",
    "docs/",
)


@dataclass
class ChangedFile:
    """A staged file entry."""

    status: str
    path: str


@dataclass
class CommitIntent:
    """Structured commit intent derived from staged changes."""

    contract: str = CONTRACT
    generated_at: str = ""
    tasks: list[str] = field(default_factory=list)
    acceptance_criteria: list[str] = field(default_factory=list)
    docs: list[str] = field(default_factory=list)
    changed_files: list[str] = field(default_factory=list)
    audit: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        return {
            "contract": self.contract,
            "generated_at": self.generated_at,
            "tasks": self.tasks,
            "acceptance_criteria": self.acceptance_criteria,
            "docs": self.docs,
            "changed_files": self.changed_files,
            "audit": self.audit,
        }


def _run_git(args: list[str], repo: Path) -> str:
    return subprocess.check_output(
        ["git", *args],
        cwd=repo,
        stderr=subprocess.DEVNULL,
    ).decode("utf-8", errors="replace")


def _run_git_bytes(args: list[str], repo: Path) -> bytes:
    return subprocess.check_output(
        ["git", *args],
        cwd=repo,
        stderr=subprocess.DEVNULL,
    )


def get_staged_files(repo: Path = Path(".")) -> list[ChangedFile]:
    """Return staged files with git status codes."""
    try:
        output = _run_git_bytes(["diff", "--cached", "--name-status", "-z"], repo)
    except subprocess.CalledProcessError:
        return []

    parts = [p.decode("utf-8", errors="replace") for p in output.split(b"\0") if p]
    files: list[ChangedFile] = []
    i = 0
    while i < len(parts):
        status = parts[i]
        i += 1
        if not status:
            continue
        # Rename/copy records are: R100\0old\0new\0. Use the new path.
        if status.startswith(("R", "C")) and i + 1 < len(parts):
            i += 1
            path = parts[i]
            i += 1
        elif i < len(parts):
            path = parts[i]
            i += 1
        else:
            break
        files.append(ChangedFile(status=status, path=path))
    return files


def is_relevant_path(path: str) -> bool:
    """Whether a path should receive a Backlog/RDM commit block."""
    normalized = path.replace("\\", "/")
    return normalized.startswith(RELEVANT_PREFIXES)


def staged_file_content(path: str, repo: Path = Path(".")) -> str:
    """Read a file from the git index, returning empty text when unavailable."""
    try:
        return _run_git(["show", f":{path}"], repo)
    except subprocess.CalledProcessError:
        return ""


def staged_backlog_task_data(path: str, content: str, repo: Path = Path(".")) -> tuple[set[str], set[str], set[str]]:
    """Parse staged Backlog.md task content with the RDM adapter."""
    normalized = path.replace("\\", "/")
    if not (
        (normalized.startswith("backlog/tasks/") or normalized.startswith("backlog/completed/"))
        and normalized.endswith(".md")
    ):
        return set(), set(), set()

    from rdm.backlog_adapter import parse_task_file

    temp_root = repo / ".git" / "rdm-commit-intent"
    temp_path = temp_root / normalized
    try:
        temp_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path.write_text(content)
        task = parse_task_file(temp_path, root=temp_root)
    except Exception:
        return set(), set(), set()
    finally:
        try:
            temp_path.unlink()
        except OSError:
            pass

    return (
        {task.id},
        {ac.id for ac in task.acceptance_criteria},
        set(task.documentation),
    )


def _sort_ids(values: set[str]) -> list[str]:
    return sorted(values, key=lambda value: (value.split(":")[0], value))


def build_intent(repo: Path = Path("."), staged: bool = True) -> CommitIntent:
    """Build commit intent from staged changes.

    Only staged mode is currently supported because the command is designed for
    prepare-commit-msg and commit-msg hooks.
    """
    if not staged:
        raise ValueError("Only staged commit intent is supported")

    changed = [entry for entry in get_staged_files(repo) if is_relevant_path(entry.path)]
    tasks: set[str] = set()
    acceptance_criteria: set[str] = set()
    docs: set[str] = set()

    for entry in changed:
        path = entry.path.replace("\\", "/")
        if path.startswith(DOC_PREFIXES):
            docs.add(path)

        content = staged_file_content(entry.path, repo)
        parsed_tasks, parsed_acs, parsed_docs = staged_backlog_task_data(path, content, repo=repo)
        tasks.update(parsed_tasks)
        acceptance_criteria.update(parsed_acs)
        docs.update(doc for doc in parsed_docs if doc.startswith(DOC_PREFIXES))

        scan_text = f"{path}\n{content}"
        for match in AC_ID_PATTERN.finditer(scan_text):
            task_id = match.group(1)
            ac_suffix = match.group(2)
            tasks.add(task_id)
            acceptance_criteria.add(f"{task_id}:{ac_suffix}")

        for match in TASK_ID_PATTERN.finditer(scan_text):
            task_id = match.group(0)
            tasks.add(task_id)

    intent = CommitIntent(
        generated_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        tasks=_sort_ids(tasks),
        acceptance_criteria=_sort_ids(acceptance_criteria),
        docs=sorted(docs),
        changed_files=sorted(entry.path for entry in changed),
        audit={"scope": "full-story-audit", "status": "not-run"},
    )
    if has_commit_intent(intent):
        intent.audit = run_story_audit(repo)
    return intent


def run_story_audit(repo: Path = Path(".")) -> dict[str, str]:
    """Run the existing story audit quietly and return a compact status."""
    try:
        from rdm.story_audit.audit import story_audit_command

        output = StringIO()
        with redirect_stdout(output):
            exit_code = story_audit_command(repo)
    except Exception as error:
        return {
            "scope": "full-story-audit",
            "status": "failed",
            "detail": type(error).__name__,
        }

    return {
        "scope": "full-story-audit",
        "status": "passed" if exit_code == 0 else "failed",
    }


def has_commit_intent(intent: CommitIntent) -> bool:
    """Whether the intent contains relevant staged changes."""
    return bool(intent.changed_files)


def _format_list(label: str, values: list[str], max_items: int | None = None) -> list[str]:
    if not values:
        return [f"  {label}: (none found)"]

    items = values if max_items is None else values[:max_items]
    lines = [f"  {label}:"]
    lines.extend(f"    {value}" for value in items)
    if max_items is not None and len(values) > max_items:
        lines.append(f"    ... +{len(values) - max_items} more")
    return lines


def render_summary(intent: CommitIntent) -> str:
    """Render the structured commit-message body block."""
    lines = [
        BLOCK_HEADER,
        f"  Contract: {intent.contract}",
        *_format_list("Tasks", intent.tasks),
        *_format_list("AC", intent.acceptance_criteria),
        *_format_list("Docs", intent.docs),
        *_format_list("Files", intent.changed_files, max_items=20),
        f"  Audit: {intent.audit.get('scope', 'full-story-audit')} {intent.audit.get('status', 'unknown')}",
    ]
    if intent.audit.get("detail"):
        lines.append(f"  Audit detail: {intent.audit['detail']}")
    return "\n".join(lines)


def extract_summary_block(message: str) -> str | None:
    """Extract an existing Backlog-RDM block from a commit message."""
    lines = message.splitlines()
    start: int | None = None
    for index, line in enumerate(lines):
        if line.strip() == BLOCK_HEADER:
            start = index
            break
    if start is None:
        return None

    end = len(lines)
    for index in range(start + 1, len(lines)):
        line = lines[index]
        if line and not line.startswith((" ", "\t")):
            end = index
            break
    return "\n".join(lines[start:end]).strip()


def append_or_replace_summary(message: str, summary: str) -> str:
    """Append summary to message, replacing an existing Backlog-RDM block."""
    existing = extract_summary_block(message)
    if existing:
        next_message = message.replace(existing, summary)
    else:
        next_message = f"{message.rstrip()}\n\n{summary}\n"
    return next_message if next_message.endswith("\n") else f"{next_message}\n"


def prepare_commit_message(msg_file: Path, repo: Path = Path("."), staged: bool = True) -> int:
    """Append or update the Backlog-RDM block in a commit message file."""
    intent = build_intent(repo=repo, staged=staged)
    if not has_commit_intent(intent):
        return 0

    message = msg_file.read_text() if msg_file.exists() else ""
    summary = render_summary(intent)
    msg_file.write_text(append_or_replace_summary(message, summary))
    return 0


def validate_commit_message(msg_file: Path, repo: Path = Path("."), staged: bool = True) -> int:
    """Validate that a commit message contains the current Backlog-RDM block."""
    intent = build_intent(repo=repo, staged=staged)
    if not has_commit_intent(intent):
        return 0

    message = msg_file.read_text() if msg_file.exists() else ""
    expected = render_summary(intent)
    actual = extract_summary_block(message)
    if actual is None:
        print("Missing Backlog-RDM commit intent block.")
        print(expected)
        return 1
    if actual.strip() != expected.strip():
        print("Stale Backlog-RDM commit intent block.")
        print("\nExpected:\n" + expected)
        return 1
    return 0


def commit_intent_command(repo: Path = Path("."), staged: bool = True, output_format: str = "text") -> int:
    """CLI entrypoint for `rdm commit intent`."""
    intent = build_intent(repo=repo, staged=staged)
    if output_format == "json":
        print(json.dumps(intent.to_dict(), indent=2, sort_keys=True))
    else:
        print(render_summary(intent))
    return 0


def commit_summary_command(repo: Path = Path("."), staged: bool = True) -> int:
    """CLI entrypoint for `rdm commit summary`."""
    intent = build_intent(repo=repo, staged=staged)
    if has_commit_intent(intent):
        print(render_summary(intent))
    return 0
