# Reposilite Maven Uploader

**Additional Script for RepsyScraper** — Automates uploading Maven artifacts (downloaded by RepsyScraper) to a Reposilite repository.

## 📌 What Does It Do?

1. **Take downloaded artifacts** from RepsyScraper (located in `backup/net/anvian/anvianslib/...`)
2. **Validate their integrity** (checksums: SHA1, SHA256, MD5)
3. **Automatically upload them** to a Reposilite repository
4. **Verify successful uploads** by confirming files exist in Reposilite

### Project Workflow

```
RepsyScraper (downloads artifacts)
           ↓
        backup/
           ↓
  Reposilite Uploader (this script)
           ↓
   Reposilite Repository (maven.anvian.net)
```

## 📋 Requirements

- Python 3.9+
- Access to Reposilite (username + token)
- Maven artifacts in standard structure (`backup/net/anvian/anvianslib/...`)

## 🚀 Quick Setup

```bash
cd reposilite-uploader

# Install dependencies (using uv)
uv sync

# Configure credentials
cp .env.example .env
# Edit .env with your credentials
```

## ⚙️ Configuration

Edit `config.yaml` to match your Reposilite instance:

```yaml
reposilite:
  url: "https://maven.anvian.net"    # Reposilite base URL
  repository: "releases"              # releases or snapshots
```

Set credentials in `.env` or as environment variables:

```env
REPOSILITE_USER=your-username
REPOSILITE_TOKEN=your-access-token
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
4. Connect to Reposilite
5. Parallel upload (5 workers)
   ├── .pom first
   ├── .jar
   ├── -sources.jar
   └── -javadoc.jar
6. Generate report
```

## 📊 Expected Output

```
================================================================================
  Reposilite Maven Uploader
================================================================================

✓ 32 artefactos descubiertos

✅ Validación de checksums: PASSOU

✓ Conectado a https://maven.anvian.net/api/status (usuario: your-user)

Subiendo artefactos: 100%|████████████| 32/32 [03:45<00:00,  0.14 artifact/s]

================================================================================
  Reporte de Upload - Reposilite
================================================================================

📦 Artefactos totales: 32
   ✓ Exitosos: 32
   ✗ Fallidos: 0

📄 Archivos totales: 128
   ✓ Subidos: 128
   ✗ Fallidos: 0

📋 Log completo: /path/to/logs/reposilite-upload.log
================================================================================
```

## 📋 Logs

Logs are saved to `logs/reposilite-upload.log` with:
- Timestamps for each operation
- Checksum validation details
- Errors and retries
- Final summary

## 📝 Expected File Structure

```
backup/
└── net/
    └── anvian/
        └── anvianslib/
            ├── anvianslib-common/
            │   ├── 1.0/
            │   │   ├── anvianslib-common-1.0.pom
            │   │   ├── anvianslib-common-1.0.pom.sha1
            │   │   ├── anvianslib-common-1.0.pom.sha256
            │   │   ├── anvianslib-common-1.0.jar
            │   │   ├── anvianslib-common-1.0.jar.sha1
            │   │   ├── anvianslib-common-1.0-sources.jar
            │   │   ├── anvianslib-common-1.0-javadoc.jar
            │   │   └── ...
            │   └── 1.1/
            ├── anvianslib-common-1.20/
            │   └── ...
            ├── anvianslib-fabric-1.20.4/
            │   └── ...
            └── ... (36 artifact variants)
```

## 📞 Support

- Check logs in `logs/reposilite-upload.log`
- Use `--dry-run` to test without making changes
- Use `--verify-only` to validate checksums only
