
from dataclasses import dataclass
from enum import Enum


class ChangeType(str, Enum):
    FEATURE = "feature"
    BUG_FIX = "bug_fix"
    PERFORMANCE = "performance"
    TEST = "test"
    REFACTOR = "refactor"
    DOCUMENTATION = "documentation"
    CI = "ci"
    DEPENDENCY = "dependency"
    OTHER = "other"


class ImportanceLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class FileStatus(str, Enum):
    ADDED = "added"
    MODIFIED = "modified"
    DELETED = "deleted"
    RENAMED = "renamed"


@dataclass(frozen=True, slots=True)
class FileChange:
    path: str
    status: FileStatus
    additions: int = 0
    deletions: int = 0

    def __post_init__(self) -> None:
        if not self.path.strip():
            raise ValueError("File path cannot be empty.")

        if not isinstance(self.status, FileStatus):
            raise ValueError("Invalid file status.")

        if self.additions < 0:
            raise ValueError("Additions cannot be negative.")

        if self.deletions < 0:
            raise ValueError("Deletions cannot be negative.")


@dataclass(frozen=True, slots=True)
class CommitChange:
    commit_hash: str
    message: str
    author: str
    changed_files: tuple[FileChange, ...]

    def __post_init__(self) -> None:
        if not self.commit_hash.strip():
            raise ValueError("Commit hash cannot be empty.")

        if not self.message.strip():
            raise ValueError("Commit message cannot be empty.")

        if not self.author.strip():
            raise ValueError("Author cannot be empty.")

        object.__setattr__(self, "changed_files", tuple(self.changed_files))

    @property
    def insertions(self) -> int:
        return sum(file.additions for file in self.changed_files)

    @property
    def deletions(self) -> int:
        return sum(file.deletions for file in self.changed_files)


@dataclass(frozen=True, slots=True)
class CommitAnalysis:
    commit: CommitChange
    change_type: ChangeType
    importance_score: int
    importance_level: ImportanceLevel
    reasons: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not 0 <= self.importance_score <= 100:
            raise ValueError("Importance score must be between 0 and 100.")

        object.__setattr__(self, "reasons", tuple(self.reasons))

        if any(not reason.strip() for reason in self.reasons):
            raise ValueError("Analysis reasons cannot contain empty values.")
