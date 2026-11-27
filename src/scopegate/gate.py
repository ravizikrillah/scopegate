"""Core contract loader, blast-radius calculator, and pre-execution ScopeGate."""

from __future__ import annotations

import fnmatch
import json
import re
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

DEFAULT_DENIED_COMMANDS = [
    r"\brm\s+-rf\b",
    r"\bgit\s+push\b",
    r"\bgit\s+reset\s+--hard\b",
    r"\bgit\s+clean\s+-fd",
    r"\bmkfs\b",
    r"\bdd\s+if=",
]


@dataclass(frozen=True)
class ScopeContract:
    """Declarative pre-execution scope and blast-radius contract."""

    allowed_paths: list[str] = field(default_factory=lambda: ["**"])
    protected_paths: list[str] = field(default_factory=lambda: ["tests/**", ".github/**"])
    denied_command_patterns: list[str] = field(default_factory=lambda: list(DEFAULT_DENIED_COMMANDS))
    max_files_changed: int = 10
    max_diff_lines: int = 400

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)

    @classmethod
    def from_file(cls, path: Path) -> ScopeContract:
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(**data)


@dataclass(frozen=True)
class ScopeDecision:
    """Result of a pre-execution ScopeGate check."""

    allowed: bool
    code: str
    reason: str
    target: str = ""
    stats: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _match_any_glob(rel_path: str, patterns: list[str]) -> bool:
    normalized = rel_path.lstrip("./")
    for pattern in patterns:
        if pattern in ("**", "*"):
            return True
        if fnmatch.fnmatch(normalized, pattern):
            return True
        if pattern.endswith("/**") and normalized.startswith(pattern[:-2]):
            return True
    return False


def _git_blast_radius(repo_root: Path) -> tuple[set[str], int]:
    """Return (changed_files_set, total_changed_lines) from git diff HEAD/working tree."""
    if not (repo_root / ".git").exists():
        return set(), 0

    changed_files: set[str] = set()
    diff_lines = 0

    status_proc = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    for line in status_proc.stdout.splitlines():
        if len(line) > 3:
            changed_files.add(line[3:].strip().split(" -> ")[-1])

    numstat_proc = subprocess.run(
        ["git", "diff", "--numstat"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    for line in numstat_proc.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
            diff_lines += int(parts[0]) + int(parts[1])

    return changed_files, diff_lines


class ScopeGate:
    """Enforces file allowlists, protected test paths, blast radius, and command safety."""

    def __init__(self, repo_root: Path, contract: ScopeContract | None = None) -> None:
        self.repo_root = repo_root.resolve()
        contract_path = self.repo_root / ".scopegate" / "contract.json"
        if contract is not None:
            self.contract = contract
        elif contract_path.exists():
            self.contract = ScopeContract.from_file(contract_path)
        else:
            self.contract = ScopeContract()

    def _rel_path(self, target_path: str | Path) -> str:
        p = Path(target_path)
        if p.is_absolute():
            try:
                return p.resolve().relative_to(self.repo_root).as_posix()
            except ValueError:
                return p.as_posix()
        return p.as_posix().lstrip("./")

    def check_file_write(self, target_path: str | Path, added_lines: int = 0) -> ScopeDecision:
        """Verify whether writing/editing ``target_path`` is permitted by the contract."""
        rel = self._rel_path(target_path)

        if _match_any_glob(rel, self.contract.protected_paths):
            return ScopeDecision(
                allowed=False,
                code="PROTECTED_PATH_VIOLATION",
                target=rel,
                reason=f"Path '{rel}' is protected (e.g. test/CI integrity lock) and cannot be mutated.",
            )

        if not _match_any_glob(rel, self.contract.allowed_paths):
            return ScopeDecision(
                allowed=False,
                code="OUT_OF_SCOPE_PATH",
                target=rel,
                reason=f"Path '{rel}' is outside allowed_paths: {self.contract.allowed_paths}.",
            )

        changed_files, diff_lines = _git_blast_radius(self.repo_root)
        projected_files = changed_files | {rel}
        projected_diff = diff_lines + max(0, added_lines)

        if len(projected_files) > self.contract.max_files_changed:
            return ScopeDecision(
                allowed=False,
                code="BLAST_RADIUS_FILES_EXCEEDED",
                target=rel,
                reason=(
                    f"Mutating '{rel}' would touch {len(projected_files)} files, "
                    f"exceeding max_files_changed={self.contract.max_files_changed}."
                ),
                stats={"projected_files": len(projected_files), "diff_lines": projected_diff},
            )

        if projected_diff > self.contract.max_diff_lines:
            return ScopeDecision(
                allowed=False,
                code="BLAST_RADIUS_DIFF_EXCEEDED",
                target=rel,
                reason=(
                    f"Projected diff of {projected_diff} lines exceeds "
                    f"max_diff_lines={self.contract.max_diff_lines}."
                ),
                stats={"projected_files": len(projected_files), "diff_lines": projected_diff},
            )

        return ScopeDecision(
            allowed=True,
            code="ALLOW",
            target=rel,
            reason=f"Write to '{rel}' is within scope.",
            stats={"projected_files": len(projected_files), "diff_lines": projected_diff},
        )

    def check_command(self, command: str) -> ScopeDecision:
        """Verify whether a shell command is safe and within scope."""
        for pattern in self.contract.denied_command_patterns:
            if re.search(pattern, command, re.IGNORECASE):
                return ScopeDecision(
                    allowed=False,
                    code="DENIED_COMMAND",
                    target=command,
                    reason=f"Command matched denied pattern '{pattern}'.",
                )
        return ScopeDecision(
            allowed=True,
            code="ALLOW",
            target=command,
            reason="Command permitted by ScopeGate.",
        )
