"""Dessins du sujet « tempête Éric » (1/1/2027) pour film.py, version sobre : ouverture(t, s), fait(t, i, s), enjeu(t, D, s). Tout est inventé."""
import random
from dessin import *
from dessin import _forme, _rond, _membre
W = 1080; ORANGE, ROUGE, SOL, BOIS = "#FF9F45", "#FF5A4F", "#1d1830", "#6b4a33"
doux = lambda x: (lambda q: q * q * (3 - 2 * q))(max(0., min(1., x)))
def rebond(x): x = max(0., min(1., x)); return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2
_r = random.Random(7); PLUIE = [(_r.random(), _r.random(), .6 + _r.random() * .8) for _ in range(150)]; VENT = [(_r.random(), _r.random(), 160 + _r.random() * 300, .7 + _r.random() * .7) for _ in range(13)]


def pluie(t, s, y0, y1, a=.3, x0=0, x1=W):
    c = t.c; c.save(); c.rectangle(x0, y0, x1 - x0, y1 - y0); c.clip(); c.set_line_width(3); c.set_line_cap(cairo.LINE_CAP_ROUND); t.coul("#b9c4ff", a)
    for x, y, v in PLUIE:
        X = x0 + ((x * (x1 - x0 + 300) + s * 620 * v) % (x1 - x0 + 300)) - 150; Y = y0 + (y * (y1 - y0) + s * 1100 * v) % (y1 - y0); c.move_to(X, Y); c.line_to(X + 20, Y + 36)
    c.stroke(); c.restore()
def vent(t, s, y0, y1, a=.5, n=13):
    c = t.c; c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(7)
    for x, y, l, v in VENT[:n]:
        X = ((x * (W + 700) + s * 900 * v) % (W + 700)) - 500; Y = y0 + y * (y1 - y0); t.coul(BLANC, a * .55); c.move_to(X, Y); c.curve_to(X + l * .4, Y - 16, X + l * .7, Y + 16, X + l, Y); c.curve_to(X + l + 50, Y - 12, X + l + 40, Y - 56, X + l + 6, Y - 42); c.stroke()
def arbre(t, x, y, k, s, ph=0.):
    """Arbre sans feuilles plié par le vent (il penche vers la droite)."""
    c = t.c; p = .30 + .10 * math.sin(s * 5 + ph) + .05 * math.sin(s * 11 + ph)
    def br(x, y, l, a, n, e):
        a += p * (.14 + .09 * (5 - n)); X, Y = x + l * math.sin(a), y - l * math.cos(a); _membre(t, [(x, y), (X, Y)], e, BOIS)
        if n > 1: br(X, Y, l * .74, a - .42, n - 1, e * .64); br(X, Y, l * .70, a + .36, n - 1, e * .64)
    br(x, y, 150 * k, -.05, 5, 30 * k)
def maison(t, x, y, k, volets=True):
    c = t.c; c.save(); c.translate(x, y); c.scale(k, k); t.boite(70, -330, 44, 110, 4, "#8a5a4a"); t.boite(-150, -210, 300, 210, 6, "#d9d4e6"); _forme(t, [(-185, -200), (0, -345), (185, -200)], "#4a4368")
    for v in (-82, 82):
        t.boite(v - 40, -165, 80, 84, 4, "#ffd98a")
        if volets:
            for q in (-1, 1): t.boite(v + (q * 21 - 20), -169, 40, 92, 4, VIOLET); [t.boite(v + q * 21 - 14, -158 + j * 20, 28, 6, 3, "#5536d6") for j in range(4)]
    t.boite(-28, -104, 56, 104, 6, "#4a4368"); _rond(t, 16, -50, 5, 5, CREME); c.restore()
def manche(t, x, y, k, s):
    """Manche à air tendue par le vent."""
    c = t.c; c.save(); c.translate(x, y); c.scale(k, k); _membre(t, [(0, 0), (0, -400)], 16, "#c9c6d8"); t.boite(-70, -6, 140, 22, 10, "#4a4368"); _rond(t, 0, -404, 14, 14, CREME)
    n = 5; L = 84
    for i in range(n):
        d = lambda u: 15 * (u / n) * math.sin(s * 15 - u * 1.3); a, b = 64 - i * 7, 64 - (i + 1) * 7; X, Z = 10 + i * L, 10 + (i + 1) * L
        _forme(t, [(X, -372 - a / 2 + 26 + d(i)), (Z + 1, -372 - b / 2 + 26 + d(i + 1)), (Z + 1, -372 + b / 2 + 26 + d(i + 1)), (X, -372 + a / 2 + 26 + d(i))], ROUGE if i % 2 == 0 else CREME)
    c.restore()
