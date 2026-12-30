"""STRILLO · deux formats courts en vidéo verticale 1080 × 1920 (exemples du 29/12/2026, rien n'est publié).
  « devine » : « Ça monte ou ça retombe ? » (un mot, le début de sa courbe, 3 s pour répondre, la suite et la raison)
  « trois »  : « L'actu en 20 secondes » (trois mots qui montent, une phrase chacun)
  « jeu »    : le jeu expliqué (choisir un mot, investir, ça monte, ça retombe, la saison)
Usage : python3 insta/film_court.py contenu.json dossier [arrets | calage_voix.json]
Décor fixe : seuls le mot, la courbe, les phrases et la voix changent d'un jour à l'autre. calage_voix : {"fichier", "T", "morceaux"} comme film.py."""
import json, random, subprocess, sys, wave
import numpy as np
from dessin import *
from dessin import _forme, _membre
W, H, FPS = 1080, 1920, 30
D, S = json.load(open(sys.argv[1])), sys.argv[2]
VOIX = json.load(open(sys.argv[3])) if len(sys.argv) > 3 and sys.argv[3].endswith(".json") else None
GENRE = D["genre"]; T = VOIX["T"] if VOIX else ([0, 4, 7.2, 10.6, 15.6, 18.6] if GENRE == "devine" else [0, 2.6, 8, 13.4, 18.8, 22] if GENRE == "trois" else [0, 2.8, 6.6, 10.8, 14.8, 17.8, 22, 25.2])
NS = len(T) - 1; ROUGE = "#FF5A4F"
doux = lambda x: (lambda q: q * q * (3 - 2 * q))(max(0., min(1., x)))
def rebond(x): x = max(0., min(1., x)); return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2
random.seed(4); ETOILES = [(random.random() * W, random.random() * H, random.random() * 2.2 + .7, random.random() * 6) for _ in range(70)]


def groupe(t, a, f):
    if a > .01: t.c.push_group(); f(); t.c.pop_group_to_source(); t.c.paint_with_alpha(min(1, a))
def grossi(t, x, y, k, f):
    if k > .01: t.c.save(); t.c.translate(x, y); t.c.scale(k, k); f(); t.c.restore()
def fleche(t, x, y, k, haut, coul):
    v = -1 if haut else 1; c = t.c; c.save(); c.translate(x, y); c.scale(k, k * -v)
    _forme(t, [(0, -92), (84, 4), (34, 4), (34, 88), (-34, 88), (-34, 4), (-84, 4)], coul); c.restore()
def mots(t, L, y, s, taille, coul=BLANC, d=.08, inter=1.08, x=64):
    ta = min(t.texte(0, 0, l, TITRE, taille, coul, 0, maxi=W - 128) for l in L); k = 0
    for l in L:
        y += ta * inter; X = x
        for m in l.split(" "):
            q = (s - k * d) / .26; k += 1; t.police(TITRE, ta); w = t.larg(m + " ")
            if q > 0: t.texte(X, y + (1 - rebond(q)) * 50, m, TITRE, ta, coul, doux(q * 1.6))
            X += w
    return y


# --- « Ça monte ou ça retombe ? »
CX, CY, CW, CH = 64, 760, 952, 420
def courbe_devine(t, part, coul=NEON):
    """Échelle fixe du début à la fin : la suite ne se devine pas à la hauteur."""
    v, n = D["v"], len(D["v"]); i0 = D["coupe"]; k = part * (n - 1); mn, mx = min(v), max(v) if part * (n - 1) > i0 + .01 else max(v[:i0 + 1])
    e = max(v) * 1.0 - mn; zoom = doux((k - i0) / 6) if k > i0 else 0
    petit = (max(v[:i0 + 1]) - mn) or 1; haut = petit * 2.4 + (e - petit * 2.4) * zoom
    P = [(CX + j / (n - 1) * CW, CY + CH - (q - mn) / haut * CH) for j, q in enumerate(v)]; j = int(k); Q = P[:j + 1]
    if j < n - 1: f = k - j; Q.append((P[j][0] + (P[j + 1][0] - P[j][0]) * f, P[j][1] + (P[j + 1][1] - P[j][1]) * f))
    c = t.c; c.save(); c.rectangle(0, CY - 60, W, CH + 130); c.clip()
    def trace(): c.new_path(); c.move_to(*Q[0]); [c.line_to(*p) for p in Q[1:]]
    if len(Q) > 1:
        c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
        trace(); c.line_to(Q[-1][0], CY + CH + 14); c.line_to(Q[0][0], CY + CH + 14); c.close_path(); g = cairo.LinearGradient(0, CY, 0, CY + CH); g.add_color_stop_rgba(0, *rgb(coul), .32); g.add_color_stop_rgba(1, *rgb(coul), 0); c.set_source(g); c.fill()
        trace(); t.coul(coul, .22); c.set_line_width(32); c.stroke(); trace(); t.coul(coul); c.set_line_width(12); c.stroke()
    t.point(*Q[-1], 20, coul); c.restore(); return Q[-1]
