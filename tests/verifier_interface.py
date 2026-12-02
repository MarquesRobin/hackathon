# -*- coding: utf-8 -*-
"""
verifier_interface.py — vérifie l'écran d'entrée et la fenêtre (interface_entree.py, interface_principale.py).

La fenêtre est fabriquée sans s'afficher (mode « offscreen » de Qt) et pilotée par le programme :
on choisit la commune, on clique sur les boutons, on lit ce qui est affiché.

Partie 1 : recherche d'une commune (accents, tirets, code INSEE).
Partie 2 : parcours complet avec deux shapefiles (Lacroix-Falgarde, 2019 et 2022).
           Ignorée si les dossiers donnees/traitees/ocsge_2019 et ocsge_2022 n'existent pas.
Partie 3 : saisie à la main avec un seul état (Ayguesvives).
Partie 4 : messages d'erreur.

Lancement :
    conda activate env_carbone
    python tests/verifier_interface.py
"""

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")  # pas de vraie fenêtre

# On ajoute le dossier de l'outil à la liste où Python cherche les modules.
RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "codes" / "outil_carbone"))

from PyQt5.QtWidgets import QApplication              # noqa: E402

import config                                          # noqa: E402
from calcul import calculer_bilan                      # noqa: E402
from interface_entree import normaliser                # noqa: E402
from interface_principale import FenetrePrincipale, fr  # noqa: E402
from referentiels import Referentiels                  # noqa: E402
from source_shapefile import lire_shapefile            # noqa: E402

TOLERANCE_HA = 5e-5   # la grille arrondit les surfaces à 0,0001 ha
TOLERANCE_TC = 0.05

nb_echecs = 0


def verifier(condition, message):
    """Affiche OK ou ECHEC et compte les échecs."""
    global nb_echecs
    if condition:
        print(f"  OK     {message}")
    else:
        nb_echecs += 1
        print(f"  ECHEC  {message}")


def proche(a, b, tolerance=TOLERANCE_TC):
    return abs(a - b) <= tolerance


# ---------------------------------------------------------------------------
# Partie 1 : recherche d'une commune
# ---------------------------------------------------------------------------
def partie_recherche(ecran):
    print("Partie 1 : recherche d'une commune")
    verifier(normaliser("Saint-Orens-de-Gameville") == "saint orens de gameville", "normaliser : tirets")
    verifier(normaliser("Espanès") == "espanes", "normaliser : accents")
    verifier(normaliser("L'Union") == "l union", "normaliser : apostrophe")

    selecteur = ecran.selecteur
    verifier(selecteur.suggestions("espanes") == ["Espanès (31171)"], "« espanes » (sans accent) trouve Espanès")
    verifier(selecteur.suggestions("31171") == ["Espanès (31171)"], "« 31171 » (code INSEE) trouve Espanès")
    verifier(selecteur.suggestions("lacroix falgarde") == ["Lacroix-Falgarde (31259)"],
             "« lacroix falgarde » trouve Lacroix-Falgarde")
    verifier("Saint-Orens-de-Gameville (31506)" in selecteur.suggestions("saint orens"),
             "« saint orens » propose Saint-Orens-de-Gameville")
    suggestions = selecteur.suggestions("toulouse")
    verifier(suggestions[0].startswith("Toulouse (") , "« toulouse » : les noms qui commencent par le texte passent en premier")
    verifier(len(selecteur.suggestions("a")) == 30, "au plus 30 suggestions")
    verifier(selecteur.suggestions("") == [] and selecteur.suggestions("zzzzzz") == [], "texte vide ou inconnu : aucune suggestion")

    selecteur.choisir("31171")
    verifier(selecteur.commune().nom == "Espanès", "choisir(31171) donne la commune Espanès")
    selecteur.champ.textEdited.emit("Esp")  # l'utilisateur modifie le texte
    verifier(selecteur.commune() is None, "modifier le texte fait oublier la commune choisie")


