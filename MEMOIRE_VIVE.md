---
title: Mémoire vive — outil carbone des sols
author: Robin Marques
date: 2026-12-01
updated: 2026-12-02
type: suivi
status: active
tags:
  - suivi
  - memoire_vive
  - hackathon
---

# Mémoire vive — outil carbone des sols

> Le but de ce document est de retrouver rapidement le contexte de travail d'une session à l'autre. Il contient une entrée par session, la plus récente en haut, avec ce qui a été réalisé et ce qui reste à faire la prochaine fois.

## Session du 2026-12-02

**Réalisé**
- **Un shapefile OCS GE par commune** : procédure QGIS (Intersection avec les communes, puis Diviser la couche vectorielle sur `insee`), testée en ligne de commande avec QGIS 3.44, documentée dans le README, et script `codes/decouper_ocsge_par_commune.sh`. Il a produit `donnees/traitees/ocsge_2019/` et `ocsge_2022/` (36 shapefiles `insee_<code>.shp` chacun, 25 025,27 ha, surfaces identiques à l'OCS d'origine). Dossiers non versionnés.
- **Bloc 2** (`d390d1b`) : `source_shapefile.py` (`lire_shapefile`) ; les 72 shapefiles par commune égalent une requête SQL de GDAL (écart 4e-10 ha) et la surface de leur commune. Démonstration à Lacroix-Falgarde (31259) : 39 659,5 tC en 2019, 39 599,4 tC en 2022, soit -60,1 tC.
- **Bloc 3** (`44c6af0`) : `interface_entree.py` (recherche de commune sans accents, un panneau par état, grille modifiable), `interface_principale.py`, `main.py`. Robin l'a essayé sur son bureau : « l'outil est trop bien ».
- **Bloc 4** (`7612737`) : `graphiques.py` (stock par classe, surface et carbone, écart), `export.py` (CSV UTF-8 avec BOM, PNG 200 dpi), `interface_resultats.py` (chiffres clés, tableau, sous-onglets, exports), `formats.py`. Pas encore validé explicitement par Robin sur son bureau.
- **Camembert des surfaces** (`8642fe1`), demandé par Robin : sous chaque grille de l'écran d'entrée, redessiné à chaque modification. Les 12 classes sont regroupées en 6 parts (`config.GROUPES_CAMEMBERT`), car 12 parts sont illisibles.
- **Vérification d'ensemble** (dernier commit) : les 4 scripts de `tests/` passent, 134 contrôles (27 + 15 + 40 + 52) ; aucun import inutilisé ni fonction morte ; cas limites de la fenêtre essayés (deux états vides, grandes surfaces, changement de commune, exports d'une commune à accents) sans erreur ; documentation relue et corrigée (cohérence avec le code, frontmatter, chemins cités). Corrections : un attribut inutile retiré, des docstrings ajoutées, des passages périmés du cahier des charges, du README et de `CLAUDE.md` mis à jour.

**À savoir pour reprendre**
- Pièges : (1) sans `conda activate env_carbone`, GDAL ne trouve pas PROJ ; `source_shapefile.py` indique `PROJ_DATA` lui-même. (2) Les aires de l'outil sont planimétriques (Lambert-93) : 0,08 à 0,10 % de plus que `$area` de QGIS, comparer avec `area($geometry)`. (3) Le signe « − » (U+2212) dans un widget Qt fait planter `resizeColumnsToContents` : tiret ordinaire dans Qt, « − » seulement dans matplotlib. (4) `ogr.Open(...).GetLayer()` sans variable pour le jeu de données fait planter Python.
- Choix de conception : surfaces de la grille arrondies à 0,0001 ha ; l'état 2 s'active par la case de son titre ; `Etat.source` reste « shapefile » même si la grille est modifiée ensuite.
- Palette des graphiques : la charte n'en a pas et ses bruns seuls échouent au validateur dataviz. Retenus : noisette (sol) et noisette claire (biomasse), gris éclairci (surface), rouille (diminution) et un **bleu `#2F77BF` ajouté** (augmentation), tout validé. Le camembert utilise la palette de référence dataviz, validée dans l'ordre. Le bleu est à faire valider par Robin.
- Commande de vérification complète : voir `CLAUDE.md`. Depuis `~/documents/projets/hackathon`, avec `conda activate env_carbone`.

