# -*- coding: utf-8 -*-
"""
verifier_resultats.py — vérifie les graphiques, l'export et l'onglet « Résultats »
(graphiques.py, export.py, interface_resultats.py).

Tout est calculé avec des états fabriqués ici (Ayguesvives), sans dépendre des shapefiles :
les surfaces sont connues d'avance, donc les valeurs dessinées, écrites et affichées sont contrôlables.

Partie 1 : graphiques (barres, ordre des classes, couleurs, titres, cas sans écart ou sans surface).
Partie 2 : export CSV et PNG.
Partie 3 : tableau et chiffres clés, puis l'onglet dans la fenêtre (un et deux états, exports, erreur).
Partie 4 : camembert des surfaces de l'écran d'entrée (regroupement, angles, couleurs fixes, légende).

Lancement :
    conda activate env_carbone
    python tests/verifier_resultats.py
"""

import csv
import os
import struct
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")  # pas de vraie fenêtre

# On ajoute le dossier de l'outil à la liste où Python cherche les modules.
RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "codes" / "outil_carbone"))

from matplotlib import font_manager                    # noqa: E402
from matplotlib.colors import to_rgba                  # noqa: E402
from PyQt5.QtWidgets import QApplication               # noqa: E402

import config                                          # noqa: E402
import export                                          # noqa: E402
import graphiques                                      # noqa: E402
from calcul import calculer_bilan, comparer            # noqa: E402
from interface_principale import FenetrePrincipale     # noqa: E402
from interface_resultats import construire_tableau, construire_tuiles  # noqa: E402
from referentiels import Referentiels                  # noqa: E402
from structures import Commune, Etat                   # noqa: E402

TOLERANCE = 1e-6

nb_echecs = 0


def verifier(condition, message):
    """Affiche OK ou ECHEC et compte les échecs."""
    global nb_echecs
    if condition:
        print(f"  OK     {message}")
    else:
        nb_echecs += 1
        print(f"  ECHEC  {message}")


def proche(a, b, tolerance=TOLERANCE):
    return abs(a - b) <= tolerance


def liste_proche(a, b, tolerance=TOLERANCE):
    return len(a) == len(b) and all(proche(x, y, tolerance) for x, y in zip(a, b))


# ---------------------------------------------------------------------------
# Les états de l'exemple
# ---------------------------------------------------------------------------
def fabriquer(ref):
    """Deux états d'Ayguesvives : B = A où 10 ha de cultures sont devenus imperméabilisés."""
    coefficients = ref.coefficients_de("31004")
    surfaces_a = {"cultures": 100.0, "foret_feuillu": 10.0, "artif_impermeabilise": 20.0, "prairie_herbacee": 5.0}
    surfaces_b = dict(surfaces_a, cultures=90.0, artif_impermeabilise=30.0)
    etat_a = Etat("2019", "31004", "Ayguesvives", surfaces_a, non_classe_ha=3.0)
    etat_b = Etat("2022", "31004", "Ayguesvives", surfaces_b, non_classe_ha=3.0)
    bilan_a = calculer_bilan(etat_a, coefficients, ref.classes)
    bilan_b = calculer_bilan(etat_b, coefficients, ref.classes)
    return bilan_a, bilan_b, comparer(bilan_a, bilan_b)


def fins_de_barres(ax):
    """Position du bout de chaque barre horizontale d'un panneau."""
    return [patch.get_x() + patch.get_width() for patch in ax.patches]


