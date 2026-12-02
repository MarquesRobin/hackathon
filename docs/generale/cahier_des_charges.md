---
title: Cahier des charges — outil carbone expert
author: Robin Marques
date: 2026-12-01
updated: 2026-12-02
type: plan
status: active
tags:
  - hackathon
  - carbone
  - sols
  - python
  - cahier_des_charges
---
# Cahier des charges — outil carbone expert

> Le but de ce document est de fixer ce que fait l'outil carbone expert, comment il est découpé et dans quel ordre. Il contient le contexte, le périmètre de la v1, les données, la méthode de calcul, l'architecture des fichiers, l'interface, le plan de réalisation par blocs et les limites à connaître.

## Contexte

Pour préparer le diagnostic du PCAET du Sicoval, l'AUAT ne veut pas se reposer seulement sur les chiffres communaux de l'outil ALDO (ADEME). Elle demande trois choses :

1. cartographier les stocks de carbone du sol en 2019 et 2022, selon les méthodes ALDO et Muse ;
2. simuler le stock si les zones AU ouvertes étaient urbanisées à 50, 70 ou 100 % ;
3. rendre les résultats pédagogiques (infographie, webmapping, tableau de bord).

L'outil décrit ici répond à une partie de cette demande : **calculer et présenter le bilan carbone d'un état d'occupation du sol sur une commune, et comparer deux états**. Il fonctionne pour toutes les communes du référentiel ALDO (France métropolitaine hors Corse), pas seulement pour le Sicoval. La cartographie, la préparation des scénarios AU et le webmapping restent hors de l'outil (voir plus bas). Les autres projets du hackathon (FME, outil carbone public) sont présentés dans le README ; leur documentation est dans `docs/`.

---

## Périmètre de la v1

### Ce que l'outil fait

- Demander une **commune** (parmi celles du référentiel ALDO) et un ou deux **états** d'occupation du sol, par exemple 2019 et 2022.
- Pour chaque état : lire un shapefile OCS GE et le transformer en surfaces par classe de sol, ou laisser l'utilisateur saisir les surfaces directement.
- Laisser l'utilisateur corriger les surfaces avant le calcul.
- Calculer le stock de carbone par classe et au total, en tC.
- Avec deux états, calculer et afficher l'écart ; avec un seul, tout fonctionne sans cette partie.
- Afficher un tableau et des graphiques dans la fenêtre, et les exporter.

### Ce que l'outil ne fait pas (v1)