def bouton(t, x, haut, etat, s, k):
    """etat : None (on attend), True (bonne réponse), False (mauvaise)."""
    fond, encre = (NEON if haut else "#8f75ff", ENCRE) if etat is None else (NEON, ENCRE) if etat else ("#3a3357", "#7b7396")
    def f(): t.boite(-226, -92, 452, 184, 46, fond); fleche(t, -148, 0, .62, haut, encre); t.texte(-78, 24, "Ça monte" if haut else "Ça retombe", TITRE, 50, encre, maxi=282)
    grossi(t, x, 1392, k * (1 + (.025 * math.sin(s * 7 + (0 if haut else 3)) if etat is None else .06 if etat else -.05)), f)
def devine(t, n, s, L):
    vrai = D["monte"]; i0 = D["coupe"] / (len(D["v"]) - 1)
    t.texte(64, 330, "ÇA MONTE OU ÇA RETOMBE ?", MONO, 44, NEON, gras=True)
    if n < 3:
        mots(t, [D["mot"]], 340, s + (0 if n == 0 else 9), 220); t.texte(64, 660, D["sous"] if n < 2 else D.get("sous2", D["sous"]), TEXTE, 46, GRIS, doux((s - .4) / .3) if n == 0 else 1, gras=True, maxi=W - 128)
    if n < 2:
        x, y = courbe_devine(t, i0 * (doux(s / 1.6) if n == 0 else 1)); k = 1 if n else rebond((s - 1.9) / .4) if s > 1.9 else 0
        if k > 0:
            c = t.c; c.set_dash([4, 26]); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(9); t.coul(BLANC, .45 * k)
            for dy in (-250, 130): c.move_to(x + 34, y + dy * .06); c.curve_to(x + 160, y + dy * .2, x + 220, y + dy * .6, 1000, y + dy * .9); c.stroke()
            c.set_dash([]); grossi(t, 860, 1010, k, lambda: t.texte(0, 40, "?", TITRE, 190, BLANC, anc="m"))
        for j, h in enumerate((True, False)): bouton(t, 298 + j * 484, h, None, s, 1 if n else rebond((s - 2.1 - j * .15) / .4) if s > 2.1 + j * .15 else 0)
    if n == 1:   # compte à rebours 3, 2, 1
        u = s / L * 3; m = 3 - min(2, int(u)); f = u - int(u) if u < 3 else 1; c = t.c; x, y = 540, 900
        c.set_line_width(20); t.boite(x - 128, y - 128, 256, 256, 128, NUIT, .92); t.coul("#4a4368"); c.new_path(); c.arc(x, y, 118, 0, 7); c.stroke(); t.coul(NEON); c.arc(x, y, 118, -math.pi / 2, -math.pi / 2 + 2 * math.pi * (1 - f)); c.stroke()
        grossi(t, x, y, 1 + .35 * (1 - doux(f / .3)), lambda: t.texte(0, 54, str(m), TITRE, 150, BLANC, anc="m"))
    if n == 2:
        courbe_devine(t, i0 + (1 - i0) * doux(s / 1.5), NEON if vrai else ROUGE)
        for j, h in enumerate((True, False)): bouton(t, 298 + j * 484, h, (h == vrai) if s > .1 else None, s, 1)
        q = rebond((s - 1.3) / .4) if s > 1.3 else 0; grossi(t, 340 if vrai else 640, 900 if vrai else 1135, q, lambda: t.texte(0, 0, D["fois"], TITRE, 250 if vrai else 170, NEON if vrai else BLANC, anc="m"))   # retombe : sous la courbe
    if n == 3:
        y = mots(t, ["Pourquoi ?"], 340, s, 130); y = t.bloc(64, y + 130, D["raison"], TITRE, 74, W - 128, 6, 1.18, a=doux((s - .2) / .3)); q = rebond((s - .5) / .5) if s > .5 else 0; Y = 1080 + (1 - q) * 700
        j, x = D["lire"]; M = t.couper(f"«\u00a0{x}\u00a0»", TEXTE, 48, W - 220, True); h = 140 + len(M) * 60; t.boite(64, Y, W - 128, h, 36, CREME); t.texte(110, Y + 74, j, TITRE, 42, VIOLET); t.bloc(110, Y + 142, f"«\u00a0{x}\u00a0»", TEXTE, 48, W - 220, 4, 1.23, ENCRE, gras=True)
        t.texte(64, 1470, D["note"], MONO, 28, GRIS, maxi=W - 128)
    if n == 4: fin(t, s, D.get("fin", ["Tu avais", "trouvé ?"]))


