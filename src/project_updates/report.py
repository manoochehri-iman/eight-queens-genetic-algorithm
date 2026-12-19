from collections import Counter
from dataclasses import dataclass

from project_updates.models import (
    ChangeType,
    CommitAnalysis,
    ImportanceLevel,
)


@dataclass(frozen=True, slots=True)
class ProjectReport:
    total_commits: int
    total_files_changed: int
    total_insertions: int
    total_deletions: int
    high_importance_commits: int
    change_type_counts: dict[ChangeType, int]
    importance_counts: dict[ImportanceLevel, int]
    affected_areas: tuple[str, ...]
    analyses: tuple[CommitAnalysis, ...]


class ProjectReportBuilder:
    """Build an aggregated report from analyzed commits."""

    def build(
        self,
        analyses: list[CommitAnalysis],
    ) -> ProjectReport:
        analyses = list(analyses)

        change_type_counts = Counter(
            analysis.change_type
            for analysis in analyses
        )

        importance_counts = Counter(
            analysis.importance_level
            for analysis in analyses
        )

        unique_files = {
            file.path
            for analysis in analyses
            for file in analysis.commit.changed_files
        }

        affected_areas = {
            file.path.replace("\\", "/").split("/")[0]
            for analysis in analyses
            for file in analysis.commit.changed_files
            if "/" in file.path.replace("\\", "/")
        }

        total_insertions = sum(
            analysis.commit.insertions
            for analysis in analyses
        )

        total_deletions = sum(
            analysis.commit.deletions
            for analysis in analyses
        )

        high_importance_commits = sum(
            analysis.importance_level == ImportanceLevel.HIGH
            for analysis in analyses
        )

        return ProjectReport(
            total_commits=len(analyses),
            total_files_changed=len(unique_files),
            total_insertions=total_insertions,
            total_deletions=total_deletions,
            high_importance_commits=high_importance_commits,
            change_type_counts=dict(change_type_counts),
            importance_counts=dict(importance_counts),
            affected_areas=tuple(sorted(affected_areas)),
            analyses=tuple(analyses),
        )