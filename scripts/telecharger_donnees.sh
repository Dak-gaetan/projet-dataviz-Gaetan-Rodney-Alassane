#!/usr/bin/env bash
# Télécharge la collecte de l'équipe (zip de la release GitHub) dans ./data (non versionné).
# Usage : bash scripts/telecharger_donnees.sh
set -euo pipefail
cd "$(dirname "$0")/.."
if command -v python3 >/dev/null 2>&1; then
  exec python3 scripts/telecharger_donnees.py "$@"
fi
exec python scripts/telecharger_donnees.py "$@"
