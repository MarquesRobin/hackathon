# -*- coding: utf-8 -*-
"""
structures.py — les objets qui circulent entre les fichiers de l'outil.

    Classe, Commune, Coefficient : les référentiels (lus dans les CSV)
    Etat                         : ce que l'utilisateur donne (une commune + des surfaces par classe)
    LigneBilan, Bilan            : le résultat du calcul pour un état
    LigneEcart, Ecart            : la différence entre deux bilans (état B moins état A)

Ce fichier ne contient que des données : aucun calcul, aucune lecture de fichier.
"""

from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# Référentiels
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Classe:
    """Une classe de sol ALDO (une ligne retenue de classes_aldo.csv)."""
    code: str      # code normalisé, exemple "foret_feuillu"
    libelle: str   # libellé affiché, exemple "Forêt de feuillus"


@dataclass(frozen=True)
class Commune:
    """Une commune de la table ALDO."""
    insee: str     # code INSEE sur 5 caractères, exemple "31171"
    nom: str       # exemple "Espanès"


@dataclass(frozen=True)
class Coefficient:
    """Stock de référence d'une classe pour une commune, en tC par hectare."""
    sol: float       # carbone du sol
    biomasse: float  # carbone de la biomasse (forêts : vivante + morte + litière)

    @property
    def total(self):
        """Sol + biomasse."""
        return self.sol + self.biomasse


# ---------------------------------------------------------------------------
# L'état d'occupation du sol donné par l'utilisateur
# ---------------------------------------------------------------------------
@dataclass
class Etat:
    """Un état d'occupation du sol sur une commune (exemple : « 2019 »)."""
    nom: str                    # nom donné par l'utilisateur, exemple "2019"
    commune_insee: str
    commune_nom: str
    surfaces_ha: dict = field(default_factory=dict)  # {code_classe: surface en ha}
    non_classe_ha: float = 0.0  # eau, sols nus, couples (CS, US) sans classe
    source: str = "saisie"      # "shapefile" ou "saisie"


# ---------------------------------------------------------------------------
# Le résultat du calcul
# ---------------------------------------------------------------------------
@dataclass
class LigneBilan:
    """Une ligne du bilan : une classe de sol (ou la ligne « non classé »)."""
    classe: str                 # code de la classe
    libelle: str
    surface_ha: float
    sol_tc_ha: float            # coefficient utilisé
    biomasse_tc_ha: float       # coefficient utilisé
    stock_sol_tc: float         # surface x sol
    stock_biomasse_tc: float    # surface x biomasse
    stock_total_tc: float       # stock_sol + stock_biomasse
    part_surface: float = 0.0   # part de la surface totale (entre 0 et 1)
    part_stock: float = 0.0     # part du stock total (entre 0 et 1)


@dataclass
class Bilan:
    """Le bilan carbone d'un état : une ligne par classe, puis les totaux."""
    etat: Etat
    lignes: list               # liste de LigneBilan : les classes dans l'ordre d'affichage, puis non_classe
    surface_totale_ha: float   # y compris la surface non classée
    stock_sol_tc: float
    stock_biomasse_tc: float
    stock_total_tc: float
    stock_moyen_tc_ha: float   # stock total / surface totale

    def ligne(self, code):
        """Renvoie la LigneBilan d'une classe à partir de son code."""
        for ligne in self.lignes:
            if ligne.classe == code:
                return ligne
        raise KeyError(code)


@dataclass
class LigneEcart:
    """L'écart d'une classe entre deux bilans (B moins A)."""
    classe: str
    libelle: str
    delta_surface_ha: float
    delta_stock_tc: float


@dataclass
class Ecart:
    """L'écart entre deux bilans d'une même commune : bilan B moins bilan A."""
    bilan_a: Bilan
    bilan_b: Bilan
    lignes: list                    # liste de LigneEcart, dans le même ordre que les bilans
    delta_surface_totale_ha: float
    delta_stock_total_tc: float
