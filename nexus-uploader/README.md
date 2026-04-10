# Nexus 3 Maven Uploader

**Additional Script for RepsyScraper** — A complementary tool that automates uploading Maven artifacts (downloaded by RepsyScraper) to a local Nexus 3 repository.

## 📌 What Does It Do?

This script is a **complement to the main RepsyScraper workflow**. Its purpose is:

1. **Take downloaded artifacts** from RepsyScraper (located in `backup/net/anvian/...`)
2. **Validate their integrity** (checksums: SHA1, SHA256, MD5)
3. **Automatically upload them** to a local Nexus 3 repository
4. **Verify successful uploads** by confirming files exist in Nexus

### Project Workflow

```
RepsyScraper (downloads artifacts)
           ↓
        backup/
           ↓
   Nexus Uploader (this script)
           ↓
    Local Nexus 3 Repository
```

This script **only runs after** RepsyScraper downloads the artifacts. It is **not part of the download process**, but rather a complementary step to persist artifacts in a controlled repository.

---

Automatic uploading of Maven artifacts to Nexus 3 with checksum validation and parallel uploads.

## 📋 Requirements

- Python 3.7+
- Access to Nexus 3 (username + password)
- Maven artifacts in standard structure (`backup/net/anvian/...`)

## 🚀 Quick Setup

```bash
cd nexus-uploader

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
uv sync

# Configure credentials
cp .env.example .env
# Edit .env with your credentials
```

## 📖 Usage

### Normal upload (validate + upload)

```bash
uv run upload.py
```

### Dry-run mode (simulate without uploading)

```bash
uv run upload.py --dry-run
```

### Verify checksums only

```bash
uv run upload.py --verify-only
```

### Upload a specific artifact

```bash
uv run upload.py --artifact anvianslib-fabric-1.20
```

### Use alternative config file

```bash
uv run upload.py --config my-config.yaml
```

## 🔍 Execution Flow

```
1. Load config.yaml + .env (credentials)
2. Discover artifacts in backup/
3. Validate checksums (SHA1, SHA256, MD5)
4. Connect to Nexus
5. Parallel upload (5 workers)
   ├── .pom first
   ├── .jar
   ├── -sources.jar
   └── -javadoc.jar
6. Verify in Nexus
7. Generate report
```

## 📊 Expected Output

```
================================================================================
  Nexus 3 Maven Uploader
================================================================================

✓ 32 artifacts discovered

✅ Checksum validation: PASSED

✓ Connected to http://nexus.home/repository/maven-releases/ (user: your-user)

Uploading artifacts: 100%|████████████| 32/32 [03:45<00:00,  0.14 artifact/s]

================================================================================
  Upload Report - Nexus 3
================================================================================

📦 Total artifacts: 32
   ✓ Successful: 32
   ✗ Failed: 0

📄 Total files: 128
   ✓ Uploaded: 128
   ✗ Failed: 0

📋 Full log: /path/to/logs/upload.log
================================================================================
```

## 📋 Logs

Logs are saved to `logs/upload.log` with:
- Timestamps for each operation
- Checksum validation details
- Errors and retries
- Final summary


## 📝 Expected File Structure

```
backup/
└── net/
    └── anvian/
        ├── anvianslib-fabric-1.20/
        │   └── 1.4.1/
        │       ├── anvianslib-fabric-1.20-1.4.1.pom
        │       ├── anvianslib-fabric-1.20-1.4.1.pom.sha1
        │       ├── anvianslib-fabric-1.20-1.4.1.pom.sha256
        │       ├── anvianslib-fabric-1.20-1.4.1.jar
        │       ├── anvianslib-fabric-1.20-1.4.1.jar.sha1
        │       ├── anvianslib-fabric-1.20-1.4.1-sources.jar
        │       ├── anvianslib-fabric-1.20-1.4.1-javadoc.jar
        │       └── ... more files and checksums
        ├── another-library/
        │   └── 1.0.0/
        │       └── ...
        └── ... (32 artifacts total)
```

## 📞 Support

- Check logs in `logs/upload.log`
- Use `--dry-run` to test without making changes
- Use `--verify-only` to validate checksums only

