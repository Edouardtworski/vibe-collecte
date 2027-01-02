"""Dessins du sujet « Iran » (2/1/2027, sujet grave) pour film.py : ouverture(t, s), fait(t, i, s), enjeu(t, D, s).
Sobre : une ville la nuit, des dates, un schéma. Ni explosion, ni arme, ni drapeau, ni visage."""
from dessin import *
from dessin import _forme, _rond, _membre
W = 1080; ROUGE, NUIT, LUEUR = "#FF5A4F", "#2b2542", "#ffd98a"
doux = lambda x: (lambda q: q * q * (3 - 2 * q))(max(0., min(1., x)))
def rebond(x): x = max(0., min(1., x)); return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2
TOURS = [(0, 120, 250), (112, 90, 360), (196, 130, 210), (318, 84, 420), (396, 150, 290), (690, 110, 330), (794, 92, 230), (880, 120, 400), (994, 96, 270)]


def ville(t, y, s, k=1., eteint=0.):
    """Ville imaginaire, la nuit, au pied des montagnes ; les fenêtres s'éteignent peu à peu."""
    _forme(t, [(-20, y), (-20, y - 400 * k), (180, y - 590 * k), (330, y - 450 * k), (540, y - 700 * k), (720, y - 480 * k), (900, y - 620 * k), (1100, y - 420 * k), (1100, y)], "#3a335c")
    _forme(t, [(470, y - 640 * k), (540, y - 700 * k), (600, y - 628 * k), (560, y - 646 * k), (530, y - 618 * k)], "#8e88a8")
    for n, (x, l, h) in enumerate(TOURS):
        h *= k; t.boite(x, y - h, l, h + 4, 8, NUIT if n % 2 else "#332c50")
        for a in range(int(l // 30)):
            for b in range(int(h // 44)):
                g = (n * 7 + a * 5 + b * 11) % 17 / 17
                if g < .55: t.boite(x + 12 + a * 30, y - h + 20 + b * 44, 14, 20, 3, LUEUR if g / .55 > eteint else "#4a4368")
    c = t.c; x = 608; _membre(t, [(x, y), (x, y - 430 * k)], 26, "#c9c6d8"); _forme(t, [(x - 26, y - 420 * k), (x - 44, y - 470 * k), (x + 44, y - 470 * k), (x + 26, y - 420 * k)], "#c9c6d8"); _membre(t, [(x, y - 470 * k), (x, y - 590 * k)], 7, "#c9c6d8")
    b = .5 + .5 * math.sin(s * 3); t.coul(ROUGE, .3 * b); c.new_path(); c.arc(x, y - 592 * k, 24, 0, 7); c.fill(); _rond(t, x, y - 592 * k, 8, 8, ROUGE)
def date(t, x, y, k, haut, gros, coul=ROUGE):
    c = t.c; c.save(); c.translate(x, y); c.scale(k, k); t.boite(-190, -200, 380, 400, 34, CREME); t.boite(-190, -200, 380, 110, 34, coul); t.boite(-190, -130, 380, 40, 0, coul)
    for v in (-90, 90): t.boite(v - 11, -232, 22, 62, 10, "#c9c6d8")
    t.texte(0, -118, haut, TITRE, 54, BLANC, anc="m", maxi=330); t.texte(0, 120, gros, TITRE, 190, ENCRE, anc="m", maxi=330); c.restore()


def ouverture(t, s): ville(t, 1470, s, .92, doux(s / 4) * .55); t.boite(0, 1466, W, 460, 0, "#1f1a33")
def fait(t, i, s):
    c = t.c; x, y = W / 2, 1225
    if i == 0: q = rebond(s / .45); date(t, x, y, 1.0 * q + .0001, "février 2026", "28")
    elif i == 1:   # une ligne du temps : calme, puis reprise
        t.boite(x - 440, y - 8, 880, 16, 8, "#4a4368"); p = doux((s - .3) / 2.4); t.boite(x - 440, y - 8, max(16, 880 * p), 16, 8, CREME)
        for X, l, l2, h, co in ((-300, "Avril", "trêve", .5, VIOLET), (235, "Juillet", "reprise des combats", 2.0, ROUGE)):
            q = rebond((s - h) / .4) if s > h else 0
            if q > 0: _rond(t, x + X, y, 34 * q, 34 * q, co); t.texte(x + X, y - 74, l, TITRE, 72, BLANC, min(1, q), "m"); t.texte(x + X, y + 104, l2, TEXTE, 44, BLANC, min(1, q), "m", True, 470)
    elif i == 2: c.save(); c.rectangle(0, y - 250, W, 460); c.clip(); ville(t, y + 200, s, .56, .35 + .5 * doux(s / 3)); c.restore()
    else:   # schéma, sans échelle
        A, L = (x + 250, y - 20), [(x - 310, y - 130, "Israël", .7), (x - 235, y + 130, "Pays du Golfe", 1.5)]
        for X, Y, n, h in L:
            p = doux((s - h) / .8)
            if p > 0:
                c.set_dash([20, 16]); c.set_line_width(8); t.coul(ROUGE); c.new_path(); c.move_to(A[0], A[1]); c.line_to(A[0] + (X - A[0]) * p, A[1] + (Y - A[1]) * p); c.stroke(); c.set_dash([])
            q = .0001 + rebond((s - h + .5) / .4) if s > h - .5 else 0
            if q: l = 210 if len(n) < 8 else 390; t.boite(X - l / 2, Y - 48, l, 96, 26, CREME, min(1, q)); t.texte(X, Y + 17, n, TITRE, 46, ENCRE, min(1, q), "m")
        t.boite(A[0] - 140, A[1] - 74, 280, 148, 34, VIOLET); t.texte(A[0], A[1] + 24, "Iran", TITRE, 76, BLANC, anc="m")
def enjeu(t, D, s):
    for k, (q0, l) in enumerate(D["points"]):
        h = .4 if k == 0 else D["minutes"][2]; q = rebond((s - h) / .4) if s > h else 0
        if q > 0: Y = 620 + k * 330 + (1 - q) * 300; t.boite(64, Y, W - 128, 296, 36, CREME, min(1, q)); t.texte(110, Y + 82, q0, TITRE, 50, VIOLET); t.bloc(110, Y + 158, l, TEXTE, 52, W - 220, 2, 1.2, ENCRE, gras=True)
    z = doux((s - D["minutes"][2] - D["suite"]) / .3); t.bloc(64, 1372 + 30 * (1 - z), D["enjeu3"], TEXTE, 52, W - 128, 2, gras=True, a=z)
