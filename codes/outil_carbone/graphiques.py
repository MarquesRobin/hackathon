# -*- coding: utf-8 -*-
"""
graphiques.py — les trois graphiques de l'outil, sous forme de figures matplotlib.

    figure_stock_par_classe(bilans)    carbone du sol + de la biomasse, par classe (un panneau par état)
    figure_surface_et_carbone(bilans)  part de la surface contre part du carbone, par classe
    figure_ecart(ecart)                écart de surface et de stock entre deux états
    figure_message(texte)              une figure qui n'affiche qu'un message (rien à représenter)

Chaque fonction renvoie un objet Figure. Aucune ne crée de fenêtre : l'interface affiche la figure
(interface_resultats.py) et export.py l'enregistre en PNG.

Règles de dessin (couleurs et polices dans config.py) :
  - barres horizontales de 24 px au plus, 2 px de blanc entre deux segments qui se touchent ;
  - quadrillage et axes en traits fins très discrets, sans cadre ;
  - une légende dès qu'il y a deux séries, la valeur au bout des barres seulement quand c'est utile ;
  - le texte garde toujours la couleur du texte, jamais celle des barres ;
  - les valeurs exactes de tous les graphiques sont dans l'onglet « Tableau » et dans l'export CSV.
"""

import math

import matplotlib
from matplotlib.figure import Figure
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import FuncFormatter

import config
from formats import fr, moins_typographique

# Polices et couleurs de texte par défaut pour toutes les figures de l'outil.
matplotlib.rcParams.update({
    "font.family": config.POLICES_GRAPHIQUES,
    "font.size": 9.5,
    "text.color": config.COULEUR_ENCRE,
    "axes.labelcolor": config.COULEUR_GRIS,
    "xtick.color": config.COULEUR_GRIS,
    "ytick.color": config.COULEUR_ENCRE,
})

DPI = 100
LARGEUR_ETIQUETTES = 3.0   # pouces réservés aux noms de classes (à gauche)
LARGEUR_PANNEAU = 3.6      # pouces par panneau
HAUTEUR_ENTETE = 1.7       # pouces pour le titre, la légende et l'axe
HAUTEUR_PAR_CLASSE = 0.40  # 40 px par classe
EPAISSEUR = 0.6            # part de la rangée occupée par une barre : 0,6 x 40 px = 24 px
LISERE = 2                 # espace blanc entre deux segments qui se touchent (en pixels)
LARGEUR_PANNEAU_PIXELS = 330  # largeur approximative de la zone des barres d'un panneau (en pixels)
SEUIL_ECART_HA = 0.005     # en dessous, un écart de surface n'est pas affiché
SEUIL_ECART_TC = 0.05      # en dessous, un écart de stock n'est pas affiché


# ---------------------------------------------------------------------------
# Petites fonctions communes
# ---------------------------------------------------------------------------
def _police_titre(**autres):
    """Propriétés de texte d'un titre (Lato Semibold, couleur du texte)."""
    proprietes = dict(family=config.POLICES_TITRES_GRAPHIQUES, color=config.COULEUR_ENCRE)
    proprietes.update(autres)  # les propriétés données (taille, couleur...) l'emportent
    return proprietes


def _nouvelle_figure(nb_panneaux, nb_classes):
    """Une figure dont la taille dépend du nombre de panneaux et de classes (les barres gardent leur épaisseur)."""
    largeur = LARGEUR_ETIQUETTES + LARGEUR_PANNEAU * nb_panneaux
    hauteur = HAUTEUR_ENTETE + HAUTEUR_PAR_CLASSE * max(nb_classes, 1)
    return Figure(figsize=(largeur, hauteur), dpi=DPI, facecolor=config.COULEUR_FOND, layout="constrained")


def _style_axes(ax):
    """Axes épurés : pas de cadre, graduations sans trait, quadrillage vertical fin et discret."""
    ax.set_facecolor(config.COULEUR_FOND)
    for cote in ("top", "right", "left"):
        ax.spines[cote].set_visible(False)
    ax.spines["bottom"].set_color(config.COULEUR_FILET)
    ax.tick_params(axis="both", length=0)
    ax.tick_params(axis="y", labelsize=9.5)
    ax.tick_params(axis="x", labelsize=9)
    ax.xaxis.grid(True, color=config.COULEUR_FILET, linewidth=1, linestyle="-")
    ax.yaxis.grid(False)
    ax.set_axisbelow(True)


