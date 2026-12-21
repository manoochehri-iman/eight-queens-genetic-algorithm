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

There is no unified `vantex` entry point yet. Use the classes described below directly. Phases such as static analysis, security analysis, sandboxing, remediation and reporting do **not** exist.

## Installation

From the repository root:

```bash
python -m pip install -e ".[dev]"
```

No external runtime dependencies are required.

## Usage

```python
from pathlib import Path

from vantex.languages.detector import LanguageDetector
from vantex.repository.discovery import RepositoryDiscovery
from vantex.repository.metadata import RepositoryMetadataAnalyzer

snapshot = RepositoryDiscovery().discover(Path("."))

print("Files:", snapshot.file_count)
print("Extensions:", snapshot.extension_counts)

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

Custom sets **replace** the defaults. Files ending in `.pyc` and directories ending in `.egg-info` are always ignored.

## Data model

- `RepositorySnapshot` holds the root path, the sorted tuple of `RepositoryFile` entries (`path`, `extension`, `size_bytes`), and the derived `file_count` and `extension_counts`.
- `RepositoryMetadata` holds directory count, maximum depth, total size, largest files, important files, test files and documentation files.
- `LanguageReport` holds total/detected file counts and the per-language counts with percentages.

Discovery does not depend on Git, sorts its output, and returns immutable objects.

Important files are matched against the explicit `RepositoryMetadataAnalyzer.IMPORTANT_FILENAMES` set; extend it if your project uses other manifests. Documentation files are known basenames such as `README` or `CHANGELOG` anywhere, plus `.md`/`.rst` files at the repository root or under `docs`/`documentation`. Files under test-support directories such as `fixtures` or `__mocks__` are excluded from both the test and documentation lists.

## Known limitations

- An unreadable directory is skipped silently; a failure while reading a file's metadata aborts the whole scan. A snapshot can therefore be incomplete without a warning.
- Ignored directories (including `build` and `dist`), symlinks and `.pyc` files are excluded without being reported. If generated output is your real source, it will not be discovered.
- "Languages" includes data and configuration formats such as JSON, YAML and Markdown. Percentages are calculated over detected files only and rounded per language, so they do not always sum to exactly 100%.
- Ambiguous extensions are reported as certain (`.h` → C, `.m` → Objective-C, `.pl` → Perl), and variants such as `Dockerfile.dev` are not recognised.
- `RepositoryMetadataAnalyzer` requires a `RepositorySnapshot` and a non-negative integer `largest_files_limit`; invalid inputs raise `TypeError` or `ValueError`.

## Running the tests

```bash
python -m pytest tests/test_vantex -q
```
