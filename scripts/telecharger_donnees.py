"""Télécharge la collecte Vélib' de l'équipe (CSV du 9 au 25 novembre 2026).

Usage (à la racine du projet) :
    python scripts/telecharger_donnees.py

Le zip est téléchargé puis décompressé dans data/velib_status/.
Structure inspirée du script de Rodney.
"""
import shutil
import time
import zipfile
from pathlib import Path
from urllib.request import urlopen

DATA = Path(__file__).resolve().parents[1] / "data"
ARCHIVE = "velib_collecte_2026-11.zip"
ARCHIVE_URL = (
    "https://github.com/Dak-gaetan/projet-dataviz-Gaetan-Rodney-Alassane/"
    "releases/download/Donn%C3%A9es-de-collecte-Velib/velib_collecte_2026-11.zip"
)


def télécharger(url, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporaire = destination.with_suffix(destination.suffix + ".part")
    for tentative in range(3):
        try:
            with urlopen(url, timeout=60) as source, temporaire.open("wb") as sortie:
                shutil.copyfileobj(source, sortie, 1024 * 1024)
            if not zipfile.is_zipfile(temporaire):
                raise ValueError("Le fichier téléchargé n'est pas un zip valide.")
            temporaire.replace(destination)
            return
        except (OSError, ValueError, EOFError):
            temporaire.unlink(missing_ok=True)
            if tentative == 2:
                raise
            time.sleep(2 ** tentative)


def main():
    archive = DATA / "archives" / ARCHIVE
    if not archive.is_file():
        print(f"Téléchargement de {ARCHIVE} (environ 640 Mo)...")
        télécharger(ARCHIVE_URL, archive)
    cible = DATA / "velib_status"
    cible.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        z.extractall(cible)
    n = len(list(cible.glob("velib_*.csv")))
    print(f"{n} fichiers CSV disponibles dans {cible}.")


if __name__ == "__main__":
    main()
