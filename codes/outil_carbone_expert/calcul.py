# -*- coding: utf-8 -*-
"""
calcul.py — les formules de l'outil : le seul endroit où l'on calcule des stocks de carbone.

Ce fichier ne lit aucun fichier et ne connaît ni la fenêtre ni les graphiques :
on peut donc l'essayer dans un terminal.

Formule (méthode ALDO) :
    stock d'une classe (tC) = surface (ha) × ( sol (tC/ha) + biomasse (tC/ha) )
    stock total (tC)        = somme des stocks de toutes les classes

Exemple dans un terminal (depuis le dossier codes/outil_carbone_expert/) :
    from referentiels import Referentiels
    from structures import Etat
    from calcul import calculer_bilan
    ref = Referentiels()
    etat = Etat("2019", "31004", "Ayguesvives", {"cultures": 100.0, "foret_feuillu": 10.0})
    bilan = calculer_bilan(etat, ref.coefficients_de("31004"), ref.classes)
    print(bilan.stock_total_tc)
"""

import config
from structures import Bilan, Ecart, LigneBilan, LigneEcart


def _part(valeur, total):
    """Part d'une valeur dans un total (entre 0 et 1) ; 0 si le total est nul."""
    return valeur / total if total > 0 else 0.0


def _verifier_etat(etat, classes):
    """Arrête le calcul si l'état contient une classe inconnue ou une surface négative.

    Ce n'est pas un contrôle du shapefile de l'utilisateur : c'est une protection
    contre une erreur de programmation (un code de classe mal écrit serait sinon ignoré en silence).
    """
    codes_connus = {classe.code for classe in classes}
    for code, surface in etat.surfaces_ha.items():
        if code not in codes_connus:
            raise ValueError(f"Classe inconnue dans l'état « {etat.nom} » : {code!r}")
        if surface < 0:
            raise ValueError(f"Surface négative dans l'état « {etat.nom} » pour la classe {code!r} : {surface}")
    if etat.non_classe_ha < 0:
        raise ValueError(f"Surface non classée négative dans l'état « {etat.nom} » : {etat.non_classe_ha}")


def calculer_bilan(etat, coefficients, classes):
    """Calcule le bilan carbone d'un état.

    etat          : un Etat (commune + surfaces par classe, en ha)
    coefficients  : {code_classe: Coefficient} de la commune, voir Referentiels.coefficients_de()
    classes       : la liste des Classe retenues, dans l'ordre d'affichage (Referentiels.classes)

    Renvoie un Bilan : une ligne par classe, puis une ligne « non classé » (0 tC/ha), puis les totaux.
    Une classe absente de etat.surfaces_ha compte pour 0 ha.
    """
    _verifier_etat(etat, classes)

    # 1) Une ligne par classe : on multiplie la surface par chaque coefficient.
    lignes = []
    for classe in classes:
        surface = etat.surfaces_ha.get(classe.code, 0.0)
        coefficient = coefficients[classe.code]
        stock_sol = surface * coefficient.sol
        stock_biomasse = surface * coefficient.biomasse
        lignes.append(LigneBilan(
            classe=classe.code,
            libelle=classe.libelle,
            surface_ha=surface,
            sol_tc_ha=coefficient.sol,
            biomasse_tc_ha=coefficient.biomasse,
            stock_sol_tc=stock_sol,
            stock_biomasse_tc=stock_biomasse,
            stock_total_tc=stock_sol + stock_biomasse,
        ))

    # 2) La ligne « non classé » : sa surface est visible, son stock est nul.
    lignes.append(LigneBilan(
        classe=config.CODE_NON_CLASSE,
        libelle=config.LIBELLE_NON_CLASSE,
        surface_ha=etat.non_classe_ha,
        sol_tc_ha=0.0,
        biomasse_tc_ha=0.0,
        stock_sol_tc=0.0,
        stock_biomasse_tc=0.0,
        stock_total_tc=0.0,
    ))

    # 3) Les totaux.
    surface_totale = sum(ligne.surface_ha for ligne in lignes)
    stock_sol = sum(ligne.stock_sol_tc for ligne in lignes)
    stock_biomasse = sum(ligne.stock_biomasse_tc for ligne in lignes)
    stock_total = sum(ligne.stock_total_tc for ligne in lignes)

    # 4) Les parts de chaque ligne dans la surface totale et dans le stock total.
    for ligne in lignes:
        ligne.part_surface = _part(ligne.surface_ha, surface_totale)
        ligne.part_stock = _part(ligne.stock_total_tc, stock_total)

    return Bilan(
        etat=etat,
        lignes=lignes,
        surface_totale_ha=surface_totale,
        stock_sol_tc=stock_sol,
        stock_biomasse_tc=stock_biomasse,
        stock_total_tc=stock_total,
        stock_moyen_tc_ha=_part(stock_total, surface_totale),
    )


def comparer(bilan_a, bilan_b):
    """Écart entre deux bilans d'une même commune : B moins A (exemple : 2022 moins 2019).

    Un écart négatif sur le stock signifie une perte de carbone entre A et B.
    """
    if bilan_a.etat.commune_insee != bilan_b.etat.commune_insee:
        raise ValueError("La comparaison n'a de sens que pour une même commune : "
                         f"{bilan_a.etat.commune_nom} et {bilan_b.etat.commune_nom}.")
    if len(bilan_a.lignes) != len(bilan_b.lignes):
        raise ValueError("Les deux bilans n'ont pas les mêmes classes.")

    lignes = []
    for ligne_a, ligne_b in zip(bilan_a.lignes, bilan_b.lignes):
        if ligne_a.classe != ligne_b.classe:
            raise ValueError(f"Classes différentes : {ligne_a.classe!r} et {ligne_b.classe!r}.")
        lignes.append(LigneEcart(
            classe=ligne_a.classe,
            libelle=ligne_a.libelle,
            delta_surface_ha=ligne_b.surface_ha - ligne_a.surface_ha,
            delta_stock_tc=ligne_b.stock_total_tc - ligne_a.stock_total_tc,
        ))

    return Ecart(
        bilan_a=bilan_a,
        bilan_b=bilan_b,
        lignes=lignes,
        delta_surface_totale_ha=bilan_b.surface_totale_ha - bilan_a.surface_totale_ha,
        delta_stock_total_tc=bilan_b.stock_total_tc - bilan_a.stock_total_tc,
    )