**Prochaine fois** (Robin compacte la conversation, puis : nettoyage du projet et petites options)
- Robin : essayer le camembert et l'onglet « Résultats » (surtout les exports CSV et PNG) ; valider ou changer le bleu des augmentations.
- **Nettoyage du projet**, à cadrer avec Robin. Candidats relevés pendant la vérification :
  - `donnees/traitees/zone_1.gpkg` : extrait de test de Robin, rôle inconnu, versionné. Garder, déplacer ou supprimer ?
  - Placeholders `[à confirmer]` du README : sources des données, licences, formation et module.
  - `donnees/brutes/` (94 Mo) non versionné : confirmer ce choix.
  - `projet.qgz` : vérifier que ses couches pointent sur des fichiers existants (non vérifié).
  - Cosmétique : lignes de plus de 125 caractères (tableaux alignés de `config.py`, tests), docstrings des fonctions de tests, section « Avancement » du cahier des charges longue.
- **Petites options**, à définir par Robin. Idées : avertir quand les deux états portent le même nom ; réintroduire une option écartée de la v1 (tCO₂e, haies, plusieurs communes, carte, couche `DIFF`, contrôle du shapefile) ; réglages de l'interface.
- Bloc 5 (mode d'emploi du README, aperçu avec une capture, éventuel ajout de la palette graphique dans la charte) quand Robin le souhaite.
- Hors projet : ajouter `hackathon` à `outils/references/architecture.md` (absent) ; tâches `[PROJETS]` à proposer dans `~/documents/TODO.md` (essayer et valider l'outil ; nettoyage et petites options ; bloc 5 ; compléter sources et licences du README).

---

## Session du 2026-12-01

**Réalisé**
- Lecture des conventions de `outils/` et inspection des données (OCS GE 2019/2022, communes, zones U/AU, `Tables_corres_OCSGE.xlsx`).
- Vérification de la méthode : `surface × (sol + biomasse)` reproduit `stock_total_tC` d'ALDO pour 10 des 12 classes retenues ; les 2 autres (sols artificiels imperméabilisés et arbustifs) diffèrent car ALDO répartit la surface artificielle à 80 / 20 en interne, sans effet sur l'outil.
- Constat qui a motivé « un shapefile = une commune » : 724 polygones OCS (2,4 %) chevauchent plusieurs communes mais couvrent 48,7 % de la surface, donc une jointure par localisation fausserait les communes.
- Décisions prises avec Robin : deux états maximum (2019 et 2022), pas de carte, pas de haies ni de tCO₂e en v1, couche `DIFF` et zones AU hors outil, PyQt5, environnement conda dédié.
- Création de `docs/cahier_des_charges.md`, `CLAUDE.md`, `MEMOIRE_VIVE.md`, remplissage du `README.md`, ajout d'un `.gitignore` et `git init`.
- **Bloc 0 terminé** : `environment.yml` et env conda `env_carbone` créé (python 3.11.18, GDAL 3.13.3, PyQt5 5.15.11, matplotlib 3.11.2, openpyxl 3.1.5), `config.py`, `preparer_referentiels.py`, les 3 CSV de `donnees/traitees/` (34 706 communes, 12 classes, 280 couples CS×US dont 135 rattachés à une classe) et `docs/dictionnaire_classes.md`. Quatre communes (Espanès, Ayguesvives, Ayse, L'Abergement-Clémenciat) comparées case par case à l'Excel : 0 écart. Résultats identiques avec le Python de conda base et avec `env_carbone`.
- **Bloc 1 terminé** : `structures.py`, `referentiels.py` (classe `Referentiels`, exception `CommuneIntrouvable`), `calcul.py` (`calculer_bilan`, `comparer`) et `tests/verifier_calcul.py`. 27 contrôles OK : exemples à la main (Ayguesvives, Espanès, écart entre deux états, cas d'erreur) et, avec les surfaces ALDO des 34 706 communes, les `stock_total_tC` ALDO retrouvés sur 10 classes, écart maximum 0,003 tC (forêts).
- Premier commit (bloc 0). `donnees/brutes/` (94 Mo) est ignoré par `.gitignore` pour l'instant : choix par défaut réversible, à confirmer par Robin.
- Constat : la table ALDO contient 94 départements, sans Corse ni outre-mer. L'outil couvre donc la France métropolitaine hors Corse (cahier des charges, README et dictionnaire mis à jour).

**Prochaine fois**
- Voir l'entrée du 2026-12-02.

---
