"""STRILLO · « Pourquoi tout le monde en parle » en vidéo verticale 1080 × 1920, 29 s (essai du 29/12/2026, rien n'est publié).
Usage : python3 insta/film.py contenu.json dossier [arrets | calage_voix.json]. Deux fichiers : <mot>_sans_son.mp4 et <mot>_avec_son.mp4.
Dessins inventés (aucune photo, aucun logo) ; musique et bruitages fabriqués ici, donc libres de droits.
Zone utile : y de 230 à 1500 (Instagram pose ses boutons en dessous et à droite)."""
import json, random, subprocess, sys, wave
import numpy as np
from dessin import *
from dessin import _forme, _rond, _membre
W, H, FPS = 1080, 1920, 30
D, S = json.load(open(sys.argv[1])), sys.argv[2]
ROUGE = "#FF5A4F"
SUJET = __import__("sujet_" + D["sujet"]) if D.get("sujet", "station") != "station" else None   # dessins d'un autre sujet : sujet_<nom>.py (ouverture, fait, enjeu)
VOIX = json.load(open(sys.argv[3])) if len(sys.argv) > 3 and sys.argv[3].endswith(".json") else None   # calage sur une voix
T = VOIX["T"] if VOIX else [0, 3.6, 7.6, 18.6, 22.9, 26.4, 29.2]      # début de chaque scène, puis fin
NF = len(D["faits"]); F = [f - T[2] for f in VOIX["F"]] if VOIX else [i * (T[3] - T[2]) / NF for i in range(NF)]; F.append(T[3] - T[2])   # début de chaque fait
doux = lambda x: (lambda q: q * q * (3 - 2 * q))(max(0., min(1., x)))
def rebond(x): x = max(0., min(1., x)); return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2
random.seed(4); ETOILES = [(random.random() * W, random.random() * H, random.random() * 2.4 + .8, random.random() * 6) for _ in range(110)]


def ciel(t, s):
    for x, y, r, p in ETOILES: t.coul(BLANC, .22 + .18 * math.sin(s * 2 + p)); t.c.arc((x - s * 9 * r) % W, y, r, 0, 7); t.c.fill()
def groupe(t, a, f):
    if a <= .01: return
    t.c.push_group(); f(); t.c.pop_group_to_source(); t.c.paint_with_alpha(min(1, a))
def mots(t, L, y, s, taille, coul=BLANC, d=.09, inter=1.06, x=64, maxi=W - 128):
    """Lignes de titre dont les mots arrivent un par un."""
    ta = min(t.texte(0, 0, l, TITRE, taille, coul, 0, maxi=maxi) for l in L); k = 0
    for l in L:
        y += ta * inter; X = x
        for m in l.split(" "):
            q = (s - k * d) / .28; k += 1; t.police(TITRE, ta); w = t.larg(m + " ")
            if q > 0: t.texte(X, y + (1 - rebond(q)) * 60, m, TITRE, ta, coul, doux(q * 1.6))
            X += w
    return y


def panneau(t, x, y, w, h):
    t.boite(x, y, w, h, 6, "#3a53c9"); t.coul(BLANC, .35); t.c.set_line_width(2)
    for i in range(1, 4): t.c.move_to(x, y + h * i / 4); t.c.line_to(x + w, y + h * i / 4)
    t.c.move_to(x + w / 2, y); t.c.line_to(x + w / 2, y + h); t.c.stroke()
def station(t, x, y, k, s):
    c = t.c; c.save(); c.translate(x, y + 12 * math.sin(s * 1.6)); c.rotate(-.10 + .02 * math.sin(s)); c.scale(k, k)
    t.boite(-430, -11, 860, 22, 8, "#c9c6d8")
    for q in (-400, -290, 220, 330):
        for v in (-1, 1): panneau(t, q, 24 if v > 0 else -224, 72, 200)
    for q in (-130, 82): t.boite(q, 22, 48, 118, 5, CREME)
    t.boite(-52, -128, 104, 268, 46, "#efedf6"); t.boite(-150, -48, 300, 84, 40, "#dcd8ea"); t.boite(-34, -186, 68, 76, 26, "#c9c6d8")
    for q in (-78, -30, 18): _rond(t, 0, q, 15, 15, "#3a53c9")
    b, ok = .5 + .5 * math.sin(s * 9), D.get("repare"); t.coul(NEON if ok else ROUGE, .35 * b); c.arc(150, 0, 50 + 22 * b, 0, 7); c.fill(); t.boite(124, -26, 52, 52, 12, NEON if ok else ROUGE)
    if ok: _membre(t, [(136, 1), (146, 12), (165, -11)], 9, ENCRE)
    else: t.texte(150, 17, "!", TITRE, 46, BLANC, anc="m")
    c.restore()
