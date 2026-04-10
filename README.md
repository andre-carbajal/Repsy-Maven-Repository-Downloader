# Repsy Maven Repository Downloader & Nexus Uploader

Python tools to **download** a complete Maven repository from [Repsy](https://repsy.io) and **upload** it to a [Sonatype Nexus 3](https://www.sonatype.com/products/sonatype-nexus-repository) instance, maintaining the standard Maven directory structure.

## Features

### Download (`scripts/download_maven_repo.py`)

- ✅ Downloads all artifacts and metadata from the repository
- ✅ Maintains the standard Maven structure (`groupId/artifactId/version`)
- ✅ Smart skip — only downloads new or changed files (size-based diff)
- ✅ Detailed logs with timestamps for every execution
- ✅ Real-time progress bar (per-file and overall)
- ✅ Error handling with automatic continuation
- ✅ Download summary with total time and average speed

### Upload (`nexus-uploader/upload.py`)

- ✅ Uploads artifacts to Sonatype Nexus 3 via HTTP PUT
- ✅ Sequential (default) or parallel upload with `-p N` flag
- ✅ Checksum validation (SHA1, SHA256, MD5) before upload
- ✅ Automatic retry with exponential backoff (up to 3 attempts)
- ✅ Dry-run mode to simulate uploads without modifying the repository
- ✅ Upload report with success/failure summary
- ✅ Filter by specific artifact ID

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

> **Note:** The upload script also uses `pyyaml` for config parsing. Install it with `pip install pyyaml` inside the virtual environment if it is not already available.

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

```env
MAVEN_BACKUP_DIR=./backup

# Nexus 3 credentials (required for upload only)
NEXUS_USERNAME=your-username
NEXUS_PASSWORD=your-password-or-api-token
```

| Variable | Required by | Description |
|---|---|---|
| `MAVEN_BACKUP_DIR` | Download | Directory to store downloaded artifacts |
| `NEXUS_USERNAME` | Upload | Nexus 3 user with deploy permissions |
| `NEXUS_PASSWORD` | Upload | Nexus 3 password or API token |

### 3. Upload config — `nexus-uploader/config.yaml`

The upload script uses a YAML config file for Nexus connection and behavior settings:

```yaml
nexus:
  url: "http://nexus.home"
  repository: "maven-releases"

upload:
  backup_path: "../backup/net/anvian"
  dry_run: false
  timeout_seconds: 60

validation:
  verify_checksums: true
  algorithms:
    - sha1
    - sha256
    - md5

logging:
  level: "INFO"
  file: "logs/upload.log"
```

| Key | Description |
|---|---|
| `nexus.url` | Base URL of your Nexus 3 instance |
| `nexus.repository` | Target Maven repository name |
| `upload.backup_path` | Local path to the downloaded artifacts |
| `upload.dry_run` | `true` to simulate without uploading |
| `upload.timeout_seconds` | HTTP timeout per file |
| `validation.verify_checksums` | Validate checksums before upload |
| `logging.file` | Path where the log file is written |

---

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

### Download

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

### Upload

Run the upload script from the `nexus-uploader/` directory:

```powershell
# Windows (PowerShell)
cd nexus-uploader

# Sequential (default)
uv run upload.py

# Parallel — 4 threads
uv run upload.py --parallel 4

# Short form
uv run upload.py -p 4
```

```bash
# Linux / macOS
cd nexus-uploader

uv run upload.py            # Sequential (default)
uv run upload.py -p 4       # Parallel — 4 threads
```

| Flag | Description |
|---|---|
| `-p N` / `--parallel N` | Number of upload threads (default: `1` = sequential) |
| `--dry-run` | Simulate upload without sending files to Nexus |
| `--verify-only` | Only validate checksums; do not upload |
| `--artifact NAME` | Upload a specific artifact (e.g. `anvianslib-fabric-1.20`) |
| `--config FILE` | Custom config file (default: `config.yaml`) |

> **Tip:** Start with `--dry-run` to verify artifact discovery and checksum validation before uploading for real.

---

## Logs

### Download logs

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

### Upload logs

Upload logs are stored in `nexus-uploader/logs/upload.log` (configurable in `config.yaml`):

```powershell
# Windows (PowerShell)
Get-Content nexus-uploader\logs\upload.log -Tail 50
```

```bash
# Linux / macOS
tail -50 nexus-uploader/logs/upload.log
```

### Log symbols

| Symbol | Meaning |
|---|---|
| ✓ | Successfully downloaded / uploaded |
| ⊘ | Skipped (already up-to-date) |
| ✗ | Error or failure |
| 📊 | Summary statistics |

---

## Download Behavior

| Scenario | Action |
|---|---|
| File does not exist | Download |
| File exists, same size | Skip (already up-to-date) |
| File exists, different size | Re-download (update) |
| Connection error / timeout | Log error and continue with next file |
| User presses `Ctrl+C` | Graceful stop; re-run to resume |

> **Note:** The repository crawler has a safety limit of **2000 directory iterations** to prevent infinite loops. For very large repositories this may need to be increased in `download_maven_repo.py`.

## Upload Behavior

| Scenario | Action |
|---|---|
| Checksum mismatch | Abort upload (integrity error) |
| HTTP 200/201 | File uploaded successfully |
| HTTP 400 | Treated as possible duplicate — logged as success |
| HTTP error / timeout | Retry up to 3 times with exponential backoff |
| `--dry-run` mode | Simulate everything without sending data |
| User presses `Ctrl+C` | Graceful stop |

---

## Troubleshooting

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
