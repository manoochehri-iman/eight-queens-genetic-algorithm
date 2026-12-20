import subprocess
from pathlib import Path

import pytest

from project_updates.analyzer import GitAnalyzer
from project_updates.pipeline import ProjectUpdatePipeline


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
    repository = tmp_path / "merge-repository"
    repository.mkdir()

    run_git(repository, "init", "-b", "main")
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


@pytest.fixture
def repository_with_merge(git_repository: Path) -> dict:
    repository = git_repository

    base_commit = create_commit(
        repository,
        "base.py",
        "BASE = True\n",
        "feat: add base module",
    )

    run_git(repository, "switch", "-c", "feature/example")

    feature_commit = create_commit(
        repository,
        "feature.py",
        "FEATURE = True\n",
        "feat: add feature module",
    )

    run_git(repository, "switch", "main")

    main_commit = create_commit(
        repository,
        "main.py",
        "MAIN = True\n",
        "feat: add main module",
    )

    run_git(
        repository,
        "merge",
        "--no-ff",
        "feature/example",
        "-m",
        "merge: integrate example feature",
    )

    merge_commit = run_git(repository, "rev-parse", "HEAD")

    return {
        "repository": repository,
        "base": base_commit,
        "feature": feature_commit,
        "main": main_commit,
        "merge": merge_commit,
    }


def test_list_commits_excludes_merge_commits_by_default(
    repository_with_merge: dict,
) -> None:
    data = repository_with_merge
    commits = GitAnalyzer(data["repository"]).list_commits()

    assert data["merge"] not in commits
    assert data["base"] in commits
    assert data["feature"] in commits
    assert data["main"] in commits


def test_list_commits_can_include_merge_commits(
    repository_with_merge: dict,
) -> None:
    data = repository_with_merge

    commits = GitAnalyzer(data["repository"]).list_commits(
        include_merges=True,
    )

    assert data["merge"] in commits


def test_limit_applies_after_merge_filtering(
    repository_with_merge: dict,
) -> None:
    data = repository_with_merge

    commits = GitAnalyzer(data["repository"]).list_commits(limit=2)

    assert len(commits) == 2
    assert data["merge"] not in commits


@pytest.mark.parametrize(
    "invalid_value",
    ["true", 1, None, [], {}],
)
def test_list_commits_rejects_non_boolean_include_merges(
    git_repository: Path,
    invalid_value: object,
) -> None:
    analyzer = GitAnalyzer(git_repository)

    with pytest.raises(TypeError):
        analyzer.list_commits(include_merges=invalid_value)


class FakeHistoryAnalyzer:
    def __init__(self) -> None:
        self.list_commits_calls: list[dict] = []

    def list_commits(
        self,
        branch: str,
        *,
        limit: int | None = None,
        since: str | None = None,
        until: str | None = None,
        include_merges: bool = False,
    ) -> list[str]:
        self.list_commits_calls.append(
            {
                "branch": branch,
                "limit": limit,
                "since": since,
                "until": until,
                "include_merges": include_merges,
            }
        )
        return []

    def analyze_commits(self, commit_hashes: list[str]) -> list:
        return []


def test_pipeline_forwards_merge_filtering_option() -> None:
    analyzer = FakeHistoryAnalyzer()
    pipeline = ProjectUpdatePipeline(analyzer=analyzer)

    pipeline.run_from_history(include_merges=True)

    assert analyzer.list_commits_calls == [
        {
            "branch": "HEAD",
            "limit": None,
            "since": None,
            "until": None,
            "include_merges": True,
        }
    ]


def test_pipeline_excludes_merges_by_default() -> None:
    analyzer = FakeHistoryAnalyzer()
    pipeline = ProjectUpdatePipeline(analyzer=analyzer)

    pipeline.run_from_history()

    assert analyzer.list_commits_calls[0]["include_merges"] is False
