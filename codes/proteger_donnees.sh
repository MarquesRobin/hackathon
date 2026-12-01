#!/usr/bin/env bash
# --------------------------------------------------------------------------------
# title: proteger_donnees.sh
# author: Robin Marques
# date: 2026-11-17
# updated: 2026-11-17
# type: script
# status: active
# tags:
#   - qgis
#   - donnees
#   - scripts
#
# description:
#   Met en lecture seule les fichiers de donnees/brutes/ du projet QGIS,
#   pour ne pas modifier les données d'origine par erreur. Seul ce dossier
#   est concerné : projet.qgz et README.md restent modifiables.
#   Fonctionne quel que soit le dossier depuis lequel il est lancé.
#
#   Utilisation :
#     ./codes/proteger_donnees.sh        protéger les données brutes
#     ./codes/proteger_donnees.sh -d     retirer la protection
# --------------------------------------------------------------------------------

set -o errexit -o nounset -o pipefail

# --- CONFIGURATION ---
# Le projet est le dossier parent de codes/, où se trouve ce script.
readonly DOSSIER_PROJET="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
readonly DOSSIER_BRUTES="$DOSSIER_PROJET/donnees/brutes"

afficher_aide() {
    echo "Utilisation : $(basename "$0") [-d | -h]"
    echo "  (sans option)        met en lecture seule les fichiers de donnees/brutes/"
    echo "  -d, --deverrouiller  rend ces fichiers de nouveau modifiables"
    echo "  -h, --help           affiche cette aide"
}

if [[ ! -d "$DOSSIER_BRUTES" ]]; then
    echo "Erreur : dossier introuvable : $DOSSIER_BRUTES" >&2
    exit 1
fi

case "${1:-}" in
    "")
        # a-w : retire le droit d'écriture à tous, garde les droits de lecture existants
        find "$DOSSIER_BRUTES" -type f -exec chmod a-w {} +
        echo "Données brutes protégées en écriture : $DOSSIER_BRUTES"
        ;;
    -d | --deverrouiller)
        find "$DOSSIER_BRUTES" -type f -exec chmod u+w {} +
        echo "Données brutes de nouveau modifiables : $DOSSIER_BRUTES"
        ;;
    -h | --help)
        afficher_aide
        ;;
    *)
        afficher_aide >&2
        exit 1
        ;;
esac
