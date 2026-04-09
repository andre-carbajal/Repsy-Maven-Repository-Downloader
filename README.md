# Repsy Maven Repository Downloader

Python script to download a complete Maven repository from Repsy, maintaining the standard Maven structure.

## Features

- ✅ Downloads all artifacts and metadata from the repository
- ✅ Maintains the standard Maven structure (groupId/artifactId/version)
- ✅ Automatically updates existing files
- ✅ Detailed logs for each download
- ✅ Error handling and retries
- ✅ Real-time progress bar

## Prerequisites

- Python 3.9+
- `uv` (modern Python package manager)

Install `uv` from: https://astral.sh/uv/

## Installation

### 1. Clone or download the project

```bash
cd RepsyScraper
```

### 2. Initialize the environment with `uv`

```bash
uv sync
```

This command:
- Creates a virtual environment
- Installs dependencies specified in `pyproject.toml`

## Configuration

### 1. Create `.env` file

Copy the `.env.example` file and rename it to `.env`:

```bash
cp .env.example .env
```

### 2. Verify configuration

The `.env` file contains only one variable:

```env
MAVEN_BACKUP_DIR=./backup
```

## Usage

### Run the download

```bash
uv run scripts/download_maven_repo.py
```

Or if you prefer to activate the environment first:

```bash
source .venv/bin/activate  # On Linux/Mac
python scripts/download_maven_repo.py
```

### Expected output

```
======================================================================
🚀 STARTING MAVEN REPOSITORY DOWNLOAD
======================================================================
URL: https://repo.repsy.io/mvn/anvian/anvians-lib/
Destination: /Volumes/External/Personal/RepsyScraper/backup
======================================================================

Getting repository index...
Crawl completed: 2555 artifacts in 146 directories
📦 Downloading 2555 artifacts...

Overall progress: |████████████████████| 100%

✓ Downloaded: net/anvian/anvianslib/anvianslib-common-1.19/maven-metadata.xml (0.4 KB)
✓ Downloaded: net/anvian/anvianslib/anvianslib-common-1.19/maven-metadata.xml.md5 (0.0 KB)
...

======================================================================
📊 DOWNLOAD SUMMARY
======================================================================
✓ Downloaded:     2555 files
⊘ Skipped:           0 files (already exist)
✗ Failed:            0 files
📈 Total size:  542.30 MB

📝 Log saved in: ./backup/logs/download_20260408_225830.log
======================================================================
```

## File Structure

```
RepsyScraper/
├── .env                           # Configuration (git ignored)
├── .env.example                   # Configuration template
├── .gitignore                     # Git ignored files
├── .venv/                         # Virtual environment (created with uv sync)
├── pyproject.toml                 # Dependencies and configuration
├── scripts/
│   ├── download_maven_repo.py     # Main download script
│   ├── monitor.py                 # Real-time progress monitor
│   └── list_logs.py               # List and query logs
├── backup/                        # Destination folder
│   ├── logs/                      # Download logs (one per execution)
│   └── net/anvian/anvianslib/     # Maven structure
│       ├── anvianslib-common-1.19/
│       ├── anvianslib-common-1.20/
│       ├── anvianslib-fabric-1.19/
│       └── ...
└── README.md                      # This file
```

## Auxiliary Scripts

### Progress Monitor

To see the download progress in real-time:

```bash
uv run scripts/monitor.py
```

Displays:
- Number of files downloaded
- Total size in real-time
- Updates every second

### List Logs

To see all available logs:

```bash
uv run scripts/list_logs.py
```

## Logs

Each execution generates a log in `backup/logs/` with timestamp:

```bash
# View the most recent log
tail -f backup/logs/download_*.log

# Count successfully downloaded files
grep "✓ Downloaded" backup/logs/download_*.log | wc -l

# View errors
grep "✗ Error" backup/logs/download_*.log
```

Logs include:
- Successfully downloaded files with size
- Skipped files (already exist)
- Errors and exceptions
- Final summary with complete statistics

## Download Behavior

| Scenario | Action |
|----------|--------|
| File does not exist | Download |
| File exists, same size | Skip (already up-to-date) |
| File exists, different size | Update |
| Connection error | Log error and continue |

## Troubleshooting

### Error: `No artifacts found in repository`

Verify that you have internet connection and the URL is correct:
```bash
curl -I https://repo.repsy.io/mvn/anvian/anvians-lib/
```

Should return `200 OK`.

### Script is slow or hangs

- It's normal if there are ~2500 artifacts (full download takes ~1-2 hours)
- Check the logs: `tail -f backup/logs/download_*.log`
- You can cancel with `Ctrl+C` and restart (automatically resumes by detecting incomplete files)

### Incomplete downloads

The script detects incomplete files by size and retries them:
```bash
uv run scripts/download_maven_repo.py
```

## Security

- ✅ Public repository (no credentials required)
- ✅ `.env` file is in `.gitignore` (will not be versioned)
- ✅ HTTPS for all connections
- ✅ No sensitive data storage

## Development

### Add dependencies

```bash
uv add package_name
```

### Update dependencies

```bash
uv sync --upgrade
```

### View what's installed

```bash
uv pip list
```