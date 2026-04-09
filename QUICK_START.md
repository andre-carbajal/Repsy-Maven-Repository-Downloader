## 🚀 INICIO RÁPIDO

### 1. Primera vez: Inicializar entorno
```bash
cd /Volumes/External/Personal/RepsyScraper
uv sync
```

### 2. Ejecutar la descarga
```bash
uv run scripts/download_maven_repo.py
```

### 3. Monitorear progreso (otra terminal)
```bash
uv run scripts/monitor.py
```

## 📝 COMANDOS ÚTILES

### Ver logs más recientes
```bash
tail -f backup/logs/download_*.log
```

### Contar archivos descargados
```bash
find backup -type f | grep -v logs | wc -l
```

### Ver tamaño total descargado
```bash
du -sh backup/
```

### Buscar un artefacto específico
```bash
find backup -name "*anvianslib-common*"
```

### Comprimir para transferir
```bash
tar -czf anvians-lib-backup.tar.gz backup/
ls -lh anvians-lib-backup.tar.gz
```

## 🔍 TROUBLESHOOTING

### El script se detiene
- Revisa el log: `tail -f backup/logs/download_*.log`
- Reinicia: `uv run scripts/download_maven_repo.py` (resume automáticamente)

### Error de conexión
- Verifica internet: `curl -I https://repo.repsy.io/mvn/anvian/anvians-lib/`
- Espera un momento y reinicia

### Quiero saber cuántos archivos faltan
- En el log: busca "✗ Fallidos"
- O: `grep "✗ Error" backup/logs/download_*.log | wc -l`

## 📊 QUÉ ESPERAR

- **Duración**: 1-2 horas (2555 archivos)
- **Tamaño**: ~550 MB
- **Velocidad**: Depende de tu conexión y del servidor de Repsy
- **Resumible**: Si se interrumpe, corre el script de nuevo - retoma donde dejó

## 💾 DESPUÉS DE DESCARGAR

El repositorio estará en `./backup/` con estructura Maven:

```
backup/net/anvian/anvianslib/
├── anvianslib-common-1.19/
│   ├── anvianslib-common-1.19.jar
│   ├── anvianslib-common-1.19.pom
│   ├── maven-metadata.xml
│   └── [checksums: .md5, .sha1, .sha256, .sha512]
├── anvianslib-common-1.20/
├── anvianslib-fabric-1.19/
└── [más artefactos...]
```

Para transferir a otra plataforma, simplemente copia `./backup/` o comprímelo.
