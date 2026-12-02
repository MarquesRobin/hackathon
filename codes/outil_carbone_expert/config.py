# -*- coding: utf-8 -*-
"""
config.py — réglages de l'outil carbone expert.

Tout ce qui peut changer sans toucher à la logique est ici : chemins, noms
des champs du shapefile, définition des classes de sol ALDO.
Ce fichier n'importe que la bibliothèque standard.
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# 1. CHEMINS
# ---------------------------------------------------------------------------
# Les chemins sont déduits de l'emplacement de ce fichier (jamais écrits en dur) :
#   <projet>/codes/outil_carbone_expert/config.py  ->  le projet est 2 niveaux au-dessus.
DOSSIER_OUTIL = Path(__file__).resolve().parent
DOSSIER_PROJET = DOSSIER_OUTIL.parent.parent
DOSSIER_BRUTES = DOSSIER_PROJET / "donnees" / "brutes"
DOSSIER_TRAITEES = DOSSIER_PROJET / "donnees" / "traitees"

# Excel ALDO : donnée d'origine, lue une seule fois par preparer_referentiels.py
FICHIER_EXCEL_ALDO = DOSSIER_BRUTES / "Tables_corres_OCSGE.xlsx"
FEUILLE_CORRESPONDANCE = "tab_corres_aldo_ocsge"  # table (CS x US) -> classe ALDO
FEUILLE_STOCKS = "stocks_communes_2023"           # stocks de référence par commune

# Les 3 CSV produits par preparer_referentiels.py, lus par l'outil à chaque lancement
FICHIER_CLASSES = DOSSIER_TRAITEES / "classes_aldo.csv"
FICHIER_CORRESPONDANCE = DOSSIER_TRAITEES / "correspondance_cs_us.csv"
FICHIER_COEFFICIENTS = DOSSIER_TRAITEES / "coefficients_communes.csv"

SEPARATEUR_CSV = ";"
ENCODAGE_CSV = "utf-8"

# ---------------------------------------------------------------------------
# 2. SHAPEFILE D'ENTRÉE
# ---------------------------------------------------------------------------
CHAMP_CS = "CODE_CS"  # code de couverture du sol (exemple : CS2.2.1)
CHAMP_US = "CODE_US"  # code d'usage du sol (exemple : US1.1)
M2_PAR_HA = 10_000    # 1 hectare = 10 000 m²

# ---------------------------------------------------------------------------
# 3. CLASSES DE SOL ALDO
# ---------------------------------------------------------------------------
# Deux types de classe, qui changent seulement le nombre de colonnes de biomasse :
TYPE_SIMPLE = "simple"  # une colonne de biomasse
TYPE_FORET = "foret"    # trois colonnes : biomasse vivante + biomasse morte + litière

# Morceaux de noms de colonnes de l'Excel.
# Exemple complet : "forêt feuillu_sol_stock_de_reference_tC_ha-1"
SUFFIXE_STOCKS = "_stock_de_reference_tC_ha-1"        # feuille des stocks (espaces, "-1")
SUFFIXE_CORRESPONDANCE = "_sol_stock_de_reference_tC_ha.1"  # table CS x US (points, ".1")
PARTIES_BIOMASSE_FORET = ["biomasse_vivante", "biomasse_morte", "litiere"]

# Classes retenues, dans l'ordre d'affichage :
#   (code normalisé, nom exact dans l'Excel, libellé affiché, type)
# Le code normalisé : minuscules, underscores, sans accent. Il sert partout dans l'outil.
CLASSES_RETENUES = [
    ("cultures",             "cultures",                                "Cultures",                                 TYPE_SIMPLE),
    ("prairie_herbacee",     "prairies zones herbacées",                "Prairies herbacées",                       TYPE_SIMPLE),
    ("prairie_arbustive",    "prairies zones arbustives",               "Prairies arbustives",                      TYPE_SIMPLE),
    ("prairie_arboree",      "prairies zones arborées",                 "Prairies arborées",                        TYPE_SIMPLE),
    ("verger",               "vergers",                                 "Vergers",                                  TYPE_SIMPLE),
    ("vigne",                "vignes",                                  "Vignes",                                   TYPE_SIMPLE),
    ("artif_impermeabilise", "sols artificiels imperméabilisés",        "Sols artificiels imperméabilisés",         TYPE_SIMPLE),
    ("artif_arbustif",       "sols artificiels arbustifs",              "Sols artificiels arbustifs",               TYPE_SIMPLE),
    ("artif_arbore",         "sols artificiels arborés et buissonants", "Sols artificiels arborés et buissonnants", TYPE_SIMPLE),
    ("foret_feuillu",        "forêt feuillu",                           "Forêt de feuillus",                        TYPE_FORET),
    ("foret_conifere",       "forêt conifere",                          "Forêt de conifères",                       TYPE_FORET),
    ("foret_mixte",          "forêt mixte",                             "Forêt mixte",                              TYPE_FORET),
]

# Classes qui existent dans l'Excel mais que Robin exclut volontairement :
# elles figurent dans classes_aldo.csv (statut "exclue") mais n'ont aucun coefficient.
CLASSES_EXCLUES = [
    ("zone_humide",      "zones humides",    "Zones humides",        TYPE_SIMPLE),
    ("foret_peupleraie", "forêt peupleraie", "Forêt de peupleraies", TYPE_FORET),
]

# Ligne spéciale : eau, sols nus, névés et couples (CS, US) sans classe ALDO.
# Sa surface est affichée mais son stock vaut 0 tC/ha.
CODE_NON_CLASSE = "non_classe"
LIBELLE_NON_CLASSE = "Eau et non classé"

# ---------------------------------------------------------------------------
# 4. GRAPHIQUES ET EXPORTS
# ---------------------------------------------------------------------------
# Couleurs : la charte graphique (outils/references/charte_graphique.md) n'a pas encore de palette
# pour les graphiques ; on reprend ses couleurs quand c'est possible. Les séries ont été validées
# avec le validateur de la méthode dataviz (écart de couleur pour les daltoniens, contraste).
COULEUR_ENCRE = "#2B2420"         # texte (charte : Encre)
COULEUR_GRIS = "#6F655D"          # texte secondaire, graduations (charte : Gris)
COULEUR_FILET = "#E2D6C6"         # grille et axes, très discrets (charte : Filet)
COULEUR_SOL = "#7A4B2A"           # carbone du sol, et carbone en général (charte : Noisette)
COULEUR_BIOMASSE = "#C79A72"      # carbone de la biomasse : même teinte, plus clair (dégradé validé)
COULEUR_SURFACE = "#9A9086"       # part de la surface : le gris de la charte, éclairci (contraste 3,1:1 sur blanc)
COULEUR_DIMINUTION = "#B8592F"    # écart négatif (charte : Rouille)
COULEUR_AUGMENTATION = "#2F77BF"  # écart positif : bleu ajouté pour les graphiques, absent de la charte
COULEUR_FOND = "#FFFFFF"
POLICES_GRAPHIQUES = ["Lato", "DejaVu Sans"]          # la charte demande Lato
POLICES_TITRES_GRAPHIQUES = ["Lato Semibold", "Lato", "DejaVu Sans"]
DPI_EXPORT_PNG = 200

# Camembert de l'écran d'entrée : les 12 classes et « non classé » sont regroupés en 6 parts, car au-delà
# un camembert se lit mal (le détail de chaque classe reste dans la grille, juste au-dessus).
# Pour chaque groupe : (code, libellé, codes des classes, couleur). L'ordre est celui du camembert, sens horaire.
# Les couleurs sont la palette de référence de la méthode dataviz, validée dans cet ordre
# (écart pour daltoniens 9,1 ; vision normale 19,6) : une couleur appartient à son groupe, jamais à son rang.
GROUPES_CAMEMBERT = [
    ("eau_non_classe",       "Eau et non classé",               [CODE_NON_CLASSE],                                    "#2A78D6"),
    ("artif_impermeabilise", "Sols artificiels imperméabilisés", ["artif_impermeabilise"],                            "#EB6834"),
    ("artif_vegetalise",     "Sols artificiels végétalisés",     ["artif_arbustif", "artif_arbore"],                  "#1BAF7A"),
    ("agricole",             "Cultures, vergers et vignes",      ["cultures", "verger", "vigne"],                     "#EDA100"),
    ("prairies",             "Prairies",                         ["prairie_herbacee", "prairie_arbustive", "prairie_arboree"], "#E87BA4"),
    ("forets",               "Forêts",                           ["foret_feuillu", "foret_conifere", "foret_mixte"],  "#008300"),
]
SEUIL_ETIQUETTE_CAMEMBERT = 0.06  # une part porte son pourcentage à partir de 6 % du total
