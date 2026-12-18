"""
FileWatch - Week 3: Continuous Monitoring, Logging, Ignore Rules & Alerts
SkillMe Cybersecurity Internship Project
"""

import argparse
from datetime import datetime
import fnmatch
import hashlib
import hmac
import json
import logging
import os
from pathlib import Path
import sys
import time

CHUNK_SIZE = 4096
BASE_DIR = Path(__file__).resolve().parent
DEFAULT_FOLDER = BASE_DIR / "test_folder"
DEFAULT_BASELINE = BASE_DIR / "baseline.json"
DEFAULT_CONFIG = BASE_DIR / "config.json"
DEFAULT_LOG = BASE_DIR / "filewatch.log"
DEFAULT_INTERVAL = 5
DEFAULT_IGNORE_PATTERNS = [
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
    "baseline.json.sig",
]

ANSI_RESET = "\033[0m"
ANSI_RED = "\033[91m"
ANSI_BOLD_RED = "\033[1;91m"
ANSI_GREEN = "\033[92m"
ANSI_YELLOW = "\033[93m"
ANSI_CYAN = "\033[96m"


def _enable_windows_ansi():
    """Enable ANSI escape sequence support on Windows terminals when possible."""
    if os.name != "nt":
        return
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except Exception:
        pass


def _color(text, code):
    """Wrap text with ANSI color escape codes."""
    return f"{code}{text}{ANSI_RESET}"


def setup_logger(log_path=DEFAULT_LOG):
    """Configure and return the dedicated FileWatch file logger."""
    logger = logging.getLogger("filewatch")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    for handler in list(logger.handlers):
        handler.close()
        logger.removeHandler(handler)

    log_file = Path(log_path)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    return logger


def close_logger(logger):
    """Close and detach handlers from the given logger."""
    if logger is None:
        return
    for handler in list(logger.handlers):
        handler.close()
        logger.removeHandler(handler)


def load_config(config_path=DEFAULT_CONFIG):
    """Load monitoring interval and ignore patterns from config.json."""
    path = Path(config_path)
    if not path.is_file():
        return {
            "interval_seconds": DEFAULT_INTERVAL,
            "ignore_patterns": list(DEFAULT_IGNORE_PATTERNS),
        }

    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError("Invalid config format. Expected a JSON object.")

    interval = data.get("interval_seconds", DEFAULT_INTERVAL)
    if not isinstance(interval, (int, float)) or interval <= 0:
        raise ValueError("Config 'interval_seconds' must be a positive number.")

    patterns = data.get("ignore_patterns", DEFAULT_IGNORE_PATTERNS)
    if not isinstance(patterns, list) or not all(isinstance(p, str) for p in patterns):
        raise ValueError("Config 'ignore_patterns' must be a list of strings.")

    return {
        "interval_seconds": interval,
        "ignore_patterns": patterns,
    }


def is_ignored(relative_path, ignore_patterns):
    """Return True if a relative POSIX path or any of its parts matches an ignore pattern."""
    if not ignore_patterns:
        return False

    normalized = Path(relative_path).as_posix()
    if normalized.startswith("./"):
        normalized = normalized[2:]
    parts = Path(normalized).parts

    for pattern in ignore_patterns:
        if fnmatch.fnmatch(normalized, pattern):
            return True
        if any(fnmatch.fnmatch(part, pattern) for part in parts):
            return True
    return False


def hash_file(path, logger=None):
    """Calculate the SHA-256 hash of a file in 4096-byte binary chunks."""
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
        message = f"Cannot read {path}: {error}"
        print(_color(f"[ERROR] {message}", ANSI_RED))
        if logger is not None:
            logger.error(message)
        return None


def scan_folder(folder_path, ignore_patterns=None, logger=None):
    """Recursively scan files, skipping ignored paths, and collect hash, size, and mtime."""
    folder = Path(folder_path)

    if not folder.is_dir():
        raise NotADirectoryError(f"Folder not found: {folder}")

    patterns = DEFAULT_IGNORE_PATTERNS if ignore_patterns is None else ignore_patterns
    file_details = {}

    def _on_walk_error(error):
        message = f"Directory access error in {folder}: {error}"
        print(_color(f"[ERROR] {message}", ANSI_RED))
        if logger is not None:
            logger.error(message)

    for root, directories, files in os.walk(folder, onerror=_on_walk_error):
        kept_dirs = []
        for dirname in sorted(directories):
            dir_rel = (Path(root) / dirname).relative_to(folder).as_posix()
            if not is_ignored(dir_rel, patterns):
                kept_dirs.append(dirname)
        directories[:] = kept_dirs

        for filename in sorted(files):
            full_path = Path(root) / filename
            relative_path = full_path.relative_to(folder).as_posix()

            if is_ignored(relative_path, patterns):
                continue

            digest = hash_file(full_path, logger=logger)
            if digest is not None:
                try:
                    stats = full_path.stat()
                except OSError as error:
                    message = f"Cannot stat {full_path}: {error}"
                    print(_color(f"[ERROR] {message}", ANSI_RED))
                    if logger is not None:
                        logger.error(message)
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


