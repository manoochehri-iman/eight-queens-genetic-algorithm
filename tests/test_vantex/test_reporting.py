import json
from pathlib import Path

import pytest

from vantex.reporting import (
    REPORT_FORMATS,
    REPORT_LEVELS,
    SECTION_REGISTRY,
    STANDARD_SECTIONS,
    ReportContext,
    SectionDefinition,
    build_json_report,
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


def test_json_report_follows_selected_level(tmp_path: Path) -> None:
    (tmp_path / ".coverage").write_text("data", encoding="utf-8")
    (tmp_path / "main.py").write_text("import os\n", encoding="utf-8")
    snapshot = RepositoryDiscovery().discover(tmp_path)

    report = build_json_report(snapshot, sections_for("advanced"))
    payload = json.loads(report)

    assert list(payload) == [
        section.name for section in SECTION_REGISTRY
    ]
    assert payload["plain_summary"] == {
        "files": 1,
        "folders": 0,
        "skipped": 1,
    }
    assert payload["languages"] == [
        {"language": "Python", "files": 1, "percentage": 100.0}
    ]
    assert payload["import_summary"]["external_packages"] == 1
    assert payload["external_packages"] == ["os"]
    warning = payload["warnings"][0]
    assert set(warning) == {"code", "path", "severity", "message"}
    assert warning["path"] == ".coverage"
    assert warning["message"] == snapshot.warnings[0].message
    assert report == build_json_report(snapshot, sections_for("advanced"))


def test_json_report_respects_simple_level_and_custom_section(
    tmp_path: Path,
) -> None:
    (tmp_path / "main.py").write_text("", encoding="utf-8")
    snapshot = RepositoryDiscovery().discover(tmp_path)

    custom = SectionDefinition(
        "custom",
        "Custom",
        lambda context: [f"- custom: {context.snapshot.file_count}"],
    )

    payload = json.loads(
        build_json_report(snapshot, (*sections_for("simple"), custom))
    )

    assert list(payload) == [
        "plain_summary",
        "languages",
        "data_and_docs",
        "warnings",
        "custom",
    ]
    assert payload["custom"] == {"lines": ["- custom: 1"]}


def test_report_formats_are_stable() -> None:
    assert REPORT_FORMATS == ("markdown", "json")