def astronaute(t, x, y, k, s, corde=None):
    c = t.c
    if corde: t.coul(CREME, .7); c.set_line_width(5); c.move_to(*corde); c.curve_to(corde[0] + 60, corde[1] + 130, x - 160, y - 40, x, y); c.stroke()
    c.save(); c.translate(x, y); c.rotate(.18 * math.sin(s * 1.3) - .2); c.scale(k, k); b = 10 * math.sin(s * 3)
    t.boite(-72, -62, 144, 140, 26, "#a9a3bd")
    for v in (-1, 1): _membre(t, [(v * 44, 70), (v * 56, 128), (v * 50 + b * v, 178)], 46, "#efedf6"); _membre(t, [(v * 58, -30), (v * 118, -6 - b), (v * 140, -70 + b * v)], 38, "#efedf6"); _rond(t, v * 140, -76 + b * v, 22, 22, ROUGE if v > 0 else "#efedf6")
    t.boite(-62, -52, 124, 144, 36, "#ffffff"); t.boite(-32, -4, 64, 40, 8, VIOLET); _rond(t, 0, -100, 68, 66, "#ffffff"); t.boite(-46, -132, 92, 66, 30, ENCRE); t.boite(-34, -122, 30, 14, 7, NEON); c.restore()
def terre(t, s):
    g = cairo.RadialGradient(W / 2, 3010, 1380, W / 2, 3010, 1530); g.add_color_stop_rgba(0, *rgb("#4a5fe0"), 1); g.add_color_stop_rgba(.55, *rgb(VIOLET), .75); g.add_color_stop_rgba(1, *rgb(VIOLET), 0)
    t.c.set_source(g); t.c.arc(W / 2, 3010, 1530, 0, 7); t.c.fill()


def pompe(t, x, y, coul, tour, alpha=1.):
    c = t.c; t.boite(x - 150, y - 150, 300, 300, 44, coul, alpha); _rond(t, x, y, 112, 112, ENCRE); c.save(); c.translate(x, y); c.rotate(tour)
    for i in range(4): c.rotate(math.pi / 2); _forme(t, [(0, 0), (20, -60, 70, -80, 92, -40), (60, -30, 30, -10, 0, 0)], coul)
    c.restore(); _rond(t, x, y, 18, 18, BLANC)
    for v in (-1, 1):
        for w in (-1, 1): _rond(t, x + v * 124, y + w * 124, 11, 11, ENCRE)
