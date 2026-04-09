#!/usr/bin/env python3
"""
Script auxiliar para monitorear el progreso de la descarga.
Muestra estadísticas en tiempo real del directorio backup.
"""

import os
import sys
from pathlib import Path
from datetime import datetime


def get_dir_stats(directory):
    """Obtiene estadísticas del directorio."""
    total_files = 0
    total_size = 0

    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith(".log"):
                continue
            total_files += 1
            file_path = os.path.join(root, file)
            try:
                total_size += os.path.getsize(file_path)
            except OSError:
                pass

    return total_files, total_size


def format_size(size_bytes):
    """Formatea bytes a unidad legible."""
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.2f} TB"


def main():
    backup_dir = Path("./backup")

    if not backup_dir.exists():
        print("❌ Directorio backup/ no encontrado")
        return 1

    print("\n" + "=" * 60)
    print("📊 MONITOR DE DESCARGA")
    print("=" * 60)

    while True:
        try:
            files, size = get_dir_stats(backup_dir)

            # Limpiar pantalla (aproximado)
            print(
                f"\r⏰ {datetime.now().strftime('%H:%M:%S')} | 📁 Archivos: {files:>5} | 💾 Tamaño: {format_size(size):>10}      ",
                end="",
                flush=True,
            )

            import time

            time.sleep(1)
        except KeyboardInterrupt:
            print("\n\n✅ Monitor detenido")
            print("=" * 60 + "\n")
            return 0
        except Exception as e:
            print(f"\n❌ Error: {e}")
            return 1


if __name__ == "__main__":
    sys.exit(main())
