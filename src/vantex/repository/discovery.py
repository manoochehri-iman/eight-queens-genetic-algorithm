
from dataclasses import dataclass
from pathlib import Path
import os


class RepositoryDiscoveryError(Exception):
    """Raised when repository discovery cannot be completed."""


@dataclass(frozen=True, slots=True)
class RepositoryFile:
    path: str
    extension: str
    size_bytes: int


@dataclass(frozen=True, slots=True)
class RepositorySnapshot:
    root: Path
    files: tuple[RepositoryFile, ...]

    @property
    def file_count(self) -> int:
        return len(self.files)

    @property
    def extension_counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}

        for file in self.files:
            extension = file.extension or "[no extension]"
            counts[extension] = counts.get(extension, 0) + 1

        return dict(sorted(counts.items()))


class RepositoryDiscovery:
    """Discover relevant files and basic structure of a repository."""

    DEFAULT_IGNORED_DIRECTORIES = frozenset({
        ".git",
        ".venv",
        "venv",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        "node_modules",
        "dist",
        "build",
        ".tox",
    })

    IGNORED_DIRECTORY_SUFFIXES = (".egg-info",)

    DEFAULT_IGNORED_FILES = frozenset({
        ".coverage",
    })

    def __init__(
        self,
        ignored_directories: set[str] | None = None,
        ignored_files: set[str] | None = None,
    ) -> None:
        self.ignored_directories = (
            self.DEFAULT_IGNORED_DIRECTORIES
            if ignored_directories is None
            else frozenset(ignored_directories)
        )

        self.ignored_files = (
            self.DEFAULT_IGNORED_FILES
            if ignored_files is None
            else frozenset(ignored_files)
        )

    def discover(
        self,
        repository_path: str | Path = ".",
    ) -> RepositorySnapshot:
        root = Path(repository_path).resolve()

        if not root.exists():
            raise RepositoryDiscoveryError(
                f"Repository path does not exist: {root}"
            )

        if not root.is_dir():
            raise RepositoryDiscoveryError(
                f"Repository path is not a directory: {root}"
            )

        discovered_files: list[RepositoryFile] = []

        try:
            for current_root, directories, filenames in os.walk(root):
                directories[:] = sorted(
                    directory
                    for directory in directories
                    if (
                        directory not in self.ignored_directories
                        and not directory.endswith(
                            self.IGNORED_DIRECTORY_SUFFIXES
                        )
                    )
                )

                for filename in filenames:
                    if (
                        filename in self.ignored_files
                        or filename.endswith(".pyc")
                    ):
                        continue

                    file_path = Path(current_root) / filename

                    if file_path.is_symlink() or not file_path.is_file():
                        continue

                    relative_path = file_path.relative_to(root)

                    discovered_files.append(
                        RepositoryFile(
                            path=relative_path.as_posix(),
                            extension=file_path.suffix.lower(),
                            size_bytes=file_path.stat().st_size,
                        )
                    )

        except OSError as exc:
            raise RepositoryDiscoveryError(
                f"Failed to inspect repository: {exc}"
            ) from exc

        discovered_files.sort(key=lambda file: file.path)

        return RepositorySnapshot(
            root=root,
            files=tuple(discovered_files),
        )