def trois(t, n, s, L):
    if n == 0:
        mots(t, ["L’actu en", "20 secondes"], 330, s + .5, 150); t.texte(64, 760, D["date"], TEXTE, 56, NEON, doux(s / .3), gras=True)
        for i, m in enumerate(D["mots"]):
            q = rebond((s - .5 - i * .22) / .4) if s > .5 + i * .22 else 0; X = 64 - (1 - q) * 1100; t.boite(X, 850 + i * 196, W - 128, 168, 40, "#332b57"); t.texte(X + 44, 958 + i * 196, str(i + 1), TITRE, 84, NEON); t.texte(X + 140, 954 + i * 196, m["mot"], TITRE, 72, BLANC, maxi=520); fleche(t, X + W - 128 - 90, 934 + i * 196, .58, True, NEON)
    elif n <= 3:
        m = D["mots"][n - 1]
        for k in range(3):
            w = (W - 128 - 24) / 3; t.boite(64 + k * (w + 12), 310, w, 12, 6, "#4a4368"); p = 1 if k < n - 1 else s / L if k == n - 1 else 0
            if p > .04: t.boite(64 + k * (w + 12), 310, w * p, 12, 6, NEON)
        q = rebond(s / .35); t.boite(64, 372, 118 * q, 118 * q, 34, NEON); t.texte(123, 464, str(n), TITRE, 92, ENCRE, doux(s / .2), "m"); mots(t, [m["mot"]], 480, s, 200)
        y = t.bloc(64, 850, m["phrase"], TITRE, 66, W - 128, 4, 1.18, a=doux((s - .3) / .3)); t.courbe(m["v"], 64, 1130, W - 170, 230, doux((s - .3) / 1.6), 12)
        q = rebond((s - 1.6) / .4) if s > 1.6 else 0; grossi(t, W - 64, 430, q, lambda: t.texte(0, 44, m["fois"], TITRE, 130, NEON, anc="d"))
        t.texte(64, 1440, m["src"], MONO, 30, GRIS, maxi=W - 128)
    else: fin(t, s, ["Quel mot va", "monter demain ?"])


def doigt(t, x, y, s0, s):
    """Rond qui se pose sur l'écran : montre où l'on touche."""
    if s < s0 - .5: return
    q = doux((s - s0 + .5) / .5); X, Y = x + (1 - q) * 260, y + (1 - q) * 420; a = 1 - doux((s - s0 - .5) / .3)
    if s > s0: r = (s - s0) / .5; t.coul(BLANC, max(0, .6 * (1 - r))); t.c.set_line_width(10); t.c.new_path(); t.c.arc(x, y, 50 + 110 * r, 0, 7); t.c.stroke()
    t.coul(BLANC, .30 * a); t.c.arc(X, Y, 62, 0, 7); t.c.fill(); t.coul(BLANC, .95 * a); t.c.arc(X, Y, 38 - (8 if s0 < s < s0 + .15 else 0), 0, 7); t.c.fill()
