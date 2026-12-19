
import pytest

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
