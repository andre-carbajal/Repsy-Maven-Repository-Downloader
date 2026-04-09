## 🚀 QUICK START

### 1. First time: Initialize environment
```bash
cd /Volumes/External/Personal/RepsyScraper
uv sync
```

### 2. Run the download
```bash
uv run scripts/download_maven_repo.py
```

### 3. Monitor progress (another terminal)
```bash
uv run scripts/monitor.py
```

## 📝 USEFUL COMMANDS

### View latest logs
```bash
tail -f backup/logs/download_*.log
```

### Count downloaded files
```bash
find backup -type f | grep -v logs | wc -l
```

### View total download size
```bash
du -sh backup/
```

### Search for a specific artifact
```bash
find backup -name "*anvianslib-common*"
```

### Compress for transfer
```bash
tar -czf anvians-lib-backup.tar.gz backup/
ls -lh anvians-lib-backup.tar.gz
```

## 🔍 TROUBLESHOOTING

### Script stops
- Check the log: `tail -f backup/logs/download_*.log`
- Restart: `uv run scripts/download_maven_repo.py` (automatically resumes)

### Connection error
- Verify internet: `curl -I https://repo.repsy.io/mvn/anvian/anvians-lib/`
- Wait a moment and restart

### I want to know how many files are missing
- In the log: search for "✗ Failed"
- Or: `grep "✗ Error" backup/logs/download_*.log | wc -l`

## 📊 WHAT TO EXPECT

- **Duration**: 1-2 hours (2555 files)
- **Size**: ~550 MB
- **Speed**: Depends on your connection and Repsy server
- **Resumable**: If interrupted, run the script again - it picks up where it left off

## 💾 AFTER DOWNLOADING

The repository will be in `./backup/` with Maven structure:

```
backup/net/anvian/anvianslib/
├── anvianslib-common-1.19/
│   ├── anvianslib-common-1.19.jar
│   ├── anvianslib-common-1.19.pom
│   ├── maven-metadata.xml
│   └── [checksums: .md5, .sha1, .sha256, .sha512]
├── anvianslib-common-1.20/
├── anvianslib-fabric-1.19/
└── [more artifacts...]
```

To transfer to another platform, simply copy `./backup/` or compress it.
