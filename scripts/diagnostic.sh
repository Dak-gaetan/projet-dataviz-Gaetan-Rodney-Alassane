#!/usr/bin/env bash
# Vérifie que l'environnement est prêt avant de lancer les notebooks.
cd "$(dirname "$0")/.."

ok()   { echo "  [OK]  $1"; }
ko()   { echo "  [KO]  $1"; FAIL=1; }
FAIL=0

echo "== Outils =="
command -v docker >/dev/null && ok "docker" || ko "docker introuvable"
docker compose version >/dev/null 2>&1 && ok "docker compose" || ko "docker compose introuvable"
command -v git >/dev/null && ok "git" || ko "git introuvable"

echo "== Configuration =="
[ -f .env ] && ok ".env présent" || ko ".env manquant (cp .env.example .env)"

echo "== Services =="
for c in velib-rustfs velib-postgres velib-dashboard; do
  state=$(docker inspect -f '{{.State.Status}}' "$c" 2>/dev/null)
  [ "$state" = "running" ] && ok "$c" || ko "$c ($state)"
done

echo "== Données =="
if [ -s data/archives/202609-velib-stats.parquet ] && [ -s data/stations/communes.csv ]; then
  ok "archive CityBikes et référentiel disponibles"
elif compgen -G 'data/velib_status/velib_*.csv' >/dev/null; then
  ok "collecte CSV disponible"
else
  ko "aucune donnée : python scripts/telecharger_donnees.py"
fi

exit $FAIL
