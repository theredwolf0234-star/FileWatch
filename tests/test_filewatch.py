import json
from pathlib import Path
import sys

import pytest

ROOT_DIR = str(Path(__file__).resolve().parents[1])
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from filewatch import (
    hash_file,
    scan_folder,
    create_baseline,
    check_changes,
)


def test_hash_file(tmp_path):
    file = tmp_path / "hello.txt"
    file.write_text("Hello World")

    result = hash_file(file)

    assert result is not None
    assert len(result) == 64


def test_scan_folder(tmp_path):
    folder = tmp_path / "test_folder"
    folder.mkdir()

    (folder / "file1.txt").write_text("First file")

    result = scan_folder(folder)

    assert "file1.txt" in result


def test_scan_subfolder(tmp_path):
    folder = tmp_path / "test_folder"
    nested = folder / "subfolder"
    nested.mkdir(parents=True)

    (nested / "sample.txt").write_text("Nested file")

    result = scan_folder(folder)

    assert "subfolder/sample.txt" in result


def test_create_baseline(tmp_path):
    folder = tmp_path / "test_folder"
    folder.mkdir()
    (folder / "file.txt").write_text("Original")

    baseline = tmp_path / "baseline.json"

    create_baseline(folder, baseline)

    assert baseline.exists()

    data = json.loads(baseline.read_text())
    assert "file.txt" in data


def test_detect_added_file(tmp_path):
    folder = tmp_path / "test_folder"
    folder.mkdir()

    baseline = tmp_path / "baseline.json"

    create_baseline(folder, baseline)

    (folder / "new.txt").write_text("New file")

    changes = check_changes(folder, baseline)

    assert changes["added"] == ["new.txt"]


def test_detect_modified_and_deleted(tmp_path):
    folder = tmp_path / "test_folder"
    folder.mkdir()

    original = folder / "old.txt"
    original.write_text("Original content")

    deleted = folder / "deleted.txt"
    deleted.write_text("Delete me")

    baseline = tmp_path / "baseline.json"
    create_baseline(folder, baseline)

    original.write_text("Changed content")
    deleted.unlink()

    changes = check_changes(folder, baseline)

    assert changes["modified"] == ["old.txt"]
    assert changes["deleted"] == ["deleted.txt"]


def test_check_no_changes(tmp_path, capsys):
    folder = tmp_path / "test_folder"
    folder.mkdir()
    (folder / "note.txt").write_text("Unchanged")

    baseline = tmp_path / "baseline.json"
    create_baseline(folder, baseline)

    changes = check_changes(folder, baseline)
    output = capsys.readouterr().out

    assert changes == {"added": [], "modified": [], "deleted": []}
    assert "No changes detected." in output


def test_detect_nested_subfolder_changes(tmp_path, capsys):
    folder = tmp_path / "test_folder"
    nested = folder / "sub" / "deep"
    nested.mkdir(parents=True)

    keep_file = nested / "keep.txt"
    keep_file.write_text("v1")
    remove_file = nested / "remove.txt"
    remove_file.write_text("gone")

    baseline = tmp_path / "baseline.json"
    create_baseline(folder, baseline)

    keep_file.write_text("v2")
    remove_file.unlink()
    (nested / "added.txt").write_text("new")

    changes = check_changes(folder, baseline)
    output = capsys.readouterr().out

    assert changes["added"] == ["sub/deep/added.txt"]
    assert changes["modified"] == ["sub/deep/keep.txt"]
    assert changes["deleted"] == ["sub/deep/remove.txt"]
    assert "bytes" in output
    assert "modified:" in output


def test_missing_baseline_raises(tmp_path):
    folder = tmp_path / "test_folder"
    folder.mkdir()

    with pytest.raises(FileNotFoundError):
        check_changes(folder, tmp_path / "missing_baseline.json")


def test_hash_file_missing_returns_none(tmp_path):
    assert hash_file(tmp_path / "does_not_exist.txt") is None
