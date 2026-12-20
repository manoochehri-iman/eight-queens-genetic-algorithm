from pathlib import Path

from project_updates.analyzer import GitAnalyzer
from project_updates.classifier import CommitClassifier
from project_updates.models import CommitAnalysis
from project_updates.report import ProjectReport, ProjectReportBuilder
from project_updates.scoring import CommitScorer


class ProjectUpdatePipeline:
    """Coordinate commit analysis and build an aggregated project report."""

    def __init__(
        self,
        repository_path: str | Path = ".",
        *,
        analyzer: GitAnalyzer | None = None,
        classifier: CommitClassifier | None = None,
        scorer: CommitScorer | None = None,
        report_builder: ProjectReportBuilder | None = None,
    ) -> None:
        self.analyzer = (
            analyzer if analyzer is not None else GitAnalyzer(repository_path)
        )
        self.classifier = (
            classifier if classifier is not None else CommitClassifier()
        )
        self.scorer = (
            scorer if scorer is not None else CommitScorer()
        )
        self.report_builder = (
            report_builder
            if report_builder is not None
            else ProjectReportBuilder()
        )

    def run(self, commit_hashes: list[str]) -> ProjectReport:
        """Analyze supplied commits and return an aggregated report."""

        if not isinstance(commit_hashes, list):
            raise TypeError("Commit hashes must be provided as a list.")

        if any(
            not isinstance(commit_hash, str) or not commit_hash.strip()
            for commit_hash in commit_hashes
        ):
            raise ValueError(
                "Commit hashes must contain non-empty strings."
            )

        if len(commit_hashes) != len(set(commit_hashes)):
            raise ValueError("Duplicate commit hashes are not allowed.")

        commits = self.analyzer.analyze_commits(commit_hashes)

        analyses: list[CommitAnalysis] = []

        for commit in commits:
            change_type = self.classifier.classify(commit)
            analysis = self.scorer.score(commit, change_type)
            analyses.append(analysis)

        return self.report_builder.build(analyses)

    def run_from_history(
        self,
        branch: str = "HEAD",
        *,
        limit: int | None = None,
        since: str | None = None,
        until: str | None = None,
        include_merges: bool = False,
    ) -> ProjectReport:
        """Discover commits from Git history and return an aggregated report.

        Commits are processed newest first, in the order returned by Git.
        Merge commits are excluded by default. When included, their commit
        metadata is processed using the existing commit analysis behavior.
        Input validation is delegated to ``GitAnalyzer.list_commits``.
        An empty history produces an empty report.
        """

        commit_hashes = self.analyzer.list_commits(
            branch,
            limit=limit,
            since=since,
            until=until,
            include_merges=include_merges,
        )

        return self.run(commit_hashes)
