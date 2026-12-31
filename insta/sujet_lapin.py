"""Dessins du sujet « taxe lapin » (31/12/2026) pour film.py : ouverture(t, s), fait(t, i, s), enjeu(t, D, s). Lapin et salle d'attente inventés."""
from dessin import *
from dessin import _forme, _rond, _membre
W = 1080; ROUGE, ROSE, POIL, OMBRE = "#FF5A4F", "#ffb3c7", "#ffffff", "#d9d4e6"
doux = lambda x: (lambda q: q * q * (3 - 2 * q))(max(0., min(1., x)))
def rebond(x): x = max(0., min(1., x)); return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2


def lapin(t, x, y, k, s, content=True, miroir=1):
    """Lapin assis, posé sur y ; s anime les oreilles et les yeux."""
    c = t.c; c.save(); c.translate(x, y); c.scale(k * miroir, k); o = .10 * math.sin(s * 5)
    for v in (-1, 1):
        c.save(); c.translate(v * 34, -262); c.rotate(v * .16 + o * v); _rond(t, 0, -78, 27, 92, POIL); _rond(t, 0, -74, 13, 66, ROSE); c.restore()
    _rond(t, -92, -34, 30, 30, OMBRE); _rond(t, 0, -78, 98, 92, POIL); _rond(t, 0, -66, 58, 60, "#f1eef8"); _rond(t, 0, -212, 82, 74, POIL)
    f = .12 if (s % 2.6) > 2.45 else 1
    for v in (-1, 1): _rond(t, v * 32, -222, 11, 15 * f, ENCRE); _rond(t, v * 36, -228, 4, 5 * f, POIL); _rond(t, v * 52, -196, 13, 9, ROSE); _rond(t, v * 50, -8, 44, 22, POIL); _rond(t, v * 40, -96 + 4 * math.sin(s * 4 + v), 19, 26, OMBRE)
    _rond(t, 0, -198, 11, 8, "#ff7fa3"); t.boite(-9, -182, 8, 17, 3, POIL); t.boite(1, -182, 8, 17, 3, POIL)
    t.coul(ENCRE); c.set_line_width(5); c.set_line_cap(cairo.LINE_CAP_ROUND)
    if content: c.new_path(); c.arc(0, -196, 24, .5, math.pi - .5); c.stroke()
    else: c.new_path(); c.arc(0, -160, 20, math.pi + .5, -.5); c.stroke()
    c.restore()
def chaise(t, x, y, k, coul=VIOLET):
    """Chaise de salle d'attente ; y : dessus de l'assise."""
    c = t.c; c.save(); c.translate(x, y); c.scale(k, k); t.boite(-128, -268, 256, 210, 34, coul)
    for v in (-1, 1): _membre(t, [(v * 104, 30), (v * 122, 208)], 18, "#c9c6d8"); _membre(t, [(v * 104, -70), (v * 104, 10)], 18, "#c9c6d8")
    t.boite(-146, 0, 292, 46, 22, coul); t.boite(-146, 0, 292, 14, 7, "#ffffff", .22); c.restore()
def horloge(t, x, y, r, s, vite=2.4):
    c = t.c; _rond(t, x, y, r, r, CREME); t.coul(ENCRE); c.set_line_width(r * .1); c.new_path(); c.arc(x, y, r, 0, 7); c.stroke()
    for i in range(12): a = i * math.pi / 6; _rond(t, x + .78 * r * math.sin(a), y - .78 * r * math.cos(a), r * .05, r * .05, ENCRE)
    for l, a, e, co in ((.45, s * vite / 12 - .6, .11, ENCRE), (.66, s * vite, .07, ROUGE)): _membre(t, [(x, y), (x + l * r * math.sin(a), y - l * r * math.cos(a))], r * e, co)
    _rond(t, x, y, r * .08, r * .08, ENCRE)
