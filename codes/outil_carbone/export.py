# -*- coding: utf-8 -*-
"""
export.py — enregistre les résultats : le tableau en CSV et les graphiques en PNG.

    ecrire_csv(chemin, bilans, ecart)           un fichier CSV : une ligne par état et par classe, puis les totaux
    ecrire_figures(dossier, figures, commune)   un PNG par graphique
    nom_propre(texte)                           « Saint-Orens-de-Gameville » -> « saint_orens_de_gameville »

Ce fichier ne connaît ni la fenêtre ni le calcul : il reçoit des objets Bilan, Ecart et Figure et les écrit.

Le CSV : séparateur « ; », décimale « . », encodage UTF-8 avec marque BOM (les accents s'affichent
correctement quand on l'ouvre directement dans Excel).
"""

import csv
import unicodedata
from pathlib import Path

import config

ENTETE_CSV = ["commune_insee", "commune", "etat", "classe", "libelle", "surface_ha", "sol_tc_ha",
              "biomasse_tc_ha", "stock_sol_tc", "stock_biomasse_tc", "stock_total_tc",
              "part_surface", "part_stock"]


def nom_propre(texte):
    """Texte utilisable dans un nom de fichier : minuscules, sans accents, underscores."""
    sans_accents = "".join(c for c in unicodedata.normalize("NFD", texte) if unicodedata.category(c) != "Mn")
    propre = "".join(c if c.isalnum() else "_" for c in sans_accents.lower())
    return "_".join(partie for partie in propre.split("_") if partie)


def _nombre(valeur):
    """Nombre -> texte pour le CSV, sans arrondi caché (jusqu'à 6 décimales, sans zéros inutiles)."""
    return f"{valeur:.6f}".rstrip("0").rstrip(".") or "0"


def _lignes_csv(bilans, ecart):
    """Toutes les lignes du CSV, sous forme de listes de textes."""
    lignes = []
    for bilan in bilans:
        etat = bilan.etat
        base = [etat.commune_insee, etat.commune_nom, etat.nom]
        for ligne in bilan.lignes:
            lignes.append(base + [ligne.classe, ligne.libelle, _nombre(ligne.surface_ha), _nombre(ligne.sol_tc_ha),
                                  _nombre(ligne.biomasse_tc_ha), _nombre(ligne.stock_sol_tc),
                                  _nombre(ligne.stock_biomasse_tc), _nombre(ligne.stock_total_tc),
                                  _nombre(ligne.part_surface), _nombre(ligne.part_stock)])
        lignes.append(base + ["total", "Total", _nombre(bilan.surface_totale_ha), "", "",
                              _nombre(bilan.stock_sol_tc), _nombre(bilan.stock_biomasse_tc),
                              _nombre(bilan.stock_total_tc), "", ""])
    if ecart is not None:
        etat_a, etat_b = ecart.bilan_a.etat, ecart.bilan_b.etat
        base = [etat_a.commune_insee, etat_a.commune_nom, f"ecart ({etat_b.nom} moins {etat_a.nom})"]
        for ligne in ecart.lignes:  # surface_ha et stock_total_tc contiennent ici les écarts
            lignes.append(base + [ligne.classe, ligne.libelle, _nombre(ligne.delta_surface_ha), "", "", "", "",
                                  _nombre(ligne.delta_stock_tc), "", ""])
        lignes.append(base + ["total", "Total", _nombre(ecart.delta_surface_totale_ha), "", "", "", "",
                              _nombre(ecart.delta_stock_total_tc), "", ""])
    return lignes


def ecrire_csv(chemin, bilans, ecart=None):
    """Écrit le tableau complet des résultats (un ou deux états, plus l'écart s'il existe)."""
    with open(chemin, "w", newline="", encoding="utf-8-sig") as fichier:
        ecrivain = csv.writer(fichier, delimiter=config.SEPARATEUR_CSV)
        ecrivain.writerow(ENTETE_CSV)
        ecrivain.writerows(_lignes_csv(bilans, ecart))


def ecrire_figures(dossier, figures, commune):
    """Enregistre chaque figure en PNG dans le dossier et renvoie la liste des fichiers écrits.

    figures : liste de (nom_court, Figure) ; commune : un objet Commune (avec .insee et .nom)
    Les fichiers s'appellent <insee>_<commune>_<nom_court>.png.
    """
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    prefixe = f"{commune.insee}_{nom_propre(commune.nom)}"
    chemins = []
    for nom_court, figure in figures:
        chemin = dossier / f"{prefixe}_{nom_court}.png"
        figure.savefig(chemin, dpi=config.DPI_EXPORT_PNG, facecolor=config.COULEUR_FOND)
        chemins.append(chemin)
    return chemins
