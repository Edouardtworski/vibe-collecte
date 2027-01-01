"""Tempête Éric, version du soir (1/1/2027, vigilance rouge) : mêmes dessins que sujet_eric, deux premiers faits et fin changés."""
import sujet_eric as E
from sujet_eric import *
from sujet_eric import _forme, _rond
ouverture = E.ouverture


def fait(t, i, s):
    c = t.c; x, y = W / 2, 1225
    if i == 0:
        q = rebond(s / .45); garde = E.ORANGE; E.ORANGE = ROUGE; triangle(t, x - 270, y + 10, .98 * q + .0001); E.ORANGE = garde
        t.texte(x - 50, y - 110, "vigilance rouge", TEXTE, 50, BLANC, gras=True); t.texte(x - 50, y + 20, "Gironde", TITRE, 108, ROUGE); t.texte(x - 50, y + 140, "Landes", TITRE, 108, ROUGE)
    elif i == 1:
        vent(t, s, y - 230, y + 150, .3, 6); t.boite(x - 520, y + 186, 1040, 14, 7, "#4a4368")
        for k, (dx, h) in enumerate(((-325, 1.3), (0, 1.9), (325, 2.5))):
            maison(t, x + dx, y + 190, .76, False)
            if s > h or (s > h - .35 and int(s * 14) % 2):   # la lumière s'éteint, maison après maison
                c.save(); c.translate(x + dx, y + 190); c.scale(.76, .76)
                for v in (-82, 82): t.boite(v - 40, -165, 80, 84, 4, "#241f3a")
                c.restore()
    else: E.fait(t, i, s)


def enjeu(t, D, s): E.enjeu(t, D, s)
