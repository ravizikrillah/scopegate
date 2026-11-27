"""CLI entrypoint for ScopeGate."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from scopegate.gate import ScopeContract, ScopeGate


def _cmd_init(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    contract_path = repo / ".scopegate" / "contract.json"
    contract_path.parent.mkdir(parents=True, exist_ok=True)
    contract = ScopeContract(
        allowed_paths=args.allow or ["**"],
        protected_paths=args.protect or ["tests/**", ".github/**"],
        max_files_changed=args.max_files,
        max_diff_lines=args.max_diff,
    )
    contract_path.write_text(contract.to_json() + "\n", encoding="utf-8")
    print(f"Initialized ScopeGate contract at {contract_path}")
    return 0


def _cmd_check_file(args: argparse.Namespace) -> int:
    gate = ScopeGate(Path(args.repo))
    decision = gate.check_file_write(args.path, added_lines=args.added_lines)
    if args.json:
        print(json.dumps(decision.to_dict(), indent=2))
    else:
        print(f"[{decision.code}] {decision.reason}")
    return 0 if decision.allowed else 2


def _cmd_check_cmd(args: argparse.Namespace) -> int:
    gate = ScopeGate(Path(args.repo))
    cmd_str = " ".join(args.cmd[1:] if args.cmd and args.cmd[0] == "--" else args.cmd)
    decision = gate.check_command(cmd_str)
    if args.json:
        print(json.dumps(decision.to_dict(), indent=2))
    else:
        print(f"[{decision.code}] {decision.reason}")
    return 0 if decision.allowed else 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="scopegate",
        description="Pre-Execution Intent, Blast-Radius & Test-Integrity Gate",
    )
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_init = sub.add_parser("init", help="Initialize .scopegate/contract.json")
    p_init.add_argument("--repo", default=".")
    p_init.add_argument("--allow", action="append", default=None)
    p_init.add_argument("--protect", action="append", default=None)
    p_init.add_argument("--max-files", type=int, default=10)
    p_init.add_argument("--max-diff", type=int, default=400)
    p_init.set_defaults(func=_cmd_init)

    p_file = sub.add_parser("check-file", help="Check if mutating a file is within scope")
    p_file.add_argument("--repo", default=".")
    p_file.add_argument("--path", required=True)
    p_file.add_argument("--added-lines", type=int, default=0)
    p_file.add_argument("--json", action="store_true")
    p_file.set_defaults(func=_cmd_check_file)

    p_cmd = sub.add_parser("check-cmd", help="Check if a shell command is permitted")
    p_cmd.add_argument("--repo", default=".")
    p_cmd.add_argument("--json", action="store_true")
    p_cmd.add_argument("cmd", nargs=argparse.REMAINDER)
    p_cmd.set_defaults(func=_cmd_check_cmd)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
