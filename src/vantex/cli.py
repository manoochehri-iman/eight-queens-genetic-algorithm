import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from vantex.reporting import (
    REPORT_FORMATS,
    REPORT_LEVELS,
    build_json_report,
    build_report,
    sections_for,
)
from vantex.repository.discovery import (
    RepositoryDiscovery,
    RepositoryDiscoveryError,
)


def main(argv: Sequence[str] | None = None) -> int:
    """Run the VANTEX command-line interface."""

    parser = argparse.ArgumentParser(
        prog="vantex",
        description=(
            "Analyse a local repository and produce a Markdown or JSON report."
        ),
    )
    subcommands = parser.add_subparsers(
        dest="command",
        required=True,
    )
    analyze = subcommands.add_parser(
        "analyze",
        help="Analyse a local repository",
    )
    analyze.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Repository path (default: .)",
    )
    analyze.add_argument(
        "--level",
        choices=REPORT_LEVELS,
        default="standard",
        help="Report detail level (default: standard)",
    )
    analyze.add_argument(
        "--format",
        choices=REPORT_FORMATS,
        default="markdown",
        help="Report format (default: markdown)",
    )
    analyze.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Write the report to this file instead of stdout",
    )

    args = parser.parse_args(argv)

    try:
        snapshot = RepositoryDiscovery().discover(args.path)
    except RepositoryDiscoveryError as exc:
        print(f"vantex: {exc}", file=sys.stderr)
        return 2

    sections = sections_for(args.level)
    builder = build_json_report if args.format == "json" else build_report
    report = builder(snapshot, sections)

    if args.output is None:
        print(report, end="")
        return 0

    try:
        args.output.write_text(report, encoding="utf-8")
    except OSError as exc:
        print(f"vantex: {exc}", file=sys.stderr)
        return 2

    return 0
