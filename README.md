# FileWatch – File Integrity Monitoring System

A Python-based cybersecurity project that monitors file integrity using SHA-256 cryptographic hashing.

## Features

- SHA-256 file hashing in binary mode (`rb`) using 4096-byte chunks.
- Recursive folder and subfolder scanning using `os.walk()` with relative paths.
- Creates and saves a JSON baseline (`baseline.json`) including SHA-256 hash, file size, and modified timestamp.
- Detects **ADDED**, **MODIFIED**, and **DELETED** files in separate report sections (with file size and modified time).
- Reports clearly when no changes are detected.
- Handles missing baselines, missing folders, and unreadable files safely.
- Automated unit testing using `pytest` (`tmp_path`).

## Project Structure

```text
FileWatch/
├── .gitignore
├── baseline.json
├── filewatch.py
├── README.md
├── test_folder/
│   ├── file1.txt
│   ├── file2.txt
│   ├── file3.txt
│   ├── file4.txt
│   ├── file5.txt
│   ├── file6.txt
│   └── subfolder/
│       └── sample.txt
└── tests/
    └── test_filewatch.py
```

## Requirements

- Python 3.10 or later
- pytest

Install pytest:

```powershell
python -m pip install pytest
```

## How to Run

### 1. Create a baseline

```powershell
python filewatch.py baseline
```

Sample output:

```text
[SUCCESS] Baseline saved: C:\Users\satyam pathak\OneDrive\Documents\week 1\FileWatch\baseline.json
Total files recorded: 7
```

### 2. Check file changes

```powershell
python filewatch.py check
```

Sample output when unchanged:

```text
========== FILE CHANGE REPORT ==========

ADDED:
  None

MODIFIED:
  None

DELETED:
  None

No changes detected.
========================================
```

Optional flags (`--folder` and `--baseline`) are also supported to target custom directories or baseline files.

### 3. Run automated tests

```powershell
python -m pytest -v
```

## Testing Results

Ten automated tests verify:

1. SHA-256 hash generation (`test_hash_file`).
2. Folder scanning (`test_scan_folder`).
3. Recursive subfolder scanning (`test_scan_subfolder`).
4. Baseline creation (`test_create_baseline`).
5. Added-file detection (`test_detect_added_file`).
6. Modified and deleted file detection (`test_detect_modified_and_deleted`).
7. Clean check on an unchanged folder (`test_check_no_changes`).
8. Nested subfolder change detection and size/timestamp formatting (`test_detect_nested_subfolder_changes`).
9. Missing baseline error handling (`test_missing_baseline_raises`).
10. Missing file error handling in `hash_file` (`test_hash_file_missing_returns_none`).

**Latest test result: 10 passed.**

## Cybersecurity Concepts Learned

- Cryptographic hashing (SHA-256).
- File integrity monitoring (FIM).
- Baseline snapshot creation with JSON.
- Change detection (added, modified, and deleted files) using sets and dictionaries.
- Python CLI automation with `argparse`.
- Unit testing with `pytest` and `tmp_path`.

## Internship Project

SkillMe Cybersecurity Internship – Week 1 and Week 2.

## Legal and Ethical Usage Note

Scanning or attacking systems you do not own or have written permission to test is illegal, and this tool only monitors your own test folder.

This tool is intended only to monitor files and folders owned by you or for which you have explicit permission. Unauthorized monitoring or access may violate applicable laws.
