# -*- coding: utf-8 -*-
"""
verifier_calcul.py — vérifie le cœur de calcul (referentiels.py et calcul.py).

Partie 1 : exemples calculés à la main (Ayguesvives et Espanès), comparaison de deux états,
           cas d'erreur.
Partie 2 : comparaison avec les totaux ALDO de l'Excel, pour toutes les communes
           (ignorée si l'Excel ou openpyxl est absent).

Lancement :
    conda activate env_carbone
    python tests/verifier_calcul.py
"""

import sys
from pathlib import Path

# On ajoute le dossier de l'outil à la liste où Python cherche les modules.
RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "codes" / "outil_carbone"))

import config                                           # noqa: E402
from calcul import calculer_bilan, comparer            # noqa: E402
from referentiels import CommuneIntrouvable, Referentiels  # noqa: E402
from structures import Etat                            # noqa: E402

TOLERANCE_ALDO_TC = 0.05  # écart accepté avec ALDO (les coefficients du CSV sont arrondis à 6 décimales)

nb_echecs = 0


def verifier(condition, message):
    """Affiche OK ou ECHEC et compte les échecs."""
    global nb_echecs
    if condition:
        print(f"  OK     {message}")
    else:
        nb_echecs += 1
        print(f"  ECHEC  {message}")


def proche(a, b, tolerance=1e-6):
    return abs(a - b) <= tolerance


def leve(exception, fonction):
    """Vrai si fonction() lève bien l'exception attendue."""
    try:
        fonction()
    except exception:
        return True
    except Exception:
        return False
    return False


# ---------------------------------------------------------------------------
# Partie 1 : exemples calculés à la main
# ---------------------------------------------------------------------------
def partie_exemples(ref):
    print("Partie 1 : exemples calculés à la main")
    surfaces = {"cultures": 100.0, "foret_feuillu": 10.0, "artif_impermeabilise": 20.0, "prairie_herbacee": 5.0}

    # Ayguesvives (31004), valeurs de référence (tC/ha, sol + biomasse) :
    #   cultures 43 + 0 | forêt de feuillus 83 + 109,05 | imperméabilisé 30 + 0 | prairie herbacée 55 + 0
    coefficients = ref.coefficients_de("31004")
    etat = Etat("exemple", "31004", "Ayguesvives", dict(surfaces), non_classe_ha=3.0)
    bilan = calculer_bilan(etat, coefficients, ref.classes)
    verifier(proche(bilan.ligne("cultures").stock_total_tc, 4300.0), "Ayguesvives : cultures = 100 x 43 = 4300 tC")
    verifier(proche(bilan.ligne("foret_feuillu").stock_total_tc, 1920.5),
             "Ayguesvives : forêt de feuillus = 10 x (83 + 109,05) = 1920,5 tC")
    verifier(proche(bilan.ligne("artif_impermeabilise").stock_total_tc, 600.0),
             "Ayguesvives : imperméabilisé = 20 x 30 = 600 tC")
    verifier(proche(bilan.ligne("prairie_herbacee").stock_total_tc, 275.0),
             "Ayguesvives : prairie herbacée = 5 x 55 = 275 tC")
    verifier(proche(bilan.stock_total_tc, 7095.5), "Ayguesvives : stock total = 7095,5 tC")
    verifier(proche(bilan.stock_sol_tc, 6005.0), "Ayguesvives : dont sol = 6005 tC")
    verifier(proche(bilan.stock_biomasse_tc, 1090.5), "Ayguesvives : dont biomasse = 1090,5 tC")
    verifier(proche(bilan.surface_totale_ha, 138.0), "Ayguesvives : surface totale = 138 ha (dont 3 ha non classés)")
    verifier(proche(bilan.ligne("non_classe").surface_ha, 3.0) and bilan.ligne("non_classe").stock_total_tc == 0.0,
             "Ayguesvives : la ligne non classé affiche 3 ha et 0 tC")
    verifier(proche(bilan.stock_moyen_tc_ha, 7095.5 / 138.0), "Ayguesvives : stock moyen = 7095,5 / 138 tC/ha")
    verifier(proche(sum(l.part_surface for l in bilan.lignes), 1.0), "Ayguesvives : les parts de surface font 1")
    verifier(proche(sum(l.part_stock for l in bilan.lignes), 1.0), "Ayguesvives : les parts de stock font 1")
    verifier(len(bilan.lignes) == len(ref.classes) + 1, "Ayguesvives : 12 classes + la ligne non classé")

    # Espanès (31171) : sol plus faible (cultures 39, forêt 68, prairie 63)
    etat_e = Etat("exemple", "31171", "Espanès", dict(surfaces), non_classe_ha=3.0)
    bilan_e = calculer_bilan(etat_e, ref.coefficients_de("31171"), ref.classes)
    verifier(proche(bilan_e.ligne("cultures").stock_total_tc, 3900.0), "Espanès : cultures = 100 x 39 = 3900 tC")
    verifier(proche(bilan_e.ligne("foret_feuillu").stock_total_tc, 1770.5),
             "Espanès : forêt de feuillus = 10 x (68 + 109,05) = 1770,5 tC")
    verifier(proche(bilan_e.stock_total_tc, 6585.5), "Espanès : stock total = 6585,5 tC")

    # Comparaison : 10 ha de cultures deviennent imperméabilisés (cultures 43 -> imperméabilisé 30)
    surfaces_b = dict(surfaces, cultures=90.0, artif_impermeabilise=30.0)
    bilan_b = calculer_bilan(Etat("après", "31004", "Ayguesvives", surfaces_b, non_classe_ha=3.0),
                             coefficients, ref.classes)
    ecart = comparer(bilan, bilan_b)
    par_classe = {ligne.classe: ligne for ligne in ecart.lignes}
    verifier(proche(par_classe["cultures"].delta_surface_ha, -10.0)
             and proche(par_classe["cultures"].delta_stock_tc, -430.0), "Écart : cultures -10 ha et -430 tC")
    verifier(proche(par_classe["artif_impermeabilise"].delta_surface_ha, 10.0)
             and proche(par_classe["artif_impermeabilise"].delta_stock_tc, 300.0),
             "Écart : imperméabilisé +10 ha et +300 tC")
    verifier(proche(ecart.delta_stock_total_tc, -130.0), "Écart : total = -130 tC (perte de carbone)")
    verifier(proche(ecart.delta_surface_totale_ha, 0.0), "Écart : la surface totale ne change pas")

    # État vide : aucune division par zéro
    bilan_vide = calculer_bilan(Etat("vide", "31004", "Ayguesvives"), coefficients, ref.classes)
    verifier(bilan_vide.stock_total_tc == 0.0 and bilan_vide.stock_moyen_tc_ha == 0.0
             and all(l.part_surface == 0.0 and l.part_stock == 0.0 for l in bilan_vide.lignes),
             "État vide : tout vaut 0, sans division par zéro")

    # Cas d'erreur
    verifier(leve(ValueError, lambda: calculer_bilan(
        Etat("x", "31004", "Ayguesvives", {"cultures": -1.0}), coefficients, ref.classes)),
        "Une surface négative est refusée")
    verifier(leve(ValueError, lambda: calculer_bilan(
        Etat("x", "31004", "Ayguesvives", {"classe_inventee": 1.0}), coefficients, ref.classes)),
        "Une classe inconnue est refusée")
    verifier(leve(ValueError, lambda: comparer(bilan, bilan_e)),
             "Comparer deux communes différentes est refusé")
    verifier(leve(CommuneIntrouvable, lambda: ref.coefficients_de("99999")),
             "Une commune absente de la table ALDO lève CommuneIntrouvable")


