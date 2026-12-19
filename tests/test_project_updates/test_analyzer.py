
import subprocess
from pathlib import Path

import pytest

from project_updates.analyzer import GitAnalyzer, GitAnalyzerError
from project_updates.models import CommitChange, FileStatus


def run_git(repository: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=repository,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


@pytest.fixture
def git_repository(tmp_path: Path) -> Path:
    repository = tmp_path / "test-repository"
    repository.mkdir()

    run_git(repository, "init")
    run_git(repository, "config", "user.name", "Test User")
    run_git(repository, "config", "user.email", "test@example.com")

    return repository


def create_commit(
    repository: Path,
    filename: str,
    content: str,
    message: str,
) -> str:
    file_path = repository / filename
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(content, encoding="utf-8")

    run_git(repository, "add", filename)
    run_git(repository, "commit", "-m", message)

    return run_git(repository, "rev-parse", "HEAD")


# --------------------------------------------------
# GitAnalyzer initialization
# --------------------------------------------------


def test_analyzer_initializes_with_git_repository(
    git_repository: Path,
) -> None:
    analyzer = GitAnalyzer(git_repository)

    assert analyzer.repository_path == git_repository.resolve()


def test_analyzer_rejects_non_git_directory(
    tmp_path: Path,
) -> None:
    with pytest.raises(GitAnalyzerError):
        GitAnalyzer(tmp_path)


# --------------------------------------------------
# Single commit analysis
# --------------------------------------------------


def test_analyze_commit_returns_commit_metadata(
    git_repository: Path,
) -> None:
    commit_hash = create_commit(
        git_repository,
        "example.py",
        "print('hello')\n",
        "feat: add example file",
    )

    analyzer = GitAnalyzer(git_repository)
    result = analyzer.analyze_commit(commit_hash)

    assert isinstance(result, CommitChange)
    assert result.commit_hash == commit_hash
    assert result.message == "feat: add example file"
    assert result.author == "Test User"


def test_analyze_commit_detects_added_file(
    git_repository: Path,
) -> None:
    commit_hash = create_commit(
        git_repository,
        "example.py",
        "print('hello')\n",
        "feat: add example file",
    )

    result = GitAnalyzer(git_repository).analyze_commit(commit_hash)

    assert len(result.changed_files) == 1
    assert result.changed_files[0].status == FileStatus.ADDED
    assert result.changed_files[0].path == "example.py"
    assert result.insertions == 1


def test_analyze_commit_detects_modified_file(
    git_repository: Path,
) -> None:
    create_commit(
        git_repository,
        "example.py",
        "print('hello')\n",
        "feat: add example file",
    )

    commit_hash = create_commit(
        git_repository,
        "example.py",
        "print('hello world')\n",
        "fix: update output",
    )

    result = GitAnalyzer(git_repository).analyze_commit(commit_hash)

    assert len(result.changed_files) == 1
    assert result.changed_files[0].status == FileStatus.MODIFIED
    assert result.changed_files[0].path == "example.py"


def test_analyze_commit_detects_deleted_file(
    git_repository: Path,
) -> None:
    create_commit(
        git_repository,
        "example.py",
        "print('hello')\n",
        "feat: add example file",
    )

    (git_repository / "example.py").unlink()

    run_git(git_repository, "add", "-A")
    run_git(git_repository, "commit", "-m", "refactor: remove example file")

    commit_hash = run_git(git_repository, "rev-parse", "HEAD")

    result = GitAnalyzer(git_repository).analyze_commit(commit_hash)

    assert len(result.changed_files) == 1
    assert result.changed_files[0].status == FileStatus.DELETED
    assert result.changed_files[0].path == "example.py"
    assert result.deletions == 1


def test_analyze_commit_extracts_line_statistics(
    git_repository: Path,
) -> None:
    commit_hash = create_commit(
        git_repository,
        "example.py",
        "line one\nline two\n",
        "feat: add example file",
    )

    result = GitAnalyzer(git_repository).analyze_commit(commit_hash)

    assert result.insertions == 2
    assert result.deletions == 0


def test_analyze_multiple_commits(
    git_repository: Path,
) -> None:
    first_commit = create_commit(
        git_repository,
        "first.py",
        "print('first')\n",
        "feat: add first file",
    )

    second_commit = create_commit(
        git_repository,
        "second.py",
        "print('second')\n",
        "feat: add second file",
    )

    analyzer = GitAnalyzer(git_repository)
    results = analyzer.analyze_commits(
        [first_commit, second_commit]
    )

    assert len(results) == 2
    assert results[0].commit_hash == first_commit
    assert results[1].commit_hash == second_commit


def test_analyze_commit_rejects_empty_hash(
    git_repository: Path,
) -> None:
    analyzer = GitAnalyzer(git_repository)

    with pytest.raises(ValueError):
        analyzer.analyze_commit("")


def test_analyze_commit_rejects_unknown_hash(
    git_repository: Path,
) -> None:
    analyzer = GitAnalyzer(git_repository)

    with pytest.raises(GitAnalyzerError):
        analyzer.analyze_commit("unknown-commit-hash")


# --------------------------------------------------
# Commit history discovery
# --------------------------------------------------


def test_list_commits_returns_hashes_newest_first(
    git_repository: Path,
) -> None:
    first_commit = create_commit(
        git_repository,
        "first.py",
        "first\n",
        "feat: first commit",
    )

    second_commit = create_commit(
        git_repository,
        "second.py",
        "second\n",
        "feat: second commit",
    )

    analyzer = GitAnalyzer(git_repository)

    results = analyzer.list_commits()

    assert results == [second_commit, first_commit]


def test_list_commits_respects_limit(
    git_repository: Path,
) -> None:
    create_commit(
        git_repository,
        "first.py",
        "first\n",
        "feat: first commit",
    )

    second_commit = create_commit(
        git_repository,
        "second.py",
        "second\n",
        "feat: second commit",
    )

    analyzer = GitAnalyzer(git_repository)

    results = analyzer.list_commits(limit=1)

    assert results == [second_commit]


def test_list_commits_returns_empty_list_for_empty_repository(
    git_repository: Path,
) -> None:
    analyzer = GitAnalyzer(git_repository)

    assert analyzer.list_commits() == []


def test_list_commits_rejects_empty_branch(
    git_repository: Path,
) -> None:
    analyzer = GitAnalyzer(git_repository)

    with pytest.raises(ValueError):
        analyzer.list_commits(branch=" ")


@pytest.mark.parametrize("limit", [0, -1])
def test_list_commits_rejects_non_positive_limit(
    git_repository: Path,
    limit: int,
) -> None:
    analyzer = GitAnalyzer(git_repository)

    with pytest.raises(ValueError):
        analyzer.list_commits(limit=limit)


def test_list_commits_rejects_boolean_limit(
    git_repository: Path,
) -> None:
    analyzer = GitAnalyzer(git_repository)

    with pytest.raises(TypeError):
        analyzer.list_commits(limit=True)


def test_list_commits_rejects_unknown_branch(
    git_repository: Path,
) -> None:
    analyzer = GitAnalyzer(git_repository)

    with pytest.raises(GitAnalyzerError):
        analyzer.list_commits(branch="unknown-branch")
