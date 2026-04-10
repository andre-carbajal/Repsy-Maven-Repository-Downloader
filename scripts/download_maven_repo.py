#!/usr/bin/env python3
"""
Script to download the entire Maven repository from Repsy.
Maintains the standard Maven structure (groupId/artifactId/version).
"""

import os
import sys
import logging
import re
import argparse
import threading
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from tqdm import tqdm
from dotenv import load_dotenv
import time

# Load environment variables
load_dotenv()

# Configuration
BACKUP_DIR = Path(os.getenv("MAVEN_BACKUP_DIR", "./backup"))

# Repsy URLs - CORRECT
REPSY_BASE = "https://repo.repsy.io/mvn/anvian/anvians-lib/"

# Configure logging
LOG_DIR = BACKUP_DIR / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / f"download_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler(LOG_FILE), logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


class MavenRepositoryDownloader:
    def __init__(self, backup_dir, workers=1):
        self.backup_dir = Path(backup_dir)
        self.workers = max(1, workers)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "Maven-Repository-Downloader/1.0"})
        self.stats = {
            "files_downloaded": 0,
            "files_skipped": 0,
            "files_failed": 0,
            "total_size": 0,
            "errors": [],
        }
        self._stats_lock = threading.Lock()
        self.start_time = None
        self.end_time = None

    def get_index(self):
        """Gets the repository index from Repsy."""
        logger.info("Getting repository index...")

        try:
            artifacts = self._crawl_repository()
            return artifacts
        except Exception as e:
            logger.error(f"Fatal error getting index: {e}", exc_info=True)
            return []

    def _crawl_repository(self):
        """Crawls the repository HTML to find artifacts."""
        artifacts = []
        visited = set()
        queue = [""]

        total_iterations = 0
        max_iterations = 2000

        while queue and total_iterations < max_iterations:
            total_iterations += 1
            path = queue.pop(0)

            if path in visited:
                continue
            visited.add(path)

            url = f"{REPSY_BASE}{path}"

            try:
                logger.debug(f"Crawling: {url}")
                response = self.session.get(url, timeout=15, allow_redirects=True)
                response.raise_for_status()

                # Search for links using regex - href="..." or href='...'
                href_pattern = r'href=["\'](.*?)["\']'
                links = re.findall(href_pattern, response.text)

                logger.debug(f"  → Found {len(links)} links")

                for link in links:
                    # Ignore special cases
                    if not link or link.startswith("?") or link.startswith("#"):
                        continue

                    # Ignore external links
                    if link.startswith("http") or link.startswith("//"):
                        continue

                    # Ignore web files
                    if any(
                        link.endswith(x)
                        for x in [
                            ".html",
                            ".css",
                            ".js",
                            ".png",
                            ".jpg",
                            ".gif",
                            ".svg",
                            ".woff",
                            ".ttf",
                            ".eot",
                        ]
                    ):
                        continue

                    # Normalize the path
                    if link == "../":
                        continue

                    # Build full path
                    if path:
                        full_path = path.rstrip("/") + "/" + link.lstrip("/")
                    else:
                        full_path = link

                    # Normalize slashes
                    full_path = full_path.replace("//", "/")

                    # If it ends with / it's a directory - add to queue
                    if link.endswith("/"):
                        if full_path not in visited and full_path not in queue:
                            queue.append(full_path)
                            logger.debug(f"    • Directory found: {full_path}")
                    # If it's a file, add it
                    else:
                        # Filter files that are likely Maven artifacts
                        # (jar, pom, war, ear, zip, asc, md5, sha1, etc.)
                        artifact_extensions = [
                            ".jar",
                            ".pom",
                            ".war",
                            ".ear",
                            ".zip",
                            ".tar",
                            ".gz",
                            ".asc",
                            ".md5",
                            ".sha1",
                            ".sha256",
                            ".sha512",
                            ".aar",
                            ".apk",
                            ".sources",
                            ".javadoc",
                            ".xml",
                        ]
                        if any(full_path.endswith(x) for x in artifact_extensions):
                            artifacts.append(full_path)
                            logger.debug(f"    • Artifact found: {full_path}")

            except requests.exceptions.Timeout:
                logger.warning(f"Timeout crawling {url}")
                continue
            except requests.exceptions.ConnectionError as e:
                logger.warning(f"Connection error at {url}: {e}")
                continue
            except requests.exceptions.RequestException as e:
                logger.warning(f"HTTP error at {url}: {e}")
                continue
            except Exception as e:
                logger.warning(f"Error processing {url}: {e}")
                continue

        logger.info(
            f"Crawl completed: {len(artifacts)} artifacts in {len(visited)} directories"
        )
        return artifacts

    def _get_session(self):
        """Returns a thread-local requests session for parallel downloads."""
        local = threading.local()
        if not hasattr(local, "session"):
            local.session = requests.Session()
            local.session.headers.update(
                {"User-Agent": "Maven-Repository-Downloader/1.0"}
            )
        return local.session

    def download_artifact(self, artifact_path, session=None):
        """Downloads a single artifact."""
        url = f"{REPSY_BASE}{artifact_path}"
        local_path = self.backup_dir / artifact_path
        session = session or self.session

        # Create directory if it doesn't exist
        local_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            # HEAD request to get file info
            head_response = session.head(url, timeout=15, allow_redirects=True)
            remote_size = int(head_response.headers.get("Content-Length", 0))

            # Check if file already exists and has the same size
            if local_path.exists():
                local_size = local_path.stat().st_size
                if local_size == remote_size and remote_size > 0:
                    with self._stats_lock:
                        self.stats["files_skipped"] += 1
                    logger.debug(f"⊘ Skipped (exists): {artifact_path}")
                    return True

            # Download the file
            response = session.get(
                url, timeout=30, stream=True, allow_redirects=True
            )
            response.raise_for_status()

            total_size = int(response.headers.get("Content-Length", 0))

            # Disable per-file progress bar in parallel mode to keep output clean
            show_file_bar = self.workers == 1

            with open(local_path, "wb") as f:
                if show_file_bar:
                    with tqdm(
                        total=total_size,
                        unit="B",
                        unit_scale=True,
                        leave=False,
                        desc=artifact_path[:50],
                    ) as pbar:
                        for chunk in response.iter_content(chunk_size=8192):
                            if chunk:
                                f.write(chunk)
                                pbar.update(len(chunk))
                else:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)

            with self._stats_lock:
                self.stats["files_downloaded"] += 1
                self.stats["total_size"] += total_size
            logger.info(f"✓ Downloaded: {artifact_path} ({total_size / 1024:.1f} KB)")
            return True

        except requests.exceptions.Timeout:
            with self._stats_lock:
                self.stats["files_failed"] += 1
                error_msg = f"✗ Timeout downloading {artifact_path}"
                self.stats["errors"].append(error_msg)
            logger.error(error_msg)
            return False
        except Exception as e:
            with self._stats_lock:
                self.stats["files_failed"] += 1
                error_msg = f"✗ Error downloading {artifact_path}: {e}"
                self.stats["errors"].append(error_msg)
            logger.error(error_msg)
            return False

    def download_all(self):
        """Downloads all artifacts from the repository."""
        self.start_time = time.time()  # Capture start time

        logger.info("=" * 70)
        logger.info("🚀 STARTING MAVEN REPOSITORY DOWNLOAD")
        logger.info("=" * 70)
        logger.info(f"URL: {REPSY_BASE}")
        logger.info(f"Destination: {self.backup_dir.resolve()}")
        logger.info(f"Mode: {'parallel (' + str(self.workers) + ' workers)' if self.workers > 1 else 'sequential'}")
        logger.info("=" * 70)
        logger.info("")

        artifacts = self.get_index()

        if not artifacts:
            logger.error("❌ No artifacts found in the repository")
            return False

        logger.info(f"📦 Downloading {len(artifacts)} artifacts...")
        logger.info("")

        if self.workers > 1:
            self._download_parallel(artifacts)
        else:
            self._download_sequential(artifacts)

        self.end_time = time.time()  # Capture end time
        self._print_summary()
        return True

    def _download_sequential(self, artifacts):
        """Downloads artifacts one by one."""
        for artifact in tqdm(artifacts, desc="Overall progress", unit="artifact"):
            self.download_artifact(artifact)
            # Small pause to not saturate the server
            time.sleep(0.05)

    def _download_parallel(self, artifacts):
        """Downloads artifacts in parallel using a thread pool."""
        with tqdm(total=len(artifacts), desc="Overall progress", unit="artifact") as pbar:
            with ThreadPoolExecutor(max_workers=self.workers) as executor:
                # Each thread gets its own session
                sessions = {}

                def _worker(artifact_path):
                    tid = threading.current_thread().ident
                    if tid not in sessions:
                        sessions[tid] = requests.Session()
                        sessions[tid].headers.update(
                            {"User-Agent": "Maven-Repository-Downloader/1.0"}
                        )
                    return self.download_artifact(artifact_path, session=sessions[tid])

                futures = {
                    executor.submit(_worker, artifact): artifact
                    for artifact in artifacts
                }

                for future in as_completed(futures):
                    pbar.update(1)

    def _format_time(self, seconds):
        """Formats seconds to readable format (hh:mm:ss)."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)

        if hours > 0:
            return f"{hours}h {minutes}m {secs}s"
        elif minutes > 0:
            return f"{minutes}m {secs}s"
        else:
            return f"{secs}s"

    def _calculate_speed(self, total_bytes, total_seconds):
        """Calculates the average speed in MB/s."""
        if total_seconds <= 0:
            return 0
        total_mb = total_bytes / (1024 * 1024)
        return total_mb / total_seconds

    def _print_summary(self):
        """Prints download summary."""
        # Calculate total time and speed
        total_seconds = (
            self.end_time - self.start_time if self.end_time and self.start_time else 0
        )
        time_formatted = self._format_time(total_seconds)
        speed_mbps = self._calculate_speed(self.stats["total_size"], total_seconds)

        logger.info("")
        logger.info("=" * 70)
        logger.info("📊 DOWNLOAD SUMMARY")
        logger.info("=" * 70)
        logger.info(f"✓ Downloaded:    {self.stats['files_downloaded']:>5} files")
        logger.info(
            f"⊘ Skipped:      {self.stats['files_skipped']:>5} files (already exist)"
        )
        logger.info(f"✗ Failed:        {self.stats['files_failed']:>5} files")
        logger.info(
            f"📈 Total size:   {self.stats['total_size'] / (1024 * 1024):>7.2f} MB"
        )
        logger.info(f"⏱️  Total time:    {time_formatted:>18}")
        logger.info(f"📊 Avg speed:     {speed_mbps:>7.2f} MB/s")

        if self.stats["errors"]:
            logger.info("")
            logger.info("⚠️  ERRORS ENCOUNTERED:")
            for error in self.stats["errors"][:15]:
                logger.info(f"  {error}")
            if len(self.stats["errors"]) > 15:
                logger.info(f"  ... and {len(self.stats['errors']) - 15} more errors")

        logger.info("")
        logger.info(f"📝 Log saved at: {LOG_FILE}")
        logger.info("=" * 70)


def parse_args():
    """Parses command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Download a complete Maven repository from Repsy."
    )
    parser.add_argument(
        "-p",
        "--parallel",
        type=int,
        default=1,
        metavar="N",
        help="Number of parallel download threads (default: 1 = sequential)",
    )
    return parser.parse_args()


def main():
    """Main function."""
    args = parse_args()
    try:
        downloader = MavenRepositoryDownloader(BACKUP_DIR, workers=args.parallel)
        success = downloader.download_all()
        return 0 if success else 1
    except KeyboardInterrupt:
        logger.info("\n⏸  Download canceled by user")
        return 1
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
