from dataclasses import dataclass
from pathlib import PurePosixPath

from vantex.repository.discovery import (
    RepositoryFile,
    RepositorySnapshot,
)


@dataclass(frozen=True, slots=True)
class RepositoryMetadata:
    directory_count: int
    maximum_depth: int
    total_size_bytes: int
    largest_files: tuple[RepositoryFile, ...]
    important_files: tuple[RepositoryFile, ...]
    test_files: tuple[RepositoryFile, ...]
    documentation_files: tuple[RepositoryFile, ...]


class RepositoryMetadataAnalyzer:
    """Analyze structural metadata from a repository snapshot."""

    IMPORTANT_FILENAMES = frozenset({
        "pyproject.toml",
        "setup.py",
        "setup.cfg",
        "requirements.txt",
        "pipfile",
        "poetry.lock",
        "package.json",
        "package-lock.json",
        "yarn.lock",
        "pnpm-lock.yaml",
        "cargo.toml",
        "cargo.lock",
        "go.mod",
        "go.sum",
        "pom.xml",
        "build.gradle",
        "build.gradle.kts",
        "composer.json",
        "gemfile",
        "makefile",
        "dockerfile",
        "docker-compose.yml",
    })

    DOCUMENTATION_FILENAMES = frozenset({
        "readme",
        "contributing",
        "changelog",
        "changes",
        "documentation",
    })

    DOCUMENTATION_EXTENSIONS = frozenset({
        ".md",
        ".rst",
    })

    TEST_DIRECTORY_NAMES = frozenset({
        "test",
        "tests",
        "__tests__",
        "spec",
        "specs",
    })

    TEST_SUPPORT_DIRECTORY_NAMES = frozenset({
        "fixtures",
        "__fixtures__",
        "__mocks__",
        "__snapshots__",
        "testdata",
        "test_data",
    })

    TEST_SUPPORT_FILENAMES = frozenset({
        "__init__.py",
        "conftest.py",
    })

    SOURCE_EXTENSIONS = frozenset({
        ".py",
        ".js",
        ".jsx",
        ".mjs",
        ".cjs",
        ".ts",
        ".tsx",
        ".java",
        ".kt",
        ".kts",
        ".scala",
        ".go",
        ".rs",
        ".rb",
        ".php",
        ".cs",
        ".swift",
        ".c",
        ".cc",
        ".cpp",
        ".cxx",
        ".h",
        ".hpp",
        ".dart",
        ".ex",
        ".exs",
        ".lua",
    })

    CLASS_NAME_TEST_EXTENSIONS = frozenset({
        ".java",
        ".kt",
        ".scala",
        ".cs",
        ".swift",
        ".php",
    })

    def __init__(self, largest_files_limit: int = 10) -> None:
        if largest_files_limit < 0:
            raise ValueError("largest_files_limit cannot be negative.")

        self.largest_files_limit = largest_files_limit

    def analyze(
        self,
        snapshot: RepositorySnapshot,
    ) -> RepositoryMetadata:
        directories: set[str] = set()
        maximum_depth = 0

        total_size_bytes = sum(
            file.size_bytes for file in snapshot.files
        )

        important_files: list[RepositoryFile] = []
        test_files: list[RepositoryFile] = []
        documentation_files: list[RepositoryFile] = []

        for file in snapshot.files:
            parts = file.path.split("/")
            filename = parts[-1]
            lowercase_filename = filename.lower()

            parent_parts = parts[:-1]

            for index in range(1, len(parent_parts) + 1):
                directories.add("/".join(parent_parts[:index]))

            maximum_depth = max(
                maximum_depth,
                len(parent_parts),
            )

            if lowercase_filename in self.IMPORTANT_FILENAMES:
                important_files.append(file)

            if self._is_test_file(parts):
                test_files.append(file)

            if self._is_documentation_file(
                lowercase_filename,
                file.extension,
                parent_parts,
            ):
                documentation_files.append(file)

        largest_files = tuple(
            sorted(
                snapshot.files,
                key=lambda file: (-file.size_bytes, file.path),
            )[:self.largest_files_limit]
        )

        return RepositoryMetadata(
            directory_count=len(directories),
            maximum_depth=maximum_depth,
            total_size_bytes=total_size_bytes,
            largest_files=largest_files,
            important_files=tuple(important_files),
            test_files=tuple(test_files),
            documentation_files=tuple(documentation_files),
        )

    @classmethod
    def _is_test_file(cls, parts: list[str]) -> bool:
        """Return True for source files that contain tests.

        A test file is a source file that either follows a common test
        naming convention or lives inside a test directory. Package markers,
        conftest files and anything under fixture-like directories are
        test support material and are not reported as test files.
        """

        filename = parts[-1]
        path = PurePosixPath(filename)
        extension = path.suffix.lower()

        if extension not in cls.SOURCE_EXTENSIONS:
            return False

        if filename.lower() in cls.TEST_SUPPORT_FILENAMES:
            return False

        directories = {part.lower() for part in parts[:-1]}

        if directories & cls.TEST_SUPPORT_DIRECTORY_NAMES:
            return False

        return (
            bool(directories & cls.TEST_DIRECTORY_NAMES)
            or cls._has_test_file_name(path.stem, extension)
        )

    @classmethod
    def _has_test_file_name(cls, stem: str, extension: str) -> bool:
        lowercase_stem = stem.lower()

        if lowercase_stem.startswith("test_"):
            return True

        if lowercase_stem.endswith(("_test", "_spec", ".test", ".spec")):
            return True

        if lowercase_stem == "tests" and extension == ".py":
            return True

        if extension in cls.CLASS_NAME_TEST_EXTENSIONS:
            return any(
                stem.endswith(suffix) and len(stem) > len(suffix)
                for suffix in ("Test", "Tests")
            )

        return False

    @classmethod
    def _is_documentation_file(
        cls,
        filename: str,
        extension: str,
        parent_parts: list[str],
    ) -> bool:
        name_without_extension = filename.rsplit(".", 1)[0]

        return (
            name_without_extension in cls.DOCUMENTATION_FILENAMES
            or extension.lower() in cls.DOCUMENTATION_EXTENSIONS
            or any(
                part.lower() in {"docs", "documentation"}
                for part in parent_parts
            )
        )
