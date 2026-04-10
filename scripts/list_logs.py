#!/usr/bin/env python3
"""
Auxiliary script to manage and view download logs.
"""

import os
import sys
from pathlib import Path
from datetime import datetime


def main():
    logs_dir = Path("./backup/logs")

    if not logs_dir.exists():
        print("❌ Logs directory not found: ./backup/logs/")
        return 1

    logs = sorted(logs_dir.glob("*.log"), key=lambda x: x.stat().st_mtime, reverse=True)

    if not logs:
        print("📝 No logs available")
        return 0

    print("\n" + "=" * 70)
    print("📋 AVAILABLE LOGS")
    print("=" * 70)

    for i, log_file in enumerate(logs[:10], 1):
        size = log_file.stat().st_size
        mtime = datetime.fromtimestamp(log_file.stat().st_mtime)
        print(f"{i}. {log_file.name}")
        print(f"   📅 {mtime.strftime('%Y-%m-%d %H:%M:%S')} | 📊 {size / 1024:.1f} KB")

    if len(logs) > 10:
        print(f"\n... and {len(logs) - 10} more logs")

    print("\n💡 View the most recent log with:")
    print(f"   tail -f {logs[0]}")
    print("\nOr search in the log:")
    print(f"   grep 'Downloaded' {logs[0]} | head -50")
    print("=" * 70 + "\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())