def panne(t, i, s):
    """Dessin sous chaque date ; s : secondes depuis le début du fait."""
    x, y, c = W / 2, 1225, t.c
    if i == 0:
        v = 1 - doux((s - .5) / .9); tour = 9 * min(s, .5) + 4 * (1 - v); pompe(t, x, y, "#8e88a8" if v < .05 else "#c9c6d8", tour); q = doux((s - 1.3) / .25)
        if q: t.coul(ROUGE, .4 * q); c.arc(x + 160, y - 150, 60 + 12 * math.sin(s * 9), 0, 7); c.fill(); _rond(t, x + 160, y - 150, 52 * q, 52 * q, ROUGE); t.texte(x + 160, y - 126, "!", TITRE, 68, BLANC, q, "m")
    elif i == 1:
        pompe(t, x + 130, y, "#8e88a8", .6); f = 5 * math.sin(s * 34) * (s > .7)
        _membre(t, [(x - 60, y + f), (x - 20, y + f)], 60, ROUGE); astronaute(t, x - 260 + f, y + 20, 1.25, s)
        if s > .8: t.coul(ROUGE); c.set_line_width(9); [(c.move_to(x - 40 + a * 46, y - 56 + b * 0), c.line_to(x - 40 + a * 66, y - 96)) for a, b in ((-1, 0), (0, 0), (1, 0))]; c.stroke()
    elif i == 2:
        q = doux(s / .5); r = rebond((s - .55) / .5) if s > .55 else 0
        if q < 1: pompe(t, x - 700 * q, y, "#8e88a8", .6)
        if r: pompe(t, x + 760 * (1 - r), y, NEON, .4)
        k = s - 1.1
        if k > 0: c.save(); c.translate(x + 124, y - 124); c.rotate(k * 4 if k < 1.2 else 4.8); _membre(t, [(0, 0), (0, -120), (90, -120)], 24, BLANC); c.restore()
    else:
        P = [(-1, -70), (-1, 70), (1, -70), (1, 70)]
        for j, (v, b) in enumerate(P):
            g = (86 * (1 - rebond((s - .25 - j * .3) / .3)) if s > .25 + j * .3 else 86) if D.get("repare") else 60 + 26 * math.sin(s * 3 + j * 1.5); _membre(t, [(x + v * 560, y + b * 1.5), (x + v * 380, y + b * 1.5), (x + v * (160 + g), y + b)], 40, CREME); _membre(t, [(x + v * (178 + g), y + b), (x + v * (156 + g), y + b)], 58, VIOLET); t.boite(x + v * 156 - 14, y + b - 25, 28, 50, 8, "#c9c6d8")
        pompe(t, x, y, NEON, .4 + (5 * max(0, s - 1.5) ** 1.6 if D.get("repare") else 0))


def circuits(t, s):
    c = t.c
    for i, (n, ok) in enumerate((("A", True), ("B", bool(D.get("repare")) and s > 3.4))):
        x, y = 290 + i * 500, 1010; q = rebond((s - .25 - i * .2) / .4) if s > .25 + i * .2 else 0
        if q <= 0: continue
        c.save(); c.translate(x, y); c.scale(q, q); co = NEON if ok else "#5b5573"; t.coul(co, .28 if ok else .6); c.set_line_width(44); c.arc(0, 0, 150, 0, 7); c.stroke()
        for j in range(9):
            a = j * 2 * math.pi / 9 + (s * 2.2 if ok else 0); _rond(t, 150 * math.cos(a), 150 * math.sin(a), 12, 12, NEON if ok else GRIS)
        t.texte(0, 42, n, TITRE, 120, BLANC if ok else GRIS, anc="m"); c.restore(); t.pastille(x, y + 206, "MARCHE" if ok else "ARRÊTÉ", 32, NEON if ok else ROUGE, ENCRE if ok else BLANC, "m")


