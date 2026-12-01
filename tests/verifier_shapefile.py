# -*- coding: utf-8 -*-
"""
verifier_shapefile.py — vérifie la lecture des shapefiles (source_shapefile.py).

Partie 1 : un petit shapefile fabriqué ici, avec des surfaces connues d'avance
           (polygone troué, multipolygone, couple inconnu, eau).
Partie 2 : les 72 shapefiles par commune (2019 et 2022) comparés à une requête SQL de GDAL
           faite sans passer par source_shapefile.py, et à la surface de chaque commune.
           Ignorée si les dossiers donnees/traitees/ocsge_2019 et ocsge_2022 n'existent pas
           (les produire avec codes/decouper_ocsge_par_commune.sh).
Partie 3 : démonstration sur Lacroix-Falgarde (31259) : bilan 2019, 2022 et écart.

Lancement :
    conda activate env_carbone
    python tests/verifier_shapefile.py
"""

import csv
import sys
import tempfile
from pathlib import Path

# On ajoute le dossier de l'outil à la liste où Python cherche les modules.
RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "codes" / "outil_carbone"))

import config                                          # noqa: E402
from source_shapefile import lire_shapefile            # noqa: E402  (à importer avant osgeo : règle PROJ)
from osgeo import ogr                                  # noqa: E402
from calcul import calculer_bilan, comparer            # noqa: E402
from referentiels import Referentiels                  # noqa: E402

TOLERANCE_HA = 1e-6       # écart accepté entre deux calculs de surface
TOLERANCE_COMMUNE_HA = 1e-3  # écart accepté avec la surface de la commune
COMMUNE_DEMO = "31259"    # Lacroix-Falgarde : 9 classes, de la forêt, de l'eau

nb_echecs = 0


def verifier(condition, message):
    """Affiche OK ou ECHEC et compte les échecs."""
    global nb_echecs
    if condition:
        print(f"  OK     {message}")
    else:
        nb_echecs += 1
        print(f"  ECHEC  {message}")


def proche(a, b, tolerance=TOLERANCE_HA):
    return abs(a - b) <= tolerance


# ---------------------------------------------------------------------------
# Partie 1 : un shapefile fabriqué, aux surfaces connues
# ---------------------------------------------------------------------------
def fabriquer_shapefile(chemin):
    """Écrit un shapefile de 7 polygones (SCR métrique, sans fichier .prj)."""
    pilote = ogr.GetDriverByName("ESRI Shapefile")
    jeu = pilote.CreateDataSource(str(chemin))
    couche = jeu.CreateLayer("test", None, ogr.wkbPolygon)
    for champ in (config.CHAMP_CS, config.CHAMP_US):
        couche.CreateField(ogr.FieldDefn(champ, ogr.OFTString))

    polygones = [
        # (CS, US, géométrie en WKT)                                         surface
        ("CS2.2.1", "US1.1", "POLYGON((0 0,100 0,100 100,0 100,0 0))"),                       # 1 ha, cultures
        ("CS2.2.1", "US1.1", "POLYGON((200 0,300 0,300 100,200 100,200 0))"),                 # 1 ha, cultures
        ("CS2.1.1.1", "US1.2", "POLYGON((0 200,200 200,200 300,0 300,0 200))"),               # 2 ha, forêt de feuillus
        ("CS1.2.2", "US6.3", "POLYGON((0 400,50 400,50 500,0 500,0 400))"),                   # 0,5 ha, eau
        ("CS9.9", "US9.9", "POLYGON((100 400,150 400,150 450,100 450,100 400))"),             # 0,25 ha, couple inconnu
        ("CS1.1.1.1", "US5", "POLYGON((0 600,100 600,100 700,0 700,0 600),"
                             "(25 625,75 625,75 675,25 675,25 625))"),                        # 0,75 ha (trou de 0,25 ha)
        ("CS2.1.3", "US1.1", "MULTIPOLYGON(((0 800,100 800,100 900,0 900,0 800)),"
                             "((200 800,300 800,300 900,200 900,200 800)))"),                 # 2 ha, vignes
    ]
    for cs, us, wkt in polygones:
        objet = ogr.Feature(couche.GetLayerDefn())
        objet.SetField(config.CHAMP_CS, cs)
        objet.SetField(config.CHAMP_US, us)
        objet.SetGeometry(ogr.CreateGeometryFromWkt(wkt))
        couche.CreateFeature(objet)
    jeu = None  # ferme et écrit le fichier