# ---------------------------------------------------------------------------
# Partie 1 : graphiques
# ---------------------------------------------------------------------------
def partie_graphiques(bilan_a, bilan_b, ecart, ref):
    print("Partie 1 : graphiques")
    verifier("Lato" in font_manager.findfont("Lato Semibold", fallback_to_default=True),
             "la police Lato (charte graphique) est installée")

    # --- graphique 1 : stock par classe ---
    fig = graphiques.figure_stock_par_classe([bilan_a])
    ax = fig.axes[0]
    libelles = [t.get_text() for t in ax.get_yticklabels()]
    verifier(libelles == ["Cultures", "Forêt de feuillus", "Sols artificiels imperméabilisés", "Prairies herbacées"],
             "stock par classe : 4 classes, de la plus grande à la plus petite (cultures en haut)")
    ends = fins_de_barres(ax)
    attendus = [4300.0, 1920.5, 600.0, 275.0]
    verifier(all(any(proche(fin, total) for fin in ends) for total in attendus),
             "stock par classe : le bout de chaque pile est son stock total (4300 ; 1920,5 ; 600 ; 275 tC)")
    couleurs = {tuple(p.get_facecolor()) for p in ax.patches}
    verifier(to_rgba(config.COULEUR_SOL) in couleurs and to_rgba(config.COULEUR_BIOMASSE) in couleurs,
             "stock par classe : sol et biomasse portent les couleurs de config.py")
    verifier("Ayguesvives" in fig.get_suptitle() and len(fig.axes) == 1, "stock par classe : le titre cite la commune")
    verifier([t.get_text() for t in fig.legends[0].get_texts()] == ["Carbone du sol", "Carbone de la biomasse"],
             "stock par classe : légende « Carbone du sol », « Carbone de la biomasse »")
    verifier(len(graphiques.figure_stock_par_classe([bilan_a, bilan_b]).axes) == 2,
             "stock par classe : deux états = deux panneaux")

    # --- graphique 2 : part de la surface contre part du carbone ---
    fig = graphiques.figure_surface_et_carbone([bilan_a])
    ax = fig.axes[0]
    libelles = [t.get_text() for t in ax.get_yticklabels()]
    verifier(libelles == ["Cultures", "Forêt de feuillus", "Sols artificiels imperméabilisés", "Prairies herbacées",
                          "Eau et non classé"],
             "surface et carbone : les classes rangées par part du carbone, « Eau et non classé » en dernier")
    n = len(libelles)
    par_code = {ligne.libelle: ligne for ligne in bilan_a.lignes}
    largeurs_surface = [p.get_width() for p in ax.patches[:n]]
    largeurs_carbone = [p.get_width() for p in ax.patches[n:2 * n]]
    verifier(liste_proche(largeurs_surface, [par_code[l].part_surface for l in libelles])
             and liste_proche(largeurs_carbone, [par_code[l].part_stock for l in libelles]),
             "surface et carbone : les barres valent les parts de surface et de stock")
    verifier(proche(largeurs_surface[0], 100 / 138) and proche(largeurs_carbone[0], 4300 / 7095.5),
             "surface et carbone : cultures = 72,5 % de la surface et 60,6 % du carbone")
    verifier(tuple(ax.patches[0].get_facecolor()) == to_rgba(config.COULEUR_SURFACE)
             and tuple(ax.patches[n].get_facecolor()) == to_rgba(config.COULEUR_SOL),
             "surface et carbone : surface en gris, carbone en noisette")

    # --- graphique 3 : écart ---
    fig = graphiques.figure_ecart(ecart)
    gauche, droite = fig.axes[0], fig.axes[1]
    verifier([t.get_text() for t in gauche.get_yticklabels()] == ["Cultures", "Sols artificiels imperméabilisés"],
             "écart : seules les 2 classes qui changent sont affichées, le plus gros effet en haut")
    verifier(liste_proche([p.get_width() for p in gauche.patches], [-10.0, 10.0])
             and liste_proche([p.get_width() for p in droite.patches], [-430.0, 300.0]),
             "écart : -10 / +10 ha et -430 / +300 tC")
    verifier(tuple(droite.patches[0].get_facecolor()) == to_rgba(config.COULEUR_DIMINUTION)
             and tuple(droite.patches[1].get_facecolor()) == to_rgba(config.COULEUR_AUGMENTATION),
             "écart : diminution en rouille, augmentation en bleu")
    verifier("−130,0 tC" in fig.get_suptitle() and "Ayguesvives" in fig.get_suptitle(),
             "écart : le titre donne l'écart total (−130,0 tC) et la commune")

    # --- cas limites ---
    identique = comparer(bilan_a, bilan_a)
    verifier("Aucun écart" in graphiques.figure_ecart(identique).texts[0].get_text(),
             "écart : deux états identiques donnent un message, pas un graphique vide")
    vide = calculer_bilan(Etat("vide", "31004", "Ayguesvives"), ref.coefficients_de("31004"), ref.classes)
    verifier("Aucun stock" in graphiques.figure_stock_par_classe([vide]).texts[0].get_text()
             and "Rien à représenter" in graphiques.figure_surface_et_carbone([vide]).texts[0].get_text(),
             "un état sans surface donne un message pour les graphiques 1 et 2")


