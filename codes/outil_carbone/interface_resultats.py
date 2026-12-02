# -*- coding: utf-8 -*-
"""
interface_resultats.py — l'onglet « Résultats » : synthèse chiffrée, tableau, trois graphiques, exports.

    afficher(bilans, ecart)   remplit tout l'onglet à partir des résultats de calcul.py

Dans l'onglet, de haut en bas :
    - le titre (la commune) et une rangée de chiffres clés : un par état, plus l'écart s'il y a deux états ;
    - quatre sous-onglets : Tableau, Stock par classe, Surface et carbone, Écart ;
    - les boutons d'export (tableau en CSV, graphiques en PNG).

Ce fichier ne calcule rien : il met en forme des Bilan et un Ecart déjà calculés (graphiques.py dessine,
export.py écrit les fichiers).

Attention : les textes affichés par Qt n'utilisent jamais le vrai signe moins « − » (U+2212) : dans un
tableau, il fait planter resizeColumnsToContents (segfault constaté avec Qt 5.15 de l'environnement).
Les négatifs s'écrivent avec le tiret ordinaire ; seuls les graphiques matplotlib emploient « − ».
"""

from pathlib import Path

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (QAbstractItemView, QFileDialog, QFrame, QHBoxLayout, QLabel, QPushButton,
                             QScrollArea, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)

import config
import export
import graphiques
from formats import fr
from structures import Commune

MESSAGE_SANS_ECART = "Cet écart demande deux états : cocher « État 2 » dans l'onglet Entrée."


# ---------------------------------------------------------------------------
# Ce qui est affiché, sous forme de textes (sans Qt : on peut le tester seul)
# ---------------------------------------------------------------------------
def construire_tuiles(bilans, ecart):
    """Les chiffres clés : liste de (intitulé, valeur, détail), un par état puis l'écart."""
    tuiles = []
    for bilan in bilans:
        tuiles.append((
            bilan.etat.nom,
            f"{fr(bilan.stock_total_tc, 0)} tC",
            f"{fr(bilan.stock_moyen_tc_ha)} tC/ha sur {fr(bilan.surface_totale_ha, 2)} ha",
        ))
    if ecart is not None:
        nom_a, nom_b = ecart.bilan_a.etat.nom, ecart.bilan_b.etat.nom
        stock_a = ecart.bilan_a.stock_total_tc
        detail = ""
        if stock_a > 0:
            detail = f"{fr(100 * ecart.delta_stock_total_tc / stock_a, 2, True)} % du stock de « {nom_a} »"
        tuiles.append((
            f"Écart : « {nom_b} » moins « {nom_a} »",
            f"{fr(ecart.delta_stock_total_tc, 1, True)} tC",
            detail,
        ))
    return tuiles


def construire_tableau(bilans, ecart):
    """Le tableau des résultats : (entêtes, lignes), tout en textes.

    Une ligne par classe présente dans au moins un état, puis « Total ». Pour chaque état : surface,
    stock du sol, stock de la biomasse, stock total, part du stock. Avec deux états : l'écart en plus.
    """
    entetes = ["Classe"]
    for bilan in bilans:
        nom = bilan.etat.nom
        entetes += [f"{nom}\nSurface (ha)", f"{nom}\nStock sol (tC)", f"{nom}\nStock biomasse (tC)",
                    f"{nom}\nStock total (tC)", f"{nom}\nPart du stock"]
    if ecart is not None:
        entetes += ["Écart\nSurface (ha)", "Écart\nStock (tC)"]

    par_bilan = [{ligne.classe: ligne for ligne in bilan.lignes} for bilan in bilans]
    par_ecart = {ligne.classe: ligne for ligne in ecart.lignes} if ecart is not None else {}
    lignes = []
    for code, modele in ((ligne.classe, ligne) for ligne in bilans[0].lignes):
        if not any(lignes_etat[code].surface_ha > 0 for lignes_etat in par_bilan):
            continue  # une classe absente de tous les états n'est pas listée
        ligne_texte = [modele.libelle]
        for lignes_etat in par_bilan:
            l = lignes_etat[code]
            ligne_texte += [fr(l.surface_ha, 2), fr(l.stock_sol_tc), fr(l.stock_biomasse_tc),
                            fr(l.stock_total_tc), f"{fr(100 * l.part_stock)} %"]
        if ecart is not None:
            e = par_ecart[code]
            ligne_texte += [fr(e.delta_surface_ha, 2, True), fr(e.delta_stock_tc, 1, True)]
        lignes.append(ligne_texte)

    total = ["Total"]
    for bilan in bilans:
        total += [fr(bilan.surface_totale_ha, 2), fr(bilan.stock_sol_tc), fr(bilan.stock_biomasse_tc),
                  fr(bilan.stock_total_tc), f"{fr(100.0 if bilan.stock_total_tc > 0 else 0.0)} %"]
    if ecart is not None:
        total += [fr(ecart.delta_surface_totale_ha, 2, True), fr(ecart.delta_stock_total_tc, 1, True)]
    lignes.append(total)
    return entetes, lignes


