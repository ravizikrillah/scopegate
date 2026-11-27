"""Tests for ScopeGate pre-execution checks."""

from __future__ import annotations

import subprocess
from pathlib import Path

from scopegate.cli import main as cli_main
from scopegate.gate import ScopeContract, ScopeGate


def _init_git(tmp_path: Path) -> Path:
    subprocess.run(["git", "init"], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.name", "T"], cwd=tmp_path, check=True)
    return tmp_path


def test_blocks_protected_test_path_and_out_of_scope(tmp_path: Path) -> None:
    repo = _init_git(tmp_path)
    gate = ScopeGate(
        repo,
        ScopeContract(allowed_paths=["src/**"], protected_paths=["tests/**"]),
    )

    d_test = gate.check_file_write("tests/test_auth.py")
    assert not d_test.allowed
    assert d_test.code == "PROTECTED_PATH_VIOLATION"

    d_outside = gate.check_file_write("infra/main.tf")
    assert not d_outside.allowed
    assert d_outside.code == "OUT_OF_SCOPE_PATH"

    d_ok = gate.check_file_write("src/auth.py")
    assert d_ok.allowed


def test_blocks_blast_radius_exceeded(tmp_path: Path) -> None:
    repo = _init_git(tmp_path)
    gate = ScopeGate(repo, ScopeContract(max_files_changed=1, max_diff_lines=10))
    (repo / "a.py").write_text("x = 1\n", encoding="utf-8")

    d_files = gate.check_file_write("b.py")
    assert not d_files.allowed
    assert d_files.code == "BLAST_RADIUS_FILES_EXCEEDED"

    d_diff = gate.check_file_write("a.py", added_lines=25)
    assert not d_diff.allowed
    assert d_diff.code == "BLAST_RADIUS_DIFF_EXCEEDED"


def test_blocks_denied_commands_and_cli_flow(tmp_path: Path) -> None:
    repo = _init_git(tmp_path)
    assert cli_main(["init", "--repo", str(repo), "--allow", "src/**"]) == 0
    assert cli_main(["check-file", "--repo", str(repo), "--path", "src/main.py"]) == 0
    assert cli_main(["check-file", "--repo", str(repo), "--path", "tests/test_main.py"]) == 2
    assert cli_main(["check-cmd", "--repo", str(repo), "--", "git", "push", "--force"]) == 2
    assert cli_main(["check-cmd", "--repo", str(repo), "--", "pytest", "-q"]) == 0
