"""STRILLO · vidéos construites sur film_presse.py (30/12/2026, demande d'Eddy) : « pingpong » (Polymarket / STRILLO, la balle passe à celui dont on parle) et « troisclics ».
Usage : python3 insta/film_duel.py contenu.json dossier [arrets | calage_voix.json] ; le contenu porte « modele »."""
import film_presse as F
from film_presse import *
D = F.D; P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "film_presse.json")))
FONCE, SOMBRE = "#3b1220", "#7a2136"

def cadenas(t, x, y, k=1., coul=CREME, trou=FONCE):
    c = t.c; c.save(); c.translate(x, y); c.scale(k, k); c.set_line_width(26); t.coul(coul); c.new_path(); c.arc(0, -40, 54, math.pi, 0); c.stroke(); t.boite(-84, -40, 168, 140, 22, coul); t.boite(-10, 6, 20, 52, 10, trou); c.restore()

# ───── ping-pong
def cote(n): return None if n in (0, NS - 1) else (0 if n % 2 else 1)          # 0 : Polymarket (haut), 1 : STRILLO (bas)
def niveau(n): return {None: 900, 0: 1190, 1: 640}[cote(n)] if n < NS - 1 else -40
def pp_texte(t, n, s, x, y, taille, coul):
    for k, l in enumerate(D["textes"][n]):
        q = (s - k * .16) / .3
        if q > 0: t.texte(x - (1 - rebond(q)) * 90, y, l, TITRE, taille, coul, doux(q * 1.5), maxi=W - 2 * x)
        y += taille * 1.1
    return y
