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

### Option 1: Automatic setup (recommended)

```bash
cd nexus-uploader
./setup.sh
```

This script:
- Creates a virtual environment
- Installs dependencies
- Creates `.env` (if not exists)
- Prompts you to enter credentials

### Option 2: Manual setup

```bash
cd nexus-uploader

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure credentials
cp .env.example .env
# Edit .env with your credentials
```

### 3. Verify Configuration

Open `config.yaml` and verify:
- `nexus.url`: Should be `http://nexus.home`
- `nexus.repository`: Should be `maven-releases`
- `upload.backup_path`: Path to artifacts (`../backup/net/anvian`)
- `upload.max_workers`: Parallel workers (recommended 5 for 32+ artifacts)

## 📖 Usage

### Normal upload (validate + upload)

```bash
python upload.py
```

### Dry-run mode (simulate without uploading)

```bash
python upload.py --dry-run
```

### Verify checksums only

```bash
python upload.py --verify-only
```

### Upload a specific artifact

```bash
python upload.py --artifact anvianslib-fabric-1.20
```

### Use alternative config file

```bash
python upload.py --config my-config.yaml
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

## 🛡️ Security

- ✅ **Don't commit credentials**: `.env` is in `.gitignore`
- ✅ **Use env vars**: Credentials are loaded from environment variables
- ✅ **API token recommended**: Use an API token instead of password in `NEXUS_PASSWORD`
- ✅ **Pre-upload validation**: Checksums verified before uploading
- ✅ **Post-upload verification**: Confirmation that files exist in Nexus

## ⚙️ Advanced Configuration

### Increase parallel workers

Edit `config.yaml`:
```yaml
upload:
  max_workers: 10  # More threads for faster uploads
```

### Change timeout

```yaml
upload:
  timeout_seconds: 120  # Increase if connection is slow
```

### Disable checksum validation

```yaml
validation:
  verify_checksums: false
```

## 🐛 Troubleshooting

### Error: "NEXUS_USERNAME and NEXUS_PASSWORD env vars required"
- Verify that `.env` exists and is complete
- Or set variables manually: `export NEXUS_USERNAME=...`

### Error: "No artifacts found"
- Verify that `backup_path` in `config.yaml` is correct
- Verify folder structure is: `backup/net/anvian/[artifact]/[version]/`

### Checksum validation fails
- Some files may be corrupted
- Verify integrity of `backup/` from original source

### Upload is very slow
- Increase `max_workers` in `config.yaml`
- Verify connection to Nexus
- Check latency: `ping nexus.home`

### Timeout on large files
- Increase `timeout_seconds` in `config.yaml`
- Reduce `max_workers` for less concurrency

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

## 🔗 Useful URLs

- Nexus: http://nexus.home
- Maven Release Repository: http://nexus.home/repository/maven-releases
- Nexus REST API: http://nexus.home/service/rest/v1

## 📞 Support

- Check logs in `logs/upload.log`
- Use `--dry-run` to test without making changes
- Use `--verify-only` to validate checksums only

## 📄 License

Internal use - RepsyScraper Project