# ---------------------------------------------------------------------------
# Partie 2 : exports
# ---------------------------------------------------------------------------
def partie_exports(bilan_a, bilan_b, ecart):
    print("Partie 2 : export CSV et PNG")
    verifier(export.nom_propre("Saint-Orens-de-Gameville") == "saint_orens_de_gameville"
             and export.nom_propre("L'Union") == "l_union" and export.nom_propre("Espanès") == "espanes",
             "nom_propre : minuscules, sans accents, underscores")

    with tempfile.TemporaryDirectory() as dossier:
        dossier = Path(dossier)
        chemin = dossier / "bilan.csv"
        export.ecrire_csv(chemin, [bilan_a, bilan_b], ecart)
        octets = chemin.read_bytes()
        verifier(octets.startswith(b"\xef\xbb\xbf"), "CSV : encodage UTF-8 avec BOM (accents corrects dans Excel)")
        with open(chemin, newline="", encoding="utf-8-sig") as fichier:
            lecteur = list(csv.reader(fichier, delimiter=";"))
        entete, lignes = lecteur[0], lecteur[1:]
        verifier(entete == export.ENTETE_CSV, "CSV : les 13 colonnes attendues, séparées par « ; »")
        verifier(len(lignes) == 2 * 14 + 14, "CSV : 14 lignes par état (12 classes, non classé, total) + 14 d'écart")
        total_a = next(l for l in lignes if l[2] == "2019" and l[3] == "total")
        verifier(proche(float(total_a[10]), 7095.5) and proche(float(total_a[5]), 138.0),
             "CSV : total de l'état 2019 = 7095,5 tC sur 138 ha (décimale « . »)")
        somme = sum(float(l[10]) for l in lignes if l[2] == "2019" and l[3] != "total")
        verifier(proche(somme, float(total_a[10])), "CSV : les lignes par classe s'additionnent au total")
        total_ecart = next(l for l in lignes if l[2].startswith("ecart") and l[3] == "total")
        verifier(proche(float(total_ecart[10]), -130.0) and total_ecart[2] == "ecart (2022 moins 2019)",
                 "CSV : l'écart total vaut -130 tC et est étiqueté « ecart (2022 moins 2019) »")
        verifier(all(l[0] == "31004" and l[1] == "Ayguesvives" for l in lignes), "CSV : chaque ligne porte la commune")

        export.ecrire_csv(dossier / "seul.csv", [bilan_a], None)
        with open(dossier / "seul.csv", newline="", encoding="utf-8-sig") as fichier:
            nb_seul = len(list(csv.reader(fichier, delimiter=";"))) - 1
        verifier(nb_seul == 14, "CSV : avec un seul état, pas de lignes d'écart")

        figures = [("stock_par_classe", graphiques.figure_stock_par_classe([bilan_a, bilan_b])),
                   ("ecart", graphiques.figure_ecart(ecart))]
        chemins = export.ecrire_figures(dossier / "graphiques", figures, Commune("31004", "Ayguesvives"))
        verifier([c.name for c in chemins] == ["31004_ayguesvives_stock_par_classe.png", "31004_ayguesvives_ecart.png"],
                 "PNG : fichiers nommés <insee>_<commune>_<graphique>.png")
        entete_png = chemins[0].read_bytes()[:24]
        largeur = struct.unpack(">I", entete_png[16:20])[0]
        attendu = round(figures[0][1].get_size_inches()[0] * config.DPI_EXPORT_PNG)
        verifier(entete_png[:8] == b"\x89PNG\r\n\x1a\n" and abs(largeur - attendu) <= 1,
                 f"PNG : image valide, {largeur} px de large ({config.DPI_EXPORT_PNG} dpi)")


