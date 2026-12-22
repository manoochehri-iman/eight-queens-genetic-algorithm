from collections.abc import Callable, Sequence
from dataclasses import dataclass

from vantex.languages.detector import (
    LanguageDetection,
    LanguageDetector,
    LanguageReport,
)
from vantex.repository.discovery import (
    RepositoryFile,
    RepositorySnapshot,
)
from vantex.repository.metadata import (
    RepositoryMetadata,
    RepositoryMetadataAnalyzer,
)


@dataclass(frozen=True, slots=True)
class ReportContext:
    """Shared, computed inputs passed to every report section."""

    snapshot: RepositorySnapshot
    metadata: RepositoryMetadata
    language_report: LanguageReport


@dataclass(frozen=True, slots=True)
class SectionDefinition:
    """One row in the report registry: a stable name, title and renderer."""

    name: str
    title: str
    render: Callable[[ReportContext], list[str]]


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


def _render_summary(context: ReportContext) -> list[str]:
    return [
        f"- Files: {context.snapshot.file_count}",
        f"- Directories: {context.metadata.directory_count}",
        f"- Maximum depth: {context.metadata.maximum_depth}",
        f"- Total size (bytes): {context.metadata.total_size_bytes}",
        f"- Important files: {len(context.metadata.important_files)}",
        f"- Test files: {len(context.metadata.test_files)}",
        (
            f"- Documentation files: "
            f"{len(context.metadata.documentation_files)}"
        ),
        f"- Detected files: {context.language_report.detected_files}",
        f"- Undetected files: {context.language_report.undetected_files}",
        f"- Warnings: {len(context.snapshot.warnings)}",
    ]


def _render_languages(context: ReportContext) -> list[str]:
    return _language_lines(context.language_report.languages)


def _render_data_and_docs(context: ReportContext) -> list[str]:
    return _language_lines(context.language_report.data_and_docs)


def _render_important_files(context: ReportContext) -> list[str]:
    return _bullet_paths(context.metadata.important_files)


def _render_test_files(context: ReportContext) -> list[str]:
    return _bullet_paths(context.metadata.test_files)


def _render_documentation_files(context: ReportContext) -> list[str]:
    return _bullet_paths(context.metadata.documentation_files)


def _render_warnings(context: ReportContext) -> list[str]:
    return [f"- {warning}" for warning in context.snapshot.warnings] or [
        "_None._"
    ]


SECTION_REGISTRY: tuple[SectionDefinition, ...] = (
    SectionDefinition("summary", "Summary", _render_summary),
    SectionDefinition("languages", "Languages", _render_languages),
    SectionDefinition("data_and_docs", "Data & docs", _render_data_and_docs),
    SectionDefinition(
        "important_files", "Important files", _render_important_files
    ),
    SectionDefinition("test_files", "Test files", _render_test_files),
    SectionDefinition(
        "documentation_files",
        "Documentation files",
        _render_documentation_files,
    ),
    SectionDefinition("warnings", "Warnings", _render_warnings),
)


def build_report(
    snapshot: RepositorySnapshot,
    sections: Sequence[SectionDefinition] = SECTION_REGISTRY,
) -> str:
    """Render a deterministic Markdown report from registered sections."""

    context = ReportContext(
        snapshot=snapshot,
        metadata=RepositoryMetadataAnalyzer().analyze(snapshot),
        language_report=LanguageDetector().detect(snapshot),
    )

    lines = ["# VANTEX repository report", ""]
    for index, section in enumerate(sections):
        if index:
            lines.append("")
        lines.extend([f"## {section.title}", ""])
        lines.extend(section.render(context))

    return "\n".join(lines) + "\n"
