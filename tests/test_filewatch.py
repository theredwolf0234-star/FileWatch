
import json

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
