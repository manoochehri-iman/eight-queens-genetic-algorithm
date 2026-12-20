import subprocess
from pathlib import Path

import pytest

from project_updates.analyzer import GitAnalyzerError
from project_updates.models import (
    ChangeType,
    CommitAnalysis,
    CommitChange,
    FileChange,
    FileStatus,
    ImportanceLevel,
)
from project_updates.pipeline import ProjectUpdatePipeline
from project_updates.report import ProjectReport, ProjectReportBuilder


class FakeAnalyzer:
    def __init__(self, commits: list[CommitChange]) -> None:
        self.commits = commits
        self.received_hashes: list[str] | None = None

    def analyze_commits(
        self,
        commit_hashes: list[str],
    ) -> list[CommitChange]:
        self.received_hashes = commit_hashes
        return self.commits


class FakeHistoryAnalyzer(FakeAnalyzer):
    """Fake analyzer that can also discover commit hashes from history."""

    def __init__(
        self,
        commits: list[CommitChange],
        history_hashes: list[str],
    ) -> None:
        super().__init__(commits)
        self.history_hashes = history_hashes
        self.list_commits_calls: list[dict[str, object]] = []

    def list_commits(
        self,
        branch: str = "HEAD",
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
        return list(self.history_hashes)


class FakeClassifier:
    def __init__(self, change_type: ChangeType) -> None:
        self.change_type = change_type
        self.classified_commits: list[CommitChange] = []

    def classify(self, commit: CommitChange) -> ChangeType:
        self.classified_commits.append(commit)
        return self.change_type


class FakeScorer:
    def __init__(self) -> None:
        self.scored_commits: list[tuple[CommitChange, ChangeType]] = []

    def score(
        self,
        commit: CommitChange,
        change_type: ChangeType,
    ) -> CommitAnalysis:
        self.scored_commits.append((commit, change_type))

        return CommitAnalysis(
            commit=commit,
            change_type=change_type,
            importance_score=50,
            importance_level=ImportanceLevel.MEDIUM,
            reasons=("Test analysis.",),
        )


def make_commit(
    commit_hash: str = "abc123",
    message: str = "feat: add example",
) -> CommitChange:
    return CommitChange(
        commit_hash=commit_hash,
        message=message,
        author="Test Author",
        changed_files=(
            FileChange(
                path="src/example.py",
                status=FileStatus.ADDED,
                additions=10,
            ),
        ),
    )


def run_git(repository: Path, *args: str) -> None:
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Test Author",
            "-c",
            "user.email=test@example.com",
            "-c",
            "commit.gpgsign=false",
            *args,
        ],
        cwd=repository,
        check=True,
        capture_output=True,
        text=True,
    )


def commit_file(
    repository: Path,
    filename: str,
    content: str,
    message: str,
) -> None:
    (repository / filename).write_text(content, encoding="utf-8")
    run_git(repository, "add", filename)
    run_git(repository, "commit", "-m", message)


def test_pipeline_processes_commits_and_builds_report() -> None:
    commits = [
        make_commit("abc123"),
        make_commit("def456", "fix: correct example"),
    ]

    analyzer = FakeAnalyzer(commits)
    classifier = FakeClassifier(ChangeType.FEATURE)
    scorer = FakeScorer()
    report_builder = ProjectReportBuilder()

    pipeline = ProjectUpdatePipeline(
        analyzer=analyzer,
        classifier=classifier,
        scorer=scorer,
        report_builder=report_builder,
    )

    report = pipeline.run(["abc123", "def456"])

    assert isinstance(report, ProjectReport)
    assert report.total_commits == 2
    assert report.total_files_changed == 1
    assert report.total_insertions == 20
    assert analyzer.received_hashes == ["abc123", "def456"]
    assert len(classifier.classified_commits) == 2
    assert len(scorer.scored_commits) == 2
    assert report.change_type_counts[ChangeType.FEATURE] == 2


