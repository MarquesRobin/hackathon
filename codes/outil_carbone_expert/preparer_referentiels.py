# -*- coding: utf-8 -*-
"""
preparer_referentiels.py — à lancer UNE SEULE FOIS (et si ALDO publie une nouvelle version).

Lit l'Excel ALDO et écrit 3 petits CSV dans donnees/traitees/ :
  - classes_aldo.csv          : dictionnaire des classes (noms complets <-> codes normalisés)
  - correspondance_cs_us.csv  : classe ALDO de chaque couple (couverture CS, usage US)
  - coefficients_communes.csv : stocks de référence (tC/ha) de chaque commune et de chaque classe

L'outil ne lit ensuite que ces CSV : c'est plus rapide, et openpyxl n'est plus nécessaire.

Lancement :
    conda activate env_carbone
    python codes/outil_carbone_expert/preparer_referentiels.py
"""

import csv
import sys

import openpyxl

import config


# ---------------------------------------------------------------------------
# Petites fonctions utilitaires
# ---------------------------------------------------------------------------
def texte_propre(valeur):
    """Texte sans espaces autour ; chaîne vide si la case est vide."""
    if valeur is None:
        return ""
    return str(valeur).strip()


def en_nombre(valeur):
    """Convertit une case de l'Excel en nombre ; None si la case est vide ou illisible.

    Dans l'Excel ALDO, beaucoup de nombres sont stockés comme du texte ("16494.858").
    """
    texte = texte_propre(valeur).replace(",", ".")
    if texte == "":
        return None
    try:
        return float(texte)
    except ValueError:
        return None


def code_insee(valeur):
    """Code INSEE sur 5 caractères.

    L'Excel stocke parfois un nombre : 1001 pour l'Ain (01001). La Corse a des lettres (2A004).
    """
    if isinstance(valeur, float) and valeur.is_integer():
        valeur = int(valeur)
    texte = texte_propre(valeur)
    return texte.zfill(5) if texte else ""


def formater(nombre):
    """Nombre -> texte pour le CSV : 6 décimales au plus, sans zéros inutiles ; vide si absent."""
    if nombre is None:
        return ""
    return f"{nombre:.6f}".rstrip("0").rstrip(".") or "0"


def lire_case(ligne, indice):
    """Contenu d'une case ; None si la ligne est plus courte que prévu."""
    return ligne[indice] if indice < len(ligne) else None


def ecrire_csv(chemin, entete, lignes):
    """Écrit un CSV (séparateur et encodage définis dans config.py)."""
    with open(chemin, "w", newline="", encoding=config.ENCODAGE_CSV) as fichier:
        ecrivain = csv.writer(fichier, delimiter=config.SEPARATEUR_CSV)
        ecrivain.writerow(entete)
        ecrivain.writerows(lignes)


# ---------------------------------------------------------------------------
# Noms de colonnes de l'Excel
# ---------------------------------------------------------------------------
def colonne_sol(nom):
    """Exemple : 'forêt feuillu' -> 'forêt feuillu_sol_stock_de_reference_tC_ha-1'."""
    return f"{nom}_sol{config.SUFFIXE_STOCKS}"


def colonnes_biomasse(nom, type_classe):
    """Colonnes de biomasse d'une classe : une seule, ou trois pour les forêts."""
    if type_classe == config.TYPE_FORET:
        return [f"{nom}_{partie}{config.SUFFIXE_STOCKS}" for partie in config.PARTIES_BIOMASSE_FORET]
    return [f"{nom}_biomasse{config.SUFFIXE_STOCKS}"]


def nom_table_cs_us(nom):
    """Nom de la classe tel qu'écrit dans la table CS x US : espaces -> points, suffixe '.1'."""
    return nom.replace(" ", ".") + config.SUFFIXE_CORRESPONDANCE


