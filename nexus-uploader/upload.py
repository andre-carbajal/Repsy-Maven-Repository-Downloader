#!/usr/bin/env python3
"""
Nexus 3 Maven Repository Uploader
Upload artifacts from local Maven repository to Sonatype Nexus 3
"""

import os
import sys
import argparse
import yaml
import hashlib
import logging
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Tuple, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

import requests
from requests.auth import HTTPBasicAuth
from tqdm import tqdm
from dotenv import load_dotenv


# ============================================================================
# CONFIGURATION & SETUP
# ============================================================================


class Config:
    """Load and manage configuration"""

    def __init__(self, config_file: str = "config.yaml"):
        self.config_file = config_file
        self.data = {}
        self.username = ""
        self.password = ""
        self.load()

    def load(self):
        """Load config from YAML and environment variables"""
        # Load .env file
        load_dotenv()

        # Load config.yaml
        if not os.path.exists(self.config_file):
            raise FileNotFoundError(f"Config file not found: {self.config_file}")

        with open(self.config_file, "r") as f:
            self.data = yaml.safe_load(f) or {}

        # Load credentials from environment
        self.username = os.getenv("NEXUS_USERNAME")
        self.password = os.getenv("NEXUS_PASSWORD")

        if not self.username or not self.password:
            raise ValueError("NEXUS_USERNAME and NEXUS_PASSWORD env vars required")

    @property
    def nexus_url(self) -> str:
        return self.data.get("nexus", {}).get("url", "").rstrip("/")

    @property
    def nexus_repository(self) -> str:
        return self.data.get("nexus", {}).get("repository", "maven-release")

    @property
    def repository_url(self) -> str:
        return f"{self.nexus_url}/repository/{self.nexus_repository}"

    @property
    def backup_path(self) -> str:
        path = self.data.get("upload", {}).get("backup_path", "../backup/net/anvian")
        return os.path.normpath(path)

    @property
    def dry_run(self) -> bool:
        return self.data.get("upload", {}).get("dry_run", False)

    @property
    def max_workers(self) -> int:
        return self.data.get("upload", {}).get("max_workers", 5)

    @property
    def timeout_seconds(self) -> int:
        return self.data.get("upload", {}).get("timeout_seconds", 60)

    @property
    def verify_checksums(self) -> bool:
        return self.data.get("validation", {}).get("verify_checksums", True)

    @property
    def checksum_algorithms(self) -> List[str]:
        return self.data.get("validation", {}).get(
            "algorithms", ["sha1", "sha256", "md5"]
        )

    @property
    def log_level(self) -> str:
        return self.data.get("logging", {}).get("level", "INFO")

    @property
    def log_file(self) -> str:
        return self.data.get("logging", {}).get("file", "logs/upload.log")


# ============================================================================
# LOGGING SETUP
# ============================================================================


def setup_logging(config: Config):
    """Configure logging to file and console"""
    log_file = config.log_file
    os.makedirs(os.path.dirname(log_file), exist_ok=True)

    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # File handler
    file_handler = logging.FileHandler(log_file)
    file_handler.setFormatter(formatter)

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger = logging.getLogger(__name__)
    logger.setLevel(getattr(logging, config.log_level))
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


# ============================================================================
# ARTIFACT DISCOVERY
# ============================================================================


class MavenArtifact:
    """Represents a Maven artifact with its files"""

    def __init__(self, group_id: str, artifact_id: str, version: str, base_path: str):
        self.group_id = group_id
        self.artifact_id = artifact_id
        self.version = version
        self.base_path = Path(base_path)
        self.files: Dict[str, Path] = {}
        self.checksums: Dict[str, Dict[str, str]] = {}

    def __repr__(self) -> str:
        return f"{self.group_id}:{self.artifact_id}:{self.version}"

    def discover_files(self):
        """Discover all files and checksums for this artifact"""
        pattern = f"{self.artifact_id}-{self.version}"

        for file_path in self.base_path.glob(f"{pattern}*"):
            if file_path.is_file():
                relative_name = file_path.name

                # Extract checksum type
                for algo in ["sha512", "sha256", "sha1", "md5"]:
                    if relative_name.endswith(f".{algo}"):
                        # This is a checksum file
                        checksum_type = algo
                        original_file = relative_name[: -len(f".{algo}")]

                        with open(file_path, "r") as f:
                            checksum_value = (
                                f.read().strip().split()[0]
                            )  # First word only

                        if original_file not in self.checksums:
                            self.checksums[original_file] = {}
                        self.checksums[original_file][checksum_type] = checksum_value
                        break
                else:
                    # This is an artifact file (not a checksum)
                    self.files[relative_name] = file_path

    def get_upload_order(self) -> List[str]:
        """Return files in upload order: .pom first, then jars, sources, javadoc"""
        order_map = {
            ".pom": 0,
            ".jar": 1,
            "-sources.jar": 2,
            "-javadoc.jar": 3,
            ".module": 4,
        }

        files = sorted(
            self.files.keys(),
            key=lambda f: order_map.get(
                next((suffix for suffix in order_map if f.endswith(suffix)), ".other"),
                999,
            ),
        )
        return files


