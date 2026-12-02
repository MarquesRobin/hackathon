# Outil carbone expert — hackathon 2026

Outil Python qui calcule et présente le bilan carbone du sol d'une commune à partir de l'occupation du sol (OCS GE) et des stocks de référence ALDO, pour appuyer le diagnostic du PCAET du Sicoval.

## Sommaire

- [Présentation](#présentation)
- [Projets du hackathon](#projets-du-hackathon)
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

L'AUAT veut une vision infracommunale des stocks de carbone du sol du Sicoval en 2019 et 2022, au-delà des chiffres communaux de l'outil ALDO (ADEME). Ce dépôt réunit les données de travail, un projet QGIS et les projets de l'équipe (voir « Projets du hackathon »). Le projet décrit ici est l'outil carbone expert, développé en Python : à partir d'un shapefile OCS GE découpé sur une commune, ou de surfaces saisies à la main, l'outil multiplie les surfaces par les stocks de référence ALDO de la commune, puis présente le bilan en tableau et en graphiques. Il fonctionne pour toute commune du référentiel ALDO (France métropolitaine hors Corse) et compare deux états, par exemple 2019 et 2022.

**État du projet** : en développement, bloc par bloc (voir la feuille de route). L'outil complet fonctionne (entrée, calcul, tableau, graphiques, exports) ; il reste le mode d'emploi (bloc 5) et quelques petites options. Cahier des charges : `docs/generale/cahier_des_charges.md`.

## Projets du hackathon

Le dépôt réunit les projets de l'équipe. Chacun a son dossier dans `codes/` et sa documentation dans `docs/` ; seul l'outil carbone expert est détaillé dans ce README.

| Projet               | Rôle                                                                                                                         | Code                            | Documentation                                    |
| -------------------- | ----------------------------------------------------------------------------------------------------------------------------- | ------------------------------- | ------------------------------------------------ |
| Outil carbone expert | Outil Python à interface graphique : bilan carbone du sol d'une commune pour un ou deux états d'occupation du sol (ce README) | `codes/outil_carbone_expert/`   | `docs/outil_carbone_expert/`, `docs/generale/`   |
| FME                  | Chaîne de traitement qui calcule le taux de carbone sur les cartes à partir de shapefiles                                      | `codes/FME/`                    | `docs/FME/`                                      |
| Outil carbone public | Moteur de rendu graphique qui fait des calculs proches de ceux de l'outil expert, en plus simple et avec un rendu web          | `codes/outil_carbone_publique/` | `docs/outil_carbone_publique/`                   |

Les documents communs (cahier des charges, nomenclature OCS GE) sont dans `docs/generale/`. Les moteurs de rendu de nos cartes sont dans un autre dépôt GitHub, dont le lien est dans `mise_en_page/lien/`.

## Fonctionnalités

Fonctionnalités de la v1 :

- Choisir une commune parmi toutes celles du référentiel ALDO.
- Transformer un shapefile OCS GE en surfaces par classe de sol, ou saisir les surfaces directement, et les corriger avant le calcul ; un camembert sous chaque grille montre la répartition de la surface en direct.
- Calculer le stock de carbone (sol et biomasse) par classe et au total, en tC.
- Comparer deux états (exemple 2019 et 2022).
- Afficher un tableau et trois graphiques, exportables en CSV et en PNG.

## Technologies

| Composant        | Rôle                                                                   |
| ---------------- | ----------------------------------------------------------------------- |
| QGIS             | Visualisation, prétraitement des shapefiles (découpage), cartographie |
| Python 3         | Langage de l'outil (`codes/outil_carbone_expert/`)                           |
| GDAL (`osgeo`) | Lecture des shapefiles et calcul des surfaces                           |
| PyQt5            | Interface graphique                                                     |
| matplotlib       | Graphiques                                                              |
| openpyxl         | Lecture de l'Excel ALDO, une seule fois                                 |
| conda            | Environnement `env_carbone` (fichier `environment.yml`)             |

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

**Préparer le shapefile d'entrée** : l'outil ne vérifie pas le fichier, il doit donc être :

- **découpé** sur une seule commune (pas « Extraire par localisation » : les polygones qui dépassent de la commune seraient gardés en entier) ;
- dans un **SCR projeté en mètres** (Lambert-93, EPSG:2154 en métropole) ;
- muni des champs `CODE_CS` et `CODE_US` de l'OCS GE.

Pour essayer l'outil sans rien préparer, utiliser les shapefiles d'exemple de `donnees/traitees/ocsge_2019/` et `ocsge_2022/` (un par commune du Sicoval, nommé `insee_<code>.shp`).

Outil carbone expert :

```bash
conda activate env_carbone
python codes/outil_carbone_expert/main.py    # ouvre l'interface
```

## Structure du projet

```
hackathon/
├── projet.qgz        # projet QGIS (chemins relatifs)
├── README.md
├── environment.yml   # environnement conda env_carbone
├── codes/            # un dossier par projet
│   ├── outil_carbone_expert/     # l'outil Python : main.py et petits modules
│   ├── outil_carbone_publique/
│   └── FME/
├── docs/             # un dossier par projet, plus les documents communs
│   ├── generale/                 # cahier des charges, nomenclature OCS GE
│   ├── outil_carbone_expert/     # dictionnaire des classes
│   ├── outil_carbone_publique/
│   ├── FME/
│   └── styles/                   # styles QGIS de l'OCS GE
├── donnees/
│   ├── brutes/       # données d'origine, jamais modifiées (non versionnées)
│   └── traitees/     # référentiels CSV, shapefiles d'exemple (ocsge_2019, ocsge_2022) et données produites
├── membres_du_projet/    # CV des membres de l'équipe
└── mise_en_page/
    ├── images/       # captures de nos cartes
    └── lien/         # lien vers le dépôt GitHub des moteurs de rendu de carte
```

## Données

**Système de coordonnées du projet** : EPSG:2154 (RGF93 / Lambert-93).

`donnees/brutes/` (environ 85 Mo) n'est pas versionné : à copier à part dans le dossier du projet. Il ne garde que ce qui sert à l'outil et à la préparation des shapefiles par commune.

**Exemples** : `traitees/ocsge_2019/` et `traitees/ocsge_2022/` (un shapefile par commune du Sicoval, environ 90 Mo en tout) sont versionnés pour essayer l'outil et lancer les tests.

| Fichier                                        | Format     | SCR       | Source                                    | Description                                                                                                 |
| ---------------------------------------------- | ---------- | --------- | ----------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| `brutes/OCSGENG_2019_Sicoval`                  | Shapefile  | EPSG:2154 | IGN, OCS GE NG [à confirmer]              | Occupation du sol 2019 du Sicoval, 29 271 polygones (`CODE_CS`, `CODE_US`), découpée par commune pour produire `ocsge_2019/` |
| `brutes/OCSGENG_2022_Sicoval`                  | Shapefile  | EPSG:2154 | IGN, OCS GE NG [à confirmer]              | Occupation du sol 2022, 29 971 polygones, découpée par commune pour produire `ocsge_2022/`                  |
| `brutes/communes_bdtopo_ca_du_sicoval`         | Shapefile  | EPSG:2154 | IGN, BD TOPO [à confirmer]                | 36 communes du Sicoval, servent à découper l'OCS GE                                                         |
| `brutes/zone_U_AU_Sicoval_Octobre_2026.gpkg`   | GeoPackage | EPSG:2154 | Géoportail de l'urbanisme [à confirmer]   | 609 zones U, AU et N des PLU, affichées dans le projet QGIS, non utilisées par l'outil                      |
| `brutes/Tables_corres_OCSGE.xlsx`              | Excel      | —         | ADEME, ALDO (stocks 2023)                 | Table CS×US vers classes ALDO et stocks de référence de 34 706 communes : **utilisé par l'outil**           |
| `traitees/ocsge_2019/`, `traitees/ocsge_2022/` | Shapefiles | EPSG:2154 | produits à partir de l'OCS GE             | 36 shapefiles par commune du Sicoval (`insee_<code>.shp`) : exemples d'entrée de l'outil                    |
| `traitees/donnees_AU_2019`, `donnees_AU_2022`  | Shapefile  | EPSG:2154 | produits à partir de l'OCS GE             | OCS GE découpée sur des zones AU (48 et 54 polygones, 60,02 ha), affichée dans le projet QGIS              |
| `traitees/classes_aldo.csv`                    | CSV        | —         | produit par `preparer_referentiels.py`    | Dictionnaire des 12 classes retenues, des 2 exclues et de `non_classe`                                      |
| `traitees/correspondance_cs_us.csv`            | CSV        | —         | produit par `preparer_referentiels.py`    | Classe ALDO de chacun des 280 couples (CS, US)                                                              |
| `traitees/coefficients_communes.csv`           | CSV        | —         | produit par `preparer_referentiels.py`    | Stocks de référence (sol, biomasse) des 12 classes pour 34 706 communes                                     |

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

- [X] Cahier des charges
- [X] Bloc 0 : environnement et référentiels
- [X] Bloc 1 : cœur de calcul
- [X] Bloc 2 : lecture du shapefile
- [X] Bloc 3 : interface d'entrée
- [X] Bloc 4 : résultats, graphiques et exports
- [ ] Bloc 5 : finitions et documentation

## Licence

Projet de hackathon, pas de licence pour l'instant [à définir]. Données sources : ADEME (ALDO), IGN, Géoportail de l'urbanisme [licence de chaque producteur à confirmer].

## Auteur

**Robin Marques**

Projet de hackathon sur la commande de l'AUAT pour le PCAET du Sicoval [formation et module à compléter].