def _regler_classes(axes, libelles):
    """Une rangée par classe, la première en haut ; les noms ne s'affichent que sur le panneau de gauche."""
    n = len(libelles)
    axes[0].set_yticks(range(n))
    axes[0].set_yticklabels(libelles)
    axes[0].set_ylim(n - 0.5, -0.5)  # axe renversé : la première classe est en haut
    for ax in axes[1:]:
        ax.tick_params(labelleft=False)


def _legende(fig, elements):
    """Légende en bas à gauche : une pastille carrée de la couleur de la série, le texte en couleur de texte."""
    poignees = [Patch(facecolor=couleur, edgecolor="none", label=texte) for couleur, texte in elements]
    fig.legend(handles=poignees, loc="outside lower left", ncols=len(poignees), frameon=False,
               handlelength=0.9, handleheight=0.9, handletextpad=0.5, columnspacing=1.8, fontsize=9.5)


def _titre_figure(fig, texte):
    fig.suptitle(texte, x=0.01, ha="left", size=13, **_police_titre())


def _lignes_par_code(bilan):
    return {ligne.classe: ligne for ligne in bilan.lignes}


def _classes_a_montrer(bilans, valeur, presente):
    """Codes des classes à représenter, de la plus grande à la plus petite valeur (maximum sur les états).

    valeur(ligne)   : ce qui sert à ranger les classes
    presente(ligne) : vrai si la classe mérite d'être affichée pour cet état
    """
    libelles = {ligne.classe: ligne.libelle for ligne in bilans[0].lignes}
    par_bilan = [_lignes_par_code(bilan) for bilan in bilans]
    retenus = [code for code in libelles if any(presente(lignes[code]) for lignes in par_bilan)]
    retenus.sort(key=lambda code: max(valeur(lignes[code]) for lignes in par_bilan), reverse=True)
    return retenus, [libelles[code] for code in retenus]


def _etiquette(ax, x, y, texte, a_droite=True):
    """Valeur écrite au bout d'une barre, en couleur de texte."""
    ax.text(x, y, texte, va="center", ha="left" if a_droite else "right", fontsize=9, color=config.COULEUR_ENCRE)


# ---------------------------------------------------------------------------
# Camembert des surfaces (écran d'entrée)
# ---------------------------------------------------------------------------
LARGEUR_CAMEMBERT = 5.0    # pouces : le camembert à gauche, la légende à droite
HAUTEUR_CAMEMBERT = 2.6


def surfaces_par_groupe(surfaces_ha, non_classe_ha):
    """Surface (ha) de chaque groupe du camembert : liste de (code, libellé, couleur, ha), dans l'ordre de config.py.

    surfaces_ha : {code_classe: ha} ; non_classe_ha : surface « eau et non classé ».
    Les six groupes sont toujours présents, même à 0 ha.
    """
    tout = dict(surfaces_ha)
    tout[config.CODE_NON_CLASSE] = non_classe_ha
    return [(code, libelle, couleur, sum(tout.get(c, 0.0) for c in classes))
            for code, libelle, classes, couleur in config.GROUPES_CAMEMBERT]


def _couleur_texte_sur(couleur):
    """Blanc ou couleur du texte, selon ce qui contraste le plus avec le fond coloré."""
    def luminance(hexa):
        """Luminance relative d'une couleur « #RRGGBB » (définition WCAG)."""
        canaux = [int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        lineaires = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in canaux]
        return 0.2126 * lineaires[0] + 0.7152 * lineaires[1] + 0.0722 * lineaires[2]

    def contraste(a, b):
        """Rapport de contraste WCAG entre deux couleurs (de 1 à 21)."""
        haut, bas = sorted((luminance(a), luminance(b)), reverse=True)
        return (haut + 0.05) / (bas + 0.05)

    return "#FFFFFF" if contraste("#FFFFFF", couleur) >= contraste(config.COULEUR_ENCRE, couleur) else config.COULEUR_ENCRE


