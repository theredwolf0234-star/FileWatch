"""
FileWatch - Week 1: SHA-256 File Hashing
SkillMe Cybersecurity Internship Project

This script calculates SHA-256 cryptographic hashes for all files in
'test_folder' and demonstrates how changing even a single character in a
file produces a completely different SHA-256 hash.
"""

import hashlib
import os

CHUNK_SIZE = 4096  # Read files in 4096-byte (4 KB) chunks


def hash_file(path):
    """Calculate and return the SHA-256 hexadecimal digest of a file.

    Reads the file in binary mode in 4096-byte chunks so large files do not
    consume excessive memory. Returns None if the file cannot be read.
    """
    sha256_hash = hashlib.sha256()

    try:
        # Open in binary mode ('rb') so raw bytes are hashed without newline translation
        with open(path, "rb") as file:
            while True:
                chunk = file.read(CHUNK_SIZE)
                if not chunk:
                    break
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()
    except FileNotFoundError:
        print(f"[ERROR] File not found: {path}")
    except PermissionError:
        print(f"[ERROR] Permission denied while reading: {path}")
    except IsADirectoryError:
        print(f"[ERROR] Expected a file, but found a directory: {path}")
    except OSError as error:
        print(f"[ERROR] Could not read '{path}': {error}")

    return None


def scan_folder(folder_path):
    """Scan all files inside folder_path and return a dict of {filename: sha256}."""
    if not os.path.isdir(folder_path):
        print(f"[ERROR] Folder not found: {folder_path}")
        return {}

    file_hashes = {}
    entries = sorted(os.listdir(folder_path))

    for name in entries:
        full_path = os.path.join(folder_path, name)
        if os.path.isfile(full_path):
            digest = hash_file(full_path)
            if digest is not None:
                file_hashes[name] = digest

    return file_hashes


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    test_folder = os.path.join(base_dir, "test_folder")

    print("=" * 68)
    print("FileWatch - Week 1: SHA-256 File Integrity Demonstration")
    print("=" * 68)
    print(f"Scanning folder: {test_folder}\n")

    initial_hashes = scan_folder(test_folder)

    if not initial_hashes:
        print("No readable files found in 'test_folder'.")
        return

    print("Initial SHA-256 Hashes:")
    print("-" * 68)
    for filename, file_hash in initial_hashes.items():
        print(f"{filename:15} | {file_hash}")
    print("-" * 68)

    # Pick 'file1.txt' for the single-character modification demonstration
    target_filename = "file1.txt" if "file1.txt" in initial_hashes else next(iter(initial_hashes))
    target_path = os.path.join(test_folder, target_filename)
    original_hash = initial_hashes[target_filename]

    print(f"\nDemonstration Target: {target_filename}")
    print(f"Original SHA-256:\n{original_hash}")

    input(
        f"\nNow modify one character in 'test_folder/{target_filename}' "
        "(e.g., change 'Hello World' to 'Hello World!'),\n"
        "save the file, and press Enter to recalculate its hash..."
    )

    updated_hash = hash_file(target_path)
    if updated_hash is None:
        print("\nResult:\nCould not recalculate hash because the file is missing or unreadable.")
        return

    print(f"\nModified SHA-256:\n{updated_hash}")
    print("\nResult:")
    if updated_hash != original_hash:
        print("File content changed - SHA-256 hashes do not match.")
    else:
        print("File content unchanged - SHA-256 hashes match.")


if __name__ == "__main__":
    main()