def partie_fabriquee(ref):
    print("Partie 1 : shapefile fabriqué, surfaces connues d'avance")
    commune = next(c for c in ref.communes if c.insee == "31004")  # Ayguesvives
    with tempfile.TemporaryDirectory() as dossier:
        chemin = Path(dossier) / "test.shp"
        fabriquer_shapefile(chemin)
        etat = lire_shapefile(chemin, commune, ref.correspondance, nom_etat="test")

    attendu = {"cultures": 2.0, "foret_feuillu": 2.0, "artif_impermeabilise": 0.75, "vigne": 2.0}
    verifier(set(etat.surfaces_ha) == set(attendu), "les classes trouvées sont cultures, forêt de feuillus, "
                                                    "imperméabilisé et vigne")
    for classe, ha in attendu.items():
        verifier(proche(etat.surfaces_ha.get(classe, -1.0), ha), f"{classe} = {ha} ha")
    verifier(proche(etat.non_classe_ha, 0.75), "non classé = eau 0,5 ha + couple inconnu 0,25 ha = 0,75 ha")
    verifier(proche(sum(etat.surfaces_ha.values()) + etat.non_classe_ha, 7.5), "total = 7,5 ha")
    verifier(etat.nom == "test" and etat.commune_insee == "31004" and etat.commune_nom == "Ayguesvives"
             and etat.source == "shapefile", "l'état porte le bon nom, la bonne commune et la source « shapefile »")

    # On enchaîne avec le calcul : 2 x 43 + 2 x (83 + 109,05) + 0,75 x 30 + 2 x (39 + 5) = 580,6 tC
    bilan = calculer_bilan(etat, ref.coefficients_de("31004"), ref.classes)
    verifier(proche(bilan.stock_total_tc, 580.6), "enchaîné avec calculer_bilan : stock total = 580,6 tC")


# ---------------------------------------------------------------------------
# Partie 2 : les shapefiles par commune, contre une requête SQL de GDAL
# ---------------------------------------------------------------------------
def lire_correspondance_csv():
    """La table CS x US lue directement dans le CSV, sans passer par referentiels.py."""
    with open(config.FICHIER_CORRESPONDANCE, newline="", encoding=config.ENCODAGE_CSV) as fichier:
        lecteur = csv.DictReader(fichier, delimiter=config.SEPARATEUR_CSV)
        return {(ligne["cs"], ligne["us"]): ligne["classe"] for ligne in lecteur if ligne["classe"]}


def surfaces_par_sql(chemin, correspondance):
    """Surfaces par classe (ha) calculées par une requête SQL de GDAL, sans source_shapefile.py."""
    jeu = ogr.Open(str(chemin))
    nom_couche = jeu.GetLayer().GetName()
    resultat = jeu.ExecuteSQL(
        f'SELECT CODE_CS AS cs, CODE_US AS us, SUM(ST_Area(geometry)) AS m2 '
        f'FROM "{nom_couche}" GROUP BY CODE_CS, CODE_US', dialect="SQLite")
    par_classe, non_classe = {}, 0.0
    for ligne in resultat:
        ha = ligne.GetField("m2") / config.M2_PAR_HA
        classe = correspondance.get((ligne.GetField("cs"), ligne.GetField("us")))
        if classe:
            par_classe[classe] = par_classe.get(classe, 0.0) + ha
        else:
            non_classe += ha
    jeu.ReleaseResultSet(resultat)
    return par_classe, non_classe


def surfaces_des_communes():
    """Surface (ha) de chaque commune du Sicoval d'après la couche des communes, ou None si absente."""
    chemin = config.DOSSIER_BRUTES / "communes_bdtopo_ca_du_sicoval.shp"
    if not chemin.exists():
        return None
    jeu = ogr.Open(str(chemin))
    return {f.GetField("insee"): f.GetGeometryRef().GetArea() / config.M2_PAR_HA for f in jeu.GetLayer()}


