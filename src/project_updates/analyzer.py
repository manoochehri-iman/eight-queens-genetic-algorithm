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

    def list_commits(
        self,
        branch: str = "HEAD",
        *,
        limit: int | None = None,
        since: str | None = None,
        until: str | None = None,
        include_merges: bool = False,
    ) -> list[str]:
        """Return full commit hashes, excluding merge commits by default."""

        if not isinstance(branch, str) or not branch.strip():
            raise ValueError("Branch or revision cannot be empty.")

        if not isinstance(include_merges, bool):
            raise TypeError("include_merges must be a boolean.")

        if limit is not None:
            if isinstance(limit, bool) or not isinstance(limit, int):
                raise TypeError("Limit must be an integer.")

            if limit <= 0:
                raise ValueError("Limit must be greater than zero.")

        for name, value in (("since", since), ("until", until)):
            if value is not None:
                if not isinstance(value, str):
                    raise TypeError(f"{name} must be a string.")

                if not value.strip():
                    raise ValueError(f"{name} cannot be empty.")

        # Handle repositories without any commits.
        if branch == "HEAD":
            try:
                result = subprocess.run(
                    [
                        "git",
                        "rev-parse",
                        "--verify",
                        "--quiet",
                        "HEAD^{commit}",
                    ],
                    cwd=self.repository_path,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    check=False,
                )
            except FileNotFoundError as exc:
                raise GitAnalyzerError(
                    "Git executable was not found."
                ) from exc

            if result.returncode != 0:
                return []

        args = [
            "log",
            "--format=%H",
            "--topo-order",
        ]

        if not include_merges:
            args.append("--no-merges")

        if limit is not None:
            args.append(f"-n{limit}")

        if since is not None:
            args.append(f"--since={since}")

        if until is not None:
            args.append(f"--until={until}")

        args.append(branch)

        output = self._run_git(*args)

        return [
            commit_hash
            for commit_hash in output.splitlines()
            if commit_hash.strip()
        ]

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

            additions_text, deletions_text, path = parts

            statistics[path] = (
                int(additions_text) if additions_text.isdigit() else 0,
                int(deletions_text) if deletions_text.isdigit() else 0,
            )

        changed_files = []
        no_statistics: tuple[int, int] = (0, 0)

        for path, status in statuses.items():
            additions, deletions = statistics.get(
                path,
                no_statistics,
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