def pingpong(s, fond):
    t = Toile(W, H, True); c = t.c; n = max(i for i in range(NS) if s >= T[i]); u = s - T[n]; v = niveau(max(0, n - 1)); z = rebond(u / .4) if n else 1
    if n == NS - 1: z = doux(u / .4)
    m = v + (niveau(n) - v) * z; q = cote(n)
    t.boite(0, 0, W, H, 0, NEON); c.save(); c.rectangle(0, 0, W, max(0, m)); c.clip(); t.boite(0, 0, W, H, 0, FONCE)
    c.set_line_width(3); t.coul(SOMBRE, .5)
    for i in range(-20, 24): c.move_to(i * 90 + (s * 26) % 90, 0); c.line_to(i * 90 + 700 + (s * 26) % 90, 1500); c.stroke()
    if n < NS - 1:
        t.texte(64, 262, "POLYMARKET", TITRE, 62 if q != 1 else 50, CREME)
        if n == 0: pp_texte(t, 0, u - .2, 64, 440, 120, CREME)
        else:
            k = n if q == 0 else n - 1
            if q == 0:
                y = pp_texte(t, k, u - .15, 64, 440, 124, "#ffffff")
                if k == 1: [t.texte(90 + i * 240, 960 + 26 * math.sin(s * 5 + i), "$", TITRE, 230, F.ROUGE, doux((u - .5 - i * .12) / .2)) for i in range(4)]
                if k == 3: [t.boite(90 + i * 118, 1120 - h, 84, h, 14, F.ROUGE, doux((u - .4) / .3)) for i, h in enumerate(60 + 340 * abs(math.sin(u * 2.2 + i * .9)) for i in range(8))]
                if k == 5:
                    for i, (l, co) in enumerate((("Gagner", CREME), ("Perdre", F.ROUGE))):
                        g = rebond((u - .5 - i * .35) / .35) if u > .5 + i * .35 else 0
                        if g > 0: t.boite(64, 760 + i * 170 + 60 * (1 - g), W - 128, 146, 40, co, min(1, g)); t.texte(110, 860 + i * 170 + 60 * (1 - g), l, TITRE, 76, FONCE, min(1, g)); t.texte(W - 110, 866 + i * 170 + 60 * (1 - g), ("+", "−")[i] + " $", TITRE, 92, FONCE, min(1, g), "d")
                if k == 7: t.bloc(64, 860, D["src5"], TEXTE, 46, W - 128, 4, 1.24, CREME, doux((u - .5) / .3), gras=True)
                if k == 9 and u > .4: cadenas(t, W / 2, 960, 1.5 * rebond((u - .4) / .4))
            else: t.bloc(64, 370, " ".join(D["textes"][k]), TITRE, 60, W - 128, 3, 1.14, CREME, .55)
    c.restore(); c.save(); c.rectangle(0, max(0, m), W, H); c.clip()
    if n < NS - 1:
        b = m + 110; t.boite(64, b - 44, 54, 54, 15, ENCRE); t.texte(91, b - 1, "S", TITRE, 43, NEON, anc="m"); t.texte(136, b + 4, "STRILLO", TITRE, 62 if q != 0 else 50, ENCRE)
        if n == 0: t.texte(64, b + 190, "Rien à voir.", TITRE, 130, ENCRE, doux((u - 1.9) / .25), maxi=W - 128)
        elif q == 1:
            pp_texte(t, n, u - .15, 64, b + 150, 112, ENCRE); y = b + 410; e = doux((u - .5) / .3)
            if n == 2: t.boite(64, y, W - 128, 300, 48, NUIT, e); t.texte(W / 2, y + 205, "0\u00a0€", TITRE, 210, NEON, e, "m")
            if n == 4: t.boite(64, y, W - 128, 360, 48, NUIT, e); t.texte(108, y + 78, "POLYMARKET", TITRE, 48, BLANC, e); t.texte(W - 108, y + 90, "×2", TITRE, 84, NEON, e, "d"); (u > .6 and t.courbe(P["v"], 108, y + 120, W - 260, 200, doux((u - .6) / 1.3), 11))
            if n == 6:                                 # classement général, puis ligue entre amis
                for i, (titre, noms) in enumerate(D["classements"]):
                    v0 = D["cartes"][i]; g = rebond((u - v0) / .4) if u > v0 else 0
                    if g <= 0: continue
                    c.save(); c.translate(64 + 233 + i * 486, y + 220); c.scale(g, g); t.boite(-233, -220, 466, 440, 44, NUIT); t.texte(-195, -146, titre, TITRE, 44, NEON, maxi=390)
                    for j, x in enumerate(noms):
                        h = doux((u - v0 - .3 - j * .15) / .2); b = -112 + j * 104; moi = x == "Toi"; t.boite(-205, b, 410, 90, 26, NEON if moi else "#2a2440", h); t.texte(-176, b + 62, str(j + 1), TITRE, 46, ENCRE if moi else GRIS, h); t.texte(-112, b + 62, x, TITRE, 46, ENCRE if moi else BLANC, h)
                    c.restore()
            if n == 8:
                ta = D["tape"]; k = doux((u - ta - .08) / .35); j, x = P["articles"][0]; t.boite(64, y, W - 128, 190, 30, NUIT, e); t.texte(104, y + 62, j, TITRE, 42, NEON, e); t.bloc(104, y + 116, "«\u00a0" + x + "\u00a0»", TEXTE, 40, W - 210, 2, 1.2, BLANC, e, gras=True)
                if k > 0: c.save(); page_article(t, 64, y, W - 128, 190 + 260 * k, j, x, k); c.restore()
                doigt(t, 800, y + 100, u - ta)
            if n == 10:
                for i, l in enumerate(("Lire", "Écouter", "Regarder")):
                    g = rebond((u - .6 - i * .28) / .35) if u > .6 + i * .28 else 0
                    if g > 0: t.boite(64, y + i * 124 + 60 * (1 - g), W - 128, 106, 53, NUIT, min(1, g)); t.texte(W / 2, y + i * 124 + 71 + 60 * (1 - g), l, TITRE, 58, NEON if i != 1 else BLANC, min(1, g), "m")
        else: t.texte(64, b + 100, D["repos"], TITRE, 54, ENCRE, .5, maxi=W - 128)
    else:
        t.boite(64, 205, 54, 54, 15, ENCRE); t.texte(91, 248, "S", TITRE, 43, NEON, anc="m"); t.texte(133, 246, "STRILLO", TITRE, 39, ENCRE); pp_texte(t, n, u - .3, 64, 520, 150, ENCRE); e = rebond((u - 1.5) / .4) if u > 1.5 else 0
        if e > 0: c.save(); c.translate(W / 2, 1230); c.scale(e, e); t.boite(-476, -140, 952, 280, 48, NUIT); t.texte(0, -10, "L’actu à sa source.", TITRE, 78, NEON, anc="m"); t.texte(0, 80, "Gratuit, sans argent · strillo.fr", TEXTE, 48, BLANC, anc="m", gras=True); c.restore()
    c.restore()
    if n < NS - 1:                                     # la balle frappe au début de chaque phrase
        g = min(1, u / (T[n + 1] - T[n])); xa, xb = (930, 150) if n % 2 else (150, 930); r = 34; y = m - (110 if q == 1 else 64) * abs(math.sin(math.pi * g * 2)) if n else m
        x = xa + (xb - xa) * g if n else W / 2
        for i in range(5): t.coul("#ffffff", .1 * (5 - i)); c.arc(x - i * 14 * (1 if xb > xa else -1) * (n > 0), y, r - i * 4, 0, 7); c.fill()
        t.coul("#ffffff"); c.arc(x, y, r, 0, 7); c.fill(); t.coul(ENCRE, .15); c.set_line_width(4); c.arc(x, y, r, 0, 7); c.stroke()
    return t