def dessiner_camembert(figure, surfaces_ha, non_classe_ha):
    """Dessine (en effaçant ce qui y était) le camembert des surfaces dans une figure existante.

    Six groupes au plus, chacun toujours de la même couleur. Le pourcentage s'écrit dans les parts d'au moins 6 %,
    la légende donne pour chaque groupe présent sa surface et sa part (de quoi tout lire sans la couleur).
    La même figure peut être redessinée à chaque modification de la grille.
    """
    figure.clear()
    figure.set_facecolor(config.COULEUR_FOND)
    groupes = [g for g in surfaces_par_groupe(surfaces_ha, non_classe_ha) if g[3] > 0]
    total = sum(g[3] for g in groupes)
    if total <= 0:
        figure.text(0.5, 0.5, "Aucune surface pour l'instant : le camembert apparaîtra ici.",
                    ha="center", va="center", fontsize=10, color=config.COULEUR_GRIS)
        return figure

    ax = figure.add_axes([0.01, 0.04, 0.40, 0.92])
    parts, _ = ax.pie([g[3] for g in groupes], colors=[g[2] for g in groupes], startangle=90, counterclock=False,
                      wedgeprops=dict(edgecolor="white", linewidth=LISERE))  # 2 px de blanc entre les parts
    for part, (_code, _libelle, couleur, ha) in zip(parts, groupes):
        if ha / total >= config.SEUIL_ETIQUETTE_CAMEMBERT:
            angle = math.radians((part.theta1 + part.theta2) / 2)
            ax.text(0.62 * math.cos(angle), 0.62 * math.sin(angle), f"{fr(100 * ha / total, 0)} %",
                    ha="center", va="center", **_police_titre(size=9.5, color=_couleur_texte_sur(couleur)))

    # Légende écrite à la main : une pastille, le nom du groupe, puis sa surface et sa part en gris.
    legende = figure.add_axes([0.44, 0.02, 0.55, 0.96])
    legende.set_xlim(0, 1)
    legende.set_ylim(0, 1)
    legende.axis("off")
    hauteur_ligne = 1 / 6  # six groupes au plus : la place d'une ligne ne change pas
    for i, (_code, libelle, couleur, ha) in enumerate(groupes):
        y = 1 - (i + 0.5) * hauteur_ligne
        legende.add_patch(Rectangle((0.0, y - 0.03), 0.045, 0.06, facecolor=couleur, edgecolor="none"))
        legende.text(0.08, y + 0.025, libelle, va="center", ha="left", fontsize=9.5, color=config.COULEUR_ENCRE)
        legende.text(0.08, y - 0.04, f"{fr(ha, 2)} ha · {fr(100 * ha / total, 1)} %", va="center", ha="left",
                     fontsize=9, color=config.COULEUR_GRIS)
    return figure


def figure_camembert(surfaces_ha, non_classe_ha):
    """Une nouvelle figure contenant le camembert des surfaces (pour les tests ou un export)."""
    figure = Figure(figsize=(LARGEUR_CAMEMBERT, HAUTEUR_CAMEMBERT), dpi=DPI, facecolor=config.COULEUR_FOND)
    return dessiner_camembert(figure, surfaces_ha, non_classe_ha)


# ---------------------------------------------------------------------------
# Figure vide
# ---------------------------------------------------------------------------
def figure_message(texte):
    """Une figure qui n'affiche qu'un message centré."""
    fig = Figure(figsize=(8.0, 2.6), dpi=DPI, facecolor=config.COULEUR_FOND)
    fig.text(0.5, 0.5, texte, ha="center", va="center", fontsize=11, color=config.COULEUR_GRIS, wrap=True)
    return fig


