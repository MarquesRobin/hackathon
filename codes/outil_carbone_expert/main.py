# -*- coding: utf-8 -*-
"""
main.py — lance l'outil carbone expert. Ce fichier ne contient aucune logique : il charge les
référentiels puis ouvre la fenêtre.

Lancement :
    conda activate env_carbone
    python codes/outil_carbone_expert/main.py

La première fois, il faut produire les référentiels (une seule fois) :
    python codes/outil_carbone_expert/preparer_referentiels.py
"""

import sys

from PyQt5.QtWidgets import QApplication, QMessageBox

from interface_principale import FenetrePrincipale, TITRE_FENETRE
from referentiels import Referentiels


def main():
    """Charge les référentiels, ouvre la fenêtre et renvoie le code de sortie du programme."""
    application = QApplication(sys.argv)
    application.setStyle("Fusion")

    try:
        referentiels = Referentiels()
    except (FileNotFoundError, ValueError) as probleme:
        QMessageBox.critical(None, TITRE_FENETRE, str(probleme))
        return 1

    fenetre = FenetrePrincipale(referentiels)
    fenetre.show()
    return application.exec_()


if __name__ == "__main__":
    sys.exit(main())
