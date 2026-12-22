# VANTEX

VANTEX is a repository-analysis toolkit inside this project. It reads a local directory, summarises its structure, test files, documentation and detected languages, and is intended to grow into a larger analysis pipeline.

## Current status

Only the first two phases of the planned 26-phase roadmap are implemented:

| Phase | Status |
|---|---|
| 1 — Repository Discovery | Implemented |
| 2 — Repository Metadata | Implemented |
| 3 — Project Input Layer | Not started |
| 4–26 | Planned, not implemented |

There is now a thin CLI for phases 1 and 2: `vantex analyze <path>`. It only runs discovery, metadata and language detection; phases such as static analysis, security analysis, sandboxing, remediation and advanced reporting do **not** exist.

## Installation

From the repository root:

```bash
python -m pip install -e ".[dev]"
```

No external runtime dependencies are required.

## Command line

```bash
vantex analyze .              # print a Markdown report to stdout
vantex analyze . -o report.md # write it to a file
```

The report is deterministic: files, directories, depth, size, important/test/documentation files, language counts and the sorted discovery warnings. Abridged real output from this repository on 2026-12-22:

```text
# VANTEX repository report

## Summary

- Files: 51
- Directories: 14
- Maximum depth: 3
- Important files: 4
- Test files: 19
- Documentation files: 2
- Detected files: 48
- Undetected files: 3
- Warnings: 17

## Languages

| Language | Files | Percentage |
|---|---:|---:|
| Python | 44 | 91.67% |
| Markdown | 2 | 4.17% |
| TOML | 1 | 2.08% |
| YAML | 1 | 2.08% |
```

The counts reflect that snapshot and change as the repository changes.

## Usage

```python
from pathlib import Path

from vantex.languages.detector import LanguageDetector
from vantex.repository.discovery import RepositoryDiscovery
from vantex.repository.metadata import RepositoryMetadataAnalyzer

snapshot = RepositoryDiscovery().discover(Path("."))

print("Files:", snapshot.file_count)
print("Extensions:", snapshot.extension_counts)
print("Warnings:", snapshot.warnings)

metadata = RepositoryMetadataAnalyzer().analyze(snapshot)
print("Directories:", metadata.directory_count)
print("Maximum depth:", metadata.maximum_depth)
print("Test files:", [file.path for file in metadata.test_files])
print("Documentation:", [file.path for file in metadata.documentation_files])
print("Important files:", [file.path for file in metadata.important_files])

report = LanguageDetector().detect(snapshot)
for item in report.languages:
    print(f"{item.language}: {item.file_count} ({item.percentage}%)")
print("Undetected files:", report.undetected_files)
```

### Custom ignores

```python
from pathlib import Path

from vantex.repository.discovery import RepositoryDiscovery

discovery = RepositoryDiscovery(
    ignored_directories={"generated", "vendor"},
    ignored_files={"secrets.env"},
)
snapshot = discovery.discover(Path("."))
```

Custom sets **extend** the defaults; they never remove them. Passing an empty set still keeps the defaults. Files ending in `.pyc` and directories ending in `.egg-info` are always ignored.

## Data model

- `RepositorySnapshot` holds the root path, the sorted tuple of `RepositoryFile` entries (`path`, `extension`, `size_bytes`), the derived `file_count` and `extension_counts`, and a sorted tuple of `warnings` for skipped or unreadable paths.
- `RepositoryMetadata` holds directory count, maximum depth, total size, largest files, important files, test files and documentation files.
- `LanguageReport` holds total/detected file counts and the per-language counts with percentages.

Discovery does not depend on Git, sorts its output, and returns immutable objects.

Important files are matched against the explicit `RepositoryMetadataAnalyzer.IMPORTANT_FILENAMES` set, extended by case-insensitive `Dockerfile`, `Containerfile`, `Makefile` and `GNUmakefile` names with an exact basename or a dot-separated suffix (for example `Dockerfile.prod`); extend the set if your project uses other manifests. Documentation files are known basenames such as `README` or `CHANGELOG` with `.md`, `.rst`, `.txt` or no extension anywhere, plus other `.md`/`.rst` files at the repository root or under `docs`/`documentation`; a source file such as `src/changes.py` is not documentation. Files under test-support directories such as `fixtures` or `__mocks__` are excluded from both the test and documentation lists; generic `helper`/`util` modules inside test directories are also excluded from the test list.

## Known limitations

- Unreadable directories and files are skipped and recorded in `RepositorySnapshot.warnings`; they are not included in `files`. A snapshot can still be incomplete, but never silently.
- Ignored directories (including `build` and `dist`), symlinks, `.pyc` files and custom-ignored files are excluded, but each skipped path is recorded in `warnings`; a symlinked directory is reported as `Symlinked directory skipped`. Custom ignore patterns are merged with the defaults and cannot unignore a default name, so generated output or a dependency directory under a default name will not be discovered — check the warnings.
- Language detection is a deterministic extension heuristic, not content analysis. "Languages" includes data and documentation formats such as JSON, YAML and Markdown, and ambiguous extensions such as `.h` → C, `.m` → Objective-C and `.pl` → Perl use a single fixed mapping. `Dockerfile`/`Containerfile` names are matched case-insensitively with an exact basename or a dot-separated suffix (for example `Dockerfile.prod`), so `DockerfileHelper.java` is detected as Java, not Dockerfile. Percentages are computed over detected files only and rounded per language, so they do not always sum to exactly 100%.
- `RepositoryMetadataAnalyzer` requires a `RepositorySnapshot` and a non-negative integer `largest_files_limit`; invalid inputs raise `TypeError` or `ValueError`.

## Running the tests

```bash
python -m pytest tests/test_vantex -q
```
