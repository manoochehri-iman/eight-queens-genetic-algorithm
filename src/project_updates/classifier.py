
import re

from project_updates.models import (
    ChangeType,
    CommitChange,
    FileStatus,
)


class CommitClassifier:
    """Classify commits using messages and changed file paths."""

    MESSAGE_RULES = (
        (r"^(feat|feature)(\(.+\))?!?:", ChangeType.FEATURE),
        (r"^(fix|bugfix)(\(.+\))?!?:", ChangeType.BUG_FIX),
        (r"^(perf|performance)(\(.+\))?!?:", ChangeType.PERFORMANCE),
        (r"^(test|tests)(\(.+\))?!?:", ChangeType.TEST),
        (r"^(refactor)(\(.+\))?!?:", ChangeType.REFACTOR),
        (r"^(docs|doc)(\(.+\))?!?:", ChangeType.DOCUMENTATION),
        (r"^(ci)(\(.+\))?!?:", ChangeType.CI),
        (r"^(build|deps|dependency)(\(.+\))?!?:", ChangeType.DEPENDENCY),
    )

    def classify(self, commit: CommitChange) -> ChangeType:
        message = commit.message.strip().lower()

        for pattern, change_type in self.MESSAGE_RULES:
            if re.match(pattern, message):
                return change_type

        paths = [file.path.lower() for file in commit.changed_files]

        if paths and all(
            path.startswith(("tests/", "test/"))
            or "/tests/" in path
            or path.endswith(("_test.py", "_tests.py"))
            for path in paths
        ):
            return ChangeType.TEST

        if paths and all(
            path.endswith((".md", ".rst", ".txt"))
            or path.startswith(("docs/", "documentation/"))
            for path in paths
        ):
            return ChangeType.DOCUMENTATION

        if paths and all(
            path.startswith((".github/workflows/",))
            for path in paths
        ):
            return ChangeType.CI

        if any(
            file.status == FileStatus.DELETED
            for file in commit.changed_files
        ):
            return ChangeType.REFACTOR

        return ChangeType.OTHER