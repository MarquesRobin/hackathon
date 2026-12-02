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
- Commits du bloc 1 (871407c) et du bloc 2 (d390d1b).
- Procédure « un shapefile OCS GE par commune » : Intersection avec les communes, puis Diviser la couche vectorielle sur `insee`. Testée en ligne de commande (QGIS 3.44), documentée dans le README, et script `codes/decouper_ocsge_par_commune.sh`.
- Dossiers `donnees/traitees/ocsge_2019/` et `ocsge_2022/` produits par ce script : 36 shapefiles `insee_<code>.shp` chacun, 30 125 et 30 830 polygones, 25 025,27 ha, surfaces identiques à l'OCS d'origine couple CS×US par couple. Dossiers non versionnés.
- **Bloc 2 terminé** : `source_shapefile.py` (`lire_shapefile`) et `tests/verifier_shapefile.py`. Un shapefile fabriqué aux surfaces connues (trou, multipolygone, eau, couple inconnu) est lu juste ; les 72 shapefiles par commune égalent une requête SQL de GDAL (écart 4e-10 ha) et la surface de leur commune. Démonstration sur Lacroix-Falgarde (31259) : 39 659,5 tC en 2019, 39 599,4 tC en 2022, soit -60,1 tC (imperméabilisé +3,25 ha, cultures -2,33 ha).
- Deux pièges relevés : (1) sans `conda activate env_carbone`, GDAL ne trouve pas PROJ ; `source_shapefile.py` renseigne `PROJ_DATA` lui-même. (2) Les aires de l'outil sont planimétriques (Lambert-93) et dépassent de 0,08 à 0,10 % l'aire ellipsoïdale `$area` de QGIS : pour comparer avec QGIS, utiliser `area($geometry)`.
- **Bloc 3 terminé** (validé par Robin sur son bureau : « l'outil est trop bien ») : `interface_entree.py` (`SelecteurCommune` avec recherche sans accents par nom ou code INSEE, `PanneauEtat`, `EcranEntree`), `interface_principale.py` (fenêtre à deux onglets, texte de résultats provisoire), `main.py` et `tests/verifier_interface.py`. La fenêtre pilotée hors écran passe 32 contrôles : parcours complet à Lacroix-Falgarde (deux shapefiles, grille corrigée, écart de -60,1 tC), saisie à la main avec un seul état (7 095,5 tC à Ayguesvives), messages d'erreur. Captures hors écran relues : mise en page correcte, bouton « Calculer le bilan » toujours visible, texte aligné. `main.py` tourne hors écran sans planter.
- Commits du bloc 3 (44c6af0) et du bloc 4 (7612737).
- **Camembert des surfaces**, demandé par Robin : sous chaque grille de l'écran d'entrée, redessiné à chaque modification (`graphiques.dessiner_camembert`, `PanneauEtat.parts_camembert`). Les 12 classes sont regroupées en 6 parts (`config.GROUPES_CAMEMBERT`) : un camembert à 12 parts est illisible. Couleurs : palette de référence dataviz, validée dans l'ordre (daltoniens 9,1, vision normale 19,6) ; contraste sous 3:1 pour jaune, rose et vert d'eau, compensé par pourcentages, légende chiffrée et grille. Testé (`verifier_resultats`, partie 4 ; `verifier_interface`) et relu en captures.
- **Bloc 4 terminé** : `formats.py`, `graphiques.py` (stock par classe, surface et carbone, écart), `export.py` (CSV UTF-8 avec BOM, PNG 200 dpi), `interface_resultats.py` (chiffres clés, tableau, sous-onglets, boutons d'export) et `tests/verifier_resultats.py`. L'onglet provisoire en texte est remplacé. Quatre scripts de vérification passent (calcul, shapefile, interface, résultats). Captures hors écran relues : légende en bas (en haut elle chevauchait le titre), barres minuscules visibles, un et deux états.
- Palette des graphiques : la charte n'en a pas et ses bruns seuls échouent au validateur dataviz. Retenus : noisette (sol) et noisette claire (biomasse), gris éclairci (surface), rouille (diminution) et un bleu `#2F77BF` ajouté (augmentation), tout validé. Le bleu est à faire valider par Robin.
- Piège : le signe « − » (U+2212) dans un `QTableWidgetItem` fait planter `resizeColumnsToContents` (segfault) ; tiret ordinaire dans Qt, « − » seulement dans matplotlib.
- Choix de conception : surfaces de la grille arrondies à 0,0001 ha ; l'état 2 s'active par la case de son titre ; une police à chasse fixe est demandée explicitement (celle du système n'en est pas une dans Qt hors écran).

**Prochaine fois**
- Robin : essayer le camembert (modifier une surface dans la grille et voir la part bouger) puis l'onglet « Résultats » sur son bureau (surtout les exports CSV et PNG) et valider ou changer le bleu des augmentations.
- Bloc 5 : mode d'emploi dans le README (installation, utilisation pas à pas, prétraitement QGIS), documentation des classes présentes ou absentes, aperçu du README (capture de l'outil), éventuel ajout de la palette graphique dans la charte.
- Vérifier que `hackathon` apparaît dans `outils/references/architecture.md` (absent à ce jour).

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
