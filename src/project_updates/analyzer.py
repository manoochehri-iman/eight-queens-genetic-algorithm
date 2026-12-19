
import subprocess
from pathlib import Path

from project_updates.models import (
    CommitChange,
    FileChange,
    FileStatus,
)


class GitAnalyzerError(RuntimeError):
    """Raised when Git analysis fails."""


class GitAnalyzer:
    def __init__(self, repository_path: str | Path = ".") -> None:
        self.repository_path = Path(repository_path).resolve()

        if not (self.repository_path / ".git").exists():
            raise GitAnalyzerError(
                f"Git repository not found: {self.repository_path}"
            )

    def _run_git(self, *args: str) -> str:
        try:
            result = subprocess.run(
                ["git", *args],
                cwd=self.repository_path,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=True,
            )
        except subprocess.CalledProcessError as exc:
            raise GitAnalyzerError(
                f"Git command failed: {' '.join(args)}\n{exc.stderr}"
            ) from exc
        except FileNotFoundError as exc:
            raise GitAnalyzerError(
                "Git executable was not found."
            ) from exc

        return result.stdout

    def analyze_commit(self, commit_hash: str) -> CommitChange:
        if not commit_hash.strip():
            raise ValueError("Commit hash cannot be empty.")

        metadata = self._run_git(
            "show",
            "-s",
            "--format=%H%x1f%s%x1f%an",
            commit_hash,
        ).strip()

        parts = metadata.split("\x1f")

        if len(parts) != 3:
            raise GitAnalyzerError(
                "Could not parse commit metadata."
            )

        full_hash, message, author = parts

        name_status_output = self._run_git(
            "diff-tree",
            "--no-commit-id",
            "--root",
            "--name-status",
            "-r",
            "--no-renames",
            full_hash,
        )

        numstat_output = self._run_git(
            "diff-tree",
            "--no-commit-id",
            "--root",
            "--numstat",
            "-r",
            "--no-renames",
            full_hash,
        )

        statuses: dict[str, FileStatus] = {}

        for line in name_status_output.splitlines():
            parts = line.split("\t", 1)

            if len(parts) != 2:
                continue

            status_code, path = parts

            status_mapping = {
                "A": FileStatus.ADDED,
                "M": FileStatus.MODIFIED,
                "D": FileStatus.DELETED,
            }

            status = status_mapping.get(status_code)

            if status is not None:
                statuses[path] = status

        statistics: dict[str, tuple[int, int]] = {}

        for line in numstat_output.splitlines():
            parts = line.split("\t", 2)

            if len(parts) != 3:
                continue

            additions, deletions, path = parts

            statistics[path] = (
                int(additions) if additions.isdigit() else 0,
                int(deletions) if deletions.isdigit() else 0,
            )

        changed_files = []

        for path, status in statuses.items():
            additions, deletions = statistics.get(
                path,
                (0, 0),
            )

            changed_files.append(
                FileChange(
                    path=path,
                    status=status,
                    additions=additions,
                    deletions=deletions,
                )
            )

        return CommitChange(
            commit_hash=full_hash,
            message=message,
            author=author,
            changed_files=tuple(changed_files),
        )

    def analyze_commits(
        self,
        commit_hashes: list[str],
    ) -> list[CommitChange]:
        return [
            self.analyze_commit(commit_hash)
            for commit_hash in commit_hashes
        ]