def scene(t, n, s, L):
    """n : scène ; s : temps dans la scène ; L : sa durée."""
    if n == 0 and SUJET: SUJET.ouverture(t, s); mots(t, D["accroche"], 270, s + 1.2, 138)
    elif n == 0:
        terre(t, s); a = 1 + .05 * s; station(t, W / 2 + 20, 1175, .94 * a, s); astronaute(t, 800 - 14 * s, 1445 - 12 * s, .62, s, (680, 1205)); mots(t, D["accroche"], 270, s + 1.2, 138)
    elif n == 1:
        t.texte(64, 330, "TOUT LE MONDE EN PARLE", MONO, 40, NEON, gras=True); mots(t, [D["mot"]], 330, s, 230); m = doux((s - .25) / 2.1); t.courbe(D["v"], 64, 780, W - 170, 480, m, 13)
        q = rebond((s - 2.0) / .4) if s > 2.0 else 0
        if q > 0: c = t.c; c.save(); c.translate(*((64, 800) if len(D["mot"]) > 6 or D.get("bas") else (W - 64, 560))); c.scale(q, q); t.texte(0, 0, D["fois"], TITRE, 210, NEON, anc="g" if len(D["mot"]) > 6 or D.get("bas") else "d"); c.restore(); t.texte(64, 1370, D["duree"], TEXTE, 50, gras=True, a=doux((s - 2) / .3), maxi=W - 128)
        t.texte(64, 1440, D.get("note", "Courbe du mot sur STRILLO, au 28 décembre"), MONO, 28, GRIS)
    elif n == 2:
        i = max(k for k in range(NF) if s >= F[k]); u, PAS = s - F[i], F[i + 1] - F[i]; j, x = D["faits"][i]; t.texte(64, 330, "CE QUE L’ON SAIT" if D.get("sobre") else "CE QUI S’EST PASSÉ", MONO, 40, NEON, gras=True)
        for k in range(len(D["faits"])):
            w = (W - 128 - 36) / 4; t.boite(64 + k * (w + 12), 366, w, 12, 6, "#4a4368"); p = 1 if k < i else u / PAS if k == i else 0
            if p > .04: t.boite(64 + k * (w + 12), 366, w * p, 12, 6, NEON)
        def corps(): t.pastille(64, 420, j, 42, VIOLET, BLANC); t.bloc(64, 610, x, TITRE, 70, W - 128, 5, 1.16); t.c.save(); t.c.translate(W / 2, 1225); t.c.scale(*[1.08 if i == 1 and not SUJET else 1.28 if not SUJET else 1.12] * 2); t.c.translate(-W / 2, -1225); (SUJET.fait if SUJET else panne)(t, i, u); t.c.restore()
        t.c.save(); t.c.translate((1 - rebond(u / .3)) * 120 if u < .3 else 0, 0); groupe(t, doux(u / .18) * (1 - doux((u - PAS + .14) / .14) if i < 3 else 1), corps); t.c.restore()
    elif n == 3 and SUJET:
        y = mots(t, D["enjeu"], 290, s, 116); t.bloc(64, y + 100, D["enjeu2"], TEXTE, 54, W - 128, 2, gras=True, a=doux((s - .3) / .3)); SUJET.enjeu(t, D, s)
    elif n == 3:
        mots(t, D["enjeu"], 290, s, 116); t.bloc(64, 640, D["enjeu2"], TEXTE, 56, W - 128, 2, gras=True, a=doux((s - .4) / .3)); circuits(t, s)
        q = doux((s - (3.4 if D.get("repare") else 1.7)) / .3); t.bloc(64, 1390 + 30 * (1 - q), D["enjeu3"], TEXTE, 56, W - 128, 2, gras=True, coul=NEON, a=q)
    elif n == 4:
        mots(t, ["À lire"], 290, s, 150); y = 560
        for k, (j, x) in enumerate(D["lire"]):
            q = rebond((s - .2 - k * .25) / .4) if s > .2 + k * .25 else 0; M = t.couper(f"«\u00a0{x}\u00a0»", TEXTE, 52, W - 220, True); h = 150 + len(M) * 64
            if q > 0: Y = y + (1 - q) * 500; t.boite(64, Y, W - 128, h, 36, CREME); t.texte(110, Y + 78, j, TITRE, 44, VIOLET); t.bloc(110, Y + 152, f"«\u00a0{x}\u00a0»", TEXTE, 52, W - 220, 5, 1.23, ENCRE, gras=True)
            y += h + 36
        t.texte(64, 1440, D["src"], MONO, 28, GRIS, maxi=W - 128)
    elif D.get("sobre"):   # sujet grave : jamais d'invitation à jouer, la courbe du mot seulement
        mots(t, ["Quand la presse", "s’emballe,", "ça se voit."], 270, s, 120); t.courbe(D["v"], 64, 760, W - 170, 380, doux((s - .2) / 1.6), 12); q = doux((s - .9) / .3)
        t.boite(64, 1230, W - 128, 176, 36, CREME, q); t.texte(104, 1306, "Suis les mots de l’actu", TITRE, 52, ENCRE, q, maxi=W - 210); t.texte(104, 1368, "strillo.fr · lien dans la bio", TEXTE, 40, ENCRE, q, gras=True); t.texte(64, 1460, "@strillo_fr", MONO, 36, GRIS, q)
    else:
        mots(t, ["Tu l’avais", "vu venir ?"], 420, s, 150); q = rebond((s - .5) / .45) if s > .5 else 0
        if q > 0:
            c = t.c; c.save(); c.translate(W / 2, 1010); k = q * (1 + .015 * math.sin(s * 6)); c.scale(k, k); t.boite(-476, -130, 952, 260, 48, NEON); t.texte(0, -10, "Joue l’actu.", TITRE, 92, ENCRE, anc="m"); t.texte(0, 72, "Jeu gratuit · strillo.fr", TEXTE, 48, ENCRE, anc="m", gras=True); c.restore()
        t.texte(W / 2, 1240, "@strillo_fr", MONO, 44, BLANC, doux((s - .9) / .3), "m", True)