def strilli(t, x, y, n, taille, coul, anc="g"):
    """Montant suivi du petit S rond du jeu."""
    t.police(TITRE, taille); l = t.larg(n); r = taille * .40; tot = l + taille * .22 + 2 * r; x -= tot / 2 if anc == "m" else tot if anc == "d" else 0
    t.texte(x, y, n, TITRE, taille, coul); cx, cy = x + l + taille * .22 + r, y - taille * .35; t.coul(NEON); t.c.new_path(); t.c.arc(cx, cy, r, 0, 7); t.c.fill(); t.texte(cx, cy + r * .55, "S", TITRE, r * 1.5, ENCRE, anc="m")
def cours(t, s, titre, m, coul):
    """Un mot, sa vraie courbe et ce que deviennent 1 000 strilli."""
    mots(t, titre, 290, s + .2, 118); Y = 600; t.boite(64, Y, W - 128, 820, 48, "#2c2549"); t.texte(110, Y + 100, m["mot"], TITRE, 76, BLANC); p = doux((s - .3) / 1.7); t.courbe(m["v"], 110, Y + 170, W - 250, 300, p, 13, coul)
    n = 1000 + (m["fin"] - 1000) * doux((p - .45) / .55); t.texte(110, Y + 590, "Tes 1 000 strilli valent maintenant", TEXTE, 42, GRIS, gras=True); strilli(t, 110, Y + 710, f"{round(n):,}".replace(",", "\u00a0"), 120, coul)
    t.texte(110, Y + 782, m["note"], MONO, 27, GRIS, maxi=W - 220)
def jeu(t, n, s, L):
    if n == 0:
        crieur(t, 560, 1500, 1.25, .5 + .5 * math.sin(s * 5), .55 + .45 * math.sin(s * 11), 1, .02 * math.sin(s * 3)); mots(t, D["accroche"], 270, s + .6, 150)
    elif n == 1:
        mots(t, ["1. Choisis", "un mot"], 290, s + .2, 130)
        for i, (m, x, h) in enumerate(D["choix"]):
            q = rebond((s - .25 - i * .15) / .4) if s > .25 + i * .15 else 0; ch = i == 0 and s > 2.1; X, Y = 64 - (1 - q) * 1100, 690 + i * 236
            t.boite(X, Y, W - 128, 206, 42, NEON if ch else "#332b57"); t.texte(X + 44, Y + 90, m, TITRE, 66, ENCRE if ch else BLANC); t.texte(X + 44, Y + 158, x, TEXTE, 39, ENCRE if ch else GRIS, gras=True, maxi=W - 216); t.texte(X + W - 172, Y + 88, h, TITRE, 50, ENCRE if ch else NEON, anc="d")
        doigt(t, 700, 800, 2.1, s)
    elif n == 2:
        mots(t, ["2. Investis"], 290, s + .2, 130); t.bloc(64, 560, "Pas d’argent réel : c’est un jeu gratuit.", TEXTE, 54, W - 128, 2, gras=True, coul=NEON, a=doux((s - 1.3) / .3))
        for i, m in enumerate(("500", "1 000", "2 000")):
            q = rebond((s - .2 - i * .12) / .4) if s > .2 + i * .12 else 0; ch = i == 1 and s > 1.1; grossi(t, 212 + i * 328, 860, q, lambda: (t.boite(-148, -100, 296, 200, 42, NEON if ch else "#332b57"), t.texte(0, 24, m, TITRE, 70, ENCRE if ch else BLANC, anc="m")))
        q = rebond((s - .6) / .4) if s > .6 else 0; ok = s > 2.4
        grossi(t, W / 2, 1180, q * (.97 if 2.4 < s < 2.55 else 1), lambda: (t.boite(-476, -110, 952, 220, 48, NEON if ok else VIOLET), t.texte(0, 28, "C’est investi !" if ok else "Investir 1 000 strilli", TITRE, 70, ENCRE if ok else BLANC, anc="m", maxi=860)))
        doigt(t, 560, 950, 1.1, s) if s < 1.75 else doigt(t, 700, 1210, 2.4, s)
    elif n == 3: cours(t, s, ["On en parle plus ?", "Ça monte."], D["haut"], NEON)
    elif n == 4: cours(t, s, ["On l’oublie ?", "Ça retombe."], D["bas"], ROUGE)
    elif n == 5:
        mots(t, ["Saison 1 :", "le 1er janvier"], 290, s + .2, 130); t.texte(64, 690, "Tout le monde repart à égalité.", TEXTE, 54, NEON, doux((s - .5) / .3), gras=True, maxi=W - 128); k = doux((s - 1.6) / .7)
        for i, (nom, y0, y1) in enumerate((("Toi", 2, 0), ("Un ami", 0, 1), ("Une collègue", 1, 2))):
            y = 780 + (y0 + (y1 - y0) * k) * 210; toi = i == 0; q = rebond((s - .2 - y0 * .15) / .4) if s > .2 + y0 * .15 else 0; X = 64 - (1 - q) * 1100; t.boite(X, y, W - 128, 180, 42, NEON if toi else "#332b57"); r = 1 + round(y0 + (y1 - y0) * k); t.texte(X + 48, y + 116, str(r), TITRE, 80, ENCRE if toi else GRIS); t.texte(X + 150, y + 114, nom, TITRE, 64, ENCRE if toi else BLANC)
            if r == 1: c = t.c; c.save(); c.translate(X + W - 128 - 110, y + 92); _forme(t, [(-52, 34), (-62, -36), (-28, -4), (0, -52), (28, -4), (62, -36), (52, 34)], VIOLET if toi else NEON); c.restore()
    else: fin(t, s, ["À toi", "de jouer !"])


