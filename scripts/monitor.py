#!/usr/bin/env python3
"""
Auxiliary script to monitor the download progress.
Shows real-time statistics from the backup directory.
"""

import os
import sys
from pathlib import Path
from datetime import datetime


def get_statistics(directory):
    """Gets directory statistics."""
    total_files = 0
    total_size = 0

    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith(".log"):
                continue
            total_files += 1
            file_path = os.path.join(root, file)
            try:
                total_size += os.path.getsize(file_path)
            except OSError:
                pass

    return total_files, total_size


def format_size(size_bytes):
    """Formats bytes to readable unit."""
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.2f} TB"


def main():
    backup_dir = Path("./backup")

    if not backup_dir.exists():
        print("❌ backup/ directory not found")
        return 1

    print("\n" + "=" * 60)
    print("📊 DOWNLOAD MONITOR")
    print("=" * 60)

    while True:
        try:
            files, size = get_statistics(backup_dir)

            # Clear screen (approximate)
            print(
                f"\r⏰ {datetime.now().strftime('%H:%M:%S')} | 📁 Files: {files:>5} | 💾 Size: {format_size(size):>10}      ",
                end="",
                flush=True,
            )

            import time

            time.sleep(1)
        except KeyboardInterrupt:
            print("\n\n✅ Monitor stopped")
            print("=" * 60 + "\n")
            return 0
        except Exception as e:
            print(f"\n❌ Error: {e}")
            return 1


if __name__ == "__main__":
    sys.exit(main())
