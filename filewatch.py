"""
FileWatch - Week 2: Baseline and Change Detection
SkillMe Cybersecurity Internship Project
"""

import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import sys

CHUNK_SIZE = 4096
BASE_DIR = Path(__file__).resolve().parent
DEFAULT_FOLDER = BASE_DIR / "test_folder"
DEFAULT_BASELINE = BASE_DIR / "baseline.json"


def hash_file(path):
    """Calculate the SHA-256 hash of a file."""
    sha256 = hashlib.sha256()

    try:
        with open(path, "rb") as file:
            while True:
                chunk = file.read(CHUNK_SIZE)
                if not chunk:
                    break
                sha256.update(chunk)

        return sha256.hexdigest()

    except OSError as error:
        print(f"[ERROR] Cannot read {path}: {error}")
        return None



def scan_folder(folder_path):
    """Recursively scan files and collect hash, size and modified time."""
    folder = Path(folder_path)

    if not folder.is_dir():
        raise NotADirectoryError(f"Folder not found: {folder}")

    file_details = {}

    for root, directories, files in os.walk(folder):
        directories.sort()
        files.sort()

        for filename in files:
            full_path = Path(root) / filename
            relative_path = full_path.relative_to(folder).as_posix()

            digest = hash_file(full_path)

            if digest is not None:
                try:
                    stats = full_path.stat()
                except OSError as error:
                    print(f"[ERROR] Cannot stat {full_path}: {error}")
                    continue

                file_details[relative_path] = {
                    "sha256": digest,
                    "size": stats.st_size,
                    "modified": stats.st_mtime,
                }

    return file_details


def _format_entry(relative_path, info):
    """Format a file entry with its size and modified timestamp for reports."""
    if not isinstance(info, dict):
        return relative_path
    size = info.get("size")
    modified = info.get("modified")
    if size is None or modified is None:
        return relative_path
    timestamp = datetime.fromtimestamp(modified).strftime("%Y-%m-%d %H:%M:%S")
    return f"{relative_path} (size: {size} bytes, modified: {timestamp})"


def create_baseline(folder_path=DEFAULT_FOLDER,
                    baseline_path=DEFAULT_BASELINE):
    """Scan files and save their hashes to baseline.json."""
    hashes = scan_folder(folder_path)

    with open(baseline_path, "w", encoding="utf-8") as file:
        json.dump(hashes, file, indent=4)

    print(f"[SUCCESS] Baseline saved: {baseline_path}")
    print(f"Total files recorded: {len(hashes)}")

    return hashes


def check_changes(folder_path=DEFAULT_FOLDER,
                  baseline_path=DEFAULT_BASELINE):
    """Compare current file hashes with the saved baseline."""

    if not Path(baseline_path).is_file():
        raise FileNotFoundError(
            "Baseline not found. Run the baseline command first."
        )

    with open(baseline_path, "r", encoding="utf-8") as file:
        old_files = json.load(file)

    if not isinstance(old_files, dict):
        raise ValueError("Invalid baseline format. Expected a JSON object.")

    new_files = scan_folder(folder_path)

    old_names = set(old_files)
    new_names = set(new_files)

    added = sorted(new_names - old_names)
    deleted = sorted(old_names - new_names)

    modified = sorted(
        name for name in old_names & new_names
        if old_files[name].get("sha256") != new_files[name].get("sha256")
    )

    print("\n========== FILE CHANGE REPORT ==========")

    print("\nADDED:")
    if added:
        for name in added:
            print(f"  + {_format_entry(name, new_files[name])}")
    else:
        print("  None")

    print("\nMODIFIED:")
    if modified:
        for name in modified:
            print(f"  * {_format_entry(name, new_files[name])}")
    else:
        print("  None")

    print("\nDELETED:")
    if deleted:
        for name in deleted:
            print(f"  - {_format_entry(name, old_files[name])}")
    else:
        print("  None")

    if not added and not modified and not deleted:
        print("\nNo changes detected.")

    print("========================================")

    return {
        "added": added,
        "modified": modified,
        "deleted": deleted
    }


def main():
    parser = argparse.ArgumentParser(
        description="FileWatch - File Integrity Monitoring"
    )

    parser.add_argument(
        "command",
        choices=["baseline", "check"],
        help="Create a baseline or check for changes"
    )

    parser.add_argument(
        "--folder",
        default=str(DEFAULT_FOLDER),
        help="Folder to monitor"
    )

    parser.add_argument(
        "--baseline",
        default=str(DEFAULT_BASELINE),
        help="Path to the baseline JSON file"
    )

    args = parser.parse_args()

    try:
        if args.command == "baseline":
            create_baseline(args.folder, args.baseline)
        else:
            check_changes(args.folder, args.baseline)

    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"[ERROR] {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
