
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
    warnings: tuple[str, ...] = ()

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
        warnings: list[str] = []

        def relative(path: str | Path) -> str:
            candidate = Path(path)
            try:
                return candidate.relative_to(root).as_posix()
            except ValueError:
                return candidate.as_posix()

        def on_walk_error(error: OSError) -> None:
            path = (
                relative(str(error.filename))
                if error.filename is not None
                else "<unknown>"
            )
            warnings.append(
                f"Unreadable directory skipped: {path}"
            )

        try:
            for current_root, directories, filenames in os.walk(
                root,
                onerror=on_walk_error,
            ):
                kept_directories: list[str] = []

                for directory in sorted(directories):
                    directory_path = Path(current_root) / directory

                    if directory_path.is_symlink():
                        warnings.append(
                            "Symlinked directory skipped: "
                            + relative(directory_path)
                        )
                        continue

                    if (
                        directory in self.ignored_directories
                        or directory.endswith(
                            self.IGNORED_DIRECTORY_SUFFIXES
                        )
                    ):
                        warnings.append(
                            "Ignored directory skipped: "
                            + relative(directory_path)
                        )
                        continue

                    kept_directories.append(directory)

                directories[:] = kept_directories

                for filename in sorted(filenames):
                    file_path = Path(current_root) / filename

                    if (
                        filename in self.ignored_files
                        or filename.endswith(".pyc")
                    ):
                        warnings.append(
                            "Ignored file skipped: "
                            + relative(file_path)
                        )
                        continue

                    try:
                        if (
                            file_path.is_symlink()
                            or not file_path.is_file()
                        ):
                            warnings.append(
                                "Non-regular file skipped: "
                                + relative(file_path)
                            )
                            continue

                        size_bytes = file_path.stat().st_size
                    except OSError as exc:
                        reason = exc.strerror or exc.__class__.__name__
                        warnings.append(
                            f"Unreadable file skipped: "
                            f"{relative(file_path)} ({reason})"
                        )
                        continue

                    relative_path = file_path.relative_to(root)

                    discovered_files.append(
                        RepositoryFile(
                            path=relative_path.as_posix(),
                            extension=file_path.suffix.lower(),
                            size_bytes=size_bytes,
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
            warnings=tuple(sorted(warnings)),
        )