# ---------------------------------------------------------------------------
# L'onglet
# ---------------------------------------------------------------------------
class EcranResultats(QWidget):
    """Synthèse chiffrée, tableau, graphiques et exports d'un calcul."""

    erreur = pyqtSignal(str)  # message à montrer à l'utilisateur

    def __init__(self, parent=None):
        super().__init__(parent)
        self.bilans, self.ecart = [], None
        self.entetes, self.lignes = [], []   # le contenu du tableau, en textes
        self.figures = []                    # les graphiques exportables : liste de (nom_court, Figure)

        # --- en-tête : titre et chiffres clés ---
        self.titre = QLabel("Aucun résultat pour l'instant")
        police = self.titre.font()
        police.setBold(True)
        police.setPointSize(police.pointSize() + 4)
        self.titre.setFont(police)
        self.invite = QLabel("Choisir une commune et remplir un état dans l'onglet Entrée, "
                             "puis cliquer sur « Calculer le bilan ».")
        self.disposition_tuiles = QHBoxLayout()

        # --- sous-onglets ---
        self.table = QTableWidget()
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.verticalHeader().hide()
        self.zones = {}  # {nom_court: QScrollArea} : une zone par graphique
        self.onglets = QTabWidget()
        self.onglets.addTab(self.table, "Tableau")
        for nom_court, intitule in (("stock_par_classe", "Stock par classe"),
                                    ("surface_et_carbone", "Surface et carbone"), ("ecart", "Écart")):
            zone = QScrollArea()
            zone.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
            zone.setFrameShape(QFrame.NoFrame)
            zone.setStyleSheet(f"QScrollArea {{ background: {config.COULEUR_FOND}; }}")
            zone.viewport().setStyleSheet(f"background: {config.COULEUR_FOND};")
            self.zones[nom_court] = zone
            self.onglets.addTab(zone, intitule)

        # --- exports ---
        self.bouton_csv = QPushButton("Exporter le tableau (CSV)")
        self.bouton_png = QPushButton("Exporter les graphiques (PNG)")
        self.etat_export = QLabel("")
        for bouton in (self.bouton_csv, self.bouton_png):
            bouton.setEnabled(False)
        ligne_export = QHBoxLayout()
        ligne_export.addWidget(self.bouton_csv)
        ligne_export.addWidget(self.bouton_png)
        ligne_export.addWidget(self.etat_export, 1)

        disposition = QVBoxLayout(self)
        disposition.addWidget(self.titre)
        disposition.addWidget(self.invite)
        disposition.addLayout(self.disposition_tuiles)
        disposition.addWidget(self.onglets, 1)
        disposition.addLayout(ligne_export)

        self.bouton_csv.clicked.connect(lambda: self.exporter_csv())
        self.bouton_png.clicked.connect(lambda: self.exporter_png())

    # --- ce que la fenêtre principale utilise ----------------------------------
    def afficher(self, bilans, ecart):
        """Remplit tout l'onglet avec le résultat d'un calcul (un ou deux bilans, et l'écart éventuel)."""
        self.bilans, self.ecart = bilans, ecart
        etat = bilans[0].etat
        self.titre.setText(f"{etat.commune_nom} ({etat.commune_insee})")
        self.invite.hide()
        self._remplir_tuiles()
        self._remplir_tableau()
        self._remplir_figures()
        self.etat_export.setText("")
        self.bouton_csv.setEnabled(True)
        self.bouton_png.setEnabled(True)

    def exporter_csv(self, chemin=None):
        """Écrit le tableau en CSV. Sans chemin, demande où l'enregistrer. Renvoie le chemin écrit, ou None."""
        if not self.bilans:
            return None
        if chemin is None:
            etat = self.bilans[0].etat
            suggestion = self._dossier_par_defaut() / (
                f"bilan_carbone_{etat.commune_insee}_{export.nom_propre(etat.commune_nom)}.csv")
            chemin, _filtre = QFileDialog.getSaveFileName(self, "Exporter le tableau", str(suggestion), "CSV (*.csv)")
            if not chemin:
                return None
            if not chemin.lower().endswith(".csv"):
                chemin += ".csv"
        try:
            export.ecrire_csv(chemin, self.bilans, self.ecart)
        except OSError as probleme:
            self.erreur.emit(f"Impossible d'écrire le fichier :\n{probleme}")
            return None
        self.etat_export.setText(f"Tableau exporté : {chemin}")
        return Path(chemin)

    def exporter_png(self, dossier=None):
        """Écrit les graphiques en PNG dans un dossier. Sans dossier, demande lequel. Renvoie les fichiers écrits."""
        if not self.figures:
            return []
        if dossier is None:
            dossier = QFileDialog.getExistingDirectory(
                self, "Choisir le dossier où enregistrer les graphiques", str(self._dossier_par_defaut()))
            if not dossier:
                return []
        etat = self.bilans[0].etat
        try:
            chemins = export.ecrire_figures(dossier, self.figures, Commune(etat.commune_insee, etat.commune_nom))
        except OSError as probleme:
            self.erreur.emit(f"Impossible d'écrire les graphiques :\n{probleme}")
            return []
        self.etat_export.setText(f"{len(chemins)} graphiques exportés dans {dossier}")
        return chemins

    # --- fonctionnement interne --------------------------------------------------
    @staticmethod
    def _dossier_par_defaut():
        """Le dossier mise_en_page/ du projet s'il existe (convention du projet), sinon le dossier personnel."""
        dossier = config.DOSSIER_PROJET / "mise_en_page"
        return dossier if dossier.is_dir() else Path.home()

    def _remplir_tuiles(self):
        while self.disposition_tuiles.count():
            element = self.disposition_tuiles.takeAt(0)
            ancienne = element.widget()
            if ancienne is not None:
                ancienne.setParent(None)  # disparaît tout de suite ; deleteLater() libère la mémoire ensuite
                ancienne.deleteLater()
        for intitule, valeur, detail in construire_tuiles(self.bilans, self.ecart):
            tuile = QLabel(f"<span style='color:{config.COULEUR_GRIS}'>{intitule}</span><br>"
                           f"<span style='font-size:20pt; font-weight:600'>{valeur}</span><br>"
                           f"<span style='color:{config.COULEUR_GRIS}'>{detail}</span>")
            tuile.setTextFormat(Qt.RichText)
            tuile.setContentsMargins(0, 6, 36, 6)
            self.disposition_tuiles.addWidget(tuile)
        self.disposition_tuiles.addStretch(1)

    def _remplir_tableau(self):
        self.entetes, self.lignes = construire_tableau(self.bilans, self.ecart)
        self.table.clear()
        self.table.setColumnCount(len(self.entetes))
        self.table.setRowCount(len(self.lignes))
        self.table.setHorizontalHeaderLabels(self.entetes)
        for numero, ligne in enumerate(self.lignes):
            derniere = numero == len(self.lignes) - 1  # la ligne « Total » est en gras
            for colonne, texte in enumerate(ligne):
                objet = QTableWidgetItem(texte)
                objet.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter if colonne == 0 else Qt.AlignRight | Qt.AlignVCenter)
                if derniere:
                    police = objet.font()
                    police.setBold(True)
                    objet.setFont(police)
                self.table.setItem(numero, colonne, objet)
        self.table.resizeColumnsToContents()
        self.table.resizeRowsToContents()

    def _remplir_figures(self):
        figures = [("stock_par_classe", graphiques.figure_stock_par_classe(self.bilans)),
                   ("surface_et_carbone", graphiques.figure_surface_et_carbone(self.bilans))]
        if self.ecart is not None:
            figures.append(("ecart", graphiques.figure_ecart(self.ecart)))
        self.figures = figures  # ce qui sera exporté en PNG
        affichees = dict(figures)
        if self.ecart is None:  # le message n'est que montré : il n'est pas exporté
            affichees["ecart"] = graphiques.figure_message(MESSAGE_SANS_ECART)
        for nom_court, figure in affichees.items():
            self._montrer(self.zones[nom_court], figure)

    @staticmethod
    def _montrer(zone, figure):
        """Affiche une figure à sa taille d'origine (les barres gardent leur épaisseur) ; la zone défile si besoin."""
        canvas = FigureCanvasQTAgg(figure)
        largeur, hauteur = figure.get_size_inches() * figure.dpi
        canvas.setFixedSize(int(largeur), int(hauteur))
        zone.setWidget(canvas)