def test_pipeline_returns_empty_report_for_empty_input() -> None:
    analyzer = FakeAnalyzer([])
    pipeline = ProjectUpdatePipeline(analyzer=analyzer)

    report = pipeline.run([])

    assert report.total_commits == 0
    assert report.total_files_changed == 0
    assert report.total_insertions == 0
    assert report.total_deletions == 0
    assert report.analyses == ()


def test_pipeline_rejects_non_list_input() -> None:
    pipeline = ProjectUpdatePipeline(analyzer=FakeAnalyzer([]))

    with pytest.raises(TypeError, match="must be provided as a list"):
        pipeline.run("abc123")  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "commit_hashes",
    [
        [""],
        ["   "],
        ["abc123", ""],
        ["abc123", "   "],
        [123],  # type: ignore[list-item]
    ],
)
def test_pipeline_rejects_invalid_commit_hashes(
    commit_hashes: list[str],
) -> None:
    pipeline = ProjectUpdatePipeline(analyzer=FakeAnalyzer([]))

    with pytest.raises(ValueError, match="non-empty strings"):
        pipeline.run(commit_hashes)


def test_pipeline_rejects_duplicate_commit_hashes() -> None:
    pipeline = ProjectUpdatePipeline(analyzer=FakeAnalyzer([]))

    with pytest.raises(ValueError, match="Duplicate commit hashes"):
        pipeline.run(["abc123", "abc123"])


def test_pipeline_preserves_injected_dependencies() -> None:
    analyzer = FakeAnalyzer([])
    classifier = FakeClassifier(ChangeType.TEST)
    scorer = FakeScorer()
    report_builder = ProjectReportBuilder()

    pipeline = ProjectUpdatePipeline(
        analyzer=analyzer,
        classifier=classifier,
        scorer=scorer,
        report_builder=report_builder,
    )

    assert pipeline.analyzer is analyzer
    assert pipeline.classifier is classifier
    assert pipeline.scorer is scorer
    assert pipeline.report_builder is report_builder


def test_pipeline_uses_real_components_by_default() -> None:
    from project_updates.analyzer import GitAnalyzer
    from project_updates.classifier import CommitClassifier
    from project_updates.scoring import CommitScorer

    pipeline = ProjectUpdatePipeline(analyzer=FakeAnalyzer([]))

    assert isinstance(pipeline.classifier, CommitClassifier)
    assert isinstance(pipeline.scorer, CommitScorer)
    assert isinstance(pipeline.report_builder, ProjectReportBuilder)
    assert isinstance(pipeline.analyzer, FakeAnalyzer)
    assert not isinstance(pipeline.analyzer, GitAnalyzer)


def test_pipeline_propagates_analyzer_errors() -> None:
    class FailingAnalyzer:
        def analyze_commits(
            self,
            commit_hashes: list[str],
        ) -> list[CommitChange]:
            raise RuntimeError("Analysis failed.")

    pipeline = ProjectUpdatePipeline(analyzer=FailingAnalyzer())  # type: ignore[arg-type]

    with pytest.raises(RuntimeError, match="Analysis failed"):
        pipeline.run(["abc123"])


def test_pipeline_does_not_classify_or_score_when_no_commits_exist() -> None:
    analyzer = FakeAnalyzer([])
    classifier = FakeClassifier(ChangeType.FEATURE)
    scorer = FakeScorer()

    pipeline = ProjectUpdatePipeline(
        analyzer=analyzer,
        classifier=classifier,
        scorer=scorer,
    )

    pipeline.run([])

    assert classifier.classified_commits == []
    assert scorer.scored_commits == []


# --- run_from_history -------------------------------------------------------


def test_run_from_history_discovers_commits_and_builds_report() -> None:
    commits = [
        make_commit("def456", "fix: correct example"),
        make_commit("abc123"),
    ]
    analyzer = FakeHistoryAnalyzer(commits, ["def456", "abc123"])
    classifier = FakeClassifier(ChangeType.FEATURE)
    scorer = FakeScorer()

    pipeline = ProjectUpdatePipeline(
        analyzer=analyzer,
        classifier=classifier,
        scorer=scorer,
    )

    report = pipeline.run_from_history(
        "feature/example",
        limit=5,
        since="2026-01-01",
        until="2026-02-01",
    )

    assert isinstance(report, ProjectReport)
    assert report.total_commits == 2
    assert analyzer.list_commits_calls == [
        {
            "branch": "feature/example",
            "limit": 5,
            "since": "2026-01-01",
            "until": "2026-02-01",
            "include_merges": False,
        }
    ]
    assert analyzer.received_hashes == ["def456", "abc123"]
    assert len(classifier.classified_commits) == 2
    assert len(scorer.scored_commits) == 2