def fin(t, s, L):
    mots(t, L, 430, s, 140); q = rebond((s - .4) / .45) if s > .4 else 0
    grossi(t, W / 2, 1010, q * (1 + .015 * math.sin(s * 6)), lambda: (t.boite(-476, -130, 952, 260, 48, NEON), t.texte(0, -10, "Joue l’actu.", TITRE, 92, ENCRE, anc="m"), t.texte(0, 72, "Jeu gratuit · strillo.fr", TEXTE, 48, ENCRE, anc="m", gras=True)))
    t.texte(W / 2, 1240, "@strillo_fr", MONO, 44, BLANC, doux((s - .8) / .3), "m", True)


def image(s, fond):
    t = Toile(W, H, True); t.c.set_source_surface(fond); t.c.paint()
    for x, y, r, p in ETOILES: t.coul(BLANC, .14 + .12 * math.sin(s * 2 + p)); t.c.arc((x - s * 9 * r) % W, y, r, 0, 7); t.c.fill()
    n = max(i for i in range(NS) if s >= T[i]); L = T[n + 1] - T[n]; u = s - T[n]; suite = GENRE == "devine"   # scènes 0 à 2 de « devine » : même décor, sans fondu
    e = 1 if n == 0 or suite and n in (1, 2) else doux(u / .16); so = 1 if n == NS - 1 or suite and n in (0, 1) else 1 - doux((u - L + .14) / .14)
    groupe(t, e * so, lambda: {'devine': devine, 'trois': trois, 'jeu': jeu}[GENRE](t, n, u, L)); t.logo(64, 232, 54); return t