# ---------------------------------------------------------------------------
# Partie 3 : tableau, chiffres clés et onglet dans la fenêtre
# ---------------------------------------------------------------------------
def partie_ecran(ref, bilan_a, bilan_b, ecart):
    print("Partie 3 : tableau, chiffres clés et onglet « Résultats »")
    entetes, lignes = construire_tableau([bilan_a, bilan_b], ecart)
    verifier(len(entetes) == 13 and entetes[1] == "2019\nSurface (ha)" and entetes[-1] == "Écart\nStock (tC)",
             "tableau : 13 colonnes (classe, 5 par état, 2 d'écart)")
    verifier([ligne[0] for ligne in lignes] == ["Cultures", "Prairies herbacées", "Sols artificiels imperméabilisés",
                                                 "Forêt de feuillus", "Eau et non classé", "Total"],
             "tableau : seules les classes présentes sont listées, puis « Total »")
    verifier(lignes[0][1] == "100,00" and lignes[0][-1] == "-430,0" and lignes[-1][4] == "7 095,5",
             "tableau : cultures 100,00 ha, écart -430,0 tC, total 7 095,5 tC (format français)")
    verifier(all("−" not in cellule for ligne in lignes for cellule in ligne + entetes),
             "tableau : jamais le signe « − » (il fait planter Qt), toujours le tiret")
    tuiles = construire_tuiles([bilan_a, bilan_b], ecart)
    verifier(len(tuiles) == 3 and tuiles[0][0] == "2019" and tuiles[2][0].startswith("Écart")
             and tuiles[2][1] == "-130,0 tC", "chiffres clés : un par état et l'écart (-130,0 tC)")
    verifier(len(construire_tuiles([bilan_a], None)) == 1, "chiffres clés : un seul état = une seule tuile")

    # --- dans la fenêtre ---
    fenetre = FenetrePrincipale(ref)
    messages = []
    fenetre.signaler = messages.append
    ecran = fenetre.ecran_entree
    resultats = fenetre.ecran_resultats
    verifier(not resultats.bouton_csv.isEnabled() and not resultats.bouton_png.isEnabled(),
             "avant tout calcul, les boutons d'export sont grisés")

    ecran.selecteur.choisir("31004")
    for panneau, etat in ((ecran.panneau_1, bilan_a.etat), (ecran.panneau_2, bilan_b.etat)):
        panneau.vider()
        panneau.champ_nom.setText(etat.nom)
        for code, surface in etat.surfaces_ha.items():
            panneau.champ_de(code).setValue(surface)
    ecran.panneau_2.setChecked(True)
    ecran.bouton_bilan.click()
    verifier(messages == [] and fenetre.onglets.currentWidget() is resultats, "deux états : calcul sans erreur")
    # Dans la fenêtre, « Eau et non classé » n'est pas modifiable à la main : 0 ha ici, donc pas de ligne pour elle.
    verifier(resultats.table.rowCount() == 5 and resultats.table.columnCount() == 13,
             "deux états : le tableau affiche 4 classes et le total (5 lignes), 13 colonnes")
    verifier([nom for nom, _ in resultats.figures] == ["stock_par_classe", "surface_et_carbone", "ecart"]
             and resultats.bouton_csv.isEnabled() and resultats.bouton_png.isEnabled(),
             "deux états : trois graphiques exportables, boutons d'export actifs")
    verifier(resultats.disposition_tuiles.count() == 4, "deux états : trois tuiles de chiffres clés")

    with tempfile.TemporaryDirectory() as dossier:
        dossier = Path(dossier)
        chemin_csv = resultats.exporter_csv(dossier / "bilan.csv")
        chemins_png = resultats.exporter_png(dossier / "png")
        verifier(chemin_csv is not None and chemin_csv.exists() and len(chemins_png) == 3
                 and all(c.stat().st_size > 5000 for c in chemins_png),
                 "export depuis l'onglet : un CSV et trois PNG non vides")
        verifier(str(dossier / "png") in resultats.etat_export.text(), "l'onglet indique où les graphiques ont été écrits")

        erreurs = []
        resultats.erreur.connect(erreurs.append)
        verifier(resultats.exporter_csv(dossier / "dossier_inexistant" / "x.csv") is None and len(erreurs) == 1
                 and erreurs[0].startswith("Impossible d'écrire le fichier"),
                 "un export impossible donne un message d'erreur, sans faire planter la fenêtre")

    # Un seul état : l'écart disparaît, l'ancien affichage aussi.
    ecran.panneau_2.setChecked(False)
    ecran.bouton_bilan.click()
    verifier(resultats.table.columnCount() == 6 and resultats.disposition_tuiles.count() == 2
             and [nom for nom, _ in resultats.figures] == ["stock_par_classe", "surface_et_carbone"],
             "un seul état : 6 colonnes, une tuile, deux graphiques exportables (pas d'écart)")
    with tempfile.TemporaryDirectory() as dossier:
        verifier(len(resultats.exporter_png(Path(dossier))) == 2, "un seul état : seuls 2 PNG sont exportés")