# ---------------------------------------------------------------------------
# Étape 1 : le dictionnaire des classes
# ---------------------------------------------------------------------------
def ecrire_classes():
    """Écrit classes_aldo.csv. Renvoie le nombre de lignes écrites."""
    entete = ["code", "libelle", "statut", "nom_excel_stocks", "nom_table_cs_us", "colonnes_biomasse"]
    lignes = []
    for statut, liste in (("retenue", config.CLASSES_RETENUES), ("exclue", config.CLASSES_EXCLUES)):
        for code, nom, libelle, type_classe in liste:
            lignes.append([
                code,
                libelle,
                statut,
                colonne_sol(nom),
                nom_table_cs_us(nom),
                "|".join(colonnes_biomasse(nom, type_classe)),
            ])
    lignes.append([config.CODE_NON_CLASSE, config.LIBELLE_NON_CLASSE, "sans_stock", "", "", ""])
    ecrire_csv(config.FICHIER_CLASSES, entete, lignes)
    return len(lignes)


# ---------------------------------------------------------------------------
# Étape 2 : la table (CS x US) -> classe
# ---------------------------------------------------------------------------
def ecrire_correspondance(classeur):
    """Écrit correspondance_cs_us.csv. Renvoie un dictionnaire de statistiques."""
    lignes_excel = list(classeur[config.FEUILLE_CORRESPONDANCE].iter_rows(values_only=True))
    codes_us = [texte_propre(us) for us in lignes_excel[0][1:]]  # US1.1, US1.2, ...

    # Nom écrit dans la table -> code normalisé (None si la classe est exclue)
    nom_vers_code = {}
    for code, nom, _libelle, _type in config.CLASSES_RETENUES:
        nom_vers_code[nom_table_cs_us(nom)] = code
    for _code, nom, _libelle, _type in config.CLASSES_EXCLUES:
        nom_vers_code[nom_table_cs_us(nom)] = None

    sortie = []
    par_classe = {}
    nb_vides = 0
    nb_exclues = 0
    nb_couvertures = 0
    for ligne in lignes_excel[1:]:
        cs = texte_propre(lire_case(ligne, 0))
        if cs == "":
            continue
        nb_couvertures += 1
        for j, us in enumerate(codes_us):
            valeur = texte_propre(lire_case(ligne, j + 1))
            if valeur == "":
                classe = ""
                nb_vides += 1
            elif valeur in nom_vers_code:
                classe = nom_vers_code[valeur] or ""
                if classe == "":
                    nb_exclues += 1
                else:
                    par_classe[classe] = par_classe.get(classe, 0) + 1
            else:
                # On préfère s'arrêter plutôt que de ranger une surface dans la mauvaise classe.
                sys.exit(f"Classe inconnue dans la table CS x US : {valeur!r} (ligne {cs}, colonne {us}).\n"
                         "Ajouter cette classe dans config.py (CLASSES_RETENUES ou CLASSES_EXCLUES).")
            sortie.append([cs, us, classe])

    ecrire_csv(config.FICHIER_CORRESPONDANCE, ["cs", "us", "classe"], sortie)
    return {
        "couvertures": nb_couvertures,
        "usages": len(codes_us),
        "couples": len(sortie),
        "vides": nb_vides,
        "exclues": nb_exclues,
        "par_classe": par_classe,
    }


