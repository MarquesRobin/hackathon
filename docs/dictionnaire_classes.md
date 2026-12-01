---
title: Dictionnaire des classes de sol
author: Robin Marques
date: 2026-12-01
updated: 2026-12-01
type: reference
status: active
tags:
  - hackathon
  - carbone
  - aldo
  - classes
---

# Dictionnaire des classes de sol

> Le but de ce document est de faire le lien entre les noms de classes de sol écrits de trois façons différentes (Excel des stocks, table CS×US, outil) et de documenter les classes utilisées. Il contient la table des classes, les règles de normalisation, le calcul de la biomasse et les classes présentes au Sicoval.

## Une classe, trois écritures

Exemple avec la forêt de feuillus :

| Où | Écriture |
|---|---|
| Excel ALDO, feuille `stocks_communes_2023` | `forêt feuillu_sol_stock_de_reference_tC_ha-1` |
| Excel ALDO, feuille `tab_corres_aldo_ocsge` (table CS×US) | `forêt.feuillu_sol_stock_de_reference_tC_ha.1` |
| Outil | `foret_feuillu` |

Le fichier `donnees/traitees/classes_aldo.csv`, généré par `preparer_referentiels.py`, contient ce dictionnaire sous forme de CSV. La source de la liste est `config.py` (`CLASSES_RETENUES` et `CLASSES_EXCLUES`).

## Classes retenues (12)

Pour lire les noms complets, ajouter `_sol_stock_de_reference_tC_ha-1` au nom de l'Excel, ou `_sol_stock_de_reference_tC_ha.1` au nom de la table CS×US.

| Code normalisé | Libellé affiché | Nom dans l'Excel (stocks) | Nom dans la table CS×US |
|---|---|---|---|
| `cultures` | Cultures | cultures | cultures |
| `prairie_herbacee` | Prairies herbacées | prairies zones herbacées | prairies.zones.herbacées |
| `prairie_arbustive` | Prairies arbustives | prairies zones arbustives | prairies.zones.arbustives |
| `prairie_arboree` | Prairies arborées | prairies zones arborées | prairies.zones.arborées |
| `verger` | Vergers | vergers | vergers |
| `vigne` | Vignes | vignes | vignes |
| `artif_impermeabilise` | Sols artificiels imperméabilisés | sols artificiels imperméabilisés | sols.artificiels.imperméabilisés |
| `artif_arbustif` | Sols artificiels arbustifs | sols artificiels arbustifs | sols.artificiels.arbustifs |
| `artif_arbore` | Sols artificiels arborés et buissonnants | sols artificiels arborés et buissonants | sols.artificiels.arborés.et.buissonants |
| `foret_feuillu` | Forêt de feuillus | forêt feuillu | forêt.feuillu |
| `foret_conifere` | Forêt de conifères | forêt conifere | forêt.conifere |
| `foret_mixte` | Forêt mixte | forêt mixte | forêt.mixte |

L'orthographe « buissonants » est celle de l'Excel ALDO ; le libellé affiché est corrigé.

## Classes exclues (2)

| Code normalisé | Nom dans l'Excel | Raison |
|---|---|---|
| `zone_humide` | zones humides | Exclue par choix de Robin. |
| `foret_peupleraie` | forêt peupleraie | Exclue par choix de Robin. |

Elles existent dans l'Excel mais n'ont aucun coefficient dans `coefficients_communes.csv`. La table CS×US ne les utilise pas : aucun couple (CS, US) n'y mène.

## Ligne `non_classe`

Elle regroupe l'eau (CS1.2.2), les sols nus (CS1.2.1), les névés (CS1.2.3) et les couples (CS, US) dont la case est vide dans la table CS×US. Leur surface reste visible, leur stock vaut 0 tC/ha. Elle n'a pas de coefficients dans `coefficients_communes.csv`. Dans `classes_aldo.csv`, son statut est `sans_stock`.

## Règles de normalisation

- **Code normalisé** : minuscules, underscores, sans accent.
- **Nom dans la table CS×US** : le nom de l'Excel dont les espaces deviennent des points.
- **Suffixes** : `_sol_stock_de_reference_tC_ha-1` dans la feuille des stocks, `_sol_stock_de_reference_tC_ha.1` dans la table CS×US.

## Calcul de la biomasse

Dans `coefficients_communes.csv`, chaque classe a deux colonnes : `<code>_sol` et `<code>_biomasse`.

- **Classes simples** : `_biomasse` est la colonne `<nom>_biomasse_stock_de_reference_tC_ha-1` de l'Excel.
- **Forêts** : `_biomasse` est la **somme** de trois colonnes de l'Excel, `<nom>_biomasse_vivante_…`, `<nom>_biomasse_morte_…` et `<nom>_litiere_…`. Exemple, forêt de feuillus à Ayguesvives : 91,76 + 8,29 + 9 = 109,05 tC/ha.

## Classes présentes au Sicoval

L'OCS GE 2019 et 2022 du Sicoval utilise 11 des 12 classes. **`prairie_arboree` n'apparaît pas** : aucun polygone du Sicoval n'y mène. Cela ne gêne pas le calcul : une classe sans surface contribue pour 0 tC.

Une classe peut donc être absente d'un territoire sans que ce soit une erreur. L'outil affiche toujours les 12 classes dans la grille de saisie, avec 0 ha par défaut.
