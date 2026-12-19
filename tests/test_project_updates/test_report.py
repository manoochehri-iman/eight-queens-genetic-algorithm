import pytest

from project_updates.models import (
    ChangeType,
    CommitAnalysis,
    CommitChange,
    FileChange,
    FileStatus,
    ImportanceLevel,
)
from project_updates.report import ProjectReportBuilder


def make_analysis(
    commit_hash: str,
    paths: tuple[str, ...],
    change_type: ChangeType = ChangeType.FEATURE,
    importance: ImportanceLevel = ImportanceLevel.MEDIUM,
    additions: int = 0,
    deletions: int = 0,
) -> CommitAnalysis:
    files = tuple(
        FileChange(
            path=path,
            status=FileStatus.MODIFIED,
            additions=additions,
            deletions=deletions,
        )
        for path in paths
    )

    commit = CommitChange(
        commit_hash=commit_hash,
        message="feat: add project functionality",
        author="Test User",
        changed_files=files,
    )

    return CommitAnalysis(
        commit=commit,
        change_type=change_type,
        importance_score=50,
        importance_level=importance,
    )


@pytest.fixture
def builder() -> ProjectReportBuilder:
    return ProjectReportBuilder()


def test_builds_report_from_multiple_commits(
    builder: ProjectReportBuilder,
) -> None:
    analyses = [
        make_analysis("abc123", ("src/solver.py",)),
        make_analysis("def456", ("tests/test_solver.py",)),
    ]

    report = builder.build(analyses)

    assert report.total_commits == 2
    assert report.total_files_changed == 2


def test_counts_insertions_and_deletions(
    builder: ProjectReportBuilder,
) -> None:
    analyses = [
        make_analysis(
            "abc123",
            ("src/solver.py",),
            additions=20,
            deletions=5,
        ),
        make_analysis(
            "def456",
            ("tests/test_solver.py",),
            additions=10,
            deletions=3,
        ),
    ]

    report = builder.build(analyses)

    assert report.total_insertions == 30
    assert report.total_deletions == 8


def test_counts_change_types(
    builder: ProjectReportBuilder,
) -> None:
    analyses = [
        make_analysis("abc123", ("src/a.py",), ChangeType.FEATURE),
        make_analysis("def456", ("src/b.py",), ChangeType.BUG_FIX),
        make_analysis("ghi789", ("src/c.py",), ChangeType.FEATURE),
    ]

    report = builder.build(analyses)

    assert report.change_type_counts[ChangeType.FEATURE] == 2
    assert report.change_type_counts[ChangeType.BUG_FIX] == 1


def test_counts_importance_levels(
    builder: ProjectReportBuilder,
) -> None:
    analyses = [
        make_analysis(
            "abc123",
            ("src/a.py",),
            importance=ImportanceLevel.HIGH,
        ),
        make_analysis(
            "def456",
            ("src/b.py",),
            importance=ImportanceLevel.LOW,
        ),
        make_analysis(
            "ghi789",
            ("src/c.py",),
            importance=ImportanceLevel.HIGH,
        ),
    ]

    report = builder.build(analyses)

    assert report.importance_counts[ImportanceLevel.HIGH] == 2
    assert report.importance_counts[ImportanceLevel.LOW] == 1
    assert report.high_importance_commits == 2


def test_detects_affected_project_areas(
    builder: ProjectReportBuilder,
) -> None:
    analyses = [
        make_analysis("abc123", ("src/solver.py",)),
        make_analysis("def456", ("tests/test_solver.py",)),
        make_analysis("ghi789", (".github/workflows/tests.yml",)),
    ]

    report = builder.build(analyses)

    assert report.affected_areas == (
        ".github",
        "src",
        "tests",
    )


def test_counts_unique_files_across_commits(
    builder: ProjectReportBuilder,
) -> None:
    analyses = [
        make_analysis("abc123", ("src/solver.py",)),
        make_analysis("def456", ("src/solver.py", "tests/test_solver.py")),
    ]

    report = builder.build(analyses)

    assert report.total_files_changed == 2


def test_empty_analysis_returns_empty_report(
    builder: ProjectReportBuilder,
) -> None:
    report = builder.build([])

    assert report.total_commits == 0
    assert report.total_files_changed == 0
    assert report.total_insertions == 0
    assert report.total_deletions == 0
    assert report.high_importance_commits == 0
    assert report.change_type_counts == {}
    assert report.importance_counts == {}
    assert report.affected_areas == ()
    assert report.analyses == ()


def test_report_preserves_commit_analyses(
    builder: ProjectReportBuilder,
) -> None:
    analyses = [
        make_analysis("abc123", ("src/solver.py",)),
    ]

    report = builder.build(analyses)

    assert report.analyses == tuple(analyses)