def partie_communes(ref):
    print("Partie 2 : shapefiles par commune, comparés à une requête SQL de GDAL")
    dossiers = {annee: config.DOSSIER_TRAITEES / f"ocsge_{annee}" for annee in ("2019", "2022")}
    if not all(dossier.is_dir() for dossier in dossiers.values()):
        print("  ignorée : dossiers ocsge_2019 et ocsge_2022 absents "
              "(lancer codes/decouper_ocsge_par_commune.sh)")
        return

    correspondance_csv = lire_correspondance_csv()
    communes = {c.insee: c for c in ref.communes}
    surfaces_communes = surfaces_des_communes()
    if surfaces_communes is None:
        print("  la comparaison avec la surface des communes est ignorée : couche des communes absente")

    for annee, dossier in dossiers.items():
        fichiers = sorted(dossier.glob("insee_*.shp"))
        ecart_max, ecart_commune_max, total_ha = 0.0, 0.0, 0.0
        for chemin in fichiers:
            insee = chemin.stem[len("insee_"):]
            etat = lire_shapefile(chemin, communes[insee], ref.correspondance, nom_etat=annee)
            par_classe, non_classe = surfaces_par_sql(chemin, correspondance_csv)
            for classe in set(par_classe) | set(etat.surfaces_ha):
                ecart_max = max(ecart_max, abs(etat.surfaces_ha.get(classe, 0.0) - par_classe.get(classe, 0.0)))
            ecart_max = max(ecart_max, abs(etat.non_classe_ha - non_classe))
            surface_etat = sum(etat.surfaces_ha.values()) + etat.non_classe_ha
            total_ha += surface_etat
            if surfaces_communes is not None:
                ecart_commune_max = max(ecart_commune_max, abs(surface_etat - surfaces_communes[insee]))
        verifier(len(fichiers) == 36, f"{annee} : {len(fichiers)} fichiers (36 attendus)")
        verifier(ecart_max <= TOLERANCE_HA,
                 f"{annee} : surfaces par classe égales à la requête SQL (écart maximum {ecart_max:.2e} ha)")
        if surfaces_communes is not None:
            verifier(ecart_commune_max <= TOLERANCE_COMMUNE_HA,
                     f"{annee} : surface de chaque fichier égale à celle de sa commune "
                     f"(écart maximum {ecart_commune_max:.2e} ha)")
        print(f"         {annee} : {total_ha:.2f} ha au total")


# ---------------------------------------------------------------------------
# Partie 3 : démonstration sur une commune
# ---------------------------------------------------------------------------
def demonstration(ref):
    print(f"Partie 3 : démonstration sur la commune {COMMUNE_DEMO}")
    commune = next(c for c in ref.communes if c.insee == COMMUNE_DEMO)
    chemins = {annee: config.DOSSIER_TRAITEES / f"ocsge_{annee}" / f"insee_{COMMUNE_DEMO}.shp"
               for annee in ("2019", "2022")}
    if not all(chemin.exists() for chemin in chemins.values()):
        print("  ignorée : fichiers de la commune absents")
        return

    coefficients = ref.coefficients_de(commune.insee)
    bilans = [calculer_bilan(lire_shapefile(chemin, commune, ref.correspondance, nom_etat=annee),
                             coefficients, ref.classes) for annee, chemin in chemins.items()]
    ecart = comparer(bilans[0], bilans[1])

    print(f"  {commune.nom} ({commune.insee})")
    print(f"  {'classe':40s} {'ha 2019':>9s} {'ha 2022':>9s} {'tC 2019':>11s} {'tC 2022':>11s} {'écart tC':>10s}")
    for l19, l22, e in zip(bilans[0].lignes, bilans[1].lignes, ecart.lignes):
        if l19.surface_ha == 0 and l22.surface_ha == 0:
            continue
        print(f"  {l19.libelle:40s} {l19.surface_ha:9.2f} {l22.surface_ha:9.2f} "
              f"{l19.stock_total_tc:11.1f} {l22.stock_total_tc:11.1f} {e.delta_stock_tc:+10.1f}")
    print(f"  {'TOTAL':40s} {bilans[0].surface_totale_ha:9.2f} {bilans[1].surface_totale_ha:9.2f} "
          f"{bilans[0].stock_total_tc:11.1f} {bilans[1].stock_total_tc:11.1f} {ecart.delta_stock_total_tc:+10.1f}")
    print(f"  stock moyen : {bilans[0].stock_moyen_tc_ha:.1f} tC/ha en 2019, {bilans[1].stock_moyen_tc_ha:.1f} tC/ha en 2022")


# ---------------------------------------------------------------------------
def main():
    ref = Referentiels()
    partie_fabriquee(ref)
    print()
    partie_communes(ref)
    print()
    demonstration(ref)
    print()
    if nb_echecs:
        print(f"{nb_echecs} échec(s).")
        sys.exit(1)
    print("Tous les contrôles sont passés.")


if __name__ == "__main__":
    main()