def test_run_from_history_uses_default_arguments() -> None:
    analyzer = FakeHistoryAnalyzer([], [])
    pipeline = ProjectUpdatePipeline(analyzer=analyzer)

    pipeline.run_from_history()

    assert analyzer.list_commits_calls == [
        {
            "branch": "HEAD",
            "limit": None,
            "since": None,
            "until": None,
            "include_merges": False,
        }
    ]


def test_run_from_history_returns_empty_report_for_empty_history() -> None:
    analyzer = FakeHistoryAnalyzer([], [])
    classifier = FakeClassifier(ChangeType.FEATURE)
    scorer = FakeScorer()

    pipeline = ProjectUpdatePipeline(
        analyzer=analyzer,
        classifier=classifier,
        scorer=scorer,
    )

    report = pipeline.run_from_history()

    assert report.total_commits == 0
    assert report.analyses == ()
    assert classifier.classified_commits == []
    assert scorer.scored_commits == []


def test_run_from_history_propagates_history_discovery_errors() -> None:
    class FailingHistoryAnalyzer(FakeAnalyzer):
        def list_commits(self, *args: object, **kwargs: object) -> list[str]:
            raise ValueError("Limit must be greater than zero.")

    analyzer = FailingHistoryAnalyzer([])
    pipeline = ProjectUpdatePipeline(analyzer=analyzer)  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="Limit must be greater"):
        pipeline.run_from_history(limit=0)

    assert analyzer.received_hashes is None


def test_run_from_history_rejects_duplicate_discovered_hashes() -> None:
    analyzer = FakeHistoryAnalyzer([], ["abc123", "abc123"])
    pipeline = ProjectUpdatePipeline(analyzer=analyzer)

    with pytest.raises(ValueError, match="Duplicate commit hashes"):
        pipeline.run_from_history()


def test_run_from_history_analyzes_real_repository(tmp_path: Path) -> None:
    run_git(tmp_path, "init")
    commit_file(tmp_path, "alpha.py", "x = 1\n", "feat: add alpha module")
    commit_file(tmp_path, "alpha.py", "x = 2\n", "fix: correct alpha value")

    report = ProjectUpdatePipeline(tmp_path).run_from_history()

    assert report.total_commits == 2
    assert report.total_files_changed == 1
    assert report.total_insertions == 2
    assert report.total_deletions == 1
    assert report.change_type_counts[ChangeType.FEATURE] == 1
    assert report.change_type_counts[ChangeType.BUG_FIX] == 1


def test_run_from_history_respects_commit_limit(tmp_path: Path) -> None:
    run_git(tmp_path, "init")
    commit_file(tmp_path, "alpha.py", "x = 1\n", "feat: add alpha module")
    commit_file(tmp_path, "beta.py", "y = 1\n", "feat: add beta module")

    report = ProjectUpdatePipeline(tmp_path).run_from_history(limit=1)

    assert report.total_commits == 1


def test_run_from_history_returns_empty_report_for_empty_repository(
    tmp_path: Path,
) -> None:
    run_git(tmp_path, "init")

    report = ProjectUpdatePipeline(tmp_path).run_from_history()

    assert report.total_commits == 0
    assert report.analyses == ()


def test_run_from_history_rejects_unknown_revision(tmp_path: Path) -> None:
    run_git(tmp_path, "init")
    commit_file(tmp_path, "alpha.py", "x = 1\n", "feat: add alpha module")

    pipeline = ProjectUpdatePipeline(tmp_path)

    with pytest.raises(GitAnalyzerError):
        pipeline.run_from_history("no-such-branch")