# ---------------------------------------------------------------------------
# Étape 3 : les coefficients (tC/ha) de chaque commune
# ---------------------------------------------------------------------------
def ecrire_coefficients(classeur):
    """Écrit coefficients_communes.csv. Renvoie un dictionnaire de statistiques."""
    lignes_excel = classeur[config.FEUILLE_STOCKS].iter_rows(values_only=True)
    entete_excel = next(lignes_excel)
    position = {texte_propre(nom): i for i, nom in enumerate(entete_excel) if nom is not None}

    # Toutes les colonnes dont on a besoin doivent exister, sinon on s'arrête.
    besoins = ["insee", "nom"]
    for _code, nom, _libelle, type_classe in config.CLASSES_RETENUES:
        besoins.append(colonne_sol(nom))
        besoins.extend(colonnes_biomasse(nom, type_classe))
    manquantes = [colonne for colonne in besoins if colonne not in position]
    if manquantes:
        sys.exit("Colonnes introuvables dans la feuille " + config.FEUILLE_STOCKS + " :\n  "
                 + "\n  ".join(manquantes))

    entete_csv = ["insee", "nom"]
    for code, *_ in config.CLASSES_RETENUES:
        entete_csv += [f"{code}_sol", f"{code}_biomasse"]

    sortie = []
    deja_vus = set()
    nb_doublons = 0
    nb_manquantes = 0
    for ligne in lignes_excel:
        insee = code_insee(lire_case(ligne, position["insee"]))
        if insee == "":
            continue  # ligne vide
        if insee in deja_vus:
            nb_doublons += 1
            continue
        deja_vus.add(insee)

        resultat = [insee, texte_propre(lire_case(ligne, position["nom"]))]
        for _code, nom, _libelle, type_classe in config.CLASSES_RETENUES:
            sol = en_nombre(lire_case(ligne, position[colonne_sol(nom)]))
            parties = [en_nombre(lire_case(ligne, position[c])) for c in colonnes_biomasse(nom, type_classe)]
            if all(p is None for p in parties):
                biomasse = None
            else:
                biomasse = sum(p for p in parties if p is not None)  # forêts : vivante + morte + litière
            if sol is None or biomasse is None:
                nb_manquantes += 1
            resultat += [formater(sol), formater(biomasse)]
        sortie.append(resultat)

    sortie.sort(key=lambda ligne_csv: ligne_csv[0])
    ecrire_csv(config.FICHIER_COEFFICIENTS, entete_csv, sortie)
    return {"communes": len(sortie), "doublons": nb_doublons, "manquantes": nb_manquantes}


# ---------------------------------------------------------------------------
# Programme principal
# ---------------------------------------------------------------------------
def main():
    """Écrit les 3 CSV de référentiels à partir de l'Excel ALDO et affiche un résumé de contrôle."""
    if not config.FICHIER_EXCEL_ALDO.exists():
        sys.exit(f"Excel ALDO introuvable : {config.FICHIER_EXCEL_ALDO}")
    config.DOSSIER_TRAITEES.mkdir(parents=True, exist_ok=True)

    print(f"Lecture de {config.FICHIER_EXCEL_ALDO.name} (cela peut prendre une minute)...")
    classeur = openpyxl.load_workbook(config.FICHIER_EXCEL_ALDO, read_only=True, data_only=True)
    try:
        nb_lignes_classes = ecrire_classes()
        stats_cs_us = ecrire_correspondance(classeur)
        stats_coef = ecrire_coefficients(classeur)
    finally:
        classeur.close()

    print()
    print("=== Résumé ===")
    print(f"Classes : {len(config.CLASSES_RETENUES)} retenues, {len(config.CLASSES_EXCLUES)} exclues, "
          f"1 ligne '{config.CODE_NON_CLASSE}'  ->  {config.FICHIER_CLASSES.name} ({nb_lignes_classes} lignes)")
    print(f"Table CS x US : {stats_cs_us['couvertures']} couvertures x {stats_cs_us['usages']} usages "
          f"= {stats_cs_us['couples']} couples  ->  {config.FICHIER_CORRESPONDANCE.name}")
    nb_classes = sum(stats_cs_us["par_classe"].values())
    print(f"   rattachés à une classe retenue : {nb_classes}")
    print(f"   sans classe (cases vides, non comptabilisés) : {stats_cs_us['vides']}")
    print(f"   rattachés à une classe exclue (traités comme sans classe) : {stats_cs_us['exclues']}")
    for code, nombre in sorted(stats_cs_us["par_classe"].items(), key=lambda element: -element[1]):
        print(f"      {code:22s} {nombre:3d} couples")
    print(f"Communes : {stats_coef['communes']}  ->  {config.FICHIER_COEFFICIENTS.name}")
    print(f"   doublons ignorés : {stats_coef['doublons']}")
    print(f"   coefficients manquants dans l'Excel : {stats_coef['manquantes']}")
    print()
    print("Terminé. Fichiers écrits dans", config.DOSSIER_TRAITEES)


if __name__ == "__main__":
    main()