# ---------------------------------------------------------------------------
# Graphique 1 : stock par classe
# ---------------------------------------------------------------------------
def figure_stock_par_classe(bilans):
    """Barres empilées sol + biomasse, une rangée par classe, un panneau par état."""
    codes, libelles = _classes_a_montrer(bilans, lambda l: l.stock_total_tc, lambda l: l.stock_total_tc > 0)
    if not codes:
        return figure_message("Aucun stock à représenter : toutes les surfaces sont nulles.")

    fig = _nouvelle_figure(len(bilans), len(codes))
    axes = fig.subplots(1, len(bilans), sharex=True, sharey=True, squeeze=False)[0]
    maximum = max(ligne.stock_total_tc for bilan in bilans for ligne in bilan.lignes)

    for ax, bilan in zip(axes, bilans):
        lignes = _lignes_par_code(bilan)
        sol = [lignes[code].stock_sol_tc for code in codes]
        biomasse = [lignes[code].stock_biomasse_tc for code in codes]
        rangees = range(len(codes))
        # Un espace blanc sépare le sol de la biomasse. Il est pris dans les deux segments (de part et d'autre
        # de la limite), donc la longueur totale reste exacte ; on ne le creuse pas dans un segment minuscule.
        moitie = LISERE * maximum * 1.18 / LARGEUR_PANNEAU_PIXELS / 2
        creuser = [s > 2 * moitie and b > 2 * moitie for s, b in zip(sol, biomasse)]
        ax.barh(rangees, [s - moitie if c else s for s, c in zip(sol, creuser)], height=EPAISSEUR,
                color=config.COULEUR_SOL)
        ax.barh(rangees, [b - moitie if c else b for b, c in zip(biomasse, creuser)],
                left=[s + moitie if c else s for s, c in zip(sol, creuser)], height=EPAISSEUR,
                color=config.COULEUR_BIOMASSE)
        for i, code in enumerate(codes):  # le total au bout de la barre
            _etiquette(ax, lignes[code].stock_total_tc + maximum * 0.015, i, fr(lignes[code].stock_total_tc, 0))
        ax.set_title(f"{bilan.etat.nom} : {fr(bilan.stock_total_tc, 0)} tC au total", loc="left",
                     **_police_titre(size=10.5))
        ax.set_xlim(0, maximum * 1.18)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda valeur, _: fr(valeur, 0)))
        ax.set_xlabel("Stock de carbone (tC)")
        _style_axes(ax)
    _regler_classes(axes, libelles)

    _titre_figure(fig, f"Stock de carbone par classe — {bilans[0].etat.commune_nom}")
    _legende(fig, [(config.COULEUR_SOL, "Carbone du sol"), (config.COULEUR_BIOMASSE, "Carbone de la biomasse")])
    return fig


# ---------------------------------------------------------------------------
# Graphique 2 : part de la surface contre part du carbone
# ---------------------------------------------------------------------------
def figure_surface_et_carbone(bilans):
    """Deux barres par classe : sa part de la surface (gris) et sa part du carbone (noisette)."""
    codes, libelles = _classes_a_montrer(
        bilans,
        valeur=lambda l: (l.part_stock, l.part_surface),
        presente=lambda l: l.part_stock > 0 or l.part_surface > 0)
    if not codes:
        return figure_message("Rien à représenter : toutes les surfaces sont nulles.")

    fig = _nouvelle_figure(len(bilans), len(codes))
    axes = fig.subplots(1, len(bilans), sharex=True, sharey=True, squeeze=False)[0]
    maximum = max(max(ligne.part_surface, ligne.part_stock) for bilan in bilans for ligne in bilan.lignes)
    decalage = 0.2   # les deux barres d'une classe : la surface au-dessus, le carbone en dessous
    hauteur = 0.36   # 0,36 x 40 px = 14 px chacune

    for ax, bilan in zip(axes, bilans):
        lignes = _lignes_par_code(bilan)
        rangees = list(range(len(codes)))
        ax.barh([i - decalage for i in rangees], [lignes[c].part_surface for c in codes], height=hauteur,
                color=config.COULEUR_SURFACE)
        ax.barh([i + decalage for i in rangees], [lignes[c].part_stock for c in codes], height=hauteur,
                color=config.COULEUR_SOL)
        for i, code in enumerate(codes):  # la valeur seulement sur la barre qui compte : le carbone
            part = lignes[code].part_stock
            _etiquette(ax, part + maximum * 0.015, i + decalage, f"{fr(100 * part, 1)} %")
        ax.set_title(bilan.etat.nom, loc="left", **_police_titre(size=10.5))
        ax.set_xlim(0, maximum * 1.22)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda valeur, _: f"{fr(100 * valeur, 0)} %"))
        ax.set_xlabel("Part du total de l'état")
        _style_axes(ax)
    _regler_classes(axes, libelles)

    _titre_figure(fig, f"Surface et carbone : la part de chaque classe — {bilans[0].etat.commune_nom}")
    _legende(fig, [(config.COULEUR_SURFACE, "Part de la surface"), (config.COULEUR_SOL, "Part du carbone")])
    return fig


