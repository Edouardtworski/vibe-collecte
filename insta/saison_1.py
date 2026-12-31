"""Image du 1er janvier : « Saison 1, c'est parti ». Usage : python3 insta/saison_1.py dossier"""
import sys
from dessin import *

W, HT = 1080, 1350
t = Toile(W, HT); t.logo(64, 98, 60); t.pastille(W - 64, 70, "SAISON 1", 30, anc="d"); crieur(t, W / 2 - 60, HT + 60, .98, 1, 1, 1, -.02)
t.texte(64, 262, "1er JANVIER 2027", MONO, 38, NEON, gras=True)
y = 262
for l in ("C’EST PARTI !", "TOUS À", "10 000 STRILLI"): ta = min(130, t.texte(0, 0, l, TITRE, 130, BLANC, 0, maxi=W - 120)); y += ta * 1.06; t.texte(60, y, l, TITRE, ta, NEON if l[0] == "1" else BLANC)
t.texte(64, y + 70, "Jeu gratuit, sans argent réel · strillo.fr", TEXTE, 40, GRIS); t.png(f"{sys.argv[1]}/Saison 1.png")
