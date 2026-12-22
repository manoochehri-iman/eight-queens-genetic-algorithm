from pathlib import Path

import pytest

from vantex.reporting import (
    REPORT_LEVELS,
    SECTION_REGISTRY,
    STANDARD_SECTIONS,
    ReportContext,
    SectionDefinition,
    build_report,
    sections_for,
)
from vantex.repository.discovery import RepositoryDiscovery


def test_registry_has_unique_stable_names() -> None:
    names = [section.name for section in SECTION_REGISTRY]

    assert len(names) == len(set(names))
    assert all(section.title for section in SECTION_REGISTRY)


def test_custom_section_can_be_appended(tmp_path: Path) -> None:
    (tmp_path / "main.py").write_text("", encoding="utf-8")
    snapshot = RepositoryDiscovery().discover(tmp_path)

    def render_custom(context: ReportContext) -> list[str]:
        return [f"- custom: {context.snapshot.file_count}"]

    custom = SectionDefinition("custom", "Custom", render_custom)

    report = build_report(snapshot, (*SECTION_REGISTRY, custom))

    assert report.endswith("## Custom\n\n- custom: 1\n")
    assert report.count("# VANTEX repository report") == 1


def test_report_levels_select_the_right_sections() -> None:
    assert REPORT_LEVELS == ("simple", "standard", "medium", "advanced")
    assert [section.name for section in sections_for("simple")] == [
        "plain_summary",
        "languages",
        "data_and_docs",
        "warnings",
    ]
    assert sections_for("standard") == STANDARD_SECTIONS
    assert [section.name for section in sections_for("medium")] == [
        "summary",
        "languages",
        "data_and_docs",
        "important_files",
        "test_files",
        "documentation_files",
        "warnings",
        "import_summary",
    ]
    assert sections_for("advanced") == SECTION_REGISTRY


def test_unknown_report_level_is_rejected() -> None:
    with pytest.raises(ValueError, match="Unknown report level"):
        sections_for("unknown")


def test_default_sections_produce_expected_titles(tmp_path: Path) -> None:
    snapshot = RepositoryDiscovery().discover(tmp_path)

    report = build_report(snapshot)

    assert [line for line in report.splitlines() if line.startswith("## ")] == [
        f"## {section.title}" for section in STANDARD_SECTIONS
    ]
