# FileWatch – Week 1: SHA-256 File Hashing

**FileWatch** is a beginner-friendly Python File Integrity Monitoring (FIM) learning project built for **Week 1** of the SkillMe Cybersecurity Internship. In Week 1, the tool focuses on calculating **SHA-256 cryptographic hashes** for files inside a test folder and proving the **avalanche effect**: changing even a single character in a file produces a completely different hash.

---

## Project Objective

- Calculate SHA-256 cryptographic hashes for all files inside a `test_folder` directory.
- Read files safely in **binary mode (`rb`)** and process them in **4096-byte chunks** to keep memory usage low.
- Handle missing or unreadable files gracefully without crashing.
- Demonstrate that modifying even one character (for example, changing `Hello World` to `Hello World!`) produces an entirely different SHA-256 digest.

---

## What Is SHA-256?

**SHA-256 (Secure Hash Algorithm 256-bit)** is a cryptographic hash function from the SHA-2 family. It takes input data of any size and converts it into a fixed **256-bit (32-byte)** fingerprint, commonly displayed as **64 hexadecimal characters**.

Key security properties of SHA-256:
- **Deterministic:** The exact same file bytes always produce the exact same hash.
- **One-Way (Pre-image Resistant):** You cannot reconstruct the original file from its hash.
- **Avalanche Effect:** A tiny 1-character change creates a completely unrecognizable new hash.
- **Collision Resistant:** It is computationally infeasible to find two different files that share the same SHA-256 hash.

---

## How File Hashing Works

1. The script opens each file in **binary mode (`rb`)** so raw bytes are read exactly as stored on disk (avoiding newline or encoding conversions).
2. Instead of loading the entire file into RAM at once, it reads **4096 bytes (4 KB)** at a time in a loop.
3. Each chunk updates the `hashlib.sha256()` object incrementally.
4. Once the end of the file is reached, `.hexdigest()` returns the final 64-character hexadecimal SHA-256 digest.
5. Comparing the original digest with a newly computed digest reveals whether the file's contents changed.

---

## Technologies Used

- **Python 3** (tested on Python 3.14.7)
- **Built-in Standard Libraries only:**
  - `hashlib` – provides the `sha256()` hashing algorithm
  - `os` – handles directory scanning and cross-platform file paths

No external packages or third-party dependencies are required.

---

## Project Structure

```text
FileWatch/
│
├── filewatch.py
├── README.md
│
└── test_folder/
    ├── file1.txt
    ├── file2.txt
    ├── file3.txt
    ├── file4.txt
    ├── file5.txt
    └── file6.txt
```

---

## Installation Instructions (Windows)

1. Verify Python 3 is installed:
   ```powershell
   python --version
   ```
   *(If Python is not installed, download Python 3 from https://www.python.org/downloads/ and check **"Add python.exe to PATH"** during setup.)*

2. Clone or download this repository and open the `FileWatch` folder:
   ```powershell
   cd FileWatch
   ```

No `pip install` commands are needed because `filewatch.py` uses only Python's built-in libraries.

---

## How to Execute the Script

Run the script from inside the `FileWatch` directory:

```powershell
python filewatch.py
```

When prompted:
1. Open `test_folder/file1.txt` in VS Code or Notepad.
2. Change `Hello World` to `Hello World!` (add a single `!` character) and save the file (`Ctrl + S`).
3. Return to the terminal and press **Enter** to recalculate the hash and compare results.

---

## Sample Output

```text
====================================================================
FileWatch - Week 1: SHA-256 File Integrity Demonstration
====================================================================
Scanning folder: C:\Users\satyam pathak\OneDrive\Documents\week 1\FileWatch\test_folder

Initial SHA-256 Hashes:
--------------------------------------------------------------------
file1.txt       | a591a6d40bf420404a011733cfb7b190d62c65bf0bcda32b57b277d9ad9f146e
file2.txt       | 9f6be8491d4b9e227088e31af6a4271e390eb313c1d57ac3526930afb953712a
file3.txt       | e74b8b072caffe07f02dfebff3f5220a33717a5fd7caf7ed2a705d2b54a75c9e
file4.txt       | 9d7f1dccb135d557bdd2d3ec4d30c9e51639c04ec97dc33a6232702fb7f3508b
file5.txt       | b4e560b427431d1e74eda35d5f755c28db21e387a7256933856ad283f75a93fe
file6.txt       | 547d43b177f14f08113b7147d7956577e9e9440e820eeca47b2c7bb643dbf042
--------------------------------------------------------------------

Demonstration Target: file1.txt
Original SHA-256:
a591a6d40bf420404a011733cfb7b190d62c65bf0bcda32b57b277d9ad9f146e

Now modify one character in 'test_folder/file1.txt' (e.g., change 'Hello World' to 'Hello World!'),
save the file, and press Enter to recalculate its hash...
Modified SHA-256:
7f83b1657ff1fc53b92dc18148a1d65dfc2d4b1fa3d677284addd200126d9069

Result:
File content changed - SHA-256 hashes do not match.
```

---

## Testing Procedure

1. **Initial Folder Scan:** Run `python filewatch.py` and confirm all 6 files (`file1.txt` to `file6.txt`) display valid 64-character SHA-256 hashes.
2. **Unchanged File Check:**
   - Run the program (`python filewatch.py`).
   - Do not modify `file1.txt`.
   - Press **Enter**.
   - Verify that both hashes match (`File content unchanged - SHA-256 hashes match.`).
3. **Single-Character Modification Check:** Run `python filewatch.py` again, edit `test_folder/file1.txt` from `Hello World` to `Hello World!`, save it, and press **Enter**. Verify that the original hash (`a591a6d4...`) and modified hash (`7f83b165...`) are completely different and the result states: `File content changed - SHA-256 hashes do not match.`
4. **Error Handling Check:** Run the following Python command from inside the `FileWatch` folder:
   ```powershell
   python -c "from filewatch import hash_file; print(hash_file('missing.txt'))"
   ```
   Expected result: `[ERROR] File not found: missing.txt` followed by `None`, without crashing.

*(Remember to restore `test_folder/file1.txt` back to `Hello World` after testing.)*

---

## Screenshots

### 1. Initial File Hashes
Shows SHA-256 hashes of all sample files.

### 2. Modified File Hash
Shows the updated hash after changing one character.

### 3. Hash Comparison
Demonstrates that the original and modified hashes do not match.

---

## Limitations

- **Week 1 Scope Only:** This version computes SHA-256 hashes on demand and compares a single file before and after modification in memory.
- **No Persistent Baseline:** Hashes are not saved to a file or database yet.
- **No Automated File Event Tracking:** Detecting newly added or deleted files across runs and continuous real-time directory monitoring are not implemented in Week 1.

---

## Legal and Ethical Usage Note

Scanning or attacking systems you do not own or have written permission to test is illegal, and this tool only monitors your own test folder.

This tool is intended only to monitor files and folders owned by you or for which you have explicit permission. Unauthorized monitoring or access may violate applicable laws.

