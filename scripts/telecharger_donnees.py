"""Télécharge le mois de référence et le référentiel de communes, sans dépendance."""
import argparse
import csv
import gzip
import hashlib
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

DATA = Path(__file__).resolve().parents[1] / "data"
ARCHIVE = "202609-velib-stats.parquet"
ARCHIVE_URL = f"https://data.citybik.es/dumps/by-network/2026/{ARCHIVE}"
SHA256 = "a58fe6e4c59fb0675a235d5b2a565e8b2d63de1fc54651ceb9ea1f2c4ebe10f3"
PARIS_URL = (
    "https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/"
    "velib-disponibilite-en-temps-reel/exports/csv?delimiter=%3B"
)


def empreinte(fichier):
    with fichier.open("rb") as contenu:
        return hashlib.file_digest(contenu, "sha256").hexdigest()


def vérifier_csv(fichier):
    with fichier.open("rb") as contenu:
        compressé = contenu.read(2) == b"\x1f\x8b"
    if compressé:
        fichier.write_bytes(gzip.decompress(fichier.read_bytes()))
    with fichier.open(encoding="utf-8-sig", newline="") as contenu:
        lignes = csv.DictReader(contenu, delimiter=";")
        attendues = {"stationcode", "numdocksavailable", "numbikesavailable", "nom_arrondissement_communes"}
        if not attendues <= set(lignes.fieldnames or []) or next(lignes, None) is None:
            raise ValueError("Réponse Paris Data inattendue : colonnes ou mesures manquantes.")


def télécharger(url, destination, sha256=None):
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporaire = destination.with_suffix(destination.suffix + ".part")
    for tentative in range(3):
        try:
            with urlopen(url, timeout=45) as source, temporaire.open("wb") as sortie:
                shutil.copyfileobj(source, sortie)
            if sha256:
                if empreinte(temporaire) != sha256:
                    raise ValueError("Le SHA-256 de l’archive diffère de l’empreinte documentée.")
            else:
                vérifier_csv(temporaire)
            temporaire.replace(destination)
            return
        except (OSError, ValueError, EOFError):
            temporaire.unlink(missing_ok=True)
            if tentative == 2:
                raise
            time.sleep(2 ** tentative)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instantane", action="store_true", help="Télécharger un seul CSV temps réel.")
    args = parser.parse_args()
    if args.instantane:
        nom = datetime.now(timezone.utc).strftime("velib_%Y%m%dT%H%M%SZ.csv")
        destination = DATA / "velib_status" / nom
        télécharger(PARIS_URL, destination)
        print(f"Instantané enregistré : {destination}. Choisir SOURCE_VELIB=instantanes dans .env.")
        return

    archive = DATA / "archives" / ARCHIVE
    if not archive.is_file() or empreinte(archive) != SHA256:
        télécharger(ARCHIVE_URL, archive, SHA256)
    communes = DATA / "stations" / "communes.csv"
    if not communes.is_file():
        télécharger(PARIS_URL, communes)
    vérifier_csv(communes)
    print("Archive de septembre 2026 vérifiée et référentiel de communes disponible.")


if __name__ == "__main__":
    main()