def _get_hmac_key():
    """Return the HMAC key bytes from environment or local fallback."""
    return os.environ.get("FILEWATCH_HMAC_KEY", "filewatch-default-hmac-key").encode("utf-8")


def _signature_path(baseline_path):
    """Return the companion HMAC signature path for a baseline file."""
    return Path(f"{baseline_path}.sig")


def _compute_hmac(data_bytes):
    """Compute an HMAC-SHA256 hex digest over baseline bytes."""
    return hmac.new(_get_hmac_key(), data_bytes, hashlib.sha256).hexdigest()


def verify_baseline_signature(baseline_path):
    """Verify baseline.json against its .sig HMAC file if present."""
    sig_file = _signature_path(baseline_path)
    if not sig_file.is_file():
        return None

    data_bytes = Path(baseline_path).read_bytes()
    expected_sig = _compute_hmac(data_bytes)
    actual_sig = sig_file.read_text(encoding="utf-8").strip()

    if not hmac.compare_digest(expected_sig, actual_sig):
        raise ValueError(
            "Baseline HMAC verification failed! baseline.json may have been tampered with."
        )
    return True


def _load_baseline(baseline_path, logger=None):
    """Load and validate baseline.json and verify its HMAC signature."""
    if not Path(baseline_path).is_file():
        raise FileNotFoundError(
            "Baseline not found. Run the baseline command first."
        )

    try:
        verify_baseline_signature(baseline_path)
    except ValueError as error:
        if logger is not None:
            logger.critical(str(error))
        raise

    with open(baseline_path, "r", encoding="utf-8") as file:
        old_files = json.load(file)

    if not isinstance(old_files, dict):
        raise ValueError("Invalid baseline format. Expected a JSON object.")

    return old_files


def create_baseline(folder_path=DEFAULT_FOLDER,
                    baseline_path=DEFAULT_BASELINE,
                    config_path=DEFAULT_CONFIG,
                    logger=None):
    """Scan files, save baseline.json, and write its companion HMAC signature."""
    config = load_config(config_path)
    hashes = scan_folder(
        folder_path,
        ignore_patterns=config["ignore_patterns"],
        logger=logger,
    )

    serialized = json.dumps(hashes, indent=4).encode("utf-8")
    Path(baseline_path).write_bytes(serialized)
    _signature_path(baseline_path).write_text(_compute_hmac(serialized), encoding="utf-8")

    print(_color(f"[SUCCESS] Baseline saved: {baseline_path}", ANSI_GREEN))
    print(f"Total files recorded: {len(hashes)}")
    if logger is not None:
        logger.info("Baseline saved to %s (%d files)", baseline_path, len(hashes))

    return hashes


def compare_snapshots(old_files, new_files):
    """Compare two file-detail dictionaries and return added, modified, and deleted lists."""
    old_names = set(old_files)
    new_names = set(new_files)

    added = sorted(new_names - old_names)
    deleted = sorted(old_names - new_names)
    modified = sorted(
        name for name in old_names & new_names
        if old_files[name].get("sha256") != new_files[name].get("sha256")
    )

    return {
        "added": added,
        "modified": modified,
        "deleted": deleted,
    }


def _report_changes(changes, old_files, new_files, logger=None, alert=False):
    """Print coloured change report to terminal and write entries to the log."""
    added = changes["added"]
    modified = changes["modified"]
    deleted = changes["deleted"]
    has_changes = bool(added or modified or deleted)

    if alert and has_changes:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(_color(f"\n[ALERT] File integrity change detected at {timestamp}!", ANSI_BOLD_RED))

    print("\n========== FILE CHANGE REPORT ==========")

    print(_color("\nADDED:", ANSI_GREEN))
    if added:
        for name in added:
            entry = _format_entry(name, new_files[name])
            print(_color(f"  + {entry}", ANSI_GREEN))
            if logger is not None:
                logger.warning("ADDED: %s", entry)
    else:
        print("  None")

    print(_color("\nMODIFIED:", ANSI_YELLOW))
    if modified:
        for name in modified:
            entry = _format_entry(name, new_files[name])
            print(_color(f"  * {entry}", ANSI_YELLOW))
            if logger is not None:
                logger.warning("MODIFIED: %s", entry)
    else:
        print("  None")

    print(_color("\nDELETED:", ANSI_RED))
    if deleted:
        for name in deleted:
            entry = _format_entry(name, old_files[name])
            print(_color(f"  - {entry}", ANSI_RED))
            if logger is not None:
                logger.warning("DELETED: %s", entry)
    else:
        print("  None")

    if not has_changes:
        print("\nNo changes detected.")

    print("========================================")