def feuille(t, x, y, k, titre):
    c = t.c; c.save(); c.translate(x, y); c.scale(k, k); c.rotate(-.05); t.boite(-190, -230, 380, 470, 18, OMBRE); t.boite(-200, -240, 380, 470, 18, CREME); t.texte(-10, -165, titre, TITRE, 44, ENCRE, anc="m", maxi=330)
    for i in range(7): t.boite(-160, -118 + i * 44, 300 if i % 3 != 2 else 190, 13, 6, "#b9b3c9")
    c.restore()
def tampon(t, x, y, q, mot="NON", k=1.):
    """Tampon rouge ; q : 0 en l'air, 1 posé."""
    if q <= 0: return
    c = t.c; z = k * (1 + 1.6 * (1 - q)); c.save(); c.translate(x, y); c.rotate(-.22); c.scale(z, z); a = min(1, q * 1.4); t.boite(-170, -82, 340, 164, 26, ROUGE, a); t.boite(-156, -68, 312, 136, 18, CREME, a); t.texte(0, 42, mot, TITRE, 120, ROUGE, a, "m"); c.restore()


def ouverture(t, s):
    a = 1 + .025 * s; c = t.c; t.boite(0, 1452, W, 468, 0, "#2b2542"); t.boite(0, 1446, W, 10, 0, "#5b5573"); horloge(t, 850, 760, 104, s, 5)
    c.save(); c.translate(W / 2, 1300); c.scale(a, a); c.translate(-W / 2, -1300); chaise(t, 250, 1244, .98, "#4a4368"); chaise(t, W / 2 + 20, 1220, 1.12); lapin(t, W / 2 + 20, 1222 - 16 * abs(math.sin(s * 4)) * (s > .5), 1.32, s); chaise(t, 850, 1244, .98, "#4a4368"); c.restore()
def fait(t, i, s):
    x, y = W / 2, 1225
    if i == 0:   # le rendez-vous passe, la chaise reste vide, un lapin s'y pose
        horloge(t, x + 250, y - 130, 92, s, 6); chaise(t, x - 70, y + 60, .95); q = rebond((s - 1.4) / .4) if s > 1.4 else 0
        if q > 0: lapin(t, x - 70, y + 62, .95 * q, s)
    elif i == 1: feuille(t, x, y, .86, "Budget 2025"); tampon(t, x + 40, y + 40, doux((s - .9) / .18), k=.95)
    elif i == 2:  # il ressort du dossier
        q = rebond((s - .7) / .5) if s > .7 else 0; c = t.c; t.boite(x - 235, y - 60, 470, 300, 26, "#3d36c9")
        c.save(); c.rectangle(0, 0, W, y + 24); c.clip(); lapin(t, x, y + 330 - 215 * q, .98, s); c.restore()
        t.boite(x - 255, y + 20, 510, 230, 26, VIOLET); t.texte(x, y + 118, "Budget 2027", TITRE, 56, BLANC, anc="m"); t.texte(x, y + 182, "de la Sécu", TEXTE, 44, BLANC, anc="m", gras=True)
    else: feuille(t, x - 120, y, .78, "Budget 2027"); tampon(t, x - 90, y + 40, doux((s - .35) / .16), k=.86); lapin(t, x + 235, y + 200, .82, s, False)
def enjeu(t, D, s):
    M = D.get("minutes", [.5, 2.5, 5]); q3 = doux((s - M[2]) / .3); t.bloc(64, 1400 + 30 * (1 - q3), D["enjeu3"], TEXTE, 54, W - 128, 2, gras=True, coul=NEON, a=q3)
    for k, l in enumerate(D["points"]):
        q = rebond((s - M[k]) / .4) if s > M[k] else 0
        if q <= 0: continue
        Y = 760 + k * 250 + (1 - q) * 300; t.boite(64, Y, W - 128, 214, 36, CREME, min(1, q)); _rond(t, 172, Y + 107, 54, 54, ROUGE); c = t.c
        for v in (-1, 1): _membre(t, [(172 - 22, Y + 107 - 22 * v), (172 + 22, Y + 107 + 22 * v)], 13, BLANC)
        t.bloc(262, Y + (94 if len(t.couper(l, TEXTE, 52, W - 128 - 240, True)) > 1 else 125), l, TEXTE, 52, W - 128 - 240, 2, 1.18, ENCRE, gras=True)