# ───── en trois clics
def tel(t, y=470, h=1010):
    t.boite(150, y - 16, 780, h + 32, 74, "#3d3658"); t.boite(166, y, 748, h, 60, CREME); return 166, y, 748, h
def clics(t, n, s, L):
    c = t.c
    if n == 0:
        mots(t, D["accroche"], 300, s + 1.5, 132); e = rebond((s - 2.7) / .4) if s > 2.7 else 0
        if e > 0: c.save(); c.translate(W / 2, 1230); c.scale(e, e); t.boite(-476, -120, 952, 240, 60, NEON); t.texte(0, 28, "En trois clics.", TITRE, 100, ENCRE, anc="m"); c.restore()
    elif n < 4:
        e = rebond(s / .35); c.save(); c.translate(120, 340); c.scale(e, e); t.coul(NEON); c.arc(0, 0, 66, 0, 7); c.fill(); t.texte(0, 34, str(n), TITRE, 92, ENCRE, anc="m"); c.restore(); t.bloc(220, 328, D["titres"][n - 1], TITRE, 66, W - 270, 2, 1.12, BLANC, doux((s - .1) / .2))
        x, y, w, h = tel(t); ta = D["tapes"][n - 1]; z = doux((s - ta - .1) / .35); c.save(); t.rond(x, y, w, h, 60); c.clip(); G = x + 44; LL = w - 88
        if n == 1:
            if z < 1:
                t.boite(G, y + 60, LL, 90, 45, "#ffffff", 1); t.texte(G + 36, y + 118, "Chercher un mot", TEXTE, 38, "#8b849d")
                for i, (m, v) in enumerate(D["liste"]): b = y + 190 + i * 154; t.boite(G, b, LL, 134, 26, "#ffffff"); t.texte(G + 34, b + 84, m, TITRE, 46, ENCRE); t.texte(G + LL - 30, b + 84, v, TITRE, 40, VIOLET, anc="d")
            if z > 0: t.boite(x, y + h * (1 - z), w, h, 0, NUIT); b = y + h * (1 - z); t.texte(G, b + 110, P["mot"], TITRE, 62, BLANC); t.texte(G, b + 220, "219", TITRE, 96, BLANC); t.texte(G + LL, b + 215, "×2 en 24 h", TITRE, 54, NEON, anc="d"); (z >= 1 or s > ta + .4) and t.courbe(P["v"], G, b + 330, LL - 40, 460, doux((s - ta - .45) / 1.5), 13); t.texte(G, b + h - 70, "Cours du 30 décembre, 8 h", MONO, 27, GRIS)
            doigt(t, x + 380, y + 256, s - ta)
        if n == 2:
            t.boite(x, y, w, h, 0, NUIT); t.texte(G, y + 100, P["mot"], TITRE, 56, BLANC); t.texte(G, y + 160, "DANS LA PRESSE", MONO, 32, NEON, gras=True)
            for i, (j, q) in enumerate(P["articles"]): b = y + 195 + i * 200; t.boite(G - 14, b, LL + 28, 184, 24, CREME); t.texte(G + 14, b + 48, j, TITRE, 34, VIOLET); t.bloc(G + 14, b + 94, "«\u00a0" + q + "\u00a0»", TEXTE, 33, LL - 30, 3, 1.18, ENCRE, gras=True)
            if z > 0: page_article(t, x, y + h * (1 - z), w, h, *P["articles"][0], 1, 0)
            doigt(t, x + 400, y + 290, s - ta)
        if n == 3:
            e1, e2 = D["onglets"]; k = doux((s - e1) / .25) + doux((s - e2) / .25); t.boite(x, y, w, h, 0, "#fffdf6"); t.texte(x + w / 2, y + 120, "La Revue de presse", TITRE, 58, ENCRE, anc="m"); t.boite(G, y + 146, LL, 5, 0, ENCRE); t.boite(G, y + 180, LL, 78, 39, "#ece7da"); t.boite(G + LL / 3 * k, y + 184, LL / 3, 70, 35, ENCRE)
            for i, l in enumerate(("Lire", "Écouter", "Regarder")): t.texte(G + LL / 6 + LL / 3 * i, y + 231, l, TITRE, 34, BLANC if abs(k - i) < .5 else ENCRE, anc="m")
            if k < 1: m, q, j = P["une"][0]; t.texte(G, y + 350, m, MONO, 38, F.ROUGE, 1 - k, gras=True); t.bloc(G, y + 430, q, TITRE, 58, LL, 6, 1.16, ENCRE, 1 - k); t.texte(G, y + 850, j, TEXTE, 40, "#5b5573", 1 - k, gras=True)
            a = max(0, 1 - abs(k - 1))
            if a > 0:
                for i, r in enumerate(P["radios"]): b = y + 300 + i * 150; t.boite(G, b, LL, 128, 26, "#ece7da", a); t.coul(VIOLET, a); c.arc(G + 66, b + 64, 38, 0, 7); c.fill(); t.coul(BLANC, a); c.move_to(G + 55, b + 45); c.line_to(G + 55, b + 83); c.line_to(G + 86, b + 64); c.close_path(); c.fill(); t.texte(G + 126, b + 80, r, TITRE, 42, ENCRE, a)
            a = max(0, k - 1)
            if a > 0:
                for i, r in enumerate(P["videos"]): b = G + i * (LL + 20) / 3; g = (LL - 40) / 3; t.boite(b, y + 300, g, 520, 30, (VIOLET, NUIT, F.ROUGE)[i], a); t.coul(BLANC, a); c.arc(b + g / 2, y + 530, 52, 0, 7); c.fill(); t.coul(ENCRE, a); c.move_to(b + g / 2 - 16, y + 502); c.line_to(b + g / 2 - 16, y + 558); c.line_to(b + g / 2 + 32, y + 530); c.close_path(); c.fill(); t.texte(b + g / 2, y + 740, r, TITRE, 34, BLANC, a, "m", maxi=g - 24)
            doigt(t, G + LL / 2, y + 219, s - e1); doigt(t, G + LL * 5 / 6, y + 219, s - e2)
        c.restore()
    elif n == 4:
        for i, (a, b) in enumerate((("3", "clics"), (str(P["medias"]), "médias"), ("0\u00a0€", "en jeu"))):
            u = s - .15 - i * D["pas"]; q = rebond(u / .35) if u > 0 else 0
            if q > 0: t.texte(64 - 120 * (1 - q), 560 + i * 330, a, TITRE, 290, NEON if i != 2 else BLANC, min(1, q)); t.texte(W - 64, 560 + i * 330, b, TITRE, 84, BLANC, min(1, q), "d")
    else:
        crieur(t, W / 2, 1130, .95, .5 + .5 * math.sin(s * 5), .5 + .5 * math.sin(s * 14)); e = rebond((s - .2) / .45) if s > .2 else 0
        if e > 0: c.save(); c.translate(W / 2, 1320); c.scale(e, e); t.boite(-476, -140, 952, 280, 48, NUIT); t.texte(0, -10, "L’actu à sa source.", TITRE, 78, NEON, anc="m"); t.texte(0, 80, "Gratuit, sans argent · strillo.fr", TEXTE, 48, BLANC, anc="m", gras=True); c.restore()


if D["modele"] == "pingpong": F.image = pingpong
else: F.scene = clics
if __name__ == "__main__": F.principal()