def check_changes(folder_path=DEFAULT_FOLDER,
                  baseline_path=DEFAULT_BASELINE,
                  config_path=DEFAULT_CONFIG,
                  logger=None):
    """Compare current file hashes with the saved baseline."""
    old_files = _load_baseline(baseline_path, logger=logger)
    config = load_config(config_path)
    new_files = scan_folder(
        folder_path,
        ignore_patterns=config["ignore_patterns"],
        logger=logger,
    )

    changes = compare_snapshots(old_files, new_files)
    _report_changes(changes, old_files, new_files, logger=logger, alert=False)
    return changes


def watch_folder(folder_path=DEFAULT_FOLDER,
                 baseline_path=DEFAULT_BASELINE,
                 config_path=DEFAULT_CONFIG,
                 log_path=DEFAULT_LOG,
                 interval=None,
                 max_cycles=None):
    """Continuously monitor folder_path at fixed intervals, logging and alerting on changes."""
    folder = Path(folder_path)
    if not folder.is_dir():
        raise NotADirectoryError(f"Folder not found: {folder}")

    logger = setup_logger(log_path)
    try:
        config = load_config(config_path)
        interval_seconds = interval if interval is not None else config["interval_seconds"]
        if interval_seconds <= 0:
            raise ValueError("Watch interval must be a positive number.")
        ignore_patterns = config["ignore_patterns"]

        if Path(baseline_path).is_file():
            previous_snapshot = _load_baseline(baseline_path, logger=logger)
        else:
            previous_snapshot = scan_folder(
                folder,
                ignore_patterns=ignore_patterns,
                logger=logger,
            )

        print(_color(f"[INFO] Watching '{folder}' every {interval_seconds}s...", ANSI_CYAN), flush=True)
        print(f"[INFO] Logging events to: {log_path}", flush=True)
        print("[INFO] Press Ctrl+C to stop monitoring.\n", flush=True)
        logger.info(
            "Watch started on %s (interval=%ss, ignore_patterns=%s)",
            folder,
            interval_seconds,
            ignore_patterns,
        )

        cycles = 0
        try:
            while max_cycles is None or cycles < max_cycles:
                time.sleep(interval_seconds)
                cycles += 1
                try:
                    current_snapshot = scan_folder(
                        folder,
                        ignore_patterns=ignore_patterns,
                        logger=logger,
                    )
                except OSError as error:
                    message = f"Scan error during watch cycle: {error}"
                    print(_color(f"[ERROR] {message}", ANSI_RED))
                    logger.error(message)
                    continue

                changes = compare_snapshots(previous_snapshot, current_snapshot)
                if changes["added"] or changes["modified"] or changes["deleted"]:
                    _report_changes(
                        changes,
                        previous_snapshot,
                        current_snapshot,
                        logger=logger,
                        alert=True,
                    )
                    previous_snapshot = current_snapshot
        except KeyboardInterrupt:
            logger.info("Watch stopped by user (Ctrl+C).")
            print(_color("\n[INFO] Monitoring stopped cleanly by user.", ANSI_CYAN))
    finally:
        close_logger(logger)


def main():
    _enable_windows_ansi()

    parser = argparse.ArgumentParser(
        description="FileWatch - File Integrity Monitoring"
    )

    parser.add_argument(
        "command",
        choices=["baseline", "check", "watch"],
        help="Create a baseline, check once, or watch continuously",
    )

    parser.add_argument(
        "--folder",
        default=str(DEFAULT_FOLDER),
        help="Folder to monitor",
    )

    parser.add_argument(
        "--baseline",
        default=str(DEFAULT_BASELINE),
        help="Path to the baseline JSON file",
    )

    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG),
        help="Path to the configuration JSON file",
    )

    parser.add_argument(
        "--log",
        default=str(DEFAULT_LOG),
        help="Path to the log file",
    )

    parser.add_argument(
        "--interval",
        type=float,
        default=None,
        help="Polling interval in seconds for watch mode",
    )

    args = parser.parse_args()

    logger = None
    try:
        if args.command == "watch":
            watch_folder(
                folder_path=args.folder,
                baseline_path=args.baseline,
                config_path=args.config,
                log_path=args.log,
                interval=args.interval,
            )
        else:
            logger = setup_logger(args.log)
            if args.command == "baseline":
                create_baseline(
                    args.folder,
                    args.baseline,
                    config_path=args.config,
                    logger=logger,
                )
            else:
                check_changes(
                    args.folder,
                    args.baseline,
                    config_path=args.config,
                    logger=logger,
                )
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(_color(f"[ERROR] {error}", ANSI_RED))
        if logger is not None:
            logger.error("%s", error)
        sys.exit(1)
    finally:
        close_logger(logger)


if __name__ == "__main__":
    main()
