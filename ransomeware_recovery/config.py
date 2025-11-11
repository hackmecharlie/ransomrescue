# config.py
"""
Repository-relative configuration. Defaults are cross-platform and point to
the example `original/` and `backsups/` directories inside this repository.

Edit these values or override them with your own absolute paths if needed.
"""
import os

# Base directory of the repository (one level up from this config module)
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# Directory to monitor for encrypted files (default: <repo>/original)
MONITOR_DIR = os.path.join(BASE_DIR, "original")

# Backup directory containing clean versions of files (default: <repo>/ransomeware_recovery/backups)
BACKUP_DIR = os.path.join(os.path.dirname(__file__), "backups")

# File extensions associated with ransomware
RANSOMWARE_EXTENSIONS = [".encrypted", ".locky", ".ransom", ".ransomware"]

# Normalize paths for the current OS
MONITOR_DIR = os.path.normpath(MONITOR_DIR)
BACKUP_DIR = os.path.normpath(BACKUP_DIR)
