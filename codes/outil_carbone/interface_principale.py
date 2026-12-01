# -*- coding: utf-8 -*-
"""
interface_principale.py — la fenêtre de l'outil : deux onglets et l'enchaînement entrée -> calcul -> résultat.

    Onglet « Entrée »    : interface_entree.EcranEntree (commune, un ou deux états, grilles de surfaces)
    Onglet « Résultats » : pour l'instant, un simple texte (affichage provisoire).
                           Le tableau et les graphiques viendront avec interface_resultats.py.

C'est ici que l'interface rencontre le calcul : au clic sur « Calculer le bilan », on récupère les
états, on les passe à calcul.py, et on affiche ce qui revient. La fenêtre ne calcule rien elle-même.
"""

from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import QApplication, QMainWindow, QMessageBox, QPlainTextEdit, QTabWidget

from calcul import calculer_bilan, comparer
from interface_entree import EcranEntree
from referentiels import CommuneIntrouvable

TITRE_FENETRE = "Outil carbone des sols"

# Polices à chasse fixe, par ordre de préférence : Qt prend la première installée.
# (Une police à chasse fixe est nécessaire pour que les colonnes du texte restent alignées.)
POLICES_CHASSE_FIXE = ["DejaVu Sans Mono", "Liberation Mono", "Ubuntu Mono", "Courier New", "Monospace"]


# ---------------------------------------------------------------------------
# Mise en forme du texte provisoire des résultats
# ---------------------------------------------------------------------------
def fr(valeur, decimales=1, signe=False):
    """Nombre à la française : espace entre les milliers, virgule décimale (39 659,5)."""
    texte = f"{valeur:{'+' if signe else ''},.{decimales}f}"
    return texte.replace(",", " ").replace(".", ",")


def texte_bilan(bilan):
    """Le bilan d'un état sous forme de tableau en texte (seules les classes présentes sont listées)."""
    etat = bilan.etat
    lignes = [f"{etat.commune_nom} ({etat.commune_insee}) — état « {etat.nom} » (source : {etat.source})", "",
              f"{'Classe':42s} {'Surface ha':>12s} {'tC/ha':>8s} {'Stock tC':>14s} {'Part':>8s}"]
    for ligne in bilan.lignes:
        if ligne.surface_ha == 0:
            continue
        lignes.append(f"{ligne.libelle:42s} {fr(ligne.surface_ha, 2):>12s} "
                      f"{fr(ligne.sol_tc_ha + ligne.biomasse_tc_ha):>8s} {fr(ligne.stock_total_tc):>14s} "
                      f"{fr(100 * ligne.part_stock):>6s} %")
    lignes.append(f"{'TOTAL':42s} {fr(bilan.surface_totale_ha, 2):>12s} {fr(bilan.stock_moyen_tc_ha):>8s} "
                  f"{fr(bilan.stock_total_tc):>14s}")
    lignes.append(f"dont sol : {fr(bilan.stock_sol_tc)} tC ; biomasse : {fr(bilan.stock_biomasse_tc)} tC")
    return "\n".join(lignes)


def texte_ecart(ecart):
    """L'écart entre deux états (B moins A) sous forme de tableau en texte."""
    nom_a, nom_b = ecart.bilan_a.etat.nom, ecart.bilan_b.etat.nom
    lignes = [f"Écart : « {nom_b} » moins « {nom_a} »", "",
              f"{'Classe':42s} {'Écart ha':>12s} {'Écart tC':>14s}"]
    for ligne in ecart.lignes:
        if abs(ligne.delta_surface_ha) < 1e-9 and abs(ligne.delta_stock_tc) < 1e-9:
            continue
        lignes.append(f"{ligne.libelle:42s} {fr(ligne.delta_surface_ha, 2, True):>12s} "
                      f"{fr(ligne.delta_stock_tc, 1, True):>14s}")
    lignes.append(f"{'TOTAL':42s} {fr(ecart.delta_surface_totale_ha, 2, True):>12s} "
                  f"{fr(ecart.delta_stock_total_tc, 1, True):>14s}")
    return "\n".join(lignes)


def texte_resultats(bilans, ecart):
    """Tout le texte de l'onglet « Résultats »."""
    morceaux = [texte_bilan(bilan) for bilan in bilans]
    if ecart is not None:
        morceaux.append(texte_ecart(ecart))
    return ("\n\n" + "-" * 80 + "\n\n").join(morceaux)


# ---------------------------------------------------------------------------
# La fenêtre
# ---------------------------------------------------------------------------
class FenetrePrincipale(QMainWindow):
    """Fenêtre de l'outil carbone des sols."""

    def __init__(self, referentiels):
        super().__init__()
        self._referentiels = referentiels
        self.bilans = []   # les bilans du dernier calcul (1 ou 2), repris plus tard par les graphiques
        self.ecart = None  # l'écart du dernier calcul (None avec un seul état)

        self.ecran_entree = EcranEntree(referentiels)

        police = QFont()
        police.setFamilies(POLICES_CHASSE_FIXE)
        police.setStyleHint(QFont.Monospace)
        self.sortie = QPlainTextEdit()
        self.sortie.setReadOnly(True)
        self.sortie.setFont(police)
        self.sortie.setPlaceholderText("Aucun résultat : choisir une commune, remplir un état, puis « Calculer le bilan ».")

        self.onglets = QTabWidget()
        self.onglets.addTab(self.ecran_entree, "Entrée")
        self.onglets.addTab(self.sortie, "Résultats (provisoire)")
        self.setCentralWidget(self.onglets)
        self.setWindowTitle(TITRE_FENETRE)
        ecran = QApplication.primaryScreen().availableGeometry()  # la fenêtre ne dépasse jamais l'écran
        self.resize(min(1150, ecran.width() - 40), max(600, min(900, ecran.height() - 60)))

        # Les lambda font retrouver signaler() à chaque appel (utile pour les tests).
        self.ecran_entree.erreur.connect(lambda message: self.signaler(message))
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
        self.sortie.setPlainText(texte_resultats(bilans, ecart))
        self.onglets.setCurrentWidget(self.sortie)