# ---------------------------------------------------------------------------
# Partie 2 : parcours complet avec deux shapefiles
# ---------------------------------------------------------------------------
def partie_parcours(ref, fenetre, messages):
    print("Partie 2 : parcours complet, deux shapefiles (Lacroix-Falgarde, 2019 et 2022)")
    chemins = {annee: config.DOSSIER_TRAITEES / f"ocsge_{annee}" / "insee_31259.shp" for annee in ("2019", "2022")}
    if not all(chemin.exists() for chemin in chemins.values()):
        print("  ignorée : fichiers ocsge_2019 et ocsge_2022 absents (lancer codes/decouper_ocsge_par_commune.sh)")
        return

    ecran = fenetre.ecran_entree
    ecran.selecteur.champ.setText("")
    ecran.selecteur._commune = None  # on repart sans commune choisie

    # Sans commune : message d'erreur, rien n'est calculé.
    messages.clear()
    ecran.bouton_bilan.click()
    verifier(messages == ["Choisir d'abord une commune."] and fenetre.bilans == [],
             "sans commune, « Calculer le bilan » prévient et ne calcule rien")
    messages.clear()
    ecran.panneau_1.definir_shapefile(chemins["2019"])
    ecran.panneau_1.bouton_calculer.click()
    verifier(messages == ["Choisir d'abord une commune."], "sans commune, « Calculer les surfaces » prévient")

    # État 1 : le shapefile 2019 remplit la grille.
    ecran.selecteur.choisir("31259")
    commune = ecran.commune()
    verifier(commune.nom == "Lacroix-Falgarde", "la commune choisie est Lacroix-Falgarde")
    messages.clear()
    ecran.panneau_1.bouton_calculer.click()
    direct_2019 = lire_shapefile(chemins["2019"], commune, ref.correspondance, nom_etat="2019")
    verifier(messages == [], "« Calculer les surfaces » (2019) ne signale aucune erreur")
    ecart_grille = max(abs(ecran.panneau_1.champ_de(c.code).value() - direct_2019.surfaces_ha.get(c.code, 0.0))
                       for c in ref.classes)
    verifier(ecart_grille <= TOLERANCE_HA, f"la grille 2019 égale les surfaces du shapefile (écart max {ecart_grille:.1e} ha)")
    total_direct = sum(direct_2019.surfaces_ha.values()) + direct_2019.non_classe_ha
    verifier(proche(ecran.panneau_1.total_ha(), total_direct, 1e-3),
             f"le total de la grille 2019 vaut {total_direct:.2f} ha")
    parts = ecran.panneau_1.parts_camembert()
    forets = direct_2019.surfaces_ha["foret_feuillu"] + direct_2019.surfaces_ha["foret_mixte"]
    verifier(proche(sum(parts.values()), total_direct, 1e-3) and proche(parts["Forêts"], forets, 2 * TOLERANCE_HA),
             f"le camembert regroupe la grille en 6 parts : Forêts = feuillus + mixte = {fr(forets, 2)} ha")
    verifier(len(ecran.panneau_1.figure_camembert.axes) == 2,
             "le camembert est dessiné sous la grille (camembert + légende)")

    # État 2 : facultatif, décoché au départ, puis coché avec le shapefile 2022.
    verifier(not ecran.panneau_2.est_utilise(), "l'état 2 est décoché au départ")
    ecran.panneau_2.setChecked(True)
    ecran.panneau_2.definir_shapefile(chemins["2022"])
    ecran.panneau_2.bouton_calculer.click()
    direct_2022 = lire_shapefile(chemins["2022"], commune, ref.correspondance, nom_etat="2022")
    verifier(ecran.panneau_2.est_utilise() and len(ecran.etats()) == 2, "l'état 2 coché est pris en compte")

    # Calcul du bilan : même résultat que calcul.py appelé directement.
    ecran.bouton_bilan.click()
    coefficients = ref.coefficients_de("31259")
    attendu_1 = calculer_bilan(direct_2019, coefficients, ref.classes)
    attendu_2 = calculer_bilan(direct_2022, coefficients, ref.classes)
    verifier(messages == [] and len(fenetre.bilans) == 2, "deux bilans calculés, sans message d'erreur")
    verifier(proche(fenetre.bilans[0].stock_total_tc, attendu_1.stock_total_tc),
             f"stock 2019 = {fr(attendu_1.stock_total_tc)} tC")
    verifier(proche(fenetre.bilans[1].stock_total_tc, attendu_2.stock_total_tc),
             f"stock 2022 = {fr(attendu_2.stock_total_tc)} tC")
    verifier(fenetre.ecart is not None
             and proche(fenetre.ecart.delta_stock_total_tc, attendu_2.stock_total_tc - attendu_1.stock_total_tc),
             f"écart = {fr(attendu_2.stock_total_tc - attendu_1.stock_total_tc, 1, True)} tC")
    resultats = fenetre.ecran_resultats
    verifier("Lacroix-Falgarde (31259)" in resultats.titre.text() and "Écart\nStock (tC)" in resultats.entetes
             and resultats.lignes[-1][0] == "Total",
             "l'onglet des résultats cite la commune, l'écart et la ligne « Total »")
    verifier(fenetre.onglets.currentWidget() is resultats, "la fenêtre bascule sur l'onglet des résultats")

    # L'utilisateur corrige la grille : +10 ha de cultures dans l'état 1.
    cultures = ecran.panneau_1.champ_de("cultures")
    agricole_avant = ecran.panneau_1.parts_camembert()["Cultures, vergers et vignes"]
    cultures.setValue(cultures.value() + 10.0)
    verifier(proche(ecran.panneau_1.parts_camembert()["Cultures, vergers et vignes"], agricole_avant + 10.0, 1e-3),
             "le camembert suit la modification de la grille (+10 ha dans « Cultures, vergers et vignes »)")
    verifier(proche(ecran.panneau_1.total_ha(), total_direct + 10.0, 1e-3), "le total de la grille suit la modification")
    ecran.bouton_bilan.click()
    attendu_modifie = attendu_1.stock_total_tc + 10.0 * coefficients["cultures"].total
    verifier(proche(fenetre.bilans[0].stock_total_tc, attendu_modifie),
             f"+10 ha de cultures ajoutent {fr(10 * coefficients['cultures'].total)} tC au stock de l'état 1")

    # Vider la grille repasse en saisie à la main.
    ecran.panneau_1.vider()
    verifier(ecran.panneau_1.total_ha() == 0.0 and ecran.etats()[0].source == "saisie",
             "« Vider la grille » remet tout à zéro et la source devient « saisie »")
    verifier(all(ha == 0.0 for ha in ecran.panneau_1.parts_camembert().values())
             and len(ecran.panneau_1.figure_camembert.axes) == 0
             and "Aucune surface" in ecran.panneau_1.figure_camembert.texts[0].get_text(),
             "grille vide : le camembert affiche un message au lieu d'un disque vide")


