# Repsy Maven Repository Downloader

Script Python para descargar un repositorio Maven completo desde Repsy, manteniendo la estructura estándar de Maven.

## Características

- ✅ Descarga todos los artefactos y metadata del repositorio
- ✅ Mantiene la estructura Maven estándar (groupId/artifactId/version)
- ✅ Actualiza archivos existentes automáticamente
- ✅ Logs detallados de cada descarga
- ✅ Manejo de errores y reintentos
- ✅ Barra de progreso en tiempo real

## Requisitos Previos

- Python 3.9+
- `uv` (gestor de paquetes Python moderno)

Instala `uv` desde: https://astral.sh/uv/

## Instalación

### 1. Clonar o descargar el proyecto

```bash
cd RepsyScraper
```

### 2. Inicializar el entorno con `uv`

```bash
uv sync
```

Este comando:
- Crea un entorno virtual
- Instala las dependencias especificadas en `pyproject.toml`

## Configuración

### 1. Crear archivo `.env`

Copia el archivo `.env.example` y renómbralo a `.env`:

```bash
cp .env.example .env
```

### 2. Verificar configuración

El archivo `.env` solo contiene una variable:

```env
MAVEN_BACKUP_DIR=./backup
```

## Uso

### Ejecutar la descarga

```bash
uv run scripts/download_maven_repo.py
```

O si prefieres activar el entorno primero:

```bash
source .venv/bin/activate  # En Linux/Mac
python scripts/download_maven_repo.py
```

### Salida esperada

```
======================================================================
🚀 INICIANDO DESCARGA DE REPOSITORIO MAVEN
======================================================================
URL: https://repo.repsy.io/mvn/anvian/anvians-lib/
Destino: /Volumes/External/Personal/RepsyScraper/backup
======================================================================

Obteniendo índice del repositorio...
Rastreo completado: 2555 artefactos en 146 directorios
📦 Descargando 2555 artefactos...

Progreso general: |████████████████████| 100%

✓ Descargado: net/anvian/anvianslib/anvianslib-common-1.19/maven-metadata.xml (0.4 KB)
✓ Descargado: net/anvian/anvianslib/anvianslib-common-1.19/maven-metadata.xml.md5 (0.0 KB)
...

======================================================================
📊 RESUMEN DE DESCARGA
======================================================================
✓ Descargados:     2555 archivos
⊘ Omitidos:          0 archivos (ya existentes)
✗ Fallidos:          0 archivos
📈 Tamaño total:  542.30 MB

📝 Log guardado en: ./backup/logs/download_20260408_225830.log
======================================================================
```

## Estructura de Archivos

```
RepsyScraper/
├── .env                           # Configuración (git ignored)
├── .env.example                   # Plantilla de configuración
├── .gitignore                     # Archivos ignorados por git
├── .venv/                         # Entorno virtual (creado con uv sync)
├── pyproject.toml                 # Dependencias y configuración
├── scripts/
│   ├── download_maven_repo.py     # Script principal de descarga
│   ├── monitor.py                 # Monitor de progreso en tiempo real
│   └── list_logs.py               # Listar y consultar logs
├── backup/                        # Carpeta de destino
│   ├── logs/                      # Logs de descargas (uno por ejecución)
│   └── net/anvian/anvianslib/     # Estructura Maven
│       ├── anvianslib-common-1.19/
│       ├── anvianslib-common-1.20/
│       ├── anvianslib-fabric-1.19/
│       └── ...
└── README.md                      # Este archivo
```

## Scripts Auxiliares

### Monitor de Progreso

Para ver el progreso de descarga en tiempo real:

```bash
uv run scripts/monitor.py
```

Muestra:
- Número de archivos descargados
- Tamaño total en tiempo real
- Se actualiza cada segundo

### Listar Logs

Para ver todos los logs disponibles:

```bash
uv run scripts/list_logs.py
```

## Logs

Cada ejecución genera un log en `backup/logs/` con timestamp:

```bash
# Ver el log más reciente
tail -f backup/logs/download_*.log

# Contar archivos descargados exitosamente
grep "✓ Descargado" backup/logs/download_*.log | wc -l

# Ver errores
grep "✗ Error" backup/logs/download_*.log
```

Los logs incluyen:
- Archivos descargados exitosamente con tamaño
- Archivos omitidos (ya existen)
- Errores y excepciones
- Resumen final con estadísticas completas

## Comportamiento de Descargas

| Escenario | Acción |
|-----------|--------|
| Archivo no existe | Descargar |
| Archivo existe, mismo tamaño | Omitir (ya está actualizado) |
| Archivo existe, tamaño diferente | Actualizar |
| Error de conexión | Registrar error y continuar |

## Troubleshooting

### Error: `No se encontraron artefactos en el repositorio`

Verifica que tengas conexión a internet y que la URL sea correcta:
```bash
curl -I https://repo.repsy.io/mvn/anvian/anvians-lib/
```

Debería devolver `200 OK`.

### Script lento o se congela

- Es normal si hay ~2500 artefactos (la descarga completa tarda ~1-2 horas)
- Revisa los logs: `tail -f backup/logs/download_*.log`
- Puedes cancelar con `Ctrl+C` y reiniciar (resume automáticamente detectando archivos incompletos)

### Descargas incompletas

El script detecta archivos incompletos por tamaño y los reintenta:
```bash
uv run scripts/download_maven_repo.py
```

## Seguridad

- ✅ Repositorio público (no requiere credenciales)
- ✅ Archivo `.env` está en `.gitignore` (no se versionará)
- ✅ HTTPS para todas las conexiones
- ✅ Sin almacenamiento de datos sensibles

## Desarrollo

### Agregar dependencias

```bash
uv add nombre_paquete
```

### Actualizar dependencias

```bash
uv sync --upgrade
```

### Ver qué está instalado

```bash
uv pip list
```