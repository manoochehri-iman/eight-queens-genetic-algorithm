
from pathlib import Path

import pytest

from vantex.repository.discovery import (
    RepositoryDiscovery,
    RepositoryDiscoveryError,
)


def test_discover_files_from_repository(tmp_path: Path) -> None:
    (tmp_path / "main.py").write_text("print('hello')", encoding="utf-8")
    (tmp_path / "README.md").write_text("# Project", encoding="utf-8")

    snapshot = RepositoryDiscovery().discover(tmp_path)

    assert snapshot.file_count == 2
    assert {file.path for file in snapshot.files} == {
        "main.py",
        "README.md",
    }


def test_detect_file_extensions(tmp_path: Path) -> None:
    (tmp_path / "main.py").write_text("", encoding="utf-8")
    (tmp_path / "utils.py").write_text("", encoding="utf-8")
    (tmp_path / "README.md").write_text("", encoding="utf-8")

    snapshot = RepositoryDiscovery().discover(tmp_path)

    assert snapshot.extension_counts == {
        ".md": 1,
        ".py": 2,
    }


def test_ignore_default_directories(tmp_path: Path) -> None:
    ignored = tmp_path / ".venv"
    ignored.mkdir()
    (ignored / "package.py").write_text("", encoding="utf-8")

    (tmp_path / "main.py").write_text("", encoding="utf-8")

    snapshot = RepositoryDiscovery().discover(tmp_path)

    assert snapshot.file_count == 1
    assert snapshot.files[0].path == "main.py"


def test_ignore_egg_info_directories(tmp_path: Path) -> None:
    ignored = tmp_path / "example.egg-info"
    ignored.mkdir()
    (ignored / "PKG-INFO").write_text("metadata", encoding="utf-8")

    (tmp_path / "main.py").write_text("", encoding="utf-8")

    snapshot = RepositoryDiscovery().discover(tmp_path)

    assert snapshot.file_count == 1
    assert snapshot.files[0].path == "main.py"


def test_ignore_generated_files(tmp_path: Path) -> None:
    (tmp_path / ".coverage").write_text("data", encoding="utf-8")
    (tmp_path / "module.pyc").write_bytes(b"compiled")
    (tmp_path / "main.py").write_text("print('hello')", encoding="utf-8")

    snapshot = RepositoryDiscovery().discover(tmp_path)

    assert snapshot.file_count == 1
    assert snapshot.files[0].path == "main.py"


def test_support_custom_ignored_directories(tmp_path: Path) -> None:
    ignored = tmp_path / "generated"
    ignored.mkdir()
    (ignored / "output.py").write_text("", encoding="utf-8")

    (tmp_path / "main.py").write_text("", encoding="utf-8")

    discovery = RepositoryDiscovery(
        ignored_directories={"generated"}
    )
    snapshot = discovery.discover(tmp_path)

    assert snapshot.file_count == 1


def test_reject_nonexistent_repository() -> None:
    discovery = RepositoryDiscovery()

    with pytest.raises(RepositoryDiscoveryError):
        discovery.discover("nonexistent_repository_path")


def test_reject_file_as_repository(tmp_path: Path) -> None:
    file_path = tmp_path / "file.txt"
    file_path.write_text("test", encoding="utf-8")

    with pytest.raises(RepositoryDiscoveryError):
        RepositoryDiscovery().discover(file_path)


def test_discover_empty_repository(tmp_path: Path) -> None:
    snapshot = RepositoryDiscovery().discover(tmp_path)

    assert snapshot.file_count == 0
    assert snapshot.files == ()
    assert snapshot.extension_counts == {}
