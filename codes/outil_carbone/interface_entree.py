# -*- coding: utf-8 -*-
"""
interface_entree.py — l'écran « Entrée » : la commune, un ou deux états, les grilles de surfaces.

Trois morceaux, du plus petit au plus grand :
    SelecteurCommune : champ de recherche (nom ou code INSEE) avec liste de suggestions
    PanneauEtat      : un état = nom + shapefile + bouton « Calculer les surfaces » + grille modifiable
                       + camembert des surfaces (mis à jour à chaque modification de la grille)
    EcranEntree      : l'écran complet (commune + 2 panneaux + bouton « Calculer le bilan »)

Ce fichier ne calcule aucun stock de carbone. Il récupère des surfaces (source_shapefile.py)
et fabrique des objets Etat que la fenêtre principale envoie à calcul.py.
"""

import unicodedata
from pathlib import Path

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt5.QtCore import QStringListModel, Qt, pyqtSignal
from PyQt5.QtWidgets import (QAbstractItemView, QApplication, QCompleter, QDoubleSpinBox, QFileDialog,
                             QFrame, QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton,
                             QScrollArea, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

import config
import graphiques
from source_shapefile import lire_shapefile
from structures import Etat

NB_SUGGESTIONS = 30          # nombre maximum de communes proposées pendant la frappe
DECIMALES_SURFACE = 4        # une surface est arrondie à 0,0001 ha (1 m²) dans la grille
SURFACE_MAXIMALE_HA = 10_000_000.0


# ---------------------------------------------------------------------------
# Recherche d'une commune
# ---------------------------------------------------------------------------
def normaliser(texte):
    """Minuscules, sans accents, tirets et apostrophes remplacés par des espaces.

    « Saint-Orens-de-Gameville » devient « saint orens de gameville » : on retrouve la commune
    en tapant « saint orens » ou « Saint-Orens », avec ou sans accents.
    """
    sans_accents = "".join(c for c in unicodedata.normalize("NFD", texte) if unicodedata.category(c) != "Mn")
    for caractere in "-'’":
        sans_accents = sans_accents.replace(caractere, " ")
    return " ".join(sans_accents.lower().split())


class SelecteurCommune(QWidget):
    """Champ de recherche d'une commune, avec une liste de suggestions pendant la frappe."""

    commune_changee = pyqtSignal(object)  # la Commune choisie, ou None si le texte a été modifié

    def __init__(self, communes, parent=None):
        super().__init__(parent)
        # Les communes sont rangées par nom ; on prépare une fois pour toutes le texte de recherche.
        self._communes = sorted(communes, key=lambda commune: normaliser(commune.nom))
        self._etiquettes = [f"{commune.nom} ({commune.insee})" for commune in self._communes]
        self._recherche = [normaliser(etiquette) for etiquette in self._etiquettes]
        self._par_etiquette = dict(zip(self._etiquettes, self._communes))
        self._par_insee = {commune.insee: commune for commune in self._communes}
        self._commune = None

        self.champ = QLineEdit()
        self.champ.setPlaceholderText("Rechercher une commune par son nom ou son code INSEE...")
        self.etat = QLabel()

        # Les suggestions sont calculées par nos soins (voir suggestions) : le « completer »
        # de Qt se contente de les afficher, sans les filtrer lui-même.
        self._modele = QStringListModel()
        self._completeur = QCompleter(self._modele, self)
        self._completeur.setCompletionMode(QCompleter.UnfilteredPopupCompletion)
        self._completeur.setCaseSensitivity(Qt.CaseInsensitive)
        self.champ.setCompleter(self._completeur)

        disposition = QVBoxLayout(self)
        disposition.setContentsMargins(0, 0, 0, 0)
        disposition.addWidget(self.champ)
        disposition.addWidget(self.etat)
        self._afficher_etat()

        self.champ.textEdited.connect(self._texte_modifie)
        self._completeur.activated[str].connect(self._etiquette_choisie)

    # --- ce que le reste de l'outil utilise ----------------------------------
    def commune(self):
        """La commune choisie (objet Commune), ou None."""
        return self._commune

    def choisir(self, insee):
        """Choisit une commune à partir de son code INSEE (utile pour les tests)."""
        self._definir_commune(self._par_insee[insee])

    def suggestions(self, texte):
        """Étiquettes « Nom (insee) » correspondant au texte tapé, les plus proches du début d'abord."""
        requete = normaliser(texte)
        if requete == "":
            return []
        debut, milieu = [], []
        for etiquette, recherche in zip(self._etiquettes, self._recherche):
            if recherche.startswith(requete):
                debut.append(etiquette)
            elif requete in recherche:
                milieu.append(etiquette)
        return (debut + milieu)[:NB_SUGGESTIONS]

    # --- réactions aux actions de l'utilisateur -------------------------------
    def _texte_modifie(self, texte):
        """Dès que le texte change, la commune choisie n'est plus garantie : on l'oublie."""
        if self._commune is not None:
            self._commune = None
            self.commune_changee.emit(None)
            self._afficher_etat()
        suggestions = self.suggestions(texte)
        self._modele.setStringList(suggestions)
        if suggestions:
            self._completeur.complete()

    def _etiquette_choisie(self, etiquette):
        commune = self._par_etiquette.get(etiquette)
        if commune is not None:
            self._definir_commune(commune)

    def _definir_commune(self, commune):
        self._commune = commune
        self.champ.setText(f"{commune.nom} ({commune.insee})")
        self._afficher_etat()
        self.commune_changee.emit(commune)

    def _afficher_etat(self):
        if self._commune is None:
            self.etat.setText("Aucune commune choisie : taper un nom ou un code INSEE, puis la choisir dans la liste.")
        else:
            self.etat.setText(f"Commune choisie : {self._commune.nom} (code INSEE {self._commune.insee})")


# ---------------------------------------------------------------------------
# Un état : nom, shapefile, grille de surfaces
# ---------------------------------------------------------------------------
class SpinSurface(QDoubleSpinBox):
    """Champ de saisie d'une surface en hectares : sans flèches, et la molette n'agit que s'il est sélectionné."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDecimals(DECIMALES_SURFACE)
        self.setRange(0.0, SURFACE_MAXIMALE_HA)
        self.setSuffix(" ha")
        self.setGroupSeparatorShown(True)
        self.setButtonSymbols(QDoubleSpinBox.NoButtons)
        self.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.setFocusPolicy(Qt.StrongFocus)

    def wheelEvent(self, evenement):
        """La molette ne change la valeur que si le champ est sélectionné."""
        if self.hasFocus():
            super().wheelEvent(evenement)
        else:
            evenement.ignore()  # on fait défiler la page, sans modifier la valeur par erreur


class PanneauEtat(QGroupBox):
    """Un état d'occupation du sol : on remplit la grille depuis un shapefile, ou à la main."""

    erreur = pyqtSignal(str)  # message à montrer à l'utilisateur

    def __init__(self, titre, nom_par_defaut, classes, correspondance, facultatif=False, parent=None):
        super().__init__(titre, parent)
        self._nom_par_defaut = nom_par_defaut
        self._correspondance = correspondance
        self._commune = None
        self._chemin = None
        self._source = "saisie"   # devient "shapefile" quand la grille est remplie depuis un fichier
        self._en_bloc = False     # vrai pendant qu'on remplit toute la grille : le total et le camembert attendent la fin
        if facultatif:
            self.setCheckable(True)
            self.setChecked(False)  # décochée : l'état n'est pas utilisé

        # --- en-tête : nom, fichier, boutons ---
        self.champ_nom = QLineEdit(nom_par_defaut)
        self.bouton_fichier = QPushButton("Choisir un shapefile…")
        self.etiquette_fichier = QLabel("Aucun fichier choisi")
        self.bouton_calculer = QPushButton("Calculer les surfaces")
        self.bouton_calculer.setEnabled(False)
        self.bouton_vider = QPushButton("Vider la grille")

        ligne_nom = QHBoxLayout()
        ligne_nom.addWidget(QLabel("Nom de l'état :"))
        ligne_nom.addWidget(self.champ_nom)
        ligne_fichier = QHBoxLayout()
        ligne_fichier.addWidget(self.bouton_fichier)
        ligne_fichier.addWidget(self.etiquette_fichier, 1)
        ligne_boutons = QHBoxLayout()
        ligne_boutons.addWidget(self.bouton_calculer)
        ligne_boutons.addWidget(self.bouton_vider)

        # --- grille : une ligne par classe, puis « non classé » et le total ---
        self._champs = {}  # {code_classe: SpinSurface}
        nb_lignes = len(classes) + 2
        self.table = QTableWidget(nb_lignes, 2)
        self.table.setHorizontalHeaderLabels(["Classe", "Surface"])
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        for numero, classe in enumerate(classes):
            self._ajouter_ligne(numero, classe.libelle, modifiable=True)
            self._champs[classe.code] = self.table.cellWidget(numero, 1)
        self._champ_non_classe = self._ajouter_ligne(len(classes), config.LIBELLE_NON_CLASSE, modifiable=False)
        self._champ_total = self._ajouter_ligne(len(classes) + 1, "Total", modifiable=False, gras=True)

        hauteur = self.table.horizontalHeader().height() + sum(self.table.rowHeight(i) for i in range(nb_lignes))
        self.table.setFixedHeight(hauteur + 2 * self.table.frameWidth())

        # --- camembert : la même information que la grille, en image ---
        self.titre_camembert = QLabel("Répartition de la surface")
        police_titre = self.titre_camembert.font()
        police_titre.setBold(True)
        self.titre_camembert.setFont(police_titre)
        self.figure_camembert = Figure(figsize=(graphiques.LARGEUR_CAMEMBERT, graphiques.HAUTEUR_CAMEMBERT),
                                       dpi=graphiques.DPI, facecolor=config.COULEUR_FOND)
        self._canvas_camembert = FigureCanvasQTAgg(self.figure_camembert)
        self._canvas_camembert.setFixedSize(int(graphiques.LARGEUR_CAMEMBERT * graphiques.DPI),
                                            int(graphiques.HAUTEUR_CAMEMBERT * graphiques.DPI))

        disposition = QVBoxLayout(self)
        disposition.addLayout(ligne_nom)
        disposition.addLayout(ligne_fichier)
        disposition.addLayout(ligne_boutons)
        disposition.addWidget(self.table)
        disposition.addWidget(self.titre_camembert)
        disposition.addWidget(self._canvas_camembert, alignment=Qt.AlignHCenter)
        disposition.addStretch(1)

        # --- branchements ---
        self.bouton_fichier.clicked.connect(lambda: self._choisir_fichier())
        self.bouton_calculer.clicked.connect(lambda: self.calculer_surfaces())
        self.bouton_vider.clicked.connect(lambda: self.vider())
        for champ in self._champs.values():
            champ.valueChanged.connect(lambda _valeur: self._mettre_a_jour_total())
        self._champ_non_classe.valueChanged.connect(lambda _valeur: self._mettre_a_jour_total())
        self._redessiner_camembert()  # grille vide : le camembert affiche un message

    def _ajouter_ligne(self, numero, libelle, modifiable, gras=False):
        """Ajoute une ligne (libellé + champ de surface) à la grille et renvoie le champ."""
        objet = QTableWidgetItem(libelle)
        objet.setFlags(Qt.ItemIsEnabled)
        if gras:
            police = objet.font()
            police.setBold(True)
            objet.setFont(police)
        self.table.setItem(numero, 0, objet)
        champ = SpinSurface()
        champ.setReadOnly(not modifiable)
        if gras:
            police = champ.font()
            police.setBold(True)
            champ.setFont(police)
        self.table.setCellWidget(numero, 1, champ)
        return champ

    # --- ce que l'écran d'entrée utilise -------------------------------------
    def est_utilise(self):
        """Vrai pour l'état 1 ; pour l'état 2, vrai seulement si la case du titre est cochée."""
        return self.isChecked() if self.isCheckable() else True

    def definir_commune(self, commune):
        """Mémorise la commune choisie (appelé par le sélecteur de commune)."""
        self._commune = commune

    def definir_shapefile(self, chemin):
        """Mémorise le shapefile à lire (appelé après le choix du fichier, ou directement par les tests)."""
        self._chemin = Path(chemin)
        self.etiquette_fichier.setText(self._chemin.name)
        self.etiquette_fichier.setToolTip(str(self._chemin))
        self.bouton_calculer.setEnabled(True)

    def calculer_surfaces(self):
        """Lit le shapefile choisi et remplit la grille."""
        if self._commune is None:
            self.erreur.emit("Choisir d'abord une commune.")
            return
        if self._chemin is None:
            self.erreur.emit("Choisir d'abord un shapefile.")
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            etat = lire_shapefile(self._chemin, self._commune, self._correspondance, nom_etat=self.nom())
        except Exception as probleme:  # fichier illisible, champ absent... : on prévient au lieu de planter
            self.erreur.emit(f"Impossible de lire le shapefile « {self._chemin.name} » :\n{probleme}")
            return
        finally:
            QApplication.restoreOverrideCursor()
        self.remplir(etat)
        self._source = "shapefile"

    def remplir(self, etat):
        """Écrit les surfaces d'un Etat dans la grille."""
        self._en_bloc = True  # le total et le camembert ne sont recalculés qu'une fois, à la fin
        try:
            for code, champ in self._champs.items():
                champ.setValue(etat.surfaces_ha.get(code, 0.0))
            self._champ_non_classe.setValue(etat.non_classe_ha)
        finally:
            self._en_bloc = False
        self._mettre_a_jour_total()

    def vider(self):
        """Remet toute la grille à zéro (saisie à la main)."""
        self._en_bloc = True
        try:
            for champ in self._champs.values():
                champ.setValue(0.0)
            self._champ_non_classe.setValue(0.0)
        finally:
            self._en_bloc = False
        self._mettre_a_jour_total()
        self._source = "saisie"

    def champ_de(self, code_classe):
        """Le champ de saisie d'une classe (utile pour les tests)."""
        return self._champs[code_classe]

    def nom(self):
        """Le nom de l'état saisi par l'utilisateur, ou le nom par défaut s'il est vide."""
        return self.champ_nom.text().strip() or self._nom_par_defaut

    def surfaces(self):
        """Les surfaces de la grille : {code_classe: ha}."""
        return {code: champ.value() for code, champ in self._champs.items()}

    def parts_camembert(self):
        """Ce que montre le camembert : {libellé du groupe: ha}, les six groupes, même à 0 ha."""
        groupes = graphiques.surfaces_par_groupe(self.surfaces(), self._champ_non_classe.value())
        return {libelle: ha for _code, libelle, _couleur, ha in groupes}

    def total_ha(self):
        """Le total de la grille, en hectares (y compris « eau et non classé »)."""
        return self._champ_total.value()

    def etat(self, commune):
        """Fabrique l'Etat décrit par la grille."""
        return Etat(
            nom=self.nom(),
            commune_insee=commune.insee,
            commune_nom=commune.nom,
            surfaces_ha=self.surfaces(),
            non_classe_ha=self._champ_non_classe.value(),
            source=self._source,
        )

    # --- fonctionnement interne ------------------------------------------------
    def _choisir_fichier(self):
        chemin, _filtre = QFileDialog.getOpenFileName(
            self, "Choisir un shapefile", str(config.DOSSIER_TRAITEES), "Shapefile (*.shp)")
        if chemin:
            self.definir_shapefile(chemin)

    def _mettre_a_jour_total(self):
        if self._en_bloc:
            return  # on est en train de remplir toute la grille : on recalcule à la fin
        total = sum(champ.value() for champ in self._champs.values()) + self._champ_non_classe.value()
        self._champ_total.setValue(total)
        self._redessiner_camembert()

    def _redessiner_camembert(self):
        graphiques.dessiner_camembert(self.figure_camembert, self.surfaces(), self._champ_non_classe.value())
        self._canvas_camembert.draw_idle()


# ---------------------------------------------------------------------------
# L'écran complet
# ---------------------------------------------------------------------------
class EcranEntree(QWidget):
    """Commune, état 1, état 2 (facultatif) et bouton « Calculer le bilan »."""

    calcul_demande = pyqtSignal()
    erreur = pyqtSignal(str)

    def __init__(self, referentiels, parent=None):
        super().__init__(parent)
        self.selecteur = SelecteurCommune(referentiels.communes)
        self.panneau_1 = PanneauEtat("État 1", "État 1", referentiels.classes, referentiels.correspondance)
        self.panneau_2 = PanneauEtat("État 2 (facultatif)", "État 2", referentiels.classes,
                                     referentiels.correspondance, facultatif=True)
        self.bouton_bilan = QPushButton("Calculer le bilan")

        titre_commune = QLabel("Commune")
        police = titre_commune.font()
        police.setBold(True)
        titre_commune.setFont(police)

        panneaux = QHBoxLayout()
        panneaux.addWidget(self.panneau_1)
        panneaux.addWidget(self.panneau_2)

        # Le contenu défile si l'écran est petit ; le bouton « Calculer le bilan » reste toujours visible en bas.
        contenu = QWidget()
        disposition_contenu = QVBoxLayout(contenu)
        disposition_contenu.addWidget(titre_commune)
        disposition_contenu.addWidget(self.selecteur)
        disposition_contenu.addLayout(panneaux)
        defilement = QScrollArea()
        defilement.setWidgetResizable(True)
        defilement.setFrameShape(QFrame.NoFrame)
        defilement.setWidget(contenu)

        disposition = QVBoxLayout(self)
        disposition.addWidget(defilement)
        disposition.addWidget(self.bouton_bilan, alignment=Qt.AlignHCenter)

        self.selecteur.commune_changee.connect(self.panneau_1.definir_commune)
        self.selecteur.commune_changee.connect(self.panneau_2.definir_commune)
        self.panneau_1.erreur.connect(self.erreur)
        self.panneau_2.erreur.connect(self.erreur)
        self.bouton_bilan.clicked.connect(lambda: self.calcul_demande.emit())

    def commune(self):
        """La commune choisie (objet Commune), ou None."""
        return self.selecteur.commune()

    def etats(self):
        """Les états à calculer : l'état 1, puis l'état 2 s'il est coché. Lève ValueError si aucune commune."""
        commune = self.commune()
        if commune is None:
            raise ValueError("Choisir d'abord une commune.")
        etats = [self.panneau_1.etat(commune)]
        if self.panneau_2.est_utilise():
            etats.append(self.panneau_2.etat(commune))
        return etats
