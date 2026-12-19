
import pytest

from project_updates.models import (
    ChangeType,
    CommitChange,
    FileChange,
    FileStatus,
    ImportanceLevel,
)
from project_updates.scoring import CommitScorer


@pytest.fixture
def scorer() -> CommitScorer:
    return CommitScorer()


def make_commit(
    paths: tuple[str, ...] = (),
    additions: int = 0,
    deletions: int = 0,
) -> CommitChange:
    files = tuple(
        FileChange(
            path=path,
            status=FileStatus.MODIFIED,
            additions=additions,
            deletions=deletions,
        )
        for path in paths
    )

    return CommitChange(
        commit_hash="abc123",
        message="test: scoring test",
        author="Test User",
        changed_files=files,
    )


def test_feature_receives_expected_base_score(
    scorer: CommitScorer,
) -> None:
    commit = make_commit()

    result = scorer.score(commit, ChangeType.FEATURE)

    assert result.importance_score == 35
    assert result.importance_level == ImportanceLevel.MEDIUM


def test_bug_fix_receives_expected_base_score(
    scorer: CommitScorer,
) -> None:
    commit = make_commit()

    result = scorer.score(commit, ChangeType.BUG_FIX)

    assert result.importance_score == 30
    assert result.importance_level == ImportanceLevel.LOW


def test_file_count_increases_score(
    scorer: CommitScorer,
) -> None:
    commit = make_commit(
        paths=("a.py", "b.py", "c.py"),
    )

    result = scorer.score(commit, ChangeType.FEATURE)

    assert result.importance_score == 45


def test_large_change_increases_score(
    scorer: CommitScorer,
) -> None:
    commit = make_commit(
        paths=("src/solver.py",),
        additions=100,
    )

    result = scorer.score(commit, ChangeType.FEATURE)

    assert result.importance_score == 45


def test_multiple_project_areas_increase_score(
    scorer: CommitScorer,
) -> None:
    commit = make_commit(
        paths=(
            "src/solver.py",
            "tests/test_solver.py",
            ".github/workflows/tests.yml",
        ),
    )

    result = scorer.score(commit, ChangeType.FEATURE)

    assert result.importance_score == 55


def test_score_is_capped_at_100(
    scorer: CommitScorer,
) -> None:
    commit = make_commit(
        paths=(
            "src/a.py",
            "tests/a.py",
            "docs/a.md",
            ".github/a.yml",
            "scripts/a.py",
        ),
        additions=200,
        deletions=100,
    )

    result = scorer.score(commit, ChangeType.FEATURE)

    assert result.importance_score == 70
    assert result.importance_score <= 100


def test_high_importance_classification(
    scorer: CommitScorer,
) -> None:
    commit = make_commit(
        paths=(
            "src/a.py",
            "tests/a.py",
            "docs/a.md",
            ".github/a.yml",
            "scripts/a.py",
        ),
        additions=100,
    )

    result = scorer.score(commit, ChangeType.FEATURE)

    assert result.importance_level == ImportanceLevel.HIGH


def test_low_importance_classification(
    scorer: CommitScorer,
) -> None:
    commit = make_commit()

    result = scorer.score(commit, ChangeType.DOCUMENTATION)

    assert result.importance_level == ImportanceLevel.LOW


def test_scoring_provides_reasons(
    scorer: CommitScorer,
) -> None:
    commit = make_commit(paths=("src/solver.py",))

    result = scorer.score(commit, ChangeType.FEATURE)

    assert len(result.reasons) >= 1
    assert all(reason.strip() for reason in result.reasons)


def test_scoring_is_deterministic(
    scorer: CommitScorer,
) -> None:
    commit = make_commit(
        paths=("src/solver.py", "tests/test_solver.py"),
        additions=40,
    )

    first = scorer.score(commit, ChangeType.FEATURE)
    second = scorer.score(commit, ChangeType.FEATURE)

    assert first.importance_score == second.importance_score
    assert first.importance_level == second.importance_level
