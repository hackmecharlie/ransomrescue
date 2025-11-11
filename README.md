# RansomRescue

A lightweight Python utility to detect ransomware-encrypted files in a monitored directory, quarantine them, and recover original copies from a backup directory when available.

This repository contains a small recovery/monitoring utility (`monitor_recover.py`) and supporting configuration and sample directories. It is intended as a recovery aid and educational tool — not a substitute for complete backup, offline storage, or professional incident response.

## Project structure

- `original/` — Example directory containing files that would be monitored (sample files included).
- `ransomeware_recovery/`
  - `config.py` — Configuration for monitored and backup directories and ransomware file extensions.
  - `monitor_recover.py` — Main monitor and recovery script.
  - `backups/` — Place clean backups here (sample provided).
  - `logs/` — CSV logs are written here at runtime.
  - `quarantine/` — Suspicious/encrypted files are moved here when found.
- `README.md` — This file.

## Quick overview

- Monitors a configured directory for file changes and new files.
- When a file matching a configured ransomware extension is found, it:
  - Moves the encrypted file into `quarantine/`.
  - Attempts to find a matching original in the `backups/` directory (by removing the ransomware extension) and copies it back into place.
  - Logs events to CSV logs in `logs/`.

## Requirements

- Python 3.7+ (this project uses only stdlib modules).
- On POSIX systems, the `pwd` module is used to resolve file owner names. On Windows, see "Windows compatibility" below.

No external packages are required.

## Configuration

Open `ransomeware_recovery/config.py` and set the following constants to match your environment:

- `MONITOR_DIR` — The directory to monitor (absolute path).
- `BACKUP_DIR` — Directory containing clean backups of files (absolute path).
- `RANSOMWARE_EXTENSIONS` — List of file extensions used by ransomware (e.g., `[".encrypted", ".locky", ".ransom"]`).

Example (modify to your environment):

```python
MONITOR_DIR = r"C:\path\to\original"  # Windows example
BACKUP_DIR = r"C:\path\to\ransomeware_recovery\backups"
RANSOMWARE_EXTENSIONS = [".encrypted", ".locky", ".ransom"]
```

Important: The example `config.py` in the repository uses POSIX-style paths (`/home/...`). Update these to appropriate absolute paths for your OS.

## How to run

1. Ensure `config.py` points to the correct `MONITOR_DIR` and `BACKUP_DIR`.
2. Ensure there are valid original files inside `backups/` matching the names of the un-encrypted files (the recovery logic removes the ransomware extension before matching).
3. From the project root, run:

```powershell
# Activate your virtual environment if you use one (optional)
python -m venv .venv; ; .\.venv\Scripts\Activate.ps1
python ransomeware_recovery/monitor_recover.py
```

The script runs continuously (sleeping 5 seconds between scans). To stop it, press Ctrl+C.

## Logs

- `logs/file_events_log.csv` — General file events (Created, Modified, Deleted, Quarantined) with timestamps and usernames.
- `logs/recovery_log.csv` — Recovery attempts (Success/Failure) and details with timestamps.

If the `logs/` directory does not exist, the script will create it automatically.

## Quarantine behavior

When an encrypted file is found (matching an entry in `RANSOMWARE_EXTENSIONS`):

1. It is moved to the `quarantine/` directory using its basename.
2. The script attempts to locate the backup with the original filename (without the ransomware extension) in `BACKUP_DIR` and copies it to the original location.
3. The original encrypted file remains in `quarantine/` for forensic inspection or manual recovery.

## Example (using included samples)

The repository includes sample files under `original/`, `backups/`, and `quarantine/`.

- `original/sample.txt` — example file to monitor.
- `backups/sample.txt` — backup copy used for recovery.
- `quarantine/sample.txt.ransom` — example encrypted/quarantined file.

Quick test:

1. Configure `MONITOR_DIR` to point to the `original/` folder in this repository.
2. Put `sample.txt.ransom` (or create a new file with a ransomware extension) inside `original/`.
3. Run `monitor_recover.py`. The script should detect, quarantine, and attempt recovery from `backups/sample.txt`.

## Windows compatibility notes

- The `monitor_recover.py` script uses the `pwd` module to fetch file owner usernames. `pwd` is POSIX-only and will fail on Windows.
- To make it Windows-compatible, replace the `get_username` function in `monitor_recover.py` with a safe alternative such as `os.getlogin()` or use `pathlib.Path(file_path).owner()` (requires `pywin32` or elevated privileges on Windows) or simply return a placeholder when owner resolution fails.

