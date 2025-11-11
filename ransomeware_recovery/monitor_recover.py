import os
import shutil
from config import MONITOR_DIR, BACKUP_DIR, RANSOMWARE_EXTENSIONS
import csv
import datetime
import time

# Dictionary to track the state of files in the monitored directory
file_state = {}

# Paths anchored to this module so behavior is consistent across OSes and cwd
MODULE_DIR = os.path.dirname(__file__)
REPO_ROOT = os.path.abspath(os.path.join(MODULE_DIR, ".."))

# Directory for quarantined files (inside the ransomeware_recovery folder)
QUARANTINE_DIR = os.path.join(MODULE_DIR, "quarantine")
os.makedirs(QUARANTINE_DIR, exist_ok=True)

# Logs directory (inside the ransomeware_recovery folder)
LOGS_DIR = os.path.join(MODULE_DIR, "logs")
os.makedirs(LOGS_DIR, exist_ok=True)

def find_backup_file(filepath):
    """Search for the original file in the backup directory."""
    filename = os.path.basename(filepath)
    for ext in RANSOMWARE_EXTENSIONS:
        if filename.endswith(ext):
            original_filename = filename[: -len(ext)]
            break
    else:
        original_filename = filename

    backup_path = os.path.join(BACKUP_DIR, original_filename)
    backup_path = os.path.normpath(backup_path)
    return backup_path if os.path.exists(backup_path) else None

def recover_file(encrypted_file):
    """Recover an encrypted file using its backup, without altering the encrypted file."""
    backup_file = find_backup_file(encrypted_file)
    if backup_file:
        try:
            recovery_path = encrypted_file.rsplit('.', 1)[0]
            print(f"Recovering: {recovery_path} from {backup_file}")
            shutil.copy2(backup_file, recovery_path)

            if os.path.exists(recovery_path):
                print(f"File successfully recovered to: {recovery_path}")
                return True, backup_file
            else:
                return False, "File recovery failed after copy"
        except Exception as e:
            return False, str(e)
    else:
        return False, "Backup not found"

def get_username(file_path):
    """Retrieve the username of the file owner.

    This function attempts to use POSIX `pwd` when available. On Windows it
    falls back to `os.getlogin()` or environment variables. It never imports
    `pwd` at module import time so Windows import errors are avoided.
    """
    try:
        # POSIX path: try to import pwd locally
        import pwd
        return pwd.getpwuid(os.stat(file_path).st_uid).pw_name
    except Exception:
        # Fallbacks for Windows or restricted environments
        try:
            return os.getlogin()
        except Exception:
            return os.environ.get("USERNAME") or os.environ.get("USER") or "Unknown"

def log_event(file_path, event_type, details=""):
    """Log general file events (creation, modification, deletion) to a CSV file."""
    username = get_username(file_path)
    log_file = os.path.join(LOGS_DIR, "file_events_log.csv")

    with open(log_file, "a", newline="") as csvfile:
        writer = csv.writer(csvfile)
        if csvfile.tell() == 0:
            writer.writerow(["File", "Event", "User", "Details", "Timestamp"])
        writer.writerow([file_path, event_type, username, details, datetime.datetime.now()])

def log_recovery(encrypted_file, status, details):
    """Log recovery attempts to a CSV file."""
    log_file = os.path.join(LOGS_DIR, "recovery_log.csv")

    with open(log_file, "a", newline="") as csvfile:
        writer = csv.writer(csvfile)
        if csvfile.tell() == 0:
            writer.writerow(["File", "Status", "Details", "Timestamp"])
        writer.writerow([encrypted_file, status, details, datetime.datetime.now()])

def quarantine_file(file_path):
    """Move suspicious or encrypted files to a quarantine directory."""
    try:
        quarantine_path = os.path.join(QUARANTINE_DIR, os.path.basename(file_path))
        shutil.move(file_path, quarantine_path)
        print(f"File quarantined: {file_path} -> {quarantine_path}")
        log_event(file_path, "Quarantined")
    except Exception as e:
        print(f"Failed to quarantine file {file_path}: {e}")

def scan_directory():
    """Scan the monitored directory and handle new, modified, or deleted files."""
    global file_state
    current_state = {}

    for root, _, files in os.walk(MONITOR_DIR):
        for file in files:
            file_path = os.path.join(root, file)
            # Normalize path for consistent comparisons on Windows
            file_path = os.path.normpath(file_path)
            try:
                current_state[file_path] = os.stat(file_path).st_mtime
            except FileNotFoundError:
                # File might have been removed between listing and stat
                continue

    # Detect new or modified files
    for file_path, mtime in current_state.items():
        if file_path not in file_state:
            print(f"New file detected: {file_path}")
            log_event(file_path, "Created")
            handle_new_file(file_path)
        elif file_state[file_path] != mtime:
            print(f"Modified file detected: {file_path}")
            log_event(file_path, "Modified")

    # Detect deleted files
    for file_path in list(file_state.keys()):
        if file_path not in current_state:
            print(f"File deleted: {file_path}")
            log_event(file_path, "Deleted")

    # Update the tracked state
    file_state = current_state

def handle_new_file(file_path):
    """Handle new files detected in the monitored directory."""
    for ext in RANSOMWARE_EXTENSIONS:
        if file_path.endswith(ext):
            print(f"Found encrypted file: {file_path}")
            quarantine_file(file_path)
            success, details = recover_file(file_path)
            status = "Success" if success else "Failure"
            log_recovery(file_path, status, details)

def main():
    """Main function to monitor the directory and recover files."""
    print("Starting directory monitoring and file recovery process...")
    try:
        while True:
            scan_directory()
            time.sleep(5)  # Adjust the interval as needed
    except KeyboardInterrupt:
        print("Monitoring stopped.")

if __name__ == "__main__":
    main()
