from collections import Counter
from dataclasses import dataclass
from typing import ClassVar

from vantex.repository.discovery import RepositorySnapshot


@dataclass(frozen=True, slots=True)
class LanguageDetection:
    language: str
    file_count: int
    percentage: float


@dataclass(frozen=True, slots=True)
class LanguageReport:
    total_files: int
    detected_files: int
    languages: tuple[LanguageDetection, ...]

    @property
    def undetected_files(self) -> int:
        return self.total_files - self.detected_files


class LanguageDetector:
    """Detect programming languages from repository file extensions."""

    EXTENSION_MAP: ClassVar[dict[str, str]] = {
        ".py": "Python",
        ".js": "JavaScript",
        ".jsx": "JavaScript",
        ".mjs": "JavaScript",
        ".cjs": "JavaScript",
        ".ts": "TypeScript",
        ".tsx": "TypeScript",
        ".java": "Java",
        ".c": "C",
        ".h": "C",
        ".cpp": "C++",
        ".cc": "C++",
        ".cxx": "C++",
        ".hpp": "C++",
        ".cs": "C#",
        ".go": "Go",
        ".rs": "Rust",
        ".rb": "Ruby",
        ".php": "PHP",
        ".swift": "Swift",
        ".kt": "Kotlin",
        ".kts": "Kotlin",
        ".scala": "Scala",
        ".r": "R",
        ".m": "Objective-C",
        ".mm": "Objective-C++",
        ".sh": "Shell",
        ".bash": "Shell",
        ".zsh": "Shell",
        ".ps1": "PowerShell",
        ".sql": "SQL",
        ".html": "HTML",
        ".htm": "HTML",
        ".css": "CSS",
        ".scss": "SCSS",
        ".sass": "Sass",
        ".less": "Less",
        ".xml": "XML",
        ".json": "JSON",
        ".yaml": "YAML",
        ".yml": "YAML",
        ".toml": "TOML",
        ".ini": "INI",
        ".cfg": "INI",
        ".md": "Markdown",
        ".rst": "reStructuredText",
        ".tex": "LaTeX",
        ".vue": "Vue",
        ".svelte": "Svelte",
        ".dart": "Dart",
        ".lua": "Lua",
        ".pl": "Perl",
        ".ex": "Elixir",
        ".exs": "Elixir",
        ".erl": "Erlang",
        ".hrl": "Erlang",
        ".clj": "Clojure",
        ".cljs": "ClojureScript",
        ".fs": "F#",
        ".fsx": "F#",
        ".vb": "Visual Basic",
        ".groovy": "Groovy",
        ".gradle": "Gradle",
        ".dockerfile": "Dockerfile",
        ".makefile": "Makefile",
    }

    SPECIAL_FILENAMES: ClassVar[dict[str, str]] = {
        "Dockerfile": "Dockerfile",
        "Containerfile": "Dockerfile",
        "Makefile": "Makefile",
        "GNUmakefile": "Makefile",
        "Jenkinsfile": "Groovy",
        "Vagrantfile": "Ruby",
        "Gemfile": "Ruby",
        "Rakefile": "Ruby",
        "Procfile": "Procfile",
    }

    SPECIAL_FILENAME_PREFIXES: ClassVar[dict[str, str]] = {
        "Dockerfile": "Dockerfile",
        "Containerfile": "Dockerfile",
    }

    def detect(self, snapshot: RepositorySnapshot) -> LanguageReport:
        counts: Counter[str] = Counter()
        detected_files = 0

        for file in snapshot.files:
            filename = file.path.rsplit("/", 1)[-1]
            lowercase_filename = filename.lower()

            language = next(
                (
                    detected
                    for name, detected in self.SPECIAL_FILENAMES.items()
                    if lowercase_filename == name.lower()
                ),
                None,
            )

            if language is None:
                for prefix, detected in (
                    self.SPECIAL_FILENAME_PREFIXES.items()
                ):
                    lowercase_prefix = prefix.lower()

                    if lowercase_filename == lowercase_prefix or (
                        lowercase_filename.startswith(lowercase_prefix + ".")
                    ):
                        language = detected
                        break

            if language is None:
                language = self.EXTENSION_MAP.get(file.extension.lower())

            if language is None:
                continue

            counts[language] += 1
            detected_files += 1

        languages = tuple(
            LanguageDetection(
                language=language,
                file_count=count,
                percentage=round(count / detected_files * 100, 2),
            )
            for language, count in sorted(
                counts.items(),
                key=lambda item: (-item[1], item[0]),
            )
        )

        return LanguageReport(
            total_files=snapshot.file_count,
            detected_files=detected_files,
            languages=languages,
        )
