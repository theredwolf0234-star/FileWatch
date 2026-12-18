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
    load_config,
    is_ignored,
    watch_folder,
    verify_baseline_signature,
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


def test_ignore_patterns_skip_tmp_and_git(tmp_path):
    folder = tmp_path / "test_folder"
    git_dir = folder / ".git"
    git_dir.mkdir(parents=True)
    (git_dir / "HEAD").write_text("ref: refs/heads/main")
    (folder / "temp.tmp").write_text("temporary")
    (folder / "real.txt").write_text("tracked")

    config_file = tmp_path / "config.json"
    config_file.write_text(
        json.dumps({"interval_seconds": 1, "ignore_patterns": ["*.tmp", ".git", ".git/*"]})
    )
    cfg = load_config(config_file)
    result = scan_folder(folder, ignore_patterns=cfg["ignore_patterns"])

    assert is_ignored("temp.tmp", cfg["ignore_patterns"]) is True
    assert is_ignored(".git/HEAD", cfg["ignore_patterns"]) is True
    assert list(result.keys()) == ["real.txt"]


def test_watch_detects_edit_and_ignores_tmp(tmp_path, monkeypatch, capsys):
    folder = tmp_path / "test_folder"
    folder.mkdir()
    target = folder / "watched.txt"
    target.write_text("initial")

    baseline = tmp_path / "baseline.json"
    config_file = tmp_path / "config.json"
    config_file.write_text(
        json.dumps({"interval_seconds": 0.01, "ignore_patterns": ["*.tmp", ".git"]})
    )
    log_file = tmp_path / "filewatch.log"
    create_baseline(folder, baseline, config_path=config_file)

    cycle_counter = {"n": 0}

    def fake_sleep(_seconds):
        cycle_counter["n"] += 1
        if cycle_counter["n"] == 1:
            target.write_text("modified!")
            (folder / "scratch.tmp").write_text("ignored temp")

    monkeypatch.setattr("filewatch.time.sleep", fake_sleep)

    watch_folder(
        folder_path=folder,
        baseline_path=baseline,
        config_path=config_file,
        log_path=log_file,
        max_cycles=2,
    )

    output = capsys.readouterr().out
    log_text = log_file.read_text(encoding="utf-8")

    assert "[ALERT]" in output
    assert "watched.txt" in output
    assert "scratch.tmp" not in output
    assert "MODIFIED: watched.txt" in log_text
    assert "scratch.tmp" not in log_text


def test_watch_ctrl_c_exits_cleanly(tmp_path, monkeypatch, capsys):
    folder = tmp_path / "test_folder"
    folder.mkdir()
    (folder / "a.txt").write_text("ok")

    baseline = tmp_path / "baseline.json"
    log_file = tmp_path / "filewatch.log"
    create_baseline(folder, baseline)

    def raise_interrupt(_seconds):
        raise KeyboardInterrupt

    monkeypatch.setattr("filewatch.time.sleep", raise_interrupt)

    watch_folder(
        folder_path=folder,
        baseline_path=baseline,
        log_path=log_file,
        interval=1,
    )

    output = capsys.readouterr().out
    log_text = log_file.read_text(encoding="utf-8")

    assert "Monitoring stopped cleanly by user." in output
    assert "Watch stopped by user (Ctrl+C)." in log_text


def test_watch_logs_permission_error_and_continues(tmp_path, monkeypatch):
    folder = tmp_path / "test_folder"
    folder.mkdir()
    good_file = folder / "good.txt"
    locked_file = folder / "locked.txt"
    good_file.write_text("safe")
    locked_file.write_text("secret")

    baseline = tmp_path / "baseline.json"
    log_file = tmp_path / "filewatch.log"
    create_baseline(folder, baseline)

    real_open = open
    cycles = {"n": 0}

    def fake_sleep(_seconds):
        cycles["n"] += 1

    def guarded_open(file, mode="r", *args, **kwargs):
        if Path(file) == locked_file and "rb" in mode:
            raise PermissionError("Access denied in test")
        return real_open(file, mode, *args, **kwargs)

    monkeypatch.setattr("filewatch.time.sleep", fake_sleep)
    monkeypatch.setattr("builtins.open", guarded_open)

    watch_folder(
        folder_path=folder,
        baseline_path=baseline,
        log_path=log_file,
        interval=0.01,
        max_cycles=2,
    )

    log_text = log_file.read_text(encoding="utf-8")
    assert cycles["n"] == 2
    assert "ERROR | Cannot read" in log_text


def test_baseline_hmac_detects_tampering(tmp_path):
    folder = tmp_path / "test_folder"
    folder.mkdir()
    (folder / "file.txt").write_text("clean")

    baseline = tmp_path / "baseline.json"
    create_baseline(folder, baseline)

    assert verify_baseline_signature(baseline) is True

    # Tamper with baseline.json without updating .sig
    tampered = json.loads(baseline.read_text(encoding="utf-8"))
    tampered["file.txt"]["sha256"] = "0" * 64
    baseline.write_text(json.dumps(tampered, indent=4), encoding="utf-8")

    with pytest.raises(ValueError, match="HMAC verification failed"):
        check_changes(folder, baseline)
