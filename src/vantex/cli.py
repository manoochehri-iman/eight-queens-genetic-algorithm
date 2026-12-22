import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from vantex.languages.detector import LanguageDetection, LanguageDetector
from vantex.repository.discovery import (
    RepositoryDiscovery,
    RepositoryDiscoveryError,
    RepositoryFile,
    RepositorySnapshot,
)
from vantex.repository.metadata import RepositoryMetadataAnalyzer


def build_report(snapshot: RepositorySnapshot) -> str:
    """Build a deterministic Markdown report from a repository snapshot."""

    metadata = RepositoryMetadataAnalyzer().analyze(snapshot)
    language_report = LanguageDetector().detect(snapshot)

    lines = [
        "# VANTEX repository report",
        "",
        "## Summary",
        "",
        f"- Files: {snapshot.file_count}",
        f"- Directories: {metadata.directory_count}",
        f"- Maximum depth: {metadata.maximum_depth}",
        f"- Total size (bytes): {metadata.total_size_bytes}",
        f"- Important files: {len(metadata.important_files)}",
        f"- Test files: {len(metadata.test_files)}",
        f"- Documentation files: {len(metadata.documentation_files)}",
        f"- Detected files: {language_report.detected_files}",
        f"- Undetected files: {language_report.undetected_files}",
        f"- Warnings: {len(snapshot.warnings)}",
        "",
        "## Languages",
        "",
    ]
    lines.extend(_language_lines(language_report.languages))

    lines.extend(["", "## Data & docs", ""])
    lines.extend(_language_lines(language_report.data_and_docs))

    lines.extend(["", "## Important files", ""])
    lines.extend(_bullet_paths(metadata.important_files))

    lines.extend(["", "## Test files", ""])
    lines.extend(_bullet_paths(metadata.test_files))

    lines.extend(["", "## Documentation files", ""])
    lines.extend(_bullet_paths(metadata.documentation_files))

    lines.extend(["", "## Warnings", ""])
    lines.extend(
        f"- {warning}" for warning in snapshot.warnings
    )
    if not snapshot.warnings:
        lines.append("_None._")

    return "\n".join(lines) + "\n"


def _language_lines(items: Sequence[LanguageDetection]) -> list[str]:
    if not items:
        return ["_None._"]

    lines = [
        "| Language | Files | Percentage |",
        "|---|---:|---:|",
    ]
    lines.extend(
        f"| {item.language} | {item.file_count} "
        f"| {item.percentage}% |"
        for item in items
    )
    return lines


def _bullet_paths(files: Sequence[RepositoryFile]) -> list[str]:
    return [f"- `{file.path}`" for file in files] or ["_None._"]


def main(argv: Sequence[str] | None = None) -> int:
    """Run the VANTEX command-line interface."""

    parser = argparse.ArgumentParser(
        prog="vantex",
        description=(
            "Analyse a local repository and produce a Markdown report."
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

    report = build_report(snapshot)

    if args.output is None:
        print(report, end="")
        return 0

    try:
        args.output.write_text(report, encoding="utf-8")
    except OSError as exc:
        print(f"vantex: {exc}", file=sys.stderr)
        return 2

    return 0
