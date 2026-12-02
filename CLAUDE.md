---
title: CLAUDE.md — outil carbone des sols
author: Robin Marques
date: 2026-12-01
updated: 2026-12-01
type: instructions
status: active
tags:
  - claude
  - instructions
  - hackathon
---

# CLAUDE.md — outil carbone des sols

> Le but de ce document est de donner à Claude Code les instructions pour travailler dans le projet `hackathon` (outil carbone des sols). Il contient la description du projet, le workflow de session, les commandes pour le lancer, son architecture, sa structure, ses règles propres et ses documents de référence.

## Description du projet

Outil Python (interface PyQt5) qui calcule et présente le bilan carbone du sol d'une commune à partir d'un état d'occupation du sol (shapefile OCS GE ou surfaces saisies) et des stocks de référence ALDO. Il répond à une partie de la commande de l'AUAT pour le PCAET du Sicoval. Le projet contient aussi un projet QGIS et les données de travail.

## Workflow de session

Voir `~/documents/CLAUDE.md`. Préfixe todo : `[PROJETS]`. À lire en début de session : `MEMOIRE_VIVE.md`, puis `docs/cahier_des_charges.md` (en entier si la session code).

## Lancer le projet

Les blocs 0 (environnement et référentiels), 1 (cœur de calcul), 2 (lecture du shapefile), 3 (interface d'entrée) et 4 (résultats, graphiques, exports) sont terminés ; reste le bloc 5 (mode d'emploi et finitions). L'outil se construit bloc par bloc (voir le plan de réalisation du cahier des charges). Commandes :

```bash
# Préparer les référentiels, une seule fois (bloc 0)
conda activate env_carbone
python codes/outil_carbone/preparer_referentiels.py

# Vérifier le calcul (exemples à la main, comparaison avec ALDO)
python tests/verifier_calcul.py

# Vérifier la lecture des shapefiles (demande ocsge_2019/ et ocsge_2022/ dans donnees/traitees/)
python tests/verifier_shapefile.py

# Vérifier la fenêtre (pilotée hors écran, aucune fenêtre ne s'ouvre)
python tests/verifier_interface.py

# Vérifier les graphiques, les exports et l'onglet des résultats
python tests/verifier_resultats.py

# Lancer l'outil
python codes/outil_carbone/main.py
```

## Architecture

```
Excel ALDO --(une fois)--> 3 CSV (donnees/traitees/)
shapefile -> source_shapefile -> Etat -> grille éditable -> calcul -> Bilan -> graphiques / export
saisie à la main -----------------^
```

Le détail de chaque fichier est dans `docs/cahier_des_charges.md`, qui fait foi.

## Structure

```
hackathon/
├── CLAUDE.md
├── MEMOIRE_VIVE.md
├── README.md
├── projet.qgz
├── codes/
│   ├── proteger_donnees.sh
│   ├── decouper_ocsge_par_commune.sh   # un shapefile OCS GE par commune
│   └── outil_carbone/        # l'outil Python (main.py + petits modules)
├── docs/                     # cahier des charges, dictionnaire des classes, documentation OCS GE, styles
├── tests/                    # verifier_calcul.py, verifier_shapefile.py, verifier_interface.py, verifier_resultats.py
├── donnees/
│   ├── brutes/               # jamais modifiées
│   └── traitees/             # référentiels CSV et données produites
└── mise_en_page/
```

## Règles propres au projet

- **Ne jamais lire ni utiliser `~/documents/projets/hackathon_v2/`** : autre partie du groupe, approche différente, Robin ne veut pas en être influencé.
- **Bloc par bloc** : coder uniquement le bloc en cours et attendre la validation de Robin avant le suivant. Ne pas écrire de code d'un bloc futur.
- **Simplicité avant optimisation** : plusieurs petits fichiers, un `main.py` qui appelle les autres, code très commenté en français, pas de pandas ni geopandas. Robin veut comprendre l'ensemble.
- **Séparation calcul / interface** : `calcul.py` ne lit aucun fichier et ne connaît pas la fenêtre ; l'interface ne calcule rien.
- **Le cahier des charges fait foi** : toute décision nouvelle y est reportée (tableau « Décisions prises ») ; les décisions d'exclusion y sont listées (haies, tCO₂e, zones humides, peupleraies, zones AU, couche `DIFF`, carte, contrôle du shapefile).
- **Jamais le signe « − » (U+2212) dans un widget Qt** (tableau, étiquette) : il fait planter `resizeColumnsToContents`. Tiret ordinaire dans Qt ; « − » autorisé dans les figures matplotlib.
- **Graphiques** : couleurs et polices dans `config.py` ; toute nouvelle couleur de série se valide avec le validateur de la méthode dataviz.
- **Camembert de l'écran d'entrée** : 6 groupes de classes au plus (`config.GROUPES_CAMEMBERT`), une couleur fixe par groupe ; ne pas passer à 12 parts (illisible, et aucune palette de 12 teintes ne passe le validateur).
- **Données brutes en lecture seule** : ne jamais modifier `donnees/brutes/` (`codes/proteger_donnees.sh`).
- **Pas de contrôle du shapefile en v1** : on part du principe que l'utilisateur fournit un fichier correct, découpé sur une seule commune, en SCR métrique.

## Conventions

Voir `~/documents/CLAUDE.md` pour les conventions générales. Propres au projet : noms de fichiers et d'identifiants Python en minuscules avec underscores et sans accents ; commentaires et messages de l'interface en français ; chemins déduits de l'emplacement du script (jamais écrits en dur).

## Documents de référence

- `docs/cahier_des_charges.md` — périmètre, méthode de calcul, architecture, plan de réalisation
- `docs/21_MarquePage_OCSGEV6.pdf` — nomenclature OCS GE (CS et US)
- `donnees/brutes/Tables_corres_OCSGE.xlsx` — tables de correspondance et stocks ALDO
- `MEMOIRE_VIVE.md` — journal de session
