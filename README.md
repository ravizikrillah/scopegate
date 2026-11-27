# ScopeGate

**Pre-Execution Intent, Blast-Radius & Test-Integrity Gate for AI Coding Agents.**

`ScopeGate` is Phase 1 of the deterministic AI agent safety triad (`ScopeGate` → `SagaGate` → `GroundGate`). Before an agent mutates files or runs shell commands, `ScopeGate` enforces a declarative scope contract:

1. **Test & CI Integrity Lock (`protected_paths`)**: Blocks mutations to `tests/**` or `.github/**` so agents cannot weaken tests to make a failing check pass.
2. **Path Allowlist (`allowed_paths`)**: Restricts edits to the approved directories/files for the task.
3. **Blast-Radius Budget (`max_files_changed`, `max_diff_lines`)**: Stops runaway refactors before they exceed the task's diff budget.
4. **Command Guardrails**: Blocks destructive commands (`rm -rf`, `git push`, `git reset --hard`) pre-execution.

## Installation

### Zero-Install with `uvx` (Recommended)

```bash
uvx --from git+https://github.com/ravizikrillah/scopegate.git scopegate --help
```

### Local Clone

```bash
cd scopegate
uv venv
uv pip install -e ".[dev]"
uv run pytest -v
```

## Quickstart

```bash
uv run scopegate init --repo . --allow "src/**" --protect "tests/**" --max-files 5 --max-diff 200
uv run scopegate check-file --repo . --path src/app.py --json
uv run scopegate check-cmd --repo . -- pytest -q
```

## Installing the Agent Skill

```bash
npx skills add ravizikrillah/scopegate
```

Or locally:

```bash
chmod +x install-skill.sh
./install-skill.sh
```

## License

MIT
