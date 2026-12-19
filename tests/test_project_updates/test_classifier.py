
import pytest

from project_updates.classifier import CommitClassifier
from project_updates.models import (
    ChangeType,
    CommitChange,
    FileChange,
    FileStatus,
)


@pytest.fixture
def classifier() -> CommitClassifier:
    return CommitClassifier()


def make_commit(
    message: str,
    paths: tuple[str, ...] = (),
    statuses: tuple[FileStatus, ...] = (),
) -> CommitChange:
    files = tuple(
        FileChange(path=path, status=status)
        for path, status in zip(paths, statuses)
    )

    return CommitChange(
        commit_hash="abc123",
        message=message,
        author="Test User",
        changed_files=files,
    )


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("feat: add mutation operator", ChangeType.FEATURE),
        ("feat(solver): improve algorithm", ChangeType.FEATURE),
        ("fix: correct fitness calculation", ChangeType.BUG_FIX),
        ("fix(engine): handle invalid input", ChangeType.BUG_FIX),
        ("perf: optimize selection", ChangeType.PERFORMANCE),
        ("test: add edge cases", ChangeType.TEST),
        ("refactor: simplify solver", ChangeType.REFACTOR),
        ("docs: improve README", ChangeType.DOCUMENTATION),
        ("ci: add Python matrix", ChangeType.CI),
        ("build: update dependencies", ChangeType.DEPENDENCY),
    ],
)
def test_classifies_commit_messages(
    classifier: CommitClassifier,
    message: str,
    expected: ChangeType,
) -> None:
    commit = make_commit(message)

    assert classifier.classify(commit) == expected


def test_classifies_test_files_by_path(
    classifier: CommitClassifier,
) -> None:
    commit = make_commit(
        "add solver coverage",
        ("tests/test_solver.py",),
        (FileStatus.ADDED,),
    )

    assert classifier.classify(commit) == ChangeType.TEST


def test_classifies_documentation_by_path(
    classifier: CommitClassifier,
) -> None:
    commit = make_commit(
        "update project guide",
        ("README.md", "docs/installation.md"),
        (FileStatus.MODIFIED, FileStatus.ADDED),
    )

    assert classifier.classify(commit) == ChangeType.DOCUMENTATION


def test_classifies_github_workflow_changes(
    classifier: CommitClassifier,
) -> None:
    commit = make_commit(
        "update automation workflow",
        (".github/workflows/tests.yml",),
        (FileStatus.MODIFIED,),
    )

    assert classifier.classify(commit) == ChangeType.CI


def test_classifies_deleted_file_as_refactoring(
    classifier: CommitClassifier,
) -> None:
    commit = make_commit(
        "remove obsolete module",
        ("src/old_module.py",),
        (FileStatus.DELETED,),
    )

    assert classifier.classify(commit) == ChangeType.REFACTOR


def test_unknown_commit_is_classified_as_other(
    classifier: CommitClassifier,
) -> None:
    commit = make_commit(
        "update project files",
        ("src/queens_ga/solver.py",),
        (FileStatus.MODIFIED,),
    )

    assert classifier.classify(commit) == ChangeType.OTHER


def test_empty_commit_is_classified_as_other(
    classifier: CommitClassifier,
) -> None:
    commit = make_commit("miscellaneous changes")

    assert classifier.classify(commit) == ChangeType.OTHER


def test_message_classification_has_priority_over_file_paths(
    classifier: CommitClassifier,
) -> None:
    commit = make_commit(
        "feat: add new documentation feature",
        ("README.md",),
        (FileStatus.MODIFIED,),
    )

    assert classifier.classify(commit) == ChangeType.FEATURE
