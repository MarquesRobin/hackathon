# -*- coding: utf-8 -*-
"""
referentiels.py — lit les 3 CSV produits par preparer_referentiels.py.

À chaque lancement de l'outil, on crée UN objet Referentiels qui garde tout en mémoire :

    referentiels = Referentiels()
    referentiels.classes                   # les 12 classes retenues, dans l'ordre d'affichage
    referentiels.correspondance            # {(cs, us): code_classe}
    referentiels.communes                  # la liste de toutes les communes (objets Commune)
    referentiels.coefficients_de("31171")  # {code_classe: Coefficient} pour une commune

Seule la bibliothèque standard est nécessaire (openpyxl ne sert qu'à preparer_referentiels.py).
"""

import csv

import config
from structures import Classe, Coefficient, Commune


class CommuneIntrouvable(Exception):
    """La commune n'est pas dans la table ALDO."""


def _ouvrir(chemin):
    """Ouvre un CSV de référentiel ; message clair s'il n'a pas encore été produit."""
    if not chemin.exists():
        raise FileNotFoundError(
            f"Fichier introuvable : {chemin}\n"
            "Lancer d'abord : python codes/outil_carbone_expert/preparer_referentiels.py"
        )
    return open(chemin, newline="", encoding=config.ENCODAGE_CSV)


def _nombre(texte):
    """Texte du CSV -> nombre. Une case vide vaut 0 (cela ne se produit pas avec l'Excel ALDO 2023)."""
    return float(texte) if texte != "" else 0.0


class Referentiels:
    """Les classes, la table CS x US et les coefficients de toutes les communes."""

    def __init__(self):
        self.classes = self._lire_classes()
        self.correspondance = self._lire_correspondance()
        self.communes, self._lignes, self._positions = self._lire_coefficients()

    # --- lecture des 3 CSV ---------------------------------------------------
    def _lire_classes(self):
        """classes_aldo.csv -> liste des classes retenues (les exclues et non_classe sont ignorées)."""
        with _ouvrir(config.FICHIER_CLASSES) as fichier:
            lecteur = csv.DictReader(fichier, delimiter=config.SEPARATEUR_CSV)
            return [Classe(ligne["code"], ligne["libelle"])
                    for ligne in lecteur if ligne["statut"] == "retenue"]

    def _lire_correspondance(self):
        """correspondance_cs_us.csv -> dictionnaire {(cs, us): code_classe}.

        Les couples sans classe (eau, sols nus...) n'y figurent pas :
        pour eux, correspondance.get((cs, us)) renvoie None.
        """
        codes_connus = {classe.code for classe in self.classes}
        correspondance = {}
        with _ouvrir(config.FICHIER_CORRESPONDANCE) as fichier:
            lecteur = csv.DictReader(fichier, delimiter=config.SEPARATEUR_CSV)
            for ligne in lecteur:
                if ligne["classe"] == "":
                    continue
                if ligne["classe"] not in codes_connus:
                    raise ValueError(f"Classe inconnue dans {config.FICHIER_CORRESPONDANCE.name} : "
                                     f"{ligne['classe']!r}. Relancer preparer_referentiels.py.")
                correspondance[(ligne["cs"], ligne["us"])] = ligne["classe"]
        return correspondance

    def _lire_coefficients(self):
        """coefficients_communes.csv -> (liste des communes, lignes brutes par INSEE, positions des colonnes).

        On garde les lignes sous forme de texte et on ne convertit en nombres
        que la commune demandée : le chargement reste rapide pour 34 706 communes.
        """
        communes = []
        lignes = {}
        with _ouvrir(config.FICHIER_COEFFICIENTS) as fichier:
            lecteur = csv.reader(fichier, delimiter=config.SEPARATEUR_CSV)
            entete = next(lecteur)
            positions = {}  # {code_classe: (position de la colonne sol, position de la colonne biomasse)}
            for classe in self.classes:
                try:
                    positions[classe.code] = (entete.index(f"{classe.code}_sol"),
                                              entete.index(f"{classe.code}_biomasse"))
                except ValueError:
                    raise ValueError(f"Colonnes de la classe {classe.code!r} absentes de "
                                     f"{config.FICHIER_COEFFICIENTS.name}. Relancer preparer_referentiels.py.")
            for ligne in lecteur:
                communes.append(Commune(insee=ligne[0], nom=ligne[1]))
                lignes[ligne[0]] = ligne
        return communes, lignes, positions

    # --- ce que l'outil demande ----------------------------------------------
    def coefficients_de(self, insee):
        """Renvoie {code_classe: Coefficient} pour la commune (code INSEE sur 5 caractères)."""
        ligne = self._lignes.get(insee)
        if ligne is None:
            raise CommuneIntrouvable(
                f"Commune {insee} absente de la table ALDO "
                "(France métropolitaine hors Corse, communes de 2018) : "
                "elle est peut-être fusionnée, corse ou d'outre-mer."
            )
        return {code: Coefficient(sol=_nombre(ligne[i_sol]), biomasse=_nombre(ligne[i_bio]))
                for code, (i_sol, i_bio) in self._positions.items()}
