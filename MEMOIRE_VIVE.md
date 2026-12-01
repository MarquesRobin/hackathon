---
title: Mémoire vive — outil carbone des sols
author: Robin Marques
date: 2026-12-01
updated: 2026-12-01
type: suivi
status: active
tags:
  - suivi
  - memoire_vive
  - hackathon
---

# Mémoire vive — outil carbone des sols

> Le but de ce document est de retrouver rapidement le contexte de travail d'une session à l'autre. Il contient une entrée par session, la plus récente en haut, avec ce qui a été réalisé et ce qui reste à faire la prochaine fois.

## Session du 2026-12-01

**Réalisé**
- Lecture des conventions de `outils/` et inspection des données (OCS GE 2019/2022, communes, zones U/AU, `Tables_corres_OCSGE.xlsx`).
- Vérification de la méthode : `surface × (sol + biomasse)` reproduit `stock_total_tC` d'ALDO pour 10 des 12 classes retenues ; les 2 autres (sols artificiels imperméabilisés et arbustifs) diffèrent car ALDO répartit la surface artificielle à 80 / 20 en interne, sans effet sur l'outil.
- Constat qui a motivé « un shapefile = une commune » : 724 polygones OCS (2,4 %) chevauchent plusieurs communes mais couvrent 48,7 % de la surface, donc une jointure par localisation fausserait les communes.
- Décisions prises avec Robin : deux états maximum (2019 et 2022), pas de carte, pas de haies ni de tCO₂e en v1, couche `DIFF` et zones AU hors outil, PyQt5, environnement conda dédié.
- Création de `docs/cahier_des_charges.md`, `CLAUDE.md`, `MEMOIRE_VIVE.md`, remplissage du `README.md`, ajout d'un `.gitignore` et `git init` (aucun commit).
- **Bloc 0 terminé** : `environment.yml` et env conda `env_carbone` créé (python 3.11.18, GDAL 3.13.3, PyQt5 5.15.11, matplotlib 3.11.2, openpyxl 3.1.5), `config.py`, `preparer_referentiels.py`, les 3 CSV de `donnees/traitees/` (34 706 communes, 12 classes, 280 couples CS×US dont 135 rattachés à une classe) et `docs/dictionnaire_classes.md`. Quatre communes (Espanès, Ayguesvives, Ayse, L'Abergement-Clémenciat) comparées case par case à l'Excel : 0 écart. Résultats identiques avec le Python de conda base et avec `env_carbone`.
- Premier commit (bloc 0). `donnees/brutes/` (94 Mo) est ignoré par `.gitignore` pour l'instant : choix par défaut réversible, à confirmer par Robin.
- Constat : la table ALDO contient 94 départements, sans Corse ni outre-mer. L'outil couvre donc la France métropolitaine hors Corse (cahier des charges, README et dictionnaire mis à jour).

**Prochaine fois**
- Bloc 1 : `structures.py`, `referentiels.py`, `calcul.py`. Terminé quand le bilan d'un `Etat` saisi à la main est juste et que, avec les surfaces ALDO d'une commune, on retrouve les `stock_total_tC` ALDO des 10 classes qui suivent la formule.
- Bloc 2 (à anticiper) : appeler `ogr.UseExceptions()` dans `source_shapefile.py`, GDAL 3.13 affiche un avertissement sinon.
- Bloc 3 (à anticiper) : sous Wayland, Qt peut demander `QT_QPA_PLATFORM=xcb` si la fenêtre ne s'ouvre pas.
- Robin : découper l'OCS GE 2019 sur une commune de test avec « Découper » dans QGIS (de préférence avec un peu de forêt et un peu d'eau).
- Vérifier que `hackathon` apparaît dans `outils/references/architecture.md` (absent à ce jour).

---
