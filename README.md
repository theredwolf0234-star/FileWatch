# FileWatch – File Integrity Monitoring System

A Python-based cybersecurity project that monitors file integrity using SHA-256 cryptographic hashing, JSON baselines, continuous monitoring, structured logging, ignore rules, and HMAC baseline verification.

## Features

- **SHA-256 File Hashing:** Reads files in binary mode (`rb`) using 4096-byte chunks.
- **Recursive Scanning:** Scans folders and nested subfolders with `os.walk()` and relative POSIX paths.
- **Baseline & Change Detection:** Saves snapshots to `baseline.json` (with size and modified timestamps) and reports **ADDED**, **MODIFIED**, and **DELETED** files.
- **Continuous Monitoring (`watch`):** Polls the monitored folder every *N* seconds, displays coloured terminal alerts, and stops cleanly on `Ctrl+C`.
- **Ignore Rules (`config.json`):** Filters temporary and metadata paths (such as `*.tmp` and `.git`) using `fnmatch`.
- **Structured Logging (`filewatch.log`):** Records start/stop events, timestamped file changes, and permission/read errors using Python's `logging` module.
- **HMAC Baseline Integrity (Stretch Goal):** Signs `baseline.json` with HMAC-SHA256 (`baseline.json.sig`) to detect baseline tampering.
- **Automated Testing:** 15 `pytest` unit tests covering hashing, baselines, ignore patterns, continuous watch, error handling, `Ctrl+C` shutdown, and HMAC tampering.

## Project Structure

```text
FileWatch/
├── .gitignore
├── baseline.json
├── baseline.json.sig
├── config.json
├── filewatch.log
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

### 2. Run a one-time check

```powershell
python filewatch.py check
```

### 3. Start continuous monitoring (`watch`)

```powershell
python filewatch.py watch
```

Optional flags work across commands:
- `--folder <path>` — folder to monitor (default: `test_folder`)
- `--baseline <path>` — baseline JSON file (default: `baseline.json`)
- `--config <path>` — configuration JSON file (default: `config.json`)
- `--log <path>` — log file path (default: `filewatch.log`)
- `--interval <seconds>` — override polling interval for `watch`

Press **`Ctrl + C`** to stop `watch` cleanly without a traceback.

### 4. Run automated tests

```powershell
python -m pytest -v
```

## Monitoring and Configuration

### Configuration (`config.json`)
`config.json` controls the polling interval and paths ignored during scanning and watching:

```json
{
    "interval_seconds": 5,
    "ignore_patterns": [
        "*.tmp",
        "*.swp",
        "*.bak",
        ".git",
        ".git/*",
        "__pycache__",
        "__pycache__/*",
        "*.pyc",
        "filewatch.log",
        "baseline.json",
        "baseline.json.sig"
    ]
}
```

- `interval_seconds`: How often `watch` scans the folder (can be overridden with `--interval`).
- `ignore_patterns`: `fnmatch` patterns matched against relative paths and path segments so editor temp files (`*.tmp`) and repository internals (`.git`) never trigger false alerts.

### Logging and Alerts (`filewatch.log`)
Every monitoring run logs timestamped events to `filewatch.log` using Python's `logging` module:
- `INFO` — baseline creation, watch startup, and clean `Ctrl+C` shutdown.
- `WARNING` — detected `ADDED`, `MODIFIED`, and `DELETED` files (paired with coloured terminal `[ALERT]` banners).
- `ERROR` — permission errors or files disappearing mid-scan (logged while the monitor keeps running).
- `CRITICAL` — baseline HMAC verification failure.

Sample `filewatch.log` entries:

```text
2026-12-18 22:03:02 | INFO | Baseline saved to C:\Users\satyam pathak\OneDrive\Documents\week 1\FileWatch\baseline.json (7 files)
2026-12-18 22:03:03 | INFO | Watch started on C:\Users\satyam pathak\OneDrive\Documents\week 1\FileWatch\test_folder (interval=0.5s, ignore_patterns=['*.tmp', '*.swp', '*.bak', '.git', '.git/*', '__pycache__', '__pycache__/*', '*.pyc', 'filewatch.log', 'baseline.json', 'baseline.json.sig'])
2026-12-18 22:03:04 | WARNING | ADDED: watch_demo.txt (size: 16 bytes, modified: 2026-12-18 22:03:03)
2026-12-18 22:03:04 | WARNING | MODIFIED: file1.txt (size: 12 bytes, modified: 2026-12-18 22:03:03)
2026-12-18 22:03:04 | WARNING | DELETED: watch_demo.txt (size: 16 bytes, modified: 2026-12-18 22:03:03)
2026-12-18 22:03:05 | WARNING | MODIFIED: file1.txt (size: 11 bytes, modified: 2026-12-18 22:03:05)
```

### Baseline Tamper Detection (HMAC)
When `baseline.json` is created, an HMAC-SHA256 signature is saved to `baseline.json.sig`. Before `check` or `watch` trusts `baseline.json`, it verifies the signature. For production use, set a secret key in the `FILEWATCH_HMAC_KEY` environment variable rather than relying on the built-in default key.

## Testing Results

Fifteen automated tests verify:

1. SHA-256 hash generation (`test_hash_file`).
2. Folder scanning (`test_scan_folder`).
3. Recursive subfolder scanning (`test_scan_subfolder`).
4. Baseline creation (`test_create_baseline`).
5. Added-file detection (`test_detect_added_file`).
6. Modified and deleted file detection (`test_detect_modified_and_deleted`).
7. Clean check on an unchanged folder (`test_check_no_changes`).
8. Nested subfolder change detection and size/timestamp formatting (`test_detect_nested_subfolder_changes`).
9. Missing baseline error handling (`test_missing_baseline_raises`).
10. Missing file error handling (`test_hash_file_missing_returns_none`).
11. Ignore patterns skipping `*.tmp` and `.git` (`test_ignore_patterns_skip_tmp_and_git`).
12. Continuous `watch` logging edits and ignoring temp files (`test_watch_detects_edit_and_ignores_tmp`).
13. Clean `Ctrl+C` shutdown without traceback (`test_watch_ctrl_c_exits_cleanly`).
14. Permission error logging while keeping `watch` running (`test_watch_logs_permission_error_and_continues`).
15. HMAC baseline tamper detection (`test_baseline_hmac_detects_tampering`).

**Latest test result: 15 passed.**

## Cybersecurity Concepts Learned

- Cryptographic hashing (SHA-256) and HMAC verification.
- File integrity monitoring (FIM) and continuous polling.
- Structured security logging with timestamps.
- Reducing alert fatigue with ignore rules (`fnmatch`).
- Resilient error handling for locked or ephemeral files.
- Unit testing with `pytest`, `tmp_path`, and `monkeypatch`.

## Internship Project

SkillMe Cybersecurity Internship – Week 1, Week 2, and Week 3.

## Legal and Ethical Usage Note

Scanning or attacking systems you do not own or have written permission to test is illegal, and this tool only monitors your own test folder.

This tool is intended only to monitor files and folders owned by you or for which you have explicit permission. Unauthorized monitoring or access may violate applicable laws.