# ---------------------------------------------------------------------------
# Partie 3 : saisie à la main, un seul état
# ---------------------------------------------------------------------------
def partie_saisie(fenetre, messages):
    print("Partie 3 : saisie à la main avec un seul état (Ayguesvives)")
    ecran = fenetre.ecran_entree
    ecran.selecteur.choisir("31004")
    ecran.panneau_2.setChecked(False)
    ecran.panneau_1.vider()
    ecran.panneau_1.champ_nom.setText("Scénario test")
    for code, surface in {"cultures": 100.0, "foret_feuillu": 10.0, "artif_impermeabilise": 20.0,
                          "prairie_herbacee": 5.0}.items():
        ecran.panneau_1.champ_de(code).setValue(surface)
    verifier(proche(ecran.panneau_1.total_ha(), 135.0, 1e-6), "le total de la grille vaut 135 ha")

    messages.clear()
    ecran.bouton_bilan.click()
    verifier(messages == [] and len(fenetre.bilans) == 1 and fenetre.ecart is None,
             "un seul état : un bilan et pas d'écart")
    verifier(proche(fenetre.bilans[0].stock_total_tc, 7095.5), "stock total = 7 095,5 tC (calculé à la main)")
    verifier("Scénario test" in fenetre.ecran_resultats.entetes[1] and "Écart" not in " ".join(fenetre.ecran_resultats.entetes),
             "le tableau porte le nom de l'état et, avec un seul état, aucune colonne d'écart")
    verifier(fenetre.bilans[0].etat.commune_nom == "Ayguesvives", "l'état porte la commune Ayguesvives")


# ---------------------------------------------------------------------------
# Partie 4 : messages d'erreur
# ---------------------------------------------------------------------------
def partie_erreurs(fenetre, messages):
    print("Partie 4 : messages d'erreur")
    ecran = fenetre.ecran_entree
    ecran.selecteur.choisir("31004")
    messages.clear()
    ecran.panneau_1.definir_shapefile("/chemin/qui/n/existe/pas.shp")
    ecran.panneau_1.bouton_calculer.click()
    verifier(len(messages) == 1 and messages[0].startswith("Impossible de lire le shapefile « pas.shp »"),
             "un shapefile introuvable donne un message, sans faire planter la fenêtre")
    verifier(fr(39659.5) == "39 659,5" and fr(-60.1, 1, True) == "-60,1" and fr(3.25, 2, True) == "+3,25",
             "fr() met les nombres à la française")


# ---------------------------------------------------------------------------
def main():
    application = QApplication([])  # noqa: F841  (doit rester en vie pendant les tests)
    ref = Referentiels()
    fenetre = FenetrePrincipale(ref)
    messages = []
    fenetre.signaler = messages.append  # les messages sont notés au lieu d'ouvrir une boîte de dialogue

    partie_recherche(fenetre.ecran_entree)
    print()
    partie_parcours(ref, fenetre, messages)
    print()
    partie_saisie(fenetre, messages)
    print()
    partie_erreurs(fenetre, messages)
    print()
    if nb_echecs:
        print(f"{nb_echecs} échec(s).")
        sys.exit(1)
    print("Tous les contrôles sont passés.")


if __name__ == "__main__":
    main()
