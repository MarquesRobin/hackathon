# Outil carbone des sols — hackathon Sicoval

Outil Python qui calcule et présente le bilan carbone du sol d'une commune à partir de l'occupation du sol (OCS GE) et des stocks de référence ALDO, pour appuyer le diagnostic du PCAET du Sicoval.

## Sommaire

- [Présentation](#présentation)
- [Fonctionnalités](#fonctionnalités)
- [Technologies](#technologies)
- [Installation](#installation)
- [Utilisation](#utilisation)
- [Structure du projet](#structure-du-projet)
- [Données](#données)
- [Notes et problèmes rencontrés](#notes-et-problèmes-rencontrés)
- [Feuille de route](#feuille-de-route)
- [Licence](#licence)
- [Auteur](#auteur)

## Présentation

L'AUAT veut une vision infracommunale des stocks de carbone du sol du Sicoval en 2019 et 2022, au-delà des chiffres communaux de l'outil ALDO (ADEME). Ce dépôt réunit les données de travail, un projet QGIS et le développement d'un outil Python. À partir d'un shapefile OCS GE découpé sur une commune, ou de surfaces saisies à la main, l'outil multiplie les surfaces par les stocks de référence ALDO de la commune, puis présente le bilan en tableau et en graphiques. Il fonctionne pour toute commune du référentiel ALDO (France métropolitaine hors Corse) et compare deux états, par exemple 2019 et 2022.

**État du projet** : en développement, bloc par bloc (voir la feuille de route). L'outil complet fonctionne (entrée, calcul, tableau, graphiques, exports) ; il reste le mode d'emploi (bloc 5), un nettoyage du projet et quelques petites options. Cahier des charges : `docs/cahier_des_charges.md`.

## Fonctionnalités

Fonctionnalités de la v1 :

- Choisir une commune parmi toutes celles du référentiel ALDO.
- Transformer un shapefile OCS GE en surfaces par classe de sol, ou saisir les surfaces directement, et les corriger avant le calcul ; un camembert sous chaque grille montre la répartition de la surface en direct.
- Calculer le stock de carbone (sol et biomasse) par classe et au total, en tC.
- Comparer deux états (exemple 2019 et 2022).
- Afficher un tableau et trois graphiques, exportables en CSV et en PNG.

## Technologies

| Composant | Rôle |
|---|---|
| QGIS | Visualisation, prétraitement des shapefiles (découpage), cartographie |
| Python 3 | Langage de l'outil (`codes/outil_carbone/`) |
| GDAL (`osgeo`) | Lecture des shapefiles et calcul des surfaces |
| PyQt5 | Interface graphique |
| matplotlib | Graphiques |
| openpyxl | Lecture de l'Excel ALDO, une seule fois |
| conda | Environnement `env_carbone` (fichier `environment.yml`) |

## Installation

**Prérequis** : QGIS pour le projet et le prétraitement ; conda pour l'outil Python.

Le projet est enregistré en **chemins relatifs** : copier ou déplacer toujours le dossier **en bloc**, sans séparer `projet.qgz` de `donnees/`, sinon les couches sont perdues.

Environnement de l'outil :

```bash
conda env create -f environment.yml
conda activate env_carbone
```

## Utilisation

Ouvrir `projet.qgz` dans QGIS.

Protéger les données d'origine contre une modification par erreur (seul `donnees/brutes/` est concerné, `projet.qgz` et `README.md` restent modifiables) :

```bash
./codes/proteger_donnees.sh        # protéger les données brutes
./codes/proteger_donnees.sh -d     # retirer la protection
```

Outil carbone :

```bash
conda activate env_carbone
python codes/outil_carbone/preparer_referentiels.py   # régénère les 3 CSV de donnees/traitees/ (déjà versionnés ; utile si l'Excel ALDO change)
python codes/outil_carbone/main.py                    # ouvre l'interface
python tests/verifier_calcul.py                       # vérifie le calcul (exemples à la main, comparaison avec ALDO)
python tests/verifier_shapefile.py                    # vérifie la lecture des shapefiles (et montre un bilan 2019/2022)
python tests/verifier_interface.py                    # vérifie la fenêtre (pilotée hors écran)
python tests/verifier_resultats.py                    # vérifie les graphiques, les exports et l'onglet des résultats
```

**Préparer le shapefile d'entrée** : l'outil ne vérifie pas le fichier, il doit donc être :

- **découpé** sur une seule commune (pas « Extraire par localisation » : les polygones qui dépassent de la commune seraient gardés en entier) ;
- dans un **SCR projeté en mètres** (Lambert-93, EPSG:2154 en métropole) ;
- muni des champs `CODE_CS` et `CODE_US` de l'OCS GE.

**Un shapefile par commune pour tout un territoire** (exemple du Sicoval, à refaire pour chaque année) :

1. Dans la boîte à outils de traitement de QGIS, lancer **Intersection** (*Superposition de vecteurs*). Couche en entrée : l'OCS GE (`OCSGENG_2019_Sicoval`). Couche de superposition : les communes (`communes_bdtopo_ca_du_sicoval`). Champs de superposition à conserver : `insee` et `lib_com` seulement. Laisser la sortie en couche temporaire.
2. Lancer **Diviser la couche vectorielle** (*Vecteur général*). Couche en entrée : le résultat de l'intersection. Champ d'identifiant unique : `insee`. **Type de fichier de sortie : shp** (le défaut est GeoPackage). Dossier de sortie : `donnees/traitees/ocsge_2019/`. Avec la case « Ajouter le préfixe du champ aux noms de fichiers » cochée, les fichiers s'appellent `insee_31004.shp`, `insee_31025.shp`...
3. Recommencer avec l'OCS GE 2022, dans `donnees/traitees/ocsge_2022/`.

Les mêmes étapes en une commande, sans ouvrir QGIS (le dossier de sortie doit être vide ou absent) :

```bash
./codes/decouper_ocsge_par_commune.sh \
    donnees/brutes/OCSGENG_2019_Sicoval.shp \
    donnees/brutes/communes_bdtopo_ca_du_sicoval.shp \
    donnees/traitees/ocsge_2019
```

L'intersection découpe chaque polygone à la limite des communes et lui donne le champ `insee`. Ces dossiers ne sont pas versionnés (`.gitignore`).

**Contrôle** (valeurs mesurées pour le Sicoval avec QGIS 3.44 en ligne de commande) : 36 fichiers par année, 30 125 polygones en 2019 (29 271 avant découpe) et 30 830 en 2022 (29 971 avant), 25 025,27 ha au total chaque année, identiques à l'OCS GE d'origine couple CS×US par couple.

## Structure du projet

```
hackathon/
├── projet.qgz        # projet QGIS (chemins relatifs)
├── README.md
├── CLAUDE.md
├── MEMOIRE_VIVE.md
├── environment.yml   # environnement conda env_carbone
├── codes/            # scripts du projet
│   ├── proteger_donnees.sh
│   ├── decouper_ocsge_par_commune.sh   # un shapefile OCS GE par commune (QGIS en ligne de commande)
│   └── outil_carbone/    # l'outil Python : main.py et petits modules
├── docs/             # cahier des charges, dictionnaire des classes, nomenclature OCS GE, styles QGIS
├── tests/            # vérifications du calcul, des shapefiles, de la fenêtre et des résultats
├── donnees/
│   ├── brutes/       # données d'origine, jamais modifiées
│   └── traitees/     # référentiels CSV et données produites par les traitements
└── mise_en_page/     # mises en page et cartes exportées
```

## Données

**Système de coordonnées du projet** : EPSG:2154 (RGF93 / Lambert-93).

`donnees/brutes/` (environ 94 Mo) n'est pas versionné : à copier à part dans le dossier du projet.

| Fichier | Format | SCR | Source | Description |
|---|---|---|---|---|
| `brutes/OCSGENG_2019_Sicoval` | Shapefile | EPSG:2154 | IGN, OCS GE NG [à confirmer] | Occupation du sol 2019 du Sicoval, 29 271 polygones (`CODE_CS`, `CODE_US`) |
| `brutes/OCSGENG_2022_Sicoval` | Shapefile | EPSG:2154 | IGN, OCS GE NG [à confirmer] | Occupation du sol 2022, 29 971 polygones |
| `brutes/DIFF_OCSGENG_2019-2022_Sicoval` | Shapefile | EPSG:2154 | dérivé de l'OCS GE [à confirmer] | Polygones de changement 2019-2022 (1 603), non utilisés par l'outil |
| `brutes/communes_bdtopo_ca_du_sicoval` | Shapefile | EPSG:2154 | IGN, BD TOPO [à confirmer] | 36 communes du Sicoval |
| `brutes/contour_bdtopo_ca_du_sicoval` | Shapefile | EPSG:2154 | IGN, BD TOPO [à confirmer] | Contour de la communauté d'agglomération |
| `brutes/r_zhumides_Sicoval` | Shapefile | EPSG:2154 | [à confirmer] | Zones humides, non utilisées par l'outil |
| `brutes/RPG_Parcelles_Sicoval.gpkg` | GeoPackage | EPSG:2154 | RPG [à confirmer] | Parcelles agricoles, non utilisées par l'outil |
| `brutes/BD_FORET_2019.gpkg` | GeoPackage | EPSG:2154 | IGN, BD Forêt 2019 [à confirmer] | 730 formations végétales, non utilisées par l'outil |
| `brutes/zone_U_AU_Sicoval_Octobre_2026.gpkg` | GeoPackage | EPSG:2154 | Géoportail de l'urbanisme [à confirmer] | 609 zones U, AU et N des PLU, non utilisées par l'outil |
| `brutes/Tables_corres_OCSGE.xlsx` | Excel | — | ADEME, ALDO (stocks 2023) | Table CS×US vers classes ALDO et stocks de référence de 34 706 communes : **utilisé par l'outil** |
| `brutes/REF_CULTURES_GROUPES_CULTURES_2025.csv` | CSV | — | RPG [à confirmer] | Référentiel des cultures, non utilisé par l'outil |
| `traitees/zone_1.gpkg` | GeoPackage | EPSG:2154 | produit à partir de l'OCS GE | Extrait de test croisant 2019 et 2022 (173 polygones) |
| `traitees/classes_aldo.csv` | CSV | — | produit par `preparer_referentiels.py` | Dictionnaire des 12 classes retenues, des 2 exclues et de `non_classe` |
| `traitees/correspondance_cs_us.csv` | CSV | — | produit par `preparer_referentiels.py` | Classe ALDO de chacun des 280 couples (CS, US) |
| `traitees/coefficients_communes.csv` | CSV | — | produit par `preparer_referentiels.py` | Stocks de référence (sol, biomasse) des 12 classes pour 34 706 communes |

## Notes et problèmes rencontrés

- La table ALDO 2023 repose sur la couche communale de 2018 : une commune récemment fusionnée peut manquer.
- La table ALDO contient 94 départements : ni la Corse, ni l'outre-mer.
- Sans `conda activate env_carbone`, GDAL ne trouve pas les données de PROJ (erreur « proj_identify »). `source_shapefile.py` les indique lui-même, mais il vaut mieux activer l'environnement.
- Dans les tableaux et les textes affichés par Qt, le vrai signe moins « − » (U+2212) fait planter l'environnement : on y écrit le tiret ordinaire, et « − » seulement dans les graphiques.
- La charte graphique n'a pas de palette pour les graphiques et ses teintes brunes sont trop proches pour distinguer deux séries : les graphiques ajoutent un bleu pour l'augmentation (proposition à valider, voir le cahier des charges).
- Les surfaces sont calculées sur le plan Lambert-93 : elles dépassent de 0,08 à 0,10 % l'aire ellipsoïdale `$area` de QGIS. Pour comparer avec QGIS, utiliser `area($geometry)`.
- Les noms de colonnes diffèrent entre la table CS×US (points et suffixe `.1`) et la feuille des stocks (espaces et suffixe `-1`) ; un dictionnaire des classes fait le lien.
- Les valeurs de la feuille des stocks sont stockées en texte dans l'Excel : conversion nécessaire.
- 724 polygones OCS GE (2,4 %) chevauchent plusieurs communes mais couvrent 48,7 % de la surface : on découpe l'OCS GE par la commune au lieu de faire une jointure par localisation.
- Dans l'Excel ALDO, les deux classes de sols artificiels (imperméabilisés et arbustifs) affichent la même surface, répartie en interne à 80 / 20 : cela ne concerne pas l'outil, qui classe chaque polygone OCS GE dans une seule classe.

## Feuille de route

- [x] Cahier des charges
- [x] Bloc 0 : environnement et référentiels
- [x] Bloc 1 : cœur de calcul
- [x] Bloc 2 : lecture du shapefile
- [x] Bloc 3 : interface d'entrée
- [x] Bloc 4 : résultats, graphiques et exports
- [ ] Bloc 5 : finitions et documentation

## Licence

Projet de hackathon, pas de licence pour l'instant [à définir]. Données sources : ADEME (ALDO), IGN, Géoportail de l'urbanisme [licence de chaque producteur à confirmer].

## Auteur

**Robin Marques**

Projet de hackathon sur la commande de l'AUAT pour le PCAET du Sicoval [formation et module à compléter].
