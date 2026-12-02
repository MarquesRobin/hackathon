# -*- coding: utf-8 -*-
"""
formats.py — mise en forme des nombres à la française, partagée par les graphiques, l'export et l'interface.

    fr(39659.5)            ->  "39 659,5"
    fr(-60.1, 1, True)     ->  "-60,1"
    fr(3.25, 2, True)      ->  "+3,25"
    moins_typographique()  ->  remplace le tiret "-" d'un nombre négatif par le vrai signe moins "−"

Ce fichier n'importe rien : il ne dépend ni de l'interface ni des fichiers de l'outil.
"""


def fr(valeur, decimales=1, signe=False):
    """Nombre à la française : espace entre les milliers, virgule décimale.

    signe=True ajoute un « + » devant les nombres positifs (utile pour un écart).
    """
    texte = f"{valeur:{'+' if signe else ''},.{decimales}f}"
    return texte.replace(",", " ").replace(".", ",")


def moins_typographique(texte):
    """Remplace le tiret des nombres négatifs par le signe moins « − » (plus lisible sur un graphique)."""
    return texte.replace("-", "−")