def son(chemin):
    R = 44100; N = int(T[-1] * R); x = np.arange(N) / R; o = np.zeros((N, 2)); g = np.random.default_rng(3); f = lambda m: 440 * 2 ** ((m - 69) / 12)
    def pose(d, y, v=1., pan=0.):
        i = max(0, int(d * R)); y = y[:max(0, N - i)]; o[i:i + len(y), 0] += y * v * (1 - pan); o[i:i + len(y), 1] += y * v * (1 + pan)
    def note(m, d, dec, h=(1, .35, .12)): q = np.arange(int(d * R)) / R; return sum(a * np.sin(2 * np.pi * f(m) * (k + 1) * q) for k, a in enumerate(h)) * np.exp(-q * dec) * np.minimum(1, q * 250)
    def coup(): q = np.arange(int(.5 * R)) / R; return np.sin(2 * np.pi * (45 * q + 9 * (1 - np.exp(-q * 22)))) * np.exp(-q * 9)
    b = 60 / 116; A = [(45, 57, 60, 64), (43, 55, 59, 62), (41, 53, 57, 60), (43, 55, 59, 62)]
    for k in range(int(T[-1] / b) + 1):
        d = k * b; a = A[k // 4 % 4]
        if d > T[-1] - .6: break
        if GENRE == "devine" and T[1] <= d < T[2]: continue      # suspense : la musique se tait
        pose(d, note(a[0], b * .95, 3.2, (1, .5, .25)), .2); pose(d, coup(), .3)
        for h in range(4): pose(d + h * b / 4, note(a[1 + (h + k) % 3] + 12 * (1 + h % 2), .5, 9), .055, .4 if h % 2 else -.4)
        q = g.normal(size=int(.05 * R)); pose(d + b / 2, np.diff(q, prepend=0) * np.exp(-np.arange(len(q)) / 500), .035)
    if GENRE == "devine":
        for i in range(3): pose(T[1] + i * (T[2] - T[1]) / 3, note(69, .5, 7, (1, .2, .4)), .22)
        q = np.arange(int(1.5 * R)) / R; z = 1 if D["monte"] else -1; pose(T[2], np.sin(2 * np.pi * ((200 if z > 0 else 620) * q + z * 140 * q ** 2)) * np.minimum(1, q * 3) * np.minimum(1, (1.5 - q) * 12), .07)
        for m in ((69, 73, 76, 81) if D["monte"] else (69, 65, 62, 57)): pose(T[2] + 1.3, note(m, 1.4, 3), .1)
    elif GENRE == "jeu":
        for i in range(1, NS): pose(T[i], coup(), .5); pose(T[i], note(76 + i, .4, 9), .10)
        for d in (T[1] + 2.1, T[2] + 1.1, T[2] + 2.4): pose(d, note(88, .3, 16), .12)                         # le doigt touche
        for d, z in ((T[3] + .3, 1), (T[4] + .3, -1)): q = np.arange(int(1.6 * R)) / R; pose(d, np.sin(2 * np.pi * ((200 if z > 0 else 600) * q + z * 120 * q ** 2)) * np.minimum(1, q * 3) * np.minimum(1, (1.6 - q) * 12), .06)
    else:
        for i in (1, 2, 3): pose(T[i], coup(), .5); pose(T[i], note(81 + 2 * i, .4, 9), .12); pose(T[i] + 1.6, note(88, .5, 7), .08)
    for k, m in enumerate((69, 72, 76, 81)): pose(T[NS - 1] + .4 + k * .07, note(m, 1.8, 2.2), .11)
    o *= np.minimum(1, (T[-1] - x) / .6)[:, None]; o = np.tanh(o * 1.5); o *= .84 / np.abs(o).max()
    with wave.open(chemin, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes((o * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    fond = Toile(W, H).surf; nom = D["nom"]
    if len(sys.argv) > 3 and not VOIX:
        for a in sys.argv[3].split(","): image(float(a), fond).png(f"{S}/{nom}_{float(a):05.2f}.png")
        sys.exit()
    v = f"{S}/{nom}_muet.mp4"; ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", v + ".tmp.mp4"], stdin=subprocess.PIPE)
    for i in range(int(T[-1] * FPS)): ff.stdin.write(bytes(image(i / FPS, fond).surf.get_data()))
    ff.stdin.close(); assert ff.wait() == 0; os.replace(v + ".tmp.mp4", v); son(f"{S}/{nom}.wav"); sortie = f"{S}/{nom}.mp4"
    if not VOIX: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", v, "-i", f"{S}/{nom}.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", sortie], check=True); sys.exit()
    M = VOIX["morceaux"]; fc = "".join(f"[2:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.03,areverse,afade=t=in:d=0.06,areverse,adelay={int(d * 1000)}:all=1[v{i}];" for i, (a, b, d) in enumerate(M))
    fc += "".join(f"[v{i}]" for i in range(len(M))) + f"amix={len(M)}:normalize=0,highpass=f=75,afftdn=nr=8:nf=-60,equalizer=f=3200:t=q:w=1:g=2,acompressor=threshold=-24dB:ratio=3:attack=8:release=120:makeup=6dB,loudnorm=I=-15:TP=-2:LRA=6,aresample=44100,apad=whole_dur={T[-1]},asplit[va][vb];"
    fc += "[1:a]volume=0.42[m];[m][va]sidechaincompress=threshold=0.03:ratio=5:attack=30:release=350[md];[vb]aformat=channel_layouts=stereo[vs];[md][vs]amix=2:normalize=0,alimiter=limit=0.89[o]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", v, "-i", f"{S}/{nom}.wav", "-i", VOIX["fichier"], "-filter_complex", fc, "-map", "0:v", "-map", "[o]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", str(T[-1]), "-movflags", "+faststart", sortie], check=True)
