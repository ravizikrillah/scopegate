---
name: scopegate
description: Use ScopeGate before mutating files or running shell commands to enforce allowed file paths, protect tests/CI from tampering, cap diff blast-radius, and block destructive commands.
---

# ScopeGate Agent Workflow

Use this skill at the start of any coding task to lock the allowed blast-radius and verify file/command safety before execution.

## Quick Commands

- Initialize contract: `scopegate init --repo . --allow "src/**" --protect "tests/**" --max-files 10 --max-diff 400`
- Pre-check a file edit: `scopegate check-file --repo . --path <file> --json`
- Pre-check a shell command: `scopegate check-cmd --repo . -- <command>`

## Rules

1. If `check-file` returns `PROTECTED_PATH_VIOLATION` or `OUT_OF_SCOPE_PATH`, do not edit that file; ask the user or adjust your plan within allowed paths.
2. If `check-file` returns `BLAST_RADIUS_FILES_EXCEEDED` or `BLAST_RADIUS_DIFF_EXCEEDED`, stop expanding scope and split the work.
3. If `check-cmd` returns `DENIED_COMMAND`, never bypass the guardrail.