# ---------------------------------------------------------------------------
# Graphique 3 : écart entre deux états
# ---------------------------------------------------------------------------
def figure_ecart(ecart):
    """Deux panneaux, écart de surface (ha) et écart de stock (tC), classe par classe (état B moins état A)."""
    nom_a, nom_b = ecart.bilan_a.etat.nom, ecart.bilan_b.etat.nom
    lignes = [ligne for ligne in ecart.lignes
              if abs(ligne.delta_surface_ha) >= SEUIL_ECART_HA or abs(ligne.delta_stock_tc) >= SEUIL_ECART_TC]
    if not lignes:
        return figure_message(f"Aucun écart entre « {nom_a} » et « {nom_b} » : les deux états sont identiques.")
    lignes.sort(key=lambda ligne: abs(ligne.delta_stock_tc), reverse=True)  # le plus gros effet sur le carbone en haut
    libelles = [ligne.libelle for ligne in lignes]

    fig = _nouvelle_figure(2, len(lignes))
    axes = fig.subplots(1, 2, sharey=True, squeeze=False)[0]
    panneaux = [
        (axes[0], [ligne.delta_surface_ha for ligne in lignes], "Écart de surface (ha)", 2),
        (axes[1], [ligne.delta_stock_tc for ligne in lignes], "Écart de stock (tC)", 1),
    ]
    for ax, valeurs, titre, decimales in panneaux:
        couleurs = [config.COULEUR_AUGMENTATION if v >= 0 else config.COULEUR_DIMINUTION for v in valeurs]
        ax.barh(range(len(lignes)), valeurs, height=EPAISSEUR, color=couleurs)
        ax.axvline(0, color=config.COULEUR_ENCRE, linewidth=0.8)  # la ligne de base : « pas de changement »
        amplitude = max(abs(v) for v in valeurs) or 1.0
        for i, valeur in enumerate(valeurs):
            texte = moins_typographique(fr(valeur, decimales, signe=True))
            marge = amplitude * 0.03
            if valeur >= 0:
                _etiquette(ax, valeur + marge, i, texte, a_droite=True)
            else:
                _etiquette(ax, valeur - marge, i, texte, a_droite=False)
        ax.set_xlim(-amplitude * 1.45, amplitude * 1.45)
        decimales_axe = 0 if decimales == 1 else 1   # graduations : tC entières, ha avec une décimale
        ax.xaxis.set_major_formatter(FuncFormatter(
            lambda v, _, d=decimales_axe: moins_typographique(fr(v, d))))
        ax.set_title(titre, loc="left", **_police_titre(size=10.5))
        _style_axes(ax)
    _regler_classes(axes, libelles)

    total = ecart.delta_stock_total_tc
    stock_a = ecart.bilan_a.stock_total_tc
    pourcentage = f" ({moins_typographique(fr(100 * total / stock_a, 2, signe=True))} %)" if stock_a > 0 else ""
    _titre_figure(fig, f"« {nom_b} » moins « {nom_a} » : {moins_typographique(fr(total, 1, signe=True))} tC "
                       f"de stock{pourcentage} — {ecart.bilan_a.etat.commune_nom}")
    _legende(fig, [(config.COULEUR_DIMINUTION, "Diminution"), (config.COULEUR_AUGMENTATION, "Augmentation")])
    return fig
