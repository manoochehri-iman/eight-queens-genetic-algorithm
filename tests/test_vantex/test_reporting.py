from pathlib import Path

from vantex.reporting import (
    SECTION_REGISTRY,
    ReportContext,
    SectionDefinition,
    build_report,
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


def test_default_sections_produce_expected_titles(tmp_path: Path) -> None:
    snapshot = RepositoryDiscovery().discover(tmp_path)

    report = build_report(snapshot)

    assert [line for line in report.splitlines() if line.startswith("## ")] == [
        f"## {section.title}" for section in SECTION_REGISTRY
    ]
