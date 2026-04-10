# Repsy Maven Repository Downloader

Python script to download a complete Maven repository from [Repsy](https://repsy.io), maintaining the standard Maven directory structure.

## Features

- ✅ Downloads all artifacts and metadata from the repository
- ✅ Maintains the standard Maven structure (`groupId/artifactId/version`)
- ✅ Smart skip — only downloads new or changed files (size-based diff)
- ✅ Detailed logs with timestamps for every execution
- ✅ Real-time progress bar (per-file and overall)
- ✅ Error handling with automatic continuation
- ✅ Download summary with total time and average speed

## Prerequisites

- **Python 3.9+**
- **[uv](https://astral.sh/uv/)** — modern Python package manager

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/andre-carbajal/Repsy-Maven-Repository-Downloader.git
cd Repsy-Maven-Repository-Downloader
```

### 2. Install dependencies

```bash
uv sync
```

This command creates a virtual environment and installs all dependencies defined in `pyproject.toml`:

| Dependency | Purpose |
|---|---|
| `requests` | HTTP requests to the Repsy repository |
| `python-dotenv` | Load configuration from `.env` file |
| `tqdm` | Progress bars during download |

## Configuration

### 1. Create the `.env` file

Copy the example file:

```powershell
# Windows (PowerShell)
Copy-Item .env.example .env

# Linux / macOS
cp .env.example .env
```

### 2. Edit `.env`

The `.env` file contains a single variable that controls where downloads are stored:

```env
MAVEN_BACKUP_DIR=./backup
```

> You can point this to any directory, e.g. an external drive: `MAVEN_BACKUP_DIR=D:\Backups\maven`

## Usage

### Activate the virtual environment:

```powershell
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
python scripts/download_maven_repo.py
```

```bash
# Linux / macOS
source .venv/bin/activate
python scripts/download_maven_repo.py
```

### Run the download

```bash
# Sequential (default)
uv run scripts/download_maven_repo.py

# Parallel — 4 threads
uv run scripts/download_maven_repo.py --parallel 4

# Short form
uv run scripts/download_maven_repo.py -p 8
```

| Flag | Description |
|---|---|
| `-p N` / `--parallel N` | Number of download threads (default: `1` = sequential) |

> **Tip:** A value of `4`–`8` is usually a good balance. Too many threads may cause rate-limiting or connection errors from the server.

## Logs

Each execution generates a timestamped log file in `backup/logs/`:

```powershell
# Windows (PowerShell) — View the most recent log
Get-Content backup\logs\download_*.log -Tail 50

# Count successfully downloaded files
(Select-String -Path backup\logs\download_*.log -Pattern "Downloaded").Count

# View errors
Select-String -Path backup\logs\download_*.log -Pattern "Error"
```

```bash
# Linux / macOS
tail -50 backup/logs/download_*.log
grep "✓ Downloaded" backup/logs/download_*.log | wc -l
grep "✗ Error" backup/logs/download_*.log
```

Logs include:

- ✓ Successfully downloaded files with size
- ⊘ Skipped files (already up-to-date)
- ✗ Errors and exceptions
- 📊 Final summary with stats (files, size, time, speed)

## Download Behavior

| Scenario | Action |
|---|---|
| File does not exist | Download |
| File exists, same size | Skip (already up-to-date) |
| File exists, different size | Re-download (update) |
| Connection error / timeout | Log error and continue with next file |
| User presses `Ctrl+C` | Graceful stop; re-run to resume |

> **Note:** The repository crawler has a safety limit of **2000 directory iterations** to prevent infinite loops. For very large repositories this may need to be increased in `download_maven_repo.py`.

### Script is slow or seems stuck

- This is expected for large repositories (~2500 artifacts ≈ 30–90 min depending on connection speed)
- Check the log file for progress: the script writes each download as it happens
- You can cancel with `Ctrl+C` and **re-run safely** — already downloaded files are automatically skipped

### Incomplete downloads

The script detects files that differ in size from the remote and re-downloads them:

```bash
uv run scripts/download_maven_repo.py
```

Simply re-running the script will pick up where it left off.
