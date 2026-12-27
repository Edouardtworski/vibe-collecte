"""Rétrospective 2026 (décision d'Eddy du 27/12) : trois publications des 29, 30 et 31 décembre, 1080 × 1350.
Usage : python3 insta/retro_2026.py courbes.npz dossier. courbes.npz : cours heure par heure de l'année, formule du jeu rejouée
sur la release « archive » + veille RSS (H : heures depuis le 30/11/2025, P : cours, noms). La base du jeu n'est pas touchée.
Sujets légers seulement (sport, culture, tech, économie, sciences) : hors fêtes, météo, politique, justice, drames et décès."""
import math, os, sys
from datetime import datetime, timedelta
import numpy as np
from dessin import *

z = np.load(sys.argv[1]); H, P, N = z["H"], z["P"], list(z["noms"]); S = sys.argv[2]; os.makedirs(S, exist_ok=True)
D0 = datetime(2025, 11, 30)
W, HT = 1080, 1350
MOIS = "JANVIER FÉVRIER MARS AVRIL MAI JUIN JUILLET AOÛT SEPTEMBRE OCTOBRE NOVEMBRE DÉCEMBRE".split()
DOUZE = [("CAN", "CAN", "La finale Sénégal-Maroc"), ("JO", "JO", "Les Jeux d’hiver de Milan-Cortina"),
         ("OSCARS", "OSCARS", "« Une bataille après l’autre » sacré"), ("LUNE", "LUNE", "Artemis II en fait le tour"),
         ("CANNES", "FESTIVAL DE CANNES", "La Palme d’or à « Fjord »"), ("COUPE DU MONDE", "COUPE DU MONDE", "48 équipes, et l’Espagne au bout"),
         ("TOUR DE FRANCE", "TOUR DE FRANCE", "Le cinquième de Tadej Pogacar"), ("ÉCLIPSE", "ÉCLIPSE", "Toute la France le nez en l’air"),
         ("CÉLINE DION", "CÉLINE DION", "Son grand retour sur scène, à Paris"), ("NOBEL", "NOBEL", "Anne Carson, prix de littérature"),
         ("GTA VI", "GTA VI", "Il arrive enfin, treize ans après"), ("MISS FRANCE", "MISS FRANCE", "Shana Mendes couronnée")]
# cours lus dans le jeu le 27/12 (courbe_json) : départ, sommet atteint en deux jours
CINQ = [("LÉON MARCHAND", 98, 2064, "1er décembre", "Record du monde du 200 m 4 nages en petit bassin", 21, datetime(2026, 12, 1, 23)),
        ("OUTLOOK", 132, 3980, "13 novembre", "La messagerie de Microsoft en panne dans le monde entier", 30, datetime(2026, 11, 13, 23)),
        ("TIM COOK", 99, 3057, "21 avril", "Il annonce qu’il quitte la tête d’Apple", 31, datetime(2026, 4, 21, 23)),
        ("ROBERT PATTINSON", 101, 3183, "18 novembre", "Le nouveau James Bond, c’est lui", 31, datetime(2026, 11, 18, 18)),
        ("SHANA MENDES", 100, 3218, "14 décembre", "Élue Miss France 2027", 32, datetime(2026, 12, 14, 21))]
NOTE = "Cours recalculé sur un an de titres de presse · sujets légers"
mil = lambda n: f"{n:,}".replace(",", " ")


def jours(nom):   # un point par jour (le plus haut), du 1er janvier au 26 décembre
    x = P[:, N.index(nom)]; j = (H - 32 * 24) // 24
    return [float(x[j == k].max()) if (j == k).any() else None for k in range(360)]
def lisse(v):
    d = v[0] or 100.; r = []
    for q in v: d = q if q else d; r.append(d)
    return r
def entete(t, g, d=None):
    t.logo(64, 98, 60)
    if d: t.pastille(W - 64, 70, d, 30, anc="d")
def pied(t, x=NOTE): t.texte(W / 2, HT - 52, x, MONO, 25, GRIS, anc="m")
def png(t, n): t.png(f"{S}/{n}.png")