def discover_artifacts(backup_path: str) -> List[MavenArtifact]:
    """Discover all Maven artifacts in backup directory"""
    backup = Path(backup_path)

    if not backup.exists():
        raise FileNotFoundError(f"Backup path not found: {backup_path}")

    artifacts = []

    # Structure: backup/net/anvian/[group-folder]/[artifact-id]/[version]/
    # or backup/net/anvian/[artifact-id]/[version]/
    for item in backup.iterdir():
        if not item.is_dir() or item.name.startswith("."):
            continue

        # Try to determine if this is an artifact directory or a group folder
        # by checking if it has subdirectories with version-like names or artifact files
        has_pom_or_jar = any(
            f.suffix in [".pom", ".jar"]
            for f in item.glob("*/*/*.pom") or item.glob("*/*/*.jar")
        )

        if has_pom_or_jar:
            # This is a group folder, recurse into it
            for artifact_dir in item.iterdir():
                if not artifact_dir.is_dir() or artifact_dir.name.startswith("."):
                    continue

                artifact_id = artifact_dir.name

                for version_dir in artifact_dir.iterdir():
                    if not version_dir.is_dir() or version_dir.name.startswith("."):
                        continue

                    version = version_dir.name

                    artifact = MavenArtifact(
                        group_id="net.anvian",
                        artifact_id=artifact_id,
                        version=version,
                        base_path=str(version_dir),
                    )
                    artifact.discover_files()

                    if artifact.files:
                        artifacts.append(artifact)
        else:
            # This might be an artifact directory directly
            artifact_id = item.name

            for version_dir in item.iterdir():
                if not version_dir.is_dir() or version_dir.name.startswith("."):
                    continue

                version = version_dir.name

                artifact = MavenArtifact(
                    group_id="net.anvian",
                    artifact_id=artifact_id,
                    version=version,
                    base_path=str(version_dir),
                )
                artifact.discover_files()

                if artifact.files:
                    artifacts.append(artifact)

    return sorted(artifacts, key=lambda a: (a.artifact_id, a.version))


# ============================================================================
# CHECKSUM VALIDATION
# ============================================================================


def calculate_checksum(file_path: Path, algorithm: str = "sha1") -> str:
    """Calculate checksum of a file"""
    hash_obj = hashlib.new(algorithm)

    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hash_obj.update(chunk)

    return hash_obj.hexdigest()


def validate_artifact_checksums(
    artifact: MavenArtifact, algorithms: List[str], logger
) -> Tuple[bool, List[str]]:
    """Validate checksums for artifact files"""
    errors = []

    for filename, file_path in artifact.files.items():
        if filename not in artifact.checksums:
            continue

        stored_checksums = artifact.checksums[filename]

        for algo in algorithms:
            if algo not in stored_checksums:
                continue

            expected = stored_checksums[algo]
            calculated = calculate_checksum(file_path, algo)

            if expected.lower() != calculated.lower():
                error = f"  ✗ {filename} - {algo.upper()} mismatch"
                errors.append(error)
                logger.error(error)

    return len(errors) == 0, errors


# ============================================================================
# NEXUS UPLOAD
# ============================================================================


