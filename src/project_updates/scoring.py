from typing import ClassVar

from project_updates.models import (
    ChangeType,
    CommitAnalysis,
    CommitChange,
    ImportanceLevel,
)


class CommitScorer:
    """Calculate the importance of a commit using deterministic rules."""

    BASE_SCORES: ClassVar[dict[ChangeType, int]] = {
        ChangeType.FEATURE: 35,
        ChangeType.BUG_FIX: 30,
        ChangeType.PERFORMANCE: 35,
        ChangeType.TEST: 25,
        ChangeType.REFACTOR: 25,
        ChangeType.DOCUMENTATION: 15,
        ChangeType.CI: 30,
        ChangeType.DEPENDENCY: 20,
        ChangeType.OTHER: 10,
    }

    def score(
        self,
        commit: CommitChange,
        change_type: ChangeType,
    ) -> CommitAnalysis:
        score = self.BASE_SCORES[change_type]
        reasons: list[str] = [
            (
                f"Base score for {change_type.value}: "
                f"{self.BASE_SCORES[change_type]} points."
            )
        ]

        file_count = len(commit.changed_files)

        if file_count >= 5:
            score += 15
            reasons.append("Changed five or more files: +15.")
        elif file_count >= 3:
            score += 10
            reasons.append("Changed three or more files: +10.")
        elif file_count >= 2:
            score += 5
            reasons.append("Changed two or more files: +5.")

        total_lines = commit.insertions + commit.deletions

        if total_lines >= 100:
            score += 10
            reasons.append("Changed at least 100 lines: +10.")
        elif total_lines >= 30:
            score += 5
            reasons.append("Changed at least 30 lines: +5.")

        paths = {
            file.path.replace("\\", "/").lower()
            for file in commit.changed_files
        }

        areas = {
            path.split("/")[0]
            for path in paths
            if "/" in path
        }

        if len(areas) >= 3:
            score += 10
            reasons.append("Affected three or more project areas: +10.")
        elif len(areas) == 2:
            score += 5
            reasons.append("Affected two project areas: +5.")

        score = min(score, 100)

        if score >= 65:
            importance_level = ImportanceLevel.HIGH
        elif score >= 35:
            importance_level = ImportanceLevel.MEDIUM
        else:
            importance_level = ImportanceLevel.LOW

        return CommitAnalysis(
            commit=commit,
            change_type=change_type,
            importance_score=score,
            importance_level=importance_level,
            reasons=tuple(reasons),
        )