Suggested replacement for `get_username` that is cross-platform and safe:

```python
import os

def get_username(file_path):
    try:
        # Preferred: os.getlogin(); fallback to environment variables
        return os.getlogin()
    except Exception:
        return os.environ.get('USERNAME') or os.environ.get('USER') or 'Unknown'
```

Also make sure to change `MONITOR_DIR` and `BACKUP_DIR` in `config.py` from POSIX paths to Windows-style paths if running on Windows.

## Recovery logic / contract

- Inputs: a monitored directory (`MONITOR_DIR`), a backup directory (`BACKUP_DIR`), list of ransomware extensions.
- Output: recovered files copied to their original location, quarantined encrypted files moved into `quarantine/`, and CSV logs describing events and recoveries.
- Error modes handled: missing backup (logged as failure), file copy exceptions (logged), quarantine failures (printed). The script does not attempt to delete or modify quarantined encrypted files.

Edge cases to consider:
- Filename collisions in `quarantine/` (the current script moves by basename and will overwrite if names collide).
- Backup files that don't exactly match (e.g., path structure differences) — currently the script looks for a backup with the same basename in `BACKUP_DIR`.
- Multi-user or permission-restricted environments — ensure appropriate file permissions.

## Troubleshooting

- If the script does not detect files: ensure `MONITOR_DIR` is correct and accessible, and your Python process has read permissions.
- If recoveries fail with "Backup not found": confirm the backup files are named exactly as the original files (without the ransomware extension) inside `BACKUP_DIR`.
- If you hit errors resolving usernames on Windows: see "Windows compatibility notes" above.

## Tests

This repository includes only simple sample files. Recommended quick tests:

- Happy path: place `sample.txt.ransom` in `original/` and confirm `backups/sample.txt` is copied to `original/sample.txt` and that `sample.txt.ransom` ends up in `quarantine/`.
- Missing backup: place a file with a ransomware extension in `original/` without a corresponding backup and confirm a recovery failure is logged to `logs/recovery_log.csv`.

Automation suggestions: add unit tests for `find_backup_file()` and `recover_file()` using `pytest` and temporary directories (tmp_path fixture).

## Security and limitations

- This tool assumes offline or pre-existing backups are available in `BACKUP_DIR`. It does not contact any external service or decrypt files.
- Do not assume all encryption patterns are detectable by extension — some ransomware modifies filenames or directory structure.
- Keep backups offline (not directly writable by the monitored system) to prevent the backups from being encrypted as well.

## Sensitive data, .gitignore and recommended exclusions

This repository includes directories that are likely to contain sensitive or private data (backups, logs, quarantined files). Before pushing to a public GitHub repository, make sure you do not commit real backups, logs, or other files that contain personal, proprietary, or confidential information.

What to exclude from source control:

- `ransomeware_recovery/backups/` — may contain copies of user files and should be kept out of the repo.
- `ransomeware_recovery/logs/` — CSV logs can contain filenames, user names, and timestamps and should not be public.
- `ransomeware_recovery/quarantine/` — quarantined files may be encrypted or contain sensitive content.
- Virtual environment folders (e.g. `.venv/`) and OS artifacts (`Thumbs.db`, `.DS_Store`).

Suggested `.gitignore` is provided in the repository root to make it easy to avoid accidental commits of these files. If you have real backups you must preserve, keep them in an offline location or a private storage service outside the repository.

If you accidentally committed sensitive files, remove them from the Git history (for example using `git rm --cached <file>` and rewriting history with tools like `git filter-repo` or the BFG Repo-Cleaner) and rotate any exposed secrets.

## Contributing

Small, focused PRs are welcome. Suggested improvements:

- Make path matching more robust (support nested backup structures and heuristics).
- Add unit tests and CI (GitHub Actions).
- Improve quarantine naming to avoid collisions and add metadata (timestamp, original path).
- Add configuration via environment variables or CLI arguments.

Please open an issue with any questions or security concerns before submitting significant changes.

## License

This project is provided under the MIT License. See `LICENSE` (create if needed) — or add your own license when publishing.

## Contact

If you need help using this project or want to collaborate, open an issue or contact the repository owner.

---

Completion notes:
- I updated the README to explain how the included `monitor_recover.py` works, how to configure `config.py`, and specific platform notes for Windows.
- Next recommended steps: add a cross-platform `get_username` fix, add unit tests and CI, and consider making configuration file paths environment-driven or CLI-driven for easier deployment.