class NexusUploader:
    """Handle uploads to Nexus 3 repository"""

    def __init__(self, config: Config, logger):
        self.config = config
        self.logger = logger
        self.session = requests.Session()
        self.auth = HTTPBasicAuth(config.username, config.password)
        self.upload_results = {"success": [], "failed": []}

    def validate_connection(self) -> bool:
        """Test connection to Nexus repository"""
        try:
            url = self.config.repository_url + "/"
            response = self.session.get(
                url, auth=self.auth, timeout=self.config.timeout_seconds
            )

            if response.status_code in [200, 404]:  # 404 is OK - repo might be empty
                self.logger.info(
                    f"✓ Conectado a {url} (usuario: {self.config.username})"
                )
                return True
            else:
                self.logger.error(f"✗ Error conectando: HTTP {response.status_code}")
                return False
        except Exception as e:
            self.logger.error(f"✗ Error conectando: {e}")
            return False

    def build_upload_url(self, artifact: MavenArtifact, filename: str) -> str:
        """Build the URL for uploading a file to Nexus"""
        group_path = artifact.group_id.replace(".", "/")
        return (
            f"{self.config.repository_url}/"
            f"{group_path}/"
            f"{artifact.artifact_id}/"
            f"{artifact.version}/"
            f"{filename}"
        )

    def upload_file(
        self,
        artifact: MavenArtifact,
        filename: str,
        file_path: Path,
        max_retries: int = 3,
    ) -> Tuple[bool, Optional[str]]:
        """Upload a single file to Nexus with retry logic"""
        url = self.build_upload_url(artifact, filename)

        for attempt in range(1, max_retries + 1):
            try:
                with open(file_path, "rb") as f:
                    response = self.session.put(
                        url, data=f, auth=self.auth, timeout=self.config.timeout_seconds
                    )

                if response.status_code in [200, 201]:
                    return True, None
                elif response.status_code == 400:
                    # Bad request - might be duplicate or invalid
                    return True, f"HTTP {response.status_code} (posible duplicado)"
                else:
                    error = f"HTTP {response.status_code}: {response.text[:100]}"
                    if attempt < max_retries:
                        wait_time = 2**attempt  # Exponential backoff
                        self.logger.debug(
                            f"  Reintento {attempt}/{max_retries} en {wait_time}s..."
                        )
                        time.sleep(wait_time)
                    else:
                        return False, error

            except requests.Timeout:
                error = "Timeout"
                if attempt < max_retries:
                    self.logger.debug(f"  Reintento {attempt}/{max_retries}...")
                    time.sleep(2**attempt)
                else:
                    return False, error

            except Exception as e:
                return False, str(e)

        return False, "Unknown error"

    def upload_artifact(self, artifact: MavenArtifact) -> Dict:
        """Upload all files for an artifact"""
        result = {
            "artifact": str(artifact),
            "files": [],
            "success_count": 0,
            "failed_count": 0,
            "errors": [],
        }

        files_to_upload = artifact.get_upload_order()

        for filename in files_to_upload:
            file_path = artifact.files[filename]

            if self.config.dry_run:
                result["files"].append({"name": filename, "status": "DRY_RUN"})
                result["success_count"] += 1
                continue

            success, error = self.upload_file(artifact, filename, file_path)

            file_result = {
                "name": filename,
                "status": "SUCCESS" if success else "FAILED",
                "error": error,
            }
            result["files"].append(file_result)

            if success:
                result["success_count"] += 1
            else:
                result["failed_count"] += 1
                result["errors"].append(f"{filename}: {error}")

        if result["failed_count"] == 0:
            self.upload_results["success"].append(result)
        else:
            self.upload_results["failed"].append(result)

        return result

    def upload_artifacts_sequential(self, artifacts: List[MavenArtifact]) -> List[Dict]:
        """Upload artifacts one by one (sequential mode)"""
        results = []

        with tqdm(
            total=len(artifacts), desc="Subiendo artefactos", unit="artifact"
        ) as pbar:
            for artifact in artifacts:
                result = self.upload_artifact(artifact)
                results.append(result)
                pbar.update(1)

        return results

    def upload_artifacts_parallel(self, artifacts: List[MavenArtifact], workers: int = 4) -> List[Dict]:
        """Upload multiple artifacts in parallel"""
        results = []

        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {
                executor.submit(self.upload_artifact, artifact): artifact
                for artifact in artifacts
            }

            with tqdm(
                total=len(artifacts), desc="Subiendo artefactos", unit="artifact"
            ) as pbar:
                for future in as_completed(futures):
                    result = future.result()
                    results.append(result)
                    pbar.update(1)

        return results

    def verify_in_nexus(self, artifact: MavenArtifact) -> bool:
        """Verify that artifact files exist in Nexus"""
        for filename in artifact.files.keys():
            url = self.build_upload_url(artifact, filename)
            try:
                response = self.session.head(
                    url, auth=self.auth, timeout=self.config.timeout_seconds
                )
                if response.status_code not in [200, 204]:
                    self.logger.warning(
                        f"Verificación falló para {filename}: HTTP {response.status_code}"
                    )
                    return False
            except Exception as e:
                self.logger.warning(f"Error verificando {filename}: {e}")
                return False

        return True


# ============================================================================
# REPORTING
# ============================================================================


