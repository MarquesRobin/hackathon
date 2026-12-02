# -*- coding: utf-8 -*-
"""
source_shapefile.py — transforme un shapefile OCS GE (une seule commune) en surfaces par classe.

Utilisation :
    etat = lire_shapefile("insee_31259.shp", commune, referentiels.correspondance, nom_etat="2019")

Ce que fait la fonction, polygone par polygone :
    1. lire CODE_CS et CODE_US (noms réglés dans config.py) ;
    2. calculer l'aire du polygone, dans l'unité du SCR du fichier (le mètre en Lambert-93) ;
    3. chercher la classe ALDO du couple (CS, US) dans la table de correspondance ;
    4. additionner les aires par classe, puis passer des m² aux hectares.
Les polygones dont le couple (CS, US) n'a pas de classe (eau, sols nus...) vont dans « non classé ».

Le fichier doit déjà être préparé par l'utilisateur : découpé sur une seule commune, en SCR
projeté en mètres (voir le README). Rien n'est vérifié ici.
"""

import os
import sys
from pathlib import Path

# Si l'environnement conda n'est pas activé (lancement depuis un éditeur, par exemple), GDAL ne
# trouve pas les données de PROJ et s'arrête avec « proj_identify: Open of ... share/proj failed ».
# On lui indique alors le bon dossier, qui est à côté de l'interpréteur Python de l'environnement.
if "PROJ_DATA" not in os.environ:
    _donnees_proj = Path(sys.prefix) / "share" / "proj"
    if _donnees_proj.is_dir():
        os.environ["PROJ_DATA"] = str(_donnees_proj)

from osgeo import ogr  # noqa: E402

import config  # noqa: E402
from structures import Etat  # noqa: E402

ogr.UseExceptions()  # GDAL signale les erreurs par des exceptions Python (sinon il les ignore)


def lire_shapefile(chemin, commune, correspondance, nom_etat=""):
    """Lit un shapefile et renvoie un Etat (surfaces par classe, en hectares).

    chemin          : fichier .shp d'une seule commune
    commune         : la Commune choisie dans l'interface (objet de structures.py)
    correspondance  : {(cs, us): code_classe}, voir Referentiels.correspondance
    nom_etat        : nom de l'état (exemple « 2019 ») ; par défaut, le nom du fichier
    """
    # Le jeu de données GDAL doit rester dans une variable tant qu'on lit la couche :
    # sans cela, Python le détruit trop tôt et plante.
    jeu = ogr.Open(str(chemin))
    couche = jeu.GetLayer()

    surfaces_m2 = {}       # {code_classe: somme des aires en m²}
    non_classe_m2 = 0.0
    for polygone in couche:
        cs = polygone.GetField(config.CHAMP_CS)
        us = polygone.GetField(config.CHAMP_US)
        aire_m2 = polygone.GetGeometryRef().GetArea()

        classe = correspondance.get((cs, us))
        if classe is None:
            non_classe_m2 += aire_m2   # couple sans classe : eau, sols nus, couple inconnu...
        else:
            surfaces_m2[classe] = surfaces_m2.get(classe, 0.0) + aire_m2

    return Etat(
        nom=nom_etat or Path(chemin).stem,
        commune_insee=commune.insee,
        commune_nom=commune.nom,
        surfaces_ha={classe: m2 / config.M2_PAR_HA for classe, m2 in surfaces_m2.items()},
        non_classe_ha=non_classe_m2 / config.M2_PAR_HA,
        source="shapefile",
    )