def couverture(nom, haut, gros, bas, k=1.):
    t = Toile(W, HT); entete(t, None, "RÉTRO 2026"); crieur(t, W / 2 - 70, HT + 40, .84, 1, 1, 1, -.02)
    t.texte(64, 270, haut, MONO, 38, NEON, gras=True); y = 270
    for l in gros: ta = t.texte(60, 0, l, TITRE, 170, BLANC, 0, maxi=W - 120); y += ta * 1.0; t.texte(60, y, l, TITRE, ta, BLANC)
    if bas: t.texte(64, y + 78, bas, TEXTE, 42, GRIS)
    png(t, nom)


def fin(nom, titre, sous):
    t = Toile(W, HT); entete(t, None); crieur(t, 330, HT + 60, 1.02, 1, .7)
    y = t.bloc(64, 300, titre, TITRE, 98, W - 128, 4, 1.08); t.bloc(64, y + 10, sous, TEXTE, 44, W - 128, 3, coul=GRIS)
    t.boite(610, 1130, 406, 118, 30, NEON); t.texte(813, 1206, "strillo.fr", TITRE, 50, ENCRE, anc="m"); t.texte(813, 1294, "jeu gratuit · lien en bio", MONO, 25, GRIS, anc="m")
    png(t, nom)


# ── 29/12 : 2026 en douze mots ──
couverture("retro1_00_couverture", "DE JANVIER À DÉCEMBRE", ["2026", "EN DOUZE", "MOTS"], None)
for i, (mot, cle, pourquoi) in enumerate(DOUZE):
    t = Toile(W, HT); entete(t, None, f"{i + 1}/12"); v = lisse(jours(cle))
    t.texte(64, 300, MOIS[i], MONO, 54, NEON, gras=True)
    L = [mot] if len(mot) <= 9 else (["COUPE", "DU MONDE"] if mot[:3] == "COU" else ["TOUR DE", "FRANCE"] if mot[:4] == "TOUR" else mot.split())
    ta = min(t.texte(0, 0, l, TITRE, 250 if len(L) == 1 else 196, BLANC, 0, maxi=W - 128) for l in L); y = 326
    for l in L: y += ta * .98; t.texte(56, y, l, TITRE, ta, BLANC)
    t.bloc(64, y + 88, pourquoi, TEXTE, 50, W - 128, 2, gras=True, coul=BLANC)
    X, Y, WW, HH = 64, 900, W - 128, 240
    a = (datetime(2026, i + 1, 1) - datetime(2026, 1, 1)).days; b = min(359, (datetime(2027, 1, 1) if i == 11 else datetime(2026, i + 2, 1)).toordinal() - datetime(2026, 1, 1).toordinal())
    t.boite(X + a / 359 * WW, Y - 24, (b - a) / 359 * WW, HH + 40, 10, NEON, .13)
    t.courbe(v, X, Y, WW, HH, ep=7, marque=False)
    seg = v[a:b]; k = a + seg.index(max(seg)); t.point(X + k / 359 * WW, Y + HH - (v[k] - min(v)) / (max(v) - min(v)) * HH, 13)
    for j in range(12): t.texte(X + (j + .5) / 12 * WW, Y + HH + 66, MOIS[j][0], MONO, 28, NEON if j == i else GRIS, anc="m", gras=j == i)
    pied(t); png(t, f"retro1_{i + 1:02d}_{MOIS[i].lower().replace('é', 'e').replace('û', 'u')}")
fin("retro1_13_fin", "Lequel avais-tu vu venir ?", "En 2027, investis sur les mots de l’actu. Tout le monde part à 10 000 strilli.")

