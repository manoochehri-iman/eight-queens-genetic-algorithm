
import pytest

from project_updates.models import (
    ChangeType,
    CommitAnalysis,
    CommitChange,
    FileChange,
    FileStatus,
    ImportanceLevel,
)


def test_file_change_creation():
    change = FileChange(
        path="src/queens_ga/solver.py",
        status=FileStatus.MODIFIED,
        additions=20,
        deletions=5,
    )

    assert change.path == "src/queens_ga/solver.py"
    assert change.status == FileStatus.MODIFIED
    assert change.additions == 20
    assert change.deletions == 5


def test_file_change_rejects_empty_path():
    with pytest.raises(ValueError):
        FileChange(path="", status=FileStatus.MODIFIED)


def test_file_change_rejects_invalid_status():
    with pytest.raises(ValueError):
        FileChange(path="solver.py", status="unknown")


def test_file_change_rejects_negative_additions():
    with pytest.raises(ValueError):
        FileChange(
            path="solver.py",
            status=FileStatus.MODIFIED,
            additions=-1,
        )


def test_file_change_rejects_negative_deletions():
    with pytest.raises(ValueError):
        FileChange(
            path="solver.py",
            status=FileStatus.MODIFIED,
            deletions=-1,
        )


def test_commit_change_calculates_insertions_and_deletions():
    commit = CommitChange(
        commit_hash="abc123",
        message="feat: improve solver",
        author="Test User",
        changed_files=(
            FileChange("solver.py", FileStatus.MODIFIED, 20, 5),
            FileChange("test_solver.py", FileStatus.ADDED, 15, 0),
        ),
    )

    assert commit.insertions == 35
    assert commit.deletions == 5


def test_commit_change_accepts_list_of_file_changes():
    files = [
        FileChange("solver.py", FileStatus.MODIFIED, 10, 3),
    ]

    commit = CommitChange(
        commit_hash="abc123",
        message="refactor: improve solver",
        author="Test User",
        changed_files=files,
    )

    assert isinstance(commit.changed_files, tuple)
    assert len(commit.changed_files) == 1


def test_commit_change_rejects_empty_hash():
    with pytest.raises(ValueError):
        CommitChange(
            commit_hash="",
            message="feat: add feature",
            author="Test User",
            changed_files=(),
        )


def test_commit_analysis_creation():
    commit = CommitChange(
        commit_hash="abc123",
        message="test: add solver tests",
        author="Test User",
        changed_files=(),
    )

    analysis = CommitAnalysis(
        commit=commit,
        change_type=ChangeType.TEST,
        importance_score=75,
        importance_level=ImportanceLevel.HIGH,
        reasons=("Added new test coverage.",),
    )

    assert analysis.change_type == ChangeType.TEST
    assert analysis.importance_score == 75
    assert analysis.importance_level == ImportanceLevel.HIGH


def test_commit_analysis_rejects_invalid_score():
    commit = CommitChange(
        commit_hash="abc123",
        message="docs: update readme",
        author="Test User",
        changed_files=(),
    )

    with pytest.raises(ValueError):
        CommitAnalysis(
            commit=commit,
            change_type=ChangeType.DOCUMENTATION,
            importance_score=120,
            importance_level=ImportanceLevel.LOW,
        )