def generate_report(
    artifacts: List[MavenArtifact], upload_results: Dict, config: Config, logger
):
    """Generate upload report"""
    successful = upload_results.get("success", [])
    failed = upload_results.get("failed", [])

    total_artifacts = len(artifacts)
    uploaded_artifacts = len(successful)
    failed_artifacts = len(failed)

    total_files = sum(len(a.files) for a in artifacts)
    uploaded_files = sum(result.get("success_count", 0) for result in successful)
    failed_files = sum(result.get("failed_count", 0) for result in failed)

    print("\n" + "=" * 80)
    print("  Reporte de Upload - Nexus 3")
    print("=" * 80)

    print(f"\n📦 Artefactos totales: {total_artifacts}")
    print(f"   ✓ Exitosos: {uploaded_artifacts}")
    print(f"   ✗ Fallidos: {failed_artifacts}")

    print(f"\n📄 Archivos totales: {total_files}")
    print(f"   ✓ Subidos: {uploaded_files}")
    print(f"   ✗ Fallidos: {failed_files}")

    if config.dry_run:
        print("\n⚠️  Modo DRY_RUN - Nada fue realmente subido")

    if failed_artifacts > 0:
        print(f"\n❌ Artefactos con errores:")
        for result in failed:
            print(f"   - {result['artifact']}")
            for error in result.get("errors", []):
                print(f"     → {error}")

    log_file = config.log_file
    print(f"\n📋 Log completo: {os.path.abspath(log_file)}")
    print("=" * 80 + "\n")

    return {
        "total_artifacts": total_artifacts,
        "successful_artifacts": uploaded_artifacts,
        "failed_artifacts": failed_artifacts,
        "total_files": total_files,
        "uploaded_files": uploaded_files,
        "failed_files": failed_files,
    }


# ============================================================================
# MAIN
# ============================================================================


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Upload Maven artifacts to Sonatype Nexus 3"
    )
    parser.add_argument(
        "-p",
        "--parallel",
        type=int,
        default=1,
        metavar="N",
        help="Number of parallel upload threads (default: 1 = sequential)",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Simular upload sin subir realmente"
    )
    parser.add_argument(
        "--verify-only", action="store_true", help="Solo validar checksums, no subir"
    )
    parser.add_argument(
        "--artifact", help="Subir un artefacto específico (ej: anvianslib-fabric-1.20)"
    )
    parser.add_argument(
        "--config", default="config.yaml", help="Archivo de configuración"
    )

    args = parser.parse_args()
    logger = None

    try:
        # Load configuration
        config = Config(args.config)
        logger = setup_logging(config)

        # Override with CLI flags
        if args.dry_run:
            config.data["upload"]["dry_run"] = True

        print("\n" + "=" * 80)
        print("  Nexus 3 Maven Uploader")
        print("=" * 80 + "\n")

        # Discover artifacts
        logger.info("Descubriendo artefactos...")
        artifacts = discover_artifacts(config.backup_path)

        if not artifacts:
            logger.error(f"No se encontraron artefactos en {config.backup_path}")
            sys.exit(1)

        print(f"✓ {len(artifacts)} artefactos descubiertos\n")

        # Filter by artifact ID if specified
        if args.artifact:
            artifacts = [a for a in artifacts if a.artifact_id == args.artifact]
            if not artifacts:
                logger.error(f"Artefacto no encontrado: {args.artifact}")
                sys.exit(1)
            print(f"✓ Filtrando a: {args.artifact}\n")

        # Validate checksums
        if config.verify_checksums:
            logger.info("Validando checksums...")

            total_checksums = sum(len(a.checksums) for a in artifacts)
            pbar = tqdm(total=total_checksums, desc="Validando", unit="checksum")

            all_valid = True
            for artifact in artifacts:
                valid, errors = validate_artifact_checksums(
                    artifact, config.checksum_algorithms, logger
                )

                if not valid:
                    all_valid = False
                    print(f"\n❌ {artifact}:")
                    for error in errors:
                        print(f"   {error}")

                pbar.update(len(artifact.checksums))

            pbar.close()

            if not all_valid:
                logger.error("Validación de checksums falló. Abortando.")
                sys.exit(1)

            print("✅ Validación de checksums: PASSOU\n")

        # Exit if verify-only mode
        if args.verify_only:
            logger.info("Modo verify-only completado")
            return

        # Connect to Nexus
        logger.info("Conectando a Nexus...")
        uploader = NexusUploader(config, logger)

        if not uploader.validate_connection():
            logger.error("No se pudo conectar a Nexus")
            sys.exit(1)

        # Upload artifacts
        if config.dry_run:
            print("⚠️  MODO DRY_RUN - Simulando upload sin subir realmente\n")

        workers = max(1, args.parallel)
        mode = f"parallel ({workers} workers)" if workers > 1 else "sequential"
        logger.info(f"Iniciando upload en modo {mode}...")
        print()

        if workers > 1:
            results = uploader.upload_artifacts_parallel(artifacts, workers=workers)
        else:
            results = uploader.upload_artifacts_sequential(artifacts)

        # Generate report
        report = generate_report(artifacts, uploader.upload_results, config, logger)

        logger.info(f"Reporte final: {json.dumps(report, indent=2)}")

        # Exit code based on results
        if report["failed_artifacts"] > 0:
            sys.exit(1)
        else:
            sys.exit(0)

    except KeyboardInterrupt:
        if logger:
            logger.warning("Operación cancelada por usuario")
        sys.exit(130)

    except Exception as e:
        if logger:
            logger.error(f"Error fatal: {e}", exc_info=True)
        else:
            print(f"Error fatal: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
