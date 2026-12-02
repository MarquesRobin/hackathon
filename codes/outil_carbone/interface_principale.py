# -*- coding: utf-8 -*-
"""
interface_principale.py — la fenêtre de l'outil : deux onglets et l'enchaînement entrée -> calcul -> résultats.

    Onglet « Entrée »    : interface_entree.EcranEntree (commune, un ou deux états, grilles de surfaces)
    Onglet « Résultats » : interface_resultats.EcranResultats (chiffres clés, tableau, graphiques, exports)

C'est ici que l'interface rencontre le calcul : au clic sur « Calculer le bilan », on récupère les
états, on les passe à calcul.py, et on envoie le résultat à l'onglet « Résultats ».
La fenêtre ne calcule rien elle-même.
"""

from PyQt5.QtWidgets import QApplication, QMainWindow, QMessageBox, QTabWidget

from calcul import calculer_bilan, comparer
from formats import fr  # noqa: F401  (réexporté : d'autres fichiers et les tests l'importent d'ici)
from interface_entree import EcranEntree
from interface_resultats import EcranResultats
from referentiels import CommuneIntrouvable

TITRE_FENETRE = "Outil carbone des sols"


class FenetrePrincipale(QMainWindow):
    """Fenêtre de l'outil carbone des sols."""

    def __init__(self, referentiels):
        super().__init__()
        self._referentiels = referentiels
        self.bilans = []   # les bilans du dernier calcul (1 ou 2)
        self.ecart = None  # l'écart du dernier calcul (None avec un seul état)

        self.ecran_entree = EcranEntree(referentiels)
        self.ecran_resultats = EcranResultats()

        self.onglets = QTabWidget()
        self.onglets.addTab(self.ecran_entree, "Entrée")
        self.onglets.addTab(self.ecran_resultats, "Résultats")
        self.setCentralWidget(self.onglets)
        self.setWindowTitle(TITRE_FENETRE)
        ecran = QApplication.primaryScreen().availableGeometry()  # la fenêtre ne dépasse jamais l'écran
        self.resize(min(1150, ecran.width() - 40), max(600, min(900, ecran.height() - 60)))

        # Les lambda font retrouver signaler() à chaque appel (utile pour les tests).
        self.ecran_entree.erreur.connect(lambda message: self.signaler(message))
        self.ecran_resultats.erreur.connect(lambda message: self.signaler(message))
        self.ecran_entree.calcul_demande.connect(lambda: self.calculer())

    def signaler(self, message):
        """Montre un message à l'utilisateur."""
        QMessageBox.warning(self, TITRE_FENETRE, message)

    def calculer(self):
        """Calcule le bilan de chaque état saisi, compare les deux états s'il y en a deux, puis affiche."""
        try:
            etats = self.ecran_entree.etats()
            coefficients = self._referentiels.coefficients_de(etats[0].commune_insee)
            bilans = [calculer_bilan(etat, coefficients, self._referentiels.classes) for etat in etats]
            ecart = comparer(bilans[0], bilans[1]) if len(bilans) == 2 else None
        except (ValueError, CommuneIntrouvable) as probleme:
            self.signaler(str(probleme))
            return
        self.bilans, self.ecart = bilans, ecart
        self.ecran_resultats.afficher(bilans, ecart)
        self.onglets.setCurrentWidget(self.ecran_resultats)
