"""Minimal CLI entry point.

Subcommands grow with the harness (roadmap phase 7). Phase 0 exposes ``scan`` so PII
guardrails are usable from the shell immediately.
"""

from __future__ import annotations

import argparse
import json
import sys

from lens import __version__
from lens.guardrails import scan_pii


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="lens", description="LLM evaluation & guardrails")
    parser.add_argument("--version", action="version", version=f"lens {__version__}")
    sub = parser.add_subparsers(dest="command")

    scan = sub.add_parser("scan", help="Scan text for PII and print findings")
    scan.add_argument("text", help="Text to scan")

    args = parser.parse_args(argv)
    if args.command == "scan":
        result = scan_pii(args.text)
        print(json.dumps(result.model_dump(), indent=2))
        return 0 if result.passed else 1

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
