"""Prépare l'archive des CSV de la collecte Vélib' pour la partager.

Usage (à la racine du projet) :
    python scripts/preparer_archive.py

Crée velib_collecte_2026-11.zip (non versionné) et affiche sa taille
et le nombre de fichiers qu'il contient.
"""
import sys
import zipfile
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
DOSSIER = RACINE / "data" / "velib_status"
SORTIE = RACINE / "velib_collecte_2026-11.zip"

fichiers = sorted(DOSSIER.glob("velib_*.csv"))
if not fichiers:
    sys.exit(f"Aucun CSV trouvé dans {DOSSIER}")

print(f"{len(fichiers):,} fichiers à compresser...".replace(",", " "))
with zipfile.ZipFile(SORTIE, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for i, f in enumerate(fichiers, 1):
        z.write(f, arcname=f.name)
        if i % 1000 == 0:
            print(f"  {i:,} / {len(fichiers):,}".replace(",", " "))

with zipfile.ZipFile(SORTIE) as z:
    n = len(z.namelist())

print(f"\nArchive : {SORTIE.name}")
print(f"Fichiers dedans : {n:,}".replace(",", " "))
print(f"Taille : {SORTIE.stat().st_size / 1024 / 1024:,.0f} Mo".replace(",", " "))
assert n == len(fichiers), "Le nombre de fichiers dans le zip ne correspond pas"