# ---------------------------------------------------------------------------
# Partie 2 : comparaison avec les totaux ALDO
# ---------------------------------------------------------------------------
def nombre(valeur):
    """Case de l'Excel -> nombre (les nombres y sont souvent stockés comme du texte)."""
    texte = "" if valeur is None else str(valeur).strip().replace(",", ".")
    return float(texte) if texte != "" else 0.0


def partie_aldo(ref):
    print("Partie 2 : comparaison avec les totaux ALDO de l'Excel (stock_total_tC)")
    try:
        import openpyxl
    except ImportError:
        print("  ignorée : openpyxl n'est pas installé")
        return
    if not config.FICHIER_EXCEL_ALDO.exists():
        print(f"  ignorée : Excel introuvable ({config.FICHIER_EXCEL_ALDO.name})")
        return

    print("  lecture de l'Excel (une minute environ)...")
    classeur = openpyxl.load_workbook(config.FICHIER_EXCEL_ALDO, read_only=True, data_only=True)
    lignes = classeur[config.FEUILLE_STOCKS].iter_rows(values_only=True)
    entete = [str(case).strip() if case is not None else None for case in next(lignes)]
    position = {nom: i for i, nom in enumerate(entete) if nom}

    # Les deux classes de sols artificiels ne sont pas comparables : dans l'Excel, ALDO affiche
    # pour chacune la surface artificielle totale et la répartit à 80 / 20 en interne.
    non_comparables = {"artif_impermeabilise", "artif_arbustif"}
    testees = [(code, nom) for code, nom, _libelle, _type in config.CLASSES_RETENUES
               if code not in non_comparables]
    ecart_max = {code: 0.0 for code, _ in testees}
    nb_hors_tolerance = {code: 0 for code, _ in testees}
    nb_communes = 0

    for ligne in lignes:
        brut = ligne[position["insee"]]
        if brut is None:
            continue
        insee = (str(int(brut)) if isinstance(brut, (int, float)) else str(brut).strip()).zfill(5)
        surfaces = {code: nombre(ligne[position[f"{nom}_surface_ha"]]) for code, nom in testees}
        bilan = calculer_bilan(Etat("aldo", insee, "", surfaces), ref.coefficients_de(insee), ref.classes)
        nb_communes += 1
        for code, nom in testees:
            attendu = nombre(ligne[position[f"{nom}_stock_total_tC"]])
            ecart = abs(bilan.ligne(code).stock_total_tc - attendu)
            ecart_max[code] = max(ecart_max[code], ecart)
            if ecart > TOLERANCE_ALDO_TC:
                nb_hors_tolerance[code] += 1
    classeur.close()

    print(f"  {nb_communes} communes comparées, {len(testees)} classes chacune "
          f"(tolérance {TOLERANCE_ALDO_TC} tC)")
    for code, _nom in testees:
        print(f"    {code:20s} écart maximum : {ecart_max[code]:.6f} tC")
    verifier(nb_communes == len(ref.communes), "Toutes les communes du référentiel sont dans l'Excel")
    verifier(sum(nb_hors_tolerance.values()) == 0,
             "Aucun écart au-delà de la tolérance sur les 10 classes comparables")


# ---------------------------------------------------------------------------
def main():
    ref = Referentiels()
    print(f"Référentiels chargés : {len(ref.classes)} classes, {len(ref.correspondance)} couples CS x US "
          f"rattachés à une classe, {len(ref.communes)} communes\n")
    partie_exemples(ref)
    print()
    partie_aldo(ref)
    print()
    if nb_echecs:
        print(f"{nb_echecs} échec(s).")
        sys.exit(1)
    print("Tous les contrôles sont passés.")


if __name__ == "__main__":
    main()