# ── 30/12 : les cinq plus fortes envolées ──
couverture("retro2_0_couverture", "EN DEUX JOURS, EN 2026", ["LES 5 PLUS", "FORTES", "ENVOLÉES"], None)
for r, (mot, de, a, quand, pourquoi, fois, fin_) in enumerate(CINQ):
    t = Toile(W, HT); entete(t, None, quand.upper().replace("1ER", "1er")); no = 5 - r
    t.texte(64, 320, f"N° {no}", MONO, 54, NEON, gras=True); y = 338; L = mot.split()
    ta = min(t.texte(0, 0, l, TITRE, 180, BLANC, 0, maxi=W - 128) for l in L)
    for l in L: y += ta * 1.; t.texte(58, y, l, TITRE, ta, BLANC)
    y = t.bloc(64, y + 74, pourquoi, TEXTE, 44, W - 128, 2, gras=True)
    x = P[:, N.index(mot)]; h1 = (fin_ - D0).total_seconds() / 3600 - 1; I = (H >= h1 - 84) & (H <= h1); v = [float(q) for q in x[I]]
    Y = 850; t.courbe(v, 64, Y, 480, 270, ep=11)
    t.texte(W - 64, Y + 130, f"×{fois}", TITRE, 178, NEON, anc="d"); t.texte(W - 64, Y + 190, "en deux jours", TEXTE, 40, BLANC, anc="d")
    t.texte(64, Y + 356, f"{mil(de)} → {mil(a)} strilli", MONO, 44, BLANC, gras=True); pied(t, "Sujets légers : hors politique, justice et drames"); png(t, f"retro2_{r + 1}_n{no}")
fin("retro2_6_fin", "Tu l’aurais senti venir ?", "Sur STRILLO, tu investis sur un mot avant que la presse s’en empare.")

# ── 31/12 : le mot de l'année, puis la saison 1 ──
t = Toile(W, HT); cx, cy, R = W / 2, 520, 230
for q in range(46, 0, -1): t.coul(NEON, .012); t.c.arc(cx, cy, R + q * 5.2, 0, 7); t.c.fill()
for q in range(40):
    an = q / 40 * 2 * math.pi; lg = 60 + 55 * abs(math.sin(q * 2.4)); t.coul(NEON, .20); t.c.set_line_width(7); t.c.set_line_cap(1)
    t.c.move_to(cx + math.cos(an) * (R + 22), cy + math.sin(an) * (R + 22)); t.c.line_to(cx + math.cos(an) * (R + lg), cy + math.sin(an) * (R + lg)); t.c.stroke()
t.coul(NEON); t.c.arc(cx, cy, R + 9, 0, 7); t.c.fill(); t.coul("#0f0c17"); t.c.arc(cx, cy, R, 0, 7); t.c.fill(); t.point(cx + R * .74, cy - R * .74, 17)
entete(t, None, "2026"); t.texte(cx, 500, "LE MOT", MONO, 52, NEON, anc="m", gras=True); t.texte(cx, 566, "DE L’ANNÉE", MONO, 52, NEON, anc="m", gras=True)
t.texte(cx, 990, "ÉCLIPSE", TITRE, 230, BLANC, anc="m", maxi=W - 110)
t.texte(cx, 1078, "Plus de 500 titres de presse le 12 août", TEXTE, 46, BLANC, anc="m", gras=True, maxi=W - 120)
x = P[:, N.index("ÉCLIPSE")]; v = lisse(jours("ÉCLIPSE")); t.courbe(v, 64, 1125, W - 128, 120, ep=6, marque=False)
pied(t, "Sommet : 35 000 strilli · " + "sujets légers, hors Noël"); png(t, "retro3_1_mot_de_l_annee")
t = Toile(W, HT); entete(t, None, "SAISON 1"); crieur(t, W / 2 - 60, HT + 60, .98, 1, 1, 1, -.02)
t.texte(64, 262, "DEMAIN, 1er JANVIER 2027", MONO, 38, NEON, gras=True)
y = 262
for l in ("TOUT LE MONDE", "REPART À", "10 000 STRILLI"): ta = t.texte(0, 0, l, TITRE, 130, BLANC, 0, maxi=W - 120); y += ta * 1.06; t.texte(60, y, l, TITRE, ta, NEON if l[0] == "1" else BLANC)
t.texte(64, y + 70, "Jeu gratuit, sans argent réel · strillo.fr", TEXTE, 40, GRIS); png(t, "retro3_2_saison_1")