def image(s, fond):
    t = Toile(W, H, True); t.c.set_source_surface(fond); t.c.paint(); ciel(t, s); n = max(i for i in range(6) if s >= T[i]); L = T[n + 1] - T[n]; u = s - T[n]
    groupe(t, (doux(u / .16) if n else 1) * (1 - doux((u - L + .14) / .14) if n < 5 else 1), lambda: scene(t, n, u, L)); t.logo(64, 232, 54); return t


def son(chemin):
    """Musique d'origine : nappe grave, basse, notes piquées ; montée pendant la courbe ; bruitages calés sur l'image."""
    R = 44100; N = int(T[-1] * R); x = np.arange(N) / R; o = np.zeros((N, 2)); g = np.random.default_rng(3); f = lambda m: 440 * 2 ** ((m - 69) / 12)
    def pose(d, y, v=1., pan=0.):
        i = int(d * R); y = y[:max(0, N - i)]; o[i:i + len(y), 0] += y * v * (1 - pan) ; o[i:i + len(y), 1] += y * v * (1 + pan)
    def note(m, d, dec, h=(1, .35, .12)): q = np.arange(int(d * R)) / R; return sum(a * np.sin(2 * np.pi * f(m) * (k + 1) * q) for k, a in enumerate(h)) * np.exp(-q * dec) * np.minimum(1, q * 250)
    def souffle(d, haut=True):
        n = int(d * R); b = g.normal(size=n); w = np.linspace(80, 6, n).astype(int) if haut else np.linspace(6, 80, n).astype(int); c = np.concatenate([[0], np.cumsum(b)]); i = np.arange(n); j = np.maximum(0, i - w); return (c[i + 1] - c[j]) / np.sqrt(w) * np.sin(np.pi * i / n) ** 2
    def coup(): q = np.arange(int(.5 * R)) / R; return np.sin(2 * np.pi * (45 * q + 9 * (1 - np.exp(-q * 22)))) * np.exp(-q * 9)
    b = 60 / 104; A = [(45, 57, 60, 64), (41, 53, 57, 60), (48, 55, 60, 64), (43, 55, 59, 62)]
    for k in range(int(T[-1] / b) + 1):
        d = k * b; a = A[k // 4 % 4]
        if d > T[-1] - .8: break
        if k % 4 == 0:
            q = np.arange(int(4.3 * b * R)) / R; e = np.minimum(1, q / .5) * np.minimum(1, (q[-1] - q) / .4)
            for m in a[1:]: pose(d, (np.sin(2 * np.pi * f(m) * q) + np.sin(2 * np.pi * f(m) * 1.004 * q) + .3 * np.sin(4 * np.pi * f(m) * q)) * e, .035)
        pose(d, note(a[0], b * .95, 3.2, (1, .5, .25)), .20)
        if d >= T[1] - .1: pose(d, coup(), .34)
        for h in range(2 if d < T[1] else 4): pose(d + h * b / (2 if d < T[1] else 4), note(a[1 + (h + k) % 3] + 12 * (1 + (h % 2)), .5, 9), .055, .4 if h % 2 else -.4)
        if d >= T[2]: q = g.normal(size=int(.05 * R)); pose(d + b / 2, np.diff(q, prepend=0) * np.exp(-np.arange(len(q)) / 500), .035)
    for d in T[1:6]: pose(d - .28, souffle(.5), .07); pose(d, coup(), .5)
    q = np.arange(int(2.0 * R)) / R; pose(T[1] + .25, np.sin(2 * np.pi * (180 * q + 130 * q ** 2)) * np.minimum(1, q * 3) * np.minimum(1, (2.0 - q) * 12), .06)
    for m in (69, 76, 81): pose(T[1] + 2.0, note(m, 1.4, 3), .13)
    for i in range(len(D["faits"])):
        d = T[2] + F[i]; pose(d, note(84, .25, 18), .10)
        if i: pose(d - .12, souffle(.3), .05)
    if not SUJET: q = np.arange(int(.9 * R)) / R; pose(T[2] + .5, np.sin(2 * np.pi * (240 * q - 105 * q ** 2)) * (1 - q / .9), .09)      # la pompe s'arrête
    for h in (1.3, 1.6) if not SUJET else (): pose(T[2] + h, note(63, .22, 6, (1, 0, .5, 0, .3)), .12)
    for h in range(0 if SUJET else 5): pose(T[2] + F[1] + .8 + h * .16, note(50, .09, 30, (1, .8, .7, .6)), .12)                                      # l'attache coincée
    for h in range(0 if SUJET else 7): pose(T[2] + F[2] + 1.15 + h * .16, note(88 + h, .06, 55, (1, .6, .5)), .08)                              # la clé tourne
    for k in range(len(D["lire"])): pose(T[4] + .2 + k * .25, souffle(.3), .06); pose(T[4] + .5 + k * .25, note(76 + 5 * k, .5, 8), .08)
    for k, m in enumerate((69, 72, 76, 81)): pose(T[5] + .5 + k * .07, note(m, 1.8, 2.2), .11)
    if D.get("sobre"):   # sujet grave : ni batterie ni mélodie, seulement la nappe (lente) et un souffle de vent
        o[:] = 0; e = np.minimum(1, x / 1.2)
        for k, m in enumerate((45, 52, 57, 60)): pose(0, np.sin(2 * np.pi * f(m) * x + .6 * np.sin(2 * np.pi * .11 * x + k)) * e * (.75 + .25 * np.sin(2 * np.pi * .07 * x + k)), .10)
        z = g.normal(size=N); c = np.cumsum(z); c = (c - np.concatenate([np.zeros(60), c[:-60]])) / 8; pose(0, c * e * (.5 + .5 * np.sin(2 * np.pi * .16 * x) ** 2), .05)
    o *= np.minimum(1, (T[-1] - x) / .7)[:, None]; o = np.tanh(o * 1.5); o *= .84 / np.abs(o).max()
    with wave.open(chemin, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes((o * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    fond = Toile(W, H).surf; nom = D["mot"].lower().replace(" ", "_")
    if len(sys.argv) > 3 and not VOIX:
        for a in sys.argv[3].split(","): image(float(a), fond).png(f"{S}/a_{float(a):05.2f}.png")
        sys.exit()
    n = int(T[-1] * FPS); muet, avec = f"{S}/{nom}_sans_son.mp4", f"{S}/{nom}_avec_son.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", muet + ".tmp.mp4"], stdin=subprocess.PIPE)
    for i in range(n): ff.stdin.write(bytes(image(i / FPS, fond).surf.get_data()))
    ff.stdin.close(); assert ff.wait() == 0; os.replace(muet + ".tmp.mp4", muet); son(f"{S}/son.wav")
    if VOIX:   # voix (hors du dépôt, jamais publiée seule) : morceaux [début, fin, instant dans la vidéo], musique baissée dessous
        M = VOIX["morceaux"]; fc = "".join(f"[2:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.03,areverse,afade=t=in:d=0.06,areverse,adelay={int(d * 1000)}:all=1[v{i}];" for i, (a, b, d) in enumerate(M))
        fc += "".join(f"[v{i}]" for i in range(len(M))) + f"amix={len(M)}:normalize=0,highpass=f=75,afftdn=nr=8:nf=-60,equalizer=f=3200:t=q:w=1:g=2,acompressor=threshold=-24dB:ratio=3:attack=8:release=120:makeup=6dB,loudnorm=I=-15:TP=-2:LRA=6,aresample=44100,apad=whole_dur={T[-1]},asplit[va][vb];"
        fc += "[1:a]volume=0.42[m];[m][va]sidechaincompress=threshold=0.03:ratio=5:attack=30:release=350[md];[vb]aformat=channel_layouts=stereo[vs];[md][vs]amix=2:normalize=0,alimiter=limit=0.89[o]"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", muet, "-i", f"{S}/son.wav", "-i", VOIX["fichier"], "-filter_complex", fc, "-map", "0:v", "-map", "[o]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", str(T[-1]), "-movflags", "+faststart", f"{S}/{nom}_voix.mp4"], check=True); sys.exit()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", muet, "-i", f"{S}/son.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", avec], check=True)
