# FileWatch – File Integrity Monitoring System

A Python-based cybersecurity project that monitors file integrity using SHA-256 cryptographic hashing.

## Features

- SHA-256 file hashing.
- Recursive folder scanning using `os.walk()`.
- Creates and saves a baseline in JSON format.
- Detects newly added files.
- Detects modified files.
- Detects deleted files.
- Reports when no changes are detected.
- Automated testing using pytest.

## Project Structure

```text
FileWatch/
├── filewatch.py
├── filewatch_week1_backup.py
├── baseline.json
├── README.md
├── test_folder/
│   ├── file1.txt
│   ├── file2.txt
│   └── subfolder/
│       └── sample.txt
└── tests/
    └── test_filewatch.py
```

## Requirements

- Python 3.10 or later
- pytest

Install pytest:

```bash
python -m pip install pytest
```

## How to Run

### 1. Create a baseline

```bash
python filewatch.py baseline
```

### 2. Check file changes

```bash
python filewatch.py check
```

The program reports:

- Added files
- Modified files
- Deleted files
- No changes detected

### 3. Run automated tests

```bash
python -m pytest -v
```

## Testing Results

Six automated tests have passed:

1. SHA-256 hash generation.
2. Folder scanning.
3. Recursive subfolder scanning.
4. Baseline creation.
5. Added-file detection.
6. Modified and deleted file detection.

**Latest test result: 6 passed.**

## Cybersecurity Concepts Learned

- Cryptographic hashing.
- SHA-256.
- File integrity monitoring.
- Baseline comparison.
- Change detection.
- Python automation.
- Unit testing with pytest.

## Internship Project

SkillMe Cybersecurity Internship – Week 1 and Week 2.

## Disclaimer

This project is intended for educational and defensive cybersecurity purposes.