def train(t, x, y, k):
    c = t.c; c.save(); c.translate(x, y); c.scale(k, k); t.boite(-520, 62, 1040, 12, 4, "#8e88a8")
    for i in range(13): t.boite(-510 + i * 82, 74, 44, 14, 3, "#4a4368")
    _forme(t, [(-430, 40), (-430, -150), (250, -150), (350, -140, 420, -40, 430, 40)], CREME); t.boite(-430, -22, 850, 18, 0, VIOLET); _forme(t, [(262, -118), (330, -108, 368, -60, 384, -34), (262, -34)], ENCRE)
    for i in range(6): t.boite(-400 + i * 106, -118, 78, 62, 10, ENCRE)
    for q in (-340, -210, 120, 250): _rond(t, q, 46, 28, 28, ENCRE); _rond(t, q, 46, 11, 11, "#8e88a8")
    c.restore()
def triangle(t, x, y, k, a=1.):
    c = t.c; c.save(); c.translate(x, y); c.scale(k, k); _forme(t, [(0, -130), (150, 120), (-150, 120)], ORANGE, True, 46); _forme(t, [(0, -130), (150, 120), (-150, 120)], ORANGE)
    t.boite(-17, -72, 34, 112, 16, ENCRE); _rond(t, 0, 82, 20, 20, ENCRE); c.restore()


def ouverture(t, s):
    c = t.c
    for i, (x, y, r) in enumerate(((160, 800, 120), (330, 760, 160), (560, 790, 190), (800, 750, 170), (980, 800, 130))): _rond(t, x + 18 * math.sin(s + i), y, r * 1.5, r * .62, "#3a335c")
    pluie(t, s, 800, 1460, .34); t.boite(0, 1440, W, 480, 0, SOL); maison(t, 290, 1446, 1.05); arbre(t, 790, 1452, 1.12, s); vent(t, s, 900, 1380, .7, 9)
def fait(t, i, s):
    x, y = W / 2, 1225
    if i == 0:
        q = rebond(s / .45); triangle(t, x - 220, y + 10, .98 * q + .0001); n = round(60 * doux((s - .3) / 1.1)); t.texte(x + 20, y - 130, "plus de", TEXTE, 50, BLANC, gras=True); t.texte(x + 10, y + 50, str(n), TITRE, 210, ORANGE); t.texte(x + 20, y + 128, "départements", TEXTE, 50, BLANC, gras=True)
    elif i == 1: vent(t, s, y - 210, y + 190, .45, 8); manche(t, x - 250, y + 215, 1.12, s)
    elif i == 2:
        pluie(t, s, y - 230, y + 170, .25); train(t, x - 95, y + 60, .86); b = .5 + .5 * math.sin(s * 5); _membre(t, [(x + 385, y + 120), (x + 385, y - 120)], 16, "#c9c6d8"); t.boite(x + 339, y - 230, 92, 130, 26, ENCRE); t.coul(ROUGE, .3 * b); t.c.arc(x + 385, y - 165, 62, 0, 7); t.c.fill(); _rond(t, x + 385, y - 165, 30, 30, ROUGE)
    else: pluie(t, s, y - 230, y + 190, .25); t.boite(x - 520, y + 186, 1040, 14, 7, "#4a4368"); maison(t, x - 120, y + 190, 1.05); arbre(t, x + 240, y + 190, .74, s, 1.)
def enjeu(t, D, s):
    """Baromètre dont l'aiguille tombe, puis le repère de Météo-France."""
    c = t.c; x, y, r = W / 2, 1000, 205; _rond(t, x, y, r + 22, r + 22, "#8a5a4a"); _rond(t, x, y, r, r, CREME); q = doux((s - .9) / 2.2)
    c.set_line_width(20); t.coul("#d9d4e6"); c.new_path(); c.arc(x, y, r - 34, math.radians(150), math.radians(390)); c.stroke(); t.coul(ORANGE); c.new_path(); c.arc_negative(x, y, r - 34, math.radians(360), math.radians(360 - 165 * q)); c.stroke()
    for k in range(13): a = math.radians(150 + k * 20); _membre(t, [(x + (r - 62) * math.cos(a), y + (r - 62) * math.sin(a)), (x + (r - 74) * math.cos(a), y + (r - 74) * math.sin(a))], 6, ENCRE)
    a = math.radians(360 - 165 * q + 1.2 * math.sin(s * 9)); _membre(t, [(x - 34 * math.cos(a), y - 34 * math.sin(a)), (x + (r - 54) * math.cos(a), y + (r - 54) * math.sin(a))], 13, ROUGE); _rond(t, x, y, 18, 18, ENCRE); t.texte(x, y + 112, "pression", TEXTE, 34, ENCRE, anc="m", gras=True)
    t.texte(x, y + 306, D["chute"], TITRE, 62, ORANGE, doux((s - 2.2) / .3), "m", W - 128)
    z = doux((s - D["minutes"][2]) / .3); t.bloc(64, 1392 + 30 * (1 - z), D["enjeu3"], TEXTE, 50, W - 128, 2, gras=True, a=z)
