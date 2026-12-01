#!/usr/bin/env bash
# --------------------------------------------------------------------------------
# title: decouper_ocsge_par_commune.sh
# author: Robin Marques
# date: 2026-12-02
# updated: 2026-12-02
# type: script
# status: active
# tags:
#   - qgis
#   - ocsge
#   - scripts
#
# description:
#   Produit un shapefile OCS GE par commune, avec QGIS en ligne de commande
#   (qgis_process). Deux étapes, comme dans l'interface de QGIS :
#     1. Intersection de l'OCS GE avec les communes : chaque polygone est découpé
#        à la limite des communes et reçoit les champs insee et lib_com.
#     2. Diviser la couche vectorielle sur le champ insee : un shapefile par commune,
#        nommé insee_<code>.shp.
#   Le résultat de l'étape 1 reste dans un dossier temporaire, supprimé à la fin.
#   Le script refuse d'écrire dans un dossier de sortie qui contient déjà des fichiers.
#
#   Utilisation :
#     ./codes/decouper_ocsge_par_commune.sh OCS.shp COMMUNES.shp DOSSIER_SORTIE
#   Exemple :
#     ./codes/decouper_ocsge_par_commune.sh \
#         donnees/brutes/OCSGENG_2019_Sicoval.shp \
#         donnees/brutes/communes_bdtopo_ca_du_sicoval.shp \
#         donnees/traitees/ocsge_2019
# --------------------------------------------------------------------------------

set -o errexit -o nounset -o pipefail

# --- CONFIGURATION ---
readonly CHAMP_COMMUNE="insee"   # champ de la couche des communes qui identifie chaque commune
readonly CHAMP_NOM="lib_com"     # champ du nom de la commune, gardé dans les fichiers produits
readonly TYPE_SORTIE=1           # type de fichier de sortie de QGIS : 1 = shp (0 = gpkg)

afficher_aide() {
    echo "Utilisation : $(basename "$0") OCS.shp COMMUNES.shp DOSSIER_SORTIE"
    echo "  OCS.shp          couche d'occupation du sol (OCS GE)"
    echo "  COMMUNES.shp     couche des communes, avec le champ $CHAMP_COMMUNE"
    echo "  DOSSIER_SORTIE   dossier où écrire un shapefile par commune (créé s'il n'existe pas)"
}

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
    afficher_aide
    exit 0
fi
if [[ $# -ne 3 ]]; then
    afficher_aide >&2
    exit 1
fi

if ! command -v qgis_process >/dev/null; then
    echo "Erreur : qgis_process est introuvable (installer QGIS)." >&2
    exit 1
fi

readonly OCS="$1"
readonly COMMUNES="$2"
readonly SORTIE="$3"

for fichier in "$OCS" "$COMMUNES"; do
    if [[ ! -f "$fichier" ]]; then
        echo "Erreur : fichier introuvable : $fichier" >&2
        exit 1
    fi
done

# On refuse d'écrire dans un dossier qui contient déjà des fichiers : rien n'est écrasé.
if [[ -d "$SORTIE" && -n "$(ls -A "$SORTIE")" ]]; then
    echo "Erreur : le dossier de sortie n'est pas vide : $SORTIE" >&2
    exit 1
fi
mkdir -p "$SORTIE"

# qgis_process demande des chemins absolus.
OCS_ABS="$(realpath "$OCS")"
COMMUNES_ABS="$(realpath "$COMMUNES")"
SORTIE_ABS="$(realpath "$SORTIE")"

TEMP="$(mktemp -d)"
nettoyer() {
    if [[ -n "${TEMP:-}" && -d "$TEMP" ]]; then
        rm -r -- "$TEMP"
    fi
}
trap nettoyer EXIT

# Pas de fenêtre : qgis_process tourne sans écran.
export QT_QPA_PLATFORM=offscreen

# Lance qgis_process ; n'affiche son journal que s'il échoue.
lancer() {
    if ! qgis_process run "$@" >"$TEMP/journal.txt" 2>&1; then
        cat "$TEMP/journal.txt" >&2
        echo "Erreur : qgis_process a échoué." >&2
        exit 1
    fi
}

echo "Étape 1/2 : intersection de $(basename "$OCS") avec les communes..."
lancer native:intersection \
    --INPUT="$OCS_ABS" \
    --OVERLAY="$COMMUNES_ABS" \
    --OVERLAY_FIELDS="$CHAMP_COMMUNE" \
    --OVERLAY_FIELDS="$CHAMP_NOM" \
    --OUTPUT="$TEMP/intersection.shp"

echo "Étape 2/2 : un shapefile par valeur de $CHAMP_COMMUNE..."
lancer native:splitvectorlayer \
    --INPUT="$TEMP/intersection.shp" \
    --FIELD="$CHAMP_COMMUNE" \
    --PREFIX_FIELD=1 \
    --FILE_TYPE="$TYPE_SORTIE" \
    --OUTPUT="$SORTIE_ABS"

NB_FICHIERS="$(find "$SORTIE_ABS" -maxdepth 1 -name '*.shp' | wc -l)"
echo "Terminé : $NB_FICHIERS shapefiles écrits dans $SORTIE"