# ---------------------------------------------------------------------------
# Partie 4 : camembert des surfaces de l'écran d'entrée
# ---------------------------------------------------------------------------
def partie_camembert():
    print("Partie 4 : camembert des surfaces (écran d'entrée)")
    classes = [classe[0] for classe in config.CLASSES_RETENUES] + [config.CODE_NON_CLASSE]
    groupees = [code for _g, _libelle, codes, _couleur in config.GROUPES_CAMEMBERT for code in codes]
    verifier(sorted(groupees) == sorted(classes) and len(config.GROUPES_CAMEMBERT) <= 6,
             "chaque classe (et « non classé ») est dans un seul des 6 groupes au plus")

    surfaces = {"cultures": 100.0, "foret_feuillu": 10.0, "artif_impermeabilise": 20.0, "prairie_herbacee": 5.0}
    groupes = graphiques.surfaces_par_groupe(surfaces, 3.0)
    verifier({libelle: ha for _c, libelle, _col, ha in groupes} == {
        "Eau et non classé": 3.0, "Sols artificiels imperméabilisés": 20.0, "Sols artificiels végétalisés": 0.0,
        "Cultures, vergers et vignes": 100.0, "Prairies": 5.0, "Forêts": 10.0},
        "regroupement : eau 3, imperméabilisé 20, végétalisé 0, agricole 100, prairies 5, forêts 10 ha")

    fig = graphiques.figure_camembert(surfaces, 3.0)
    secteurs = fig.axes[0].patches
    angles = [(s.theta2 - s.theta1) % 360 for s in secteurs]
    attendus = [360 * ha / 138.0 for ha in (3.0, 20.0, 100.0, 5.0, 10.0)]
    verifier(len(secteurs) == 5 and liste_proche(angles, attendus, 0.01),
             "camembert : 5 secteurs (le groupe à 0 ha n'est pas dessiné), angles proportionnels aux surfaces")
    couleurs = [tuple(s.get_facecolor()) for s in secteurs]
    verifier(couleurs == [to_rgba(g[3]) for g in config.GROUPES_CAMEMBERT if g[0] != "artif_vegetalise"],
             "camembert : chaque groupe a la couleur de config.py")
    pourcentages = {t.get_text() for t in fig.axes[0].texts if t.get_text()}
    verifier(pourcentages == {"14 %", "72 %", "7 %"},
             "camembert : le pourcentage n'est écrit que dans les parts d'au moins 6 % (14 %, 72 % et 7 %)")
    legende = [t.get_text() for t in fig.axes[1].texts]
    verifier("Cultures, vergers et vignes" in legende and "100,00 ha · 72,5 %" in legende
             and "Sols artificiels végétalisés" not in legende,
             "légende : nom, surface et part de chaque groupe présent (100,00 ha · 72,5 %)")

    # La couleur appartient au groupe, pas à son rang : elle ne change pas quand les autres groupes disparaissent.
    autre = graphiques.figure_camembert({"foret_feuillu": 30.0, "cultures": 70.0}, 0.0)
    verifier([tuple(s.get_facecolor()) for s in autre.axes[0].patches] == [
        to_rgba(config.GROUPES_CAMEMBERT[3][3]), to_rgba(config.GROUPES_CAMEMBERT[5][3])],
        "les couleurs suivent les groupes : cultures et forêts gardent leur couleur quand les autres disparaissent")

    vide = graphiques.figure_camembert({}, 0.0)
    verifier(len(vide.axes) == 0 and "Aucune surface" in vide.texts[0].get_text(),
             "sans aucune surface : un message, pas de disque vide")


# ---------------------------------------------------------------------------
def main():
    application = QApplication([])  # noqa: F841  (doit rester en vie pendant les tests)
    ref = Referentiels()
    bilan_a, bilan_b, ecart = fabriquer(ref)
    partie_graphiques(bilan_a, bilan_b, ecart, ref)
    print()
    partie_exports(bilan_a, bilan_b, ecart)
    print()
    partie_ecran(ref, bilan_a, bilan_b, ecart)
    print()
    partie_camembert()
    print()
    if nb_echecs:
        print(f"{nb_echecs} échec(s).")
        sys.exit(1)
    print("Tous les contrôles sont passés.")


if __name__ == "__main__":
    main()
