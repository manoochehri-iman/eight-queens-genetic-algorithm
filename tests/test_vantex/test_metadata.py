from pathlib import Path

import pytest

from vantex.repository.discovery import RepositoryDiscovery
from vantex.repository.metadata import RepositoryMetadataAnalyzer


def create_repository(tmp_path: Path) -> Path:
    (tmp_path / "src" / "app").mkdir(parents=True)
    (tmp_path / "tests").mkdir()
    (tmp_path / "docs").mkdir()

    (tmp_path / "pyproject.toml").write_text(
        "[project]\nname = 'example'\n",
        encoding="utf-8",
    )
    (tmp_path / "README.md").write_text(
        "# Example\n",
        encoding="utf-8",
    )
    (tmp_path / "src" / "app" / "main.py").write_text(
        "print('hello')\n",
        encoding="utf-8",
    )
    (tmp_path / "tests" / "test_main.py").write_text(
        "def test_main(): pass\n",
        encoding="utf-8",
    )
    (tmp_path / "docs" / "guide.rst").write_text(
        "Project guide\n",
        encoding="utf-8",
    )

    return tmp_path


def test_analyze_directory_count_and_depth(tmp_path):
    repository = create_repository(tmp_path)

    snapshot = RepositoryDiscovery().discover(repository)
    metadata = RepositoryMetadataAnalyzer().analyze(snapshot)

    assert metadata.directory_count == 4
    assert metadata.maximum_depth == 2


def test_calculate_total_size(tmp_path):
    repository = create_repository(tmp_path)

    snapshot = RepositoryDiscovery().discover(repository)
    metadata = RepositoryMetadataAnalyzer().analyze(snapshot)

    expected_size = sum(file.size_bytes for file in snapshot.files)

    assert metadata.total_size_bytes == expected_size


def test_detect_important_files(tmp_path):
    repository = create_repository(tmp_path)

    snapshot = RepositoryDiscovery().discover(repository)
    metadata = RepositoryMetadataAnalyzer().analyze(snapshot)

    assert [file.path for file in metadata.important_files] == [
        "pyproject.toml"
    ]


def test_detect_test_files(tmp_path):
    repository = create_repository(tmp_path)

    snapshot = RepositoryDiscovery().discover(repository)
    metadata = RepositoryMetadataAnalyzer().analyze(snapshot)

    assert [file.path for file in metadata.test_files] == [
        "tests/test_main.py"
    ]


def test_detect_test_files_across_languages(tmp_path):
    (tmp_path / "example_test.go").write_text(
        "package example\n",
        encoding="utf-8",
    )

    snapshot = RepositoryDiscovery().discover(tmp_path)
    metadata = RepositoryMetadataAnalyzer().analyze(snapshot)

    assert [file.path for file in metadata.test_files] == [
        "example_test.go"
    ]


def test_detect_documentation_files(tmp_path):
    repository = create_repository(tmp_path)

    snapshot = RepositoryDiscovery().discover(repository)
    metadata = RepositoryMetadataAnalyzer().analyze(snapshot)

    assert {
        file.path for file in metadata.documentation_files
    } == {
        "README.md",
        "docs/guide.rst",
    }


def test_find_largest_files(tmp_path):
    repository = create_repository(tmp_path)

    snapshot = RepositoryDiscovery().discover(repository)
    metadata = RepositoryMetadataAnalyzer(
        largest_files_limit=2
    ).analyze(snapshot)

    assert len(metadata.largest_files) == 2

    sizes = [
        file.size_bytes for file in metadata.largest_files
    ]

    assert sizes == sorted(sizes, reverse=True)


def test_largest_files_limit_cannot_be_negative():
    with pytest.raises(ValueError):
        RepositoryMetadataAnalyzer(largest_files_limit=-1)


def test_analyze_empty_repository(tmp_path):
    snapshot = RepositoryDiscovery().discover(tmp_path)
    metadata = RepositoryMetadataAnalyzer().analyze(snapshot)

    assert metadata.directory_count == 0
    assert metadata.maximum_depth == 0
    assert metadata.total_size_bytes == 0
    assert metadata.largest_files == ()
    assert metadata.important_files == ()
    assert metadata.test_files == ()
    assert metadata.documentation_files == ()


def test_largest_files_limit_can_be_zero(tmp_path):
    repository = create_repository(tmp_path)

    snapshot = RepositoryDiscovery().discover(repository)
    metadata = RepositoryMetadataAnalyzer(
        largest_files_limit=0
    ).analyze(snapshot)

    assert metadata.largest_files == ()