| Option écartée                   | Raison                                                                              |
| ---------------------------------- | ----------------------------------------------------------------------------------- |
| Carte, webmapping                  | La cartographie reste dans QGIS (`projet.qgz`).                                   |
| Zones AU et simulation automatique | L'utilisateur prépare l'OCS GE de sa zone, ou modifie les surfaces dans la grille. |
| Plusieurs communes en un passage   | Un shapefile = une commune. Mode « plusieurs communes » possible plus tard.       |
| Haies                              | Absentes de l'OCS GE ; Non pris en compte ici.                                      |
| tCO₂e                             | Seulement des tC en v1.                                                             |
| Zones humides, peupleraies         | Exclues par choix (aucune n'apparaît via la table CS×US).                         |
| Contrôle du shapefile             | On part du principe que l'utilisateur fournit un fichier correct.                   |
| Plus de deux états                | Deux états maximum.                                                                |

### Décisions prises (1er décembre 2026)

| Sujet              | Choix                                                                                                                             |
| ------------------ | --------------------------------------------------------------------------------------------------------------------------------- |
| Entrée            | Un shapefile = une commune, choisie dans l'interface ; plus de colonne commune ni de jointure.                                    |
| Territoire         | Toutes les communes de la table ALDO : 34 706 communes de France métropolitaine, hors Corse (94 départements, pas d'outre-mer). |
| Interface          | PyQt5.                                                                                                                            |
| Environnement      | Env conda dédié `env_carbone`, créé depuis `environment.yml` (bloc 0).                                                    |
| Découpage du code | Plusieurs petits fichiers, un `main.py` qui appelle les autres ; lisibilité avant optimisation.                                |
| Bibliothèques     | Pas de pandas ni geopandas : Python simple, GDAL pour le shapefile.                                                               |
| Référentiels     | L'Excel ALDO est lu une seule fois et converti en 3 CSV ; l'outil ne lit que les CSV.                                             |
| Développement     | Bloc par bloc, chaque bloc validé avant le suivant.                                                                             |
| Camembert          | Dans l'écran d'entrée, sous chaque grille, mis à jour en direct ; 6 groupes au lieu de 12 classes.                             |

---

## Fonctionnement en trois blocs

### Bloc 1 — Entrée

La commune se choisit en haut de l'onglet « Entrée », dans la liste de toutes les communes du référentiel (recherche par nom ou code INSEE). Pour chaque état, deux façons de remplir la grille de surfaces :

- choisir un shapefile puis cliquer sur « Calculer les surfaces » : l'outil lit les polygones, calcule leur surface, les regroupe par classe et remplit la grille ;
- ou remplir la grille directement, à partir de zéro (prédiction, scénario).

Dans les deux cas, les surfaces restent modifiables avant le calcul. L'état 2 est facultatif. **Sortie** : un objet `Etat` par état (commune, nom, surfaces par classe en ha).

### Bloc 2 — Calcul

**Entrée** : un `Etat` et les coefficients de sa commune. Pour chaque classe, l'outil multiplie la surface par le stock de référence de la commune (sol, biomasse), puis additionne. **Sortie** : un `Bilan` (une ligne par classe, plus le total). Avec deux états, un `Ecart` (état 2 moins état 1, par classe et au total).

### Bloc 3 — Restitution

Dans l'onglet « Résultats » : chiffres clés, tableau du bilan, trois graphiques, boutons d'export. Voir « Interface ».

---

## Données

### Fichiers utilisés par l'outil

| Fichier                                                                        | Rôle                                                            |
| ------------------------------------------------------------------------------ | ---------------------------------------------------------------- |
| `donnees/brutes/Tables_corres_OCSGE.xlsx`, feuille `tab_corres_aldo_ocsge` | Table (CS × US) vers classe ALDO : 14 couvertures × 20 usages. |
| même fichier, feuille `stocks_communes_2023`                                | Stocks de référence ALDO (tC/ha) pour 34 706 communes.         |
| Shapefile fourni par l'utilisateur                                             | État d'occupation du sol d'une commune.                         |

Les autres données du projet (OCS GE du Sicoval, communes, zones U/AU) servent à QGIS, notamment à préparer les shapefiles par commune, et ne sont pas utilisées par l'outil. Les shapefiles `donnees/traitees/ocsge_2019/` et `ocsge_2022/` (un par commune du Sicoval) sont fournis comme exemples, pour essayer l'outil et lancer les tests. Les feuilles `tab_corres_vdt_aldo_ocsol` et `libelle_aldo_verdeterre` ne sont pas utilisées non plus.

### Format du shapefile attendu

L'utilisateur fait ce prétraitement, l'outil ne le vérifie pas :

- **Découpé** sur la commune avec « Découper » (*Clip* dans QGIS), pas avec « Extraire par localisation » : sinon on garde des polygones entiers qui dépassent de la commune. Pour produire un fichier par commune sur tout un territoire, la procédure Intersection puis « Diviser la couche vectorielle » est décrite dans le README.
- **SCR projeté en mètres** (Lambert-93, EPSG:2154 pour la métropole). Les surfaces sont recalculées par l'outil à partir de la géométrie.
- Champs `CODE_CS` et `CODE_US` (nomenclature OCS GE). Leurs noms sont réglés dans `config.py`.

### Référentiels produits par `preparer_referentiels.py`

Trois CSV dans `donnees/traitees/`, séparateur `;`, UTF-8, décimale `.` :

| Fichier                       | Contenu                                                                                                                                                                                                     |
| ----------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `classes_aldo.csv`          | Dictionnaire des classes : `code` ; `libelle` ; `statut` (retenue, exclue ou sans_stock) ; `nom_excel_stocks` ; `nom_table_cs_us` ; `colonnes_biomasse`. Voir `docs/outil_carbone_expert/dictionnaire_classes.md`. |
| `correspondance_cs_us.csv`  | `cs` ; `us` ; `classe` (vide = non comptabilisé).                                                                                                                                                    |
| `coefficients_communes.csv` | `insee` ; `nom` ; puis `<code>_sol` et `<code>_biomasse` pour chacune des 12 classes. Environ 3,4 Mo.                                                                                               |

### Classes de sol

| Code normalisé          | Nom dans l'Excel (feuille stocks)        | Nom dans la table CS×US                 |
| ------------------------ | ---------------------------------------- | ---------------------------------------- |
| `cultures`             | cultures                                 | cultures                                 |
| `prairie_arboree`      | prairies zones arborées                 | prairies.zones.arborées                 |
| `prairie_herbacee`     | prairies zones herbacées                | prairies.zones.herbacées                |
| `prairie_arbustive`    | prairies zones arbustives                | prairies.zones.arbustives                |
| `verger`               | vergers                                  | vergers                                  |
| `vigne`                | vignes                                   | vignes                                   |
| `artif_impermeabilise` | sols artificiels imperméabilisés       | sols.artificiels.imperméabilisés       |
| `artif_arbustif`       | sols artificiels arbustifs               | sols.artificiels.arbustifs               |
| `artif_arbore`         | sols artificiels arborés et buissonants | sols.artificiels.arborés.et.buissonants |
| `foret_feuillu`        | forêt feuillu                           | forêt.feuillu                           |
| `foret_conifere`       | forêt conifere                          | forêt.conifere                          |
| `foret_mixte`          | forêt mixte                             | forêt.mixte                             |

Les noms de colonnes complets s'obtiennent en ajoutant `_sol_stock_de_reference_tC_ha-1` (Excel stocks) ou `_sol_stock_de_reference_tC_ha.1` (table CS×US). Les classes **zones humides** et **forêt peupleraie** existent dans l'Excel mais sont marquées « exclues ». Une ligne `non_classe` (eau, sols nus, névés, couples sans classe) complète la liste, à 0 tC/ha.

Au Sicoval, 11 de ces 12 classes apparaissent (`prairie_arboree` est absente). Cela ne gêne pas le calcul (voir `docs/outil_carbone_expert/dictionnaire_classes.md`).

---

## Méthode de calcul

Méthode ALDO : le stock d'une classe est sa surface multipliée par un stock de référence en tC/ha, propre à la commune.

```
stock_classe (tC) = surface (ha) × ( sol (tC/ha) + biomasse (tC/ha) )
stock_total (tC)  = somme des stocks de toutes les classes
```

- **Forêts** : la biomasse est la somme de trois colonnes de l'Excel (biomasse vivante, biomasse morte, litière).
- **Non classé** (eau, sols nus, névés, couples absents de la table) : 0 tC/ha. La surface reste visible dans une ligne dédiée, jamais ignorée en silence.
- **Vérification de la formule** : sur les 12 classes retenues, elle reproduit à l'identique la colonne `stock_total_tC` d'ALDO pour 10 classes. Les deux autres (`artif_impermeabilise`, `artif_arbustif`) diffèrent car l'Excel ALDO affiche pour chacune la surface artificielle totale de la commune et la répartit en interne à 80 % imperméabilisé et 20 % arbustif. L'outil n'a pas ce problème : chaque polygone OCS GE tombe dans une seule classe.

### Ordres de grandeur

Valeurs pour une commune standard du Sicoval (zone pédoclimatique 2_2 ; Espanès, en zone 4_2, a des stocks de sol plus faibles pour les cultures, prairies et forêts), à utiliser pour contrôler les résultats :

| Classe                   | Sol (tC/ha) | Biomasse (tC/ha) | Total (tC/ha) |
| ------------------------ | ----------- | ---------------- | ------------- |
| `cultures`             | 43          | 0                | 43            |
| `prairie_herbacee`     | 55          | 0                | 55            |
| `prairie_arbustive`    | 55          | 7                | 62            |
| `prairie_arboree`      | 55          | 44               | 99            |
| `verger`               | 46          | 16               | 62            |
| `vigne`                | 39          | 5                | 44            |
| `artif_impermeabilise` | 30          | 0                | 30            |
| `artif_arbustif`       | 55          | 7                | 62            |
| `artif_arbore`         | 83          | 44               | 127           |
| `foret_feuillu`        | 83          | 109,1            | 192,1         |
| `foret_conifere`       | 83          | 63,3             | 146,3         |
| `foret_mixte`          | 83          | 97,7             | 180,7         |

Sur tout le territoire, le sol varie par zone (une dizaine de valeurs par classe en France), la biomasse forestière varie fortement d'une commune à l'autre, et `verger`, `vigne` et `artif_impermeabilise` sont constants. Au Sicoval, 35 communes sur 36 ont des valeurs identiques.

---

## Architecture

### Arborescence

```
hackathon/
├── README.md
├── environment.yml              # environnement conda env_carbone
├── .gitignore
├── projet.qgz
├── codes/
│   ├── outil_carbone_expert/    # l'outil décrit dans ce document
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── structures.py
│   │   ├── formats.py
│   │   ├── preparer_referentiels.py
│   │   ├── referentiels.py
│   │   ├── source_shapefile.py
│   │   ├── calcul.py
│   │   ├── graphiques.py
│   │   ├── export.py
│   │   ├── interface_principale.py
│   │   ├── interface_entree.py
│   │   └── interface_resultats.py
│   ├── outil_carbone_publique/  # autre projet, voir le README
│   └── FME/                     # autre projet, voir le README
├── docs/
│   ├── generale/
│   │   ├── cahier_des_charges.md
│   │   └── marquePage_OCSGE.pdf    # nomenclature OCS GE (CS et US)
│   ├── outil_carbone_expert/
│   │   └── dictionnaire_classes.md
│   ├── outil_carbone_publique/
│   ├── FME/
│   └── styles/                  # styles QGIS de l'OCS GE
├── donnees/
│   ├── brutes/                  # Excel ALDO, OCS GE du Sicoval, communes, zones U/AU (non versionné)
│   └── traitees/                # les 3 CSV de référentiel, ocsge_2019/ et ocsge_2022/ (exemples), zones AU
├── membres_du_projet/           # CV des membres de l'équipe
└── mise_en_page/
    ├── images/                  # captures de nos cartes
    └── lien/                    # lien vers le dépôt GitHub des moteurs de rendu de carte
```

L'outil est un petit programme dans `codes/outil_carbone_expert/`. Seul `preparer_referentiels.py` doit être lancé en premier, une fois ; ensuite on lance toujours `main.py`.

### Rôle de chaque fichier

| Fichier                      | Rôle                                                                                                                                                                                                                                                                                                   | Dépend de                                                                                      |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| `main.py`                  | Une trentaine de lignes : crée l'application, charge les `Referentiels` (message clair si les CSV manquent), ouvre la fenêtre. Aucune logique.                                                                                                                                                      | `referentiels`, `interface_principale`                                                      |
| `config.py`                | Chemins du projet, noms des champs du shapefile (`CODE_CS`, `CODE_US`), classes retenues et exclues, conversion m² vers ha, couleurs et polices des graphiques, groupes du camembert.                                                                                                              | rien                                                                                            |
| `structures.py`            | Les objets qui circulent entre les fichiers : `Classe`, `Commune`, `Coefficient`, `Etat`, `LigneBilan`, `Bilan`, `LigneEcart`, `Ecart`.                                                                                                                                                 | rien                                                                                            |
| `preparer_referentiels.py` | À lancer une fois. Lit l'Excel et écrit les 3 CSV ; normalise les noms ; somme les biomasses des forêts ; affiche un résumé de contrôle. À relancer si ALDO publie une nouvelle version.                                                                                                         | `openpyxl`, `config`                                                                        |
| `referentiels.py`          | À chaque lancement, la classe `Referentiels` lit les CSV et fournit les classes, la table CS×US, la liste des communes et `coefficients_de(insee)`. Lève `CommuneIntrouvable` si la commune est absente.                                                                                       | `config`, `structures`                                                                      |
| `source_shapefile.py`      | `lire_shapefile(chemin, commune, correspondance, nom_etat)` : ouvre un shapefile, calcule l'aire de chaque polygone, regroupe par couple CS/US, passe aux classes ALDO et renvoie un `Etat`. Indique à GDAL où sont les données PROJ si l'environnement conda n'est pas activé.                 | GDAL, `config`, `structures`                                                                |
| `calcul.py`                | Le seul endroit où se trouvent les formules : `calculer_bilan(etat, coefficients, classes)` et `comparer(bilan_a, bilan_b)`. Ne lit aucun fichier et ne connaît pas la fenêtre ; testable dans un terminal.                                                                                      | `config`, `structures`                                                                      |
| `formats.py`               | `fr()` : nombres à la française (39 659,5). Partagé par les graphiques, l'export et l'interface.                                                                                                                                                                                                   | rien                                                                                            |
| `graphiques.py`            | `figure_stock_par_classe`, `figure_surface_et_carbone`, `figure_ecart`, `figure_message` : renvoient des figures matplotlib, sans fenêtre. `dessiner_camembert` redessine le camembert des surfaces de l'écran d'entrée dans une figure existante. Couleurs et polices dans `config.py`. | matplotlib, `config`, `formats`                                                             |
| `export.py`                | `ecrire_csv` (tous les états et l'écart, UTF-8 avec BOM, séparateur « ; ») et `ecrire_figures` (un PNG par graphique, 200 dpi).                                                                                                                                                                | `config`                                                                                      |
| `interface_principale.py`  | Fenêtre à deux onglets. Au clic sur « Calculer le bilan » : récupère les états, appelle `calcul.py`, envoie le résultat à l'onglet « Résultats » et garde `bilans` et `ecart`.                                                                                                        | PyQt5, `calcul`, `formats`, `interface_entree`, `interface_resultats`, `referentiels` |
| `interface_entree.py`      | `SelecteurCommune` (recherche par nom ou code INSEE, sans accents), `PanneauEtat` (shapefile, « Calculer les surfaces », grille modifiable, camembert des surfaces mis à jour à chaque modification) et `EcranEntree` (commune, deux états, bouton « Calculer le bilan »).                 | PyQt5, `source_shapefile`, `structures`                                                     |
| `interface_resultats.py`   | Onglet « Résultats » : titre, chiffres clés, sous-onglets Tableau / Stock par classe / Surface et carbone / Écart, boutons d'export.                                                                                                                                                               | PyQt5, `graphiques`, `export`, `formats`                                                  |

Règle : l'interface ne calcule rien et le calcul ne dessine rien. On peut ainsi changer de bibliothèque d'interface sans toucher à `calcul.py`.

### Objets échangés

```
Classe       code, libelle                          (référentiel)
Commune      insee, nom                             (référentiel)
Coefficient  sol, biomasse, total                   (tC/ha, pour une classe et une commune)
Etat         nom ("2019"), commune_insee, commune_nom,
             surfaces_ha {code_classe: ha}, non_classe_ha, source ("shapefile" ou "saisie")
LigneBilan   classe, libelle, surface_ha, sol_tc_ha, biomasse_tc_ha,
             stock_sol_tc, stock_biomasse_tc, stock_total_tc, part_surface, part_stock
Bilan        etat, lignes (12 classes puis non_classe), surface_totale_ha,
             stock_sol_tc, stock_biomasse_tc, stock_total_tc, stock_moyen_tc_ha
LigneEcart   classe, libelle, delta_surface_ha, delta_stock_tc
Ecart        bilan_a, bilan_b, lignes, delta_surface_totale_ha, delta_stock_total_tc   (B moins A)
```

### Flux de données

```
Excel ALDO --(une fois)--> 3 CSV
shapefile -> source_shapefile -> Etat -> grille éditable -> calcul -> Bilan -> graphiques / export
saisie à la main -----------------^
```

### Bibliothèques

| Bibliothèque    | Usage                                  | Fichier                      |
| ---------------- | -------------------------------------- | ---------------------------- |
| GDAL (`osgeo`) | Lire le shapefile, aires des polygones | `source_shapefile.py`      |
| PyQt5            | Fenêtre                               | `interface_*.py`           |
| matplotlib       | Graphiques                             | `graphiques.py`            |
| openpyxl         | Lire l'Excel, une seule fois           | `preparer_referentiels.py` |

---

## Interface

```
+----------------------------------------------------------------+
| [ Entrée ]  [ Résultats ]                                       |
+----------------------------------------------------------------+
| Commune                                                         |
| [ Lacroix-Falgarde (31259)                                    ] |
| Commune choisie : Lacroix-Falgarde (code INSEE 31259)           |
|                                                                 |
| État 1                              [x] État 2 (facultatif)     |
| Nom de l'état : [ 2019 ]            Nom de l'état : [ 2022 ]    |
| [Choisir un shapefile…] fichier     [Choisir un shapefile…] fichier
| [Calculer les surfaces] [Vider]     [Calculer les surfaces] [Vider]
| Classe              Surface         Classe              Surface |
| Cultures        331,6414 ha         Cultures        329,3072 ha |
| ... (12 classes)                    ...                         |
| Eau et non classé  11,7466 ha       Eau et non classé  11,7466 ha
| Total             610,3620 ha       Total             610,3620 ha
| Répartition de la surface           Répartition de la surface
| (camembert + légende)               (camembert + légende)       |
|                                                                 |
|                    [ Calculer le bilan ]   (toujours visible)   |
+----------------------------------------------------------------+
```

Écran d'entrée : la commune se cherche par son nom ou son code INSEE, avec ou sans accents ; le contenu défile sur un petit écran, le bouton « Calculer le bilan » reste visible. Les surfaces sont en hectares, arrondies à 0,0001 ha (1 m²). La ligne « Eau et non classé » et le total ne se modifient pas. L'état 2 s'active en cochant sa case.

Sous chaque grille, un **camembert de la surface** se redessine à chaque modification (vue graphique de ce qu'on saisit). Les 12 classes y sont regroupées en 6 parts : eau et non classé ; sols artificiels imperméabilisés ; sols artificiels végétalisés (arbustifs, arborés et buissonnants) ; cultures, vergers et vignes ; prairies ; forêts. Un camembert se lit mal au-delà de 6 parts et ne permet pas de comparer des valeurs proches : le détail par classe reste dans la grille, dans la légende (surface et part de chaque groupe) et dans les graphiques de l'onglet « Résultats ». Chaque groupe garde toujours la même couleur (palette de référence de la méthode dataviz, validée dans cet ordre : écart pour daltoniens 9,1, vision normale 19,6 ; trois teintes ont un contraste inférieur à 3:1 sur blanc, compensé par les pourcentages sur les parts, la légende chiffrée et la grille). Les groupes sont définis dans `config.py` (`GROUPES_CAMEMBERT`).

Onglet « Résultats » : le titre (la commune), une rangée de chiffres clés (le stock total de chaque état, et l'écart avec son pourcentage), puis quatre sous-onglets. « Tableau » : pour chaque état, surface, stock du sol, stock de la biomasse, stock total et part du stock, plus l'écart de surface et de stock avec deux états. Les trois autres sont des graphiques :

1. **Stock par classe** : barres empilées sol + biomasse, une rangée par classe, un panneau par état.
2. **Part de surface contre part de carbone** : montre par exemple qu'une classe occupe peu de surface mais beaucoup de carbone.
3. **Écart entre les deux états**, par classe : un panneau pour l'écart de surface (ha) et un pour l'écart de stock (tC) ; la diminution en rouille, l'augmentation en bleu (uniquement avec deux états).

Boutons : exporter le tableau (CSV), exporter les graphiques (PNG). Les exports s'ouvrent par défaut dans `mise_en_page/`.

**Couleurs et polices.** Police Lato, couleurs de `outils/references/charte_graphique.md` (encre pour le texte, gris, filet pour le quadrillage, noisette pour le carbone, rouille pour la diminution). La charte n'a pas encore de palette pour les graphiques, et ses teintes brunes sont trop proches pour distinguer deux séries (validateur de la méthode dataviz : écart insuffisant pour les daltoniens). Choix faits :

| Rôle                           | Couleur                                                                        | Validation                                                        |
| ------------------------------- | ------------------------------------------------------------------------------ | ----------------------------------------------------------------- |
| Carbone du sol / de la biomasse | noisette `#7A4B2A` / même teinte plus claire `#C79A72`                    | dégradé d'une teinte, tous les contrôles passent               |
| Part de la surface              | gris de la charte éclairci `#9A9086`                                        | contraste 3,1:1 sur blanc                                         |
| Diminution / augmentation       | rouille `#B8592F` / **bleu `#2F77BF`, ajouté, absent de la charte** | écart pour daltoniens 21 (cible 8), vision normale 26 (cible 15) |

Le bleu est une proposition à valider : s'il convient, l'ajouter à la charte (case « Graphiques et visualisations de données »). Pas d'infobulle au survol en v1 : toutes les valeurs sont dans l'onglet « Tableau ».

---

## Plan de réalisation

On code bloc par bloc ; chaque bloc se termine par une validation de Robin avant de passer au suivant.

| Bloc                               | Contenu                                                                                                                                  | Terminé quand                                                                                                                                                                                 |
| ---------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 0. Mise en place et référentiels | `environment.yml` et env `env_carbone` ; `config.py` ; `preparer_referentiels.py` ; les 3 CSV ; `docs/outil_carbone_expert/dictionnaire_classes.md` | Le résumé affiche 34 706 communes et 12 classes ; deux communes (dont Espanès) vérifiées à la main contre l'Excel.                                                                       |
| 1. Cœur de calcul                 | `structures.py`, `referentiels.py`, `calcul.py`                                                      | Dans un terminal, le bilan d'un `Etat` saisi à la main est juste ; avec les surfaces ALDO d'une commune, on retrouve les `stock_total_tC` ALDO des 10 classes qui suivent la formule.     |
| 2. Lecture du shapefile            | `source_shapefile.py`                                                                                 | Sur les 72 shapefiles par commune (2019 et 2022), les surfaces par classe égalent une requête SQL de GDAL et le total égale la surface de la commune ; démonstration sur Lacroix-Falgarde. |
| 3. Interface d'entrée             | `main.py`, `interface_principale.py`, `interface_entree.py`                                       | On choisit la commune, on charge un shapefile, on corrige la grille, on lance le calcul et on obtient le bilan (d'abord en texte, remplacé par l'onglet « Résultats » au bloc 4).          |
| 4. Résultats                      | `graphiques.py`, `interface_resultats.py`, `export.py`, `formats.py`                            | Tableau, trois graphiques et exports fonctionnent, avec un et deux états.                                                                                                                     |
| 5. Finitions                       | Mode d'emploi dans le README, prétraitement QGIS pas à pas, documentation des classes présentes ou absentes, aperçu du README        | Une personne extérieure peut installer et utiliser l'outil avec le README seul.                                                                                                               |

**Avancement** :

- Bloc 0 terminé le 1er décembre 2026 : 34 706 communes et 12 classes ; quatre communes, dont Espanès, comparées case par case à l'Excel sans aucun écart.
- Bloc 1 terminé le 1er décembre 2026 : exemples calculés à la main justes (Ayguesvives, Espanès) ; avec les surfaces ALDO des 34 706 communes, on retrouve les `stock_total_tC` ALDO des 10 classes comparables, à 0,003 tC près au maximum (forêts).
- Bloc 2 terminé le 2 décembre 2026 : surfaces des 72 shapefiles par commune égales à une requête SQL de GDAL (écart de l'ordre de 10⁻¹⁰ ha) et à la surface de chaque commune ; shapefile fabriqué lu juste (polygone troué, multipolygone, couple inconnu).
- Bloc 3 terminé le 2 décembre 2026 : la fenêtre, pilotée hors écran, passe le parcours complet (recherche de commune, deux shapefiles, correction de la grille, calcul, écart de -60,1 tC à Lacroix-Falgarde), la saisie à la main avec un seul état et les messages d'erreur. Essayé par Robin sur son bureau, qui valide l'outil.
- Bloc 4 terminé le 2 décembre 2026 : onglet « Résultats » (chiffres clés, tableau, trois graphiques, export CSV et PNG), vérifié avec des états aux valeurs connues (barres, ordre des classes, couleurs, totaux du CSV, taille des PNG). Pas encore validé explicitement par Robin sur son bureau.
- Camembert des surfaces ajouté à l'écran d'entrée le 2 décembre 2026 (demande de Robin après le bloc 4) : un par état, regroupement en 6 parts, couleurs fixes validées, mise à jour en direct.
- Vérification d'ensemble le 2 décembre 2026 : les 4 scripts de vérification (locaux, non versionnés) passent (134 contrôles : 27 + 15 + 40 + 52), le code ne contient ni import inutilisé ni fonction morte, la documentation a été relue et corrigée (cohérence avec le code, frontmatter, chemins cités).

Prochaine action : petites options demandées par Robin, puis bloc 5 (mode d'emploi).

---

## Limites et points d'attention

- **Stocks de référence, pas mesures.** Les résultats sont des estimations ALDO par classe de sol et par commune, pas des mesures de terrain.
- **Pratiques agricoles invisibles.** L'OCS GE ne distingue ni couverts végétaux, ni labour, ni agroforesterie. L'outil ne voit que les changements de classe, pas l'effet des pratiques que la commande évoque.
- **Résultats différents d'ALDO.** ALDO calcule avec ses propres surfaces communales ; l'outil recalcule les surfaces depuis l'OCS GE. Les totaux ne seront donc pas identiques, ce qui est normal.
- **Artificialisation.** Un sol imperméabilisé garde 30 tC/ha dans ALDO. Passer de cultures (43) à imperméabilisé ne coûte que 13 tC/ha, alors que passer d'une forêt de feuillus (192) à imperméabilisé en coûte environ 162. L'effet d'une urbanisation dépend donc surtout de ce qui est urbanisé.
- **Référentiel ALDO ancien.** Le tableau 2023 repose sur la couche communale de 2018 : une commune récemment fusionnée peut manquer ou porter un ancien code. Dans ce cas, un message clair doit s'afficher.
- **Couverture géographique.** La table ALDO contient 94 départements : ni la Corse (2A, 2B), ni l'outre-mer (97, 98). Pour ces communes, l'outil ne trouvera pas de coefficients.
- **Classes sans stock.** Eau (CS1.2.2), sols nus (CS1.2.1) et névés (CS1.2.3) n'ont aucune classe ALDO : leur surface apparaît en « non classé », à 0 tC.
- **Aires planimétriques.** Les surfaces sont calculées sur le plan du SCR du fichier (Lambert-93), ce qui donne de 0,08 à 0,10 % de plus que l'aire ellipsoïdale `$area` de QGIS (610,36 ha contre 609,86 ha à Lacroix-Falgarde). Négligeable pour le carbone ; pour comparer avec QGIS, utiliser `area($geometry)`.
- **Prétraitement.** Un shapefile non découpé ou en degrés donne des résultats faux sans alerte (pas de contrôle en v1).
- **Versionnement des données.** `donnees/brutes/` (environ 85 Mo, dont 24 Mo pour l'Excel) n'est pas versionné (`.gitignore`) : il faut le copier à part. À rouvrir si le dépôt doit être autonome. Les 3 CSV de `donnees/traitees/` (environ 3,4 Mo) et les shapefiles d'exemple `ocsge_2019/` et `ocsge_2022/` (environ 90 Mo) sont versionnés.

## Glossaire

| Terme   | Sens                                                                                                                                              |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| ALDO    | Outil de l'ADEME qui estime les stocks et flux de carbone d'un territoire.                                                                        |
| OCS GE  | Occupation du sol à grande échelle de l'IGN, décrite par une couverture (CS) et un usage (US).                                                 |
| CS, US  | Code de couverture du sol et code d'usage du sol dans l'OCS GE.                                                                                   |
| tC/ha   | Tonnes de carbone par hectare.                                                                                                                    |
| AU      | Zone à urbaniser d'un PLU.                                                                                                                       |
| PCAET   | Plan climat-air-énergie territorial.                                                                                                             |
| AUAT    | Agence d'urbanisme et d'aménagement Toulouse aire métropolitaine.                                                                               |
| dataviz | Méthode de création de graphiques utilisée par Claude, avec un script qui contrôle que les couleurs restent distinguables par les daltoniens. |
