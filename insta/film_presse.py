"""STRILLO · vidéo « une affaire, puis ce que STRILLO apporte : la presse, les sources, la revue » (30/12/2026, sujet Polymarket).
Usage : python3 insta/film_presse.py contenu.json dossier [arrets | calage_voix.json]. 1080 × 1920, 30 i/s.
Neuf scènes : 0 accroche, 1 comptes, 2 gain, 3 réserve, 4 « la presse », 5 courbe, 6 articles, 7 revue, 8 fin. Première partie sobre, seconde claire."""
import json, random, subprocess, sys, wave
import numpy as np
from dessin import *
W, H, FPS, ROUGE = 1080, 1920, 30, "#FF5A4F"
D, S = json.load(open(sys.argv[1])), sys.argv[2]
VOIX = json.load(open(sys.argv[3])) if len(sys.argv) > 3 and sys.argv[3].endswith(".json") else None
T = VOIX["T"] if VOIX else D.get("T") or [0, 4, 9, 12.5, 18, 21, 26, 30.5, 35, 39.5]; NS = len(T) - 1; B = D.get("bascule", 4)          # scène où la lumière s'allume
doux = lambda x: (lambda q: q * q * (3 - 2 * q))(max(0., min(1., x)))
def rebond(x): x = max(0., min(1., x)); return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2
random.seed(4); ETOILES = [(random.random() * W, random.random() * H, random.random() * 2.4 + .8, random.random() * 6) for _ in range(90)]
nb = lambda n: f"{int(n):,}".replace(",", "\u00a0")
def mots(t, L, y, s, taille, coul=BLANC, d=.09, inter=1.06, x=64, maxi=W - 128):
    ta = min(t.texte(0, 0, l, TITRE, taille, coul, 0, maxi=maxi) for l in L); k = 0
    for l in L:
        y += ta * inter; X = x
        for m in l.split(" "):
            q = (s - k * d) / .28; k += 1; t.police(TITRE, ta); w = t.larg(m + " ")
            if q > 0: t.texte(X, y + (1 - rebond(q)) * 60, m, TITRE, ta, coul, doux(q * 1.6))
            X += w
    return y
def bonhomme(t, x, y, r, coul, a=1.):
    t.coul(coul, a); t.c.arc(x, y - r * .42, r * .42, 0, 7); t.c.fill(); t.c.arc(x, y + r * .82, r * .78, math.pi, 0); t.c.close_path(); t.c.fill()
def journal(t, x, y, k, rot=0., a=1.):
    c = t.c; c.save(); c.translate(x, y); c.rotate(rot); c.scale(k, k); t.boite(-60, -76, 120, 152, 8, CREME, a); t.boite(-46, -62, 92, 18, 3, ENCRE, a); t.boite(-46, -34, 42, 44, 3, VIOLET, a)
    for i in range(3): t.boite(6, -34 + i * 17, 40, 8, 3, "#b9b3c9", a)
    for i in range(3): t.boite(-46, 24 + i * 16, 92, 8, 3, "#b9b3c9", a)
    c.restore()


def doigt(t, x, y, u):
    """Un appui : rond qui arrive, s'écrase, onde. u = secondes depuis l'appui (négatif avant)."""
    if not -.5 < u < .6: return
    c = t.c; a = doux((u + .5) / .25) * (1 - doux((u - .35) / .25)); k = 1 - .25 * math.exp(-(u / .09) ** 2)
    if u > 0: t.coul(VIOLET, .6 * (1 - u / .6)); c.set_line_width(10); c.new_path(); c.arc(x, y, 40 + 150 * u, 0, 7); c.stroke()
    t.coul(ENCRE, .3 * a); c.arc(x, y + 8, 48 * k, 0, 7); c.fill(); t.coul(BLANC, a); c.arc(x, y, 44 * k, 0, 7); c.fill(); t.coul(VIOLET, a); c.set_line_width(8); c.new_path(); c.arc(x, y, 44 * k, 0, 7); c.stroke()
def page_article(t, x, y, w, h, j, titre, a=1., r=30):
    """La page du journal, ouverte : son nom et le vrai titre ; le texte n'est que des lignes grises."""
    t.boite(x, y, w, h, r, "#ffffff", a); t.texte(x + 46, y + 92, j, TITRE, 62, ENCRE, a, maxi=w - 92); t.boite(x + 46, y + 124, w - 92, 5, 2, ENCRE, a); z = t.bloc(x + 46, y + 212, titre, TITRE, 58 if w > 800 else 46, w - 92, 6, 1.18, ENCRE, a)
    b = y + 212 + 58 * 1.18 * 5
    while b < y + h - 60: t.boite(x + 46, b, (w - 92) * (.94 if int(b) % 3 else .7), 16, 8, "#d9d5e3", a); b += 44


def scene(t, n, s, L):
    if n == 0:
        mots(t, D["accroche"], 270, s + 1.4, 138); c = t.c
        for i in range(61):                                  # la foule des comptes : quelques-uns s'allument
            x, y = 108 + (i % 9) * 108, 860 + (i // 9) * 104; on = (i * 37) % 61 < 4 + s * 7
            bonhomme(t, x, y, 38, ROUGE if on else "#4a4368", 1 if on else .75)
    elif n == 1:
        k = doux(s / 1.1); t.texte(64, 560, nb(D["comptes"] * k), TITRE, 330, BLANC); t.texte(64, 660, "comptes tout neufs", TITRE, 84, BLANC, maxi=W - 128)
        q = doux((s - 1.7) / .3); t.texte(64, 900 + 40 * (1 - q), nb(D["place"] * doux((s - 1.7) / 1.2)) + "\u00a0$", TITRE, 200, ROUGE, q, maxi=W - 128); t.bloc(64, 990, "placés sur des frappes américaines à Cuba, juste avant l’annonce", TEXTE, 58, W - 128, 3, 1.2, BLANC, q, gras=True)
        t.texte(64, 1440, D["src"], MONO, 28, GRIS, maxi=W - 128)
    elif n == 2:
        k = doux((s - .2) / 1.5); t.texte(64, 400, "Résultat", TITRE, 100, BLANC); t.texte(64, 600, nb(D["place"] + (D["gain"] - D["place"]) * k) + "\u00a0$", TITRE, 210, ROUGE, maxi=W - 128); t.texte(64, 690, "de gains cumulés", TITRE, 76, BLANC)
        h = 520; b = 1340; a = h * D["place"] / D["gain"]; t.boite(180, b - a, 280, a, 14, "#8e88a8"); z = a + (h - a) * k; t.boite(620, b - z, 280, z, 14, ROUGE); t.texte(320, b + 60, "placés", TEXTE, 48, BLANC, anc="m", gras=True); t.texte(760, b + 60, "gagnés", TEXTE, 48, BLANC, anc="m", gras=True)
        t.texte(64, 1470, D["src"], MONO, 28, GRIS, maxi=W - 128)
    elif n == 3:
        mots(t, D["reserve"], 280, s, 150); q = rebond((s - 2.4) / .4) if s > 2.4 else 0
        if q > 0:
            c = t.c; c.save(); c.translate(W / 2, 1080); c.scale(q, q); t.boite(-476, -150, 952, 300, 44, CREME); c.set_line_width(20); t.coul(ENCRE); c.new_path(); c.arc(-370, -36, 38, math.pi, 0); c.stroke(); t.boite(-428, -34, 116, 100, 16, ENCRE); t.boite(-377, 0, 14, 36, 7, CREME)
            t.texte(-270, -10, D["bloque"], TITRE, 58, ENCRE, maxi=710); t.bloc(-270, 50, D["bloque2"], TEXTE, 40, 710, 2, gras=True, coul="#5b5573"); c.restore()
        t.texte(64, 1440, D["src"], MONO, 28, GRIS, maxi=W - 128)
    elif n == 4:
        mots(t, ["Nous,", "l’actu, on la", "suit dans", "la presse."], 250, s, 142, ENCRE); crieur(t, W / 2, 1480, 1.0, .5 + .5 * math.sin(s * 5), .5 + .5 * math.sin(s * 14))
    elif n == 5:
        mots(t, ["Aucun argent."], 250, s + .2, 130, ENCRE); t.bloc(64, 500, "Un mot monte quand les journaux en parlent.", TITRE, 72, W - 128, 3, 1.14, ENCRE, doux((s - .9) / .3)); t.boite(40, 740, W - 80, 680, 48, NUIT); m = doux((s - .7) / 2.2)
        t.texte(96, 830, D["mot"], TITRE, 66, BLANC); X, Y = t.courbe(D["v"], 96, 930, W - 230, 360, m, 12); t.texte(96, 1385, D["note"], MONO, 27, GRIS)
        q = rebond((s - 2.6) / .4) if s > 2.6 else 0
        if q > 0: c = t.c; c.save(); c.translate(W - 96, 836); c.scale(q, q); t.texte(0, 0, "×2", TITRE, 110, NEON, anc="d"); c.restore()
        for i in range(5):
            u = (s - 1.2 - i * .24) / .7
            if 0 < u < 1: journal(t, -80 + (X + 80) * doux(u), 700 + 90 * i + (Y - 700 - 90 * i) * doux(u), .9 * (1 - .5 * u), .5 - u, 1 - doux((u - .8) / .2))
    elif n == 6:
        ta = D["tape"]; z = doux((s - ta - .1) / .4); mots(t, ["Un clic,", "et tu lis."], 240, s + .1, 112, ENCRE); t.boite(40, 520, W - 80, 960, 48, NUIT); t.texte(90, 610, D["mot"], TITRE, 60, BLANC); t.texte(90, 668, "DANS LA PRESSE", MONO, 32, NEON, gras=True); y = 700
        for k, (j, x) in enumerate(D["articles"]):
            q = rebond((s - .35 - k * .3) / .4) if s > .35 + k * .3 else 0
            if q > 0: t.boite(80, y + (1 - q) * 300, W - 160, 176, 26, CREME, min(1, q)); t.texte(116, y + (1 - q) * 300 + 52, j, TITRE, 38, VIOLET); t.bloc(116, y + (1 - q) * 300 + 104, "«\u00a0" + x + "\u00a0»", TEXTE, 38, W - 240, 2, 1.2, ENCRE, gras=True)
            y += 190
        if z > 0: page_article(t, 80 - 40 * z, 700 - 180 * z, W - 160 + 80 * z, 176 + 784 * z, *D["articles"][0][:1], "Polymarket et Cuba : une soixantaine de comptes créés avant l’annonce de Trump…", z)
        doigt(t, 760, 800, s - ta)
    elif n == 7:
        mots(t, ["Matin et soir,", "ta revue."], 240, s + .1, 112, ENCRE); c = t.c; t.boite(40, 520, W - 80, 940, 20, "#fffdf6"); t.texte(W / 2, 630, "La Revue de presse", TITRE, 74, ENCRE, anc="m", maxi=W - 180); t.coul(ENCRE); [(c.rectangle(90, y, W - 180, h), c.fill()) for y, h in ((660, 6), (672, 2))]; t.texte(W / 2, 718, D["edition"], TEXTE, 34, "#5b5573", anc="m")
        e1, e2 = D["onglets"]; z = doux((s - e1) / .3) + doux((s - e2) / .3); t.boite(90, 752, W - 180, 84, 42, "#ece7da"); t.boite(94 + 297 * z, 756, 298, 76, 38, ENCRE)
        for k, n_ in enumerate(("Lire", "Écouter", "Regarder")): t.texte(243 + 297 * k, 806, n_, TITRE, 38, BLANC if abs(z - k) < .5 else ENCRE, anc="m")
        if z < 1:
            m, x, j = D["une"][0]; a = 1 - z; t.texte(90, 930, m, MONO, 40, ROUGE, a, gras=True); t.bloc(90, 1010, x, TITRE, 68, W - 180, 5, 1.16, ENCRE, a); t.texte(90, 1370, j, TEXTE, 44, "#5b5573", a, gras=True)
        for k, r in enumerate(D["radios"]):
            q = min(1, rebond((s - e1 - .05 - k * .08) / .3)) * (1 - doux((s - e2) / .2)) if s > e1 + .05 + k * .08 else 0; y = 868 + k * 142
            if q > 0: t.boite(80, y, W - 160, 122, 26, "#ece7da", q); t.coul(VIOLET, q); c.arc(150, y + 61, 38, 0, 7); c.fill(); t.coul(BLANC, q); c.move_to(139, y + 42); c.line_to(139, y + 80); c.line_to(170, y + 61); c.close_path(); c.fill(); t.texte(216, y + 78, r, TITRE, 48, ENCRE, q); [t.boite(780 + i * 22, y + 61 - h, 12, 2 * h, 6, VIOLET, q) for i, h in enumerate(12 + 20 * abs(math.sin(s * 7 + k + i * 1.1)) for i in range(8))]
        for k, r in enumerate(D["videos"]):                 # trois vidéos verticales, dessinées, sans image réelle
            q = rebond((s - e2 - .1 - k * .1) / .35) if s > e2 + .1 + k * .1 else 0; x = 84 + k * 310; y = 880 + 60 * (1 - q)
            if q > 0: a = min(1, q); t.boite(x, y, 292, 540, 34, (VIOLET, NUIT, ROUGE)[k], a); t.coul(BLANC, a); c.arc(x + 146, y + 230, 62, 0, 7); c.fill(); t.coul(ENCRE, a); c.move_to(x + 126, y + 196); c.line_to(x + 126, y + 264); c.line_to(x + 184, y + 230); c.close_path(); c.fill(); t.texte(x + 146, y + 450, r, TITRE, 40, BLANC, a, "m", maxi=256); t.boite(x + 28, y + 490, 236, 10, 5, "#ffffff", a * .35); t.boite(x + 28, y + 490, 236 * min(1, .1 + (s - e2) / 3), 10, 5, NEON, a)
    else:
        k = doux(s / .9); t.texte(W / 2, 640, nb(D["medias"] * k), TITRE, 340, ENCRE, anc="m"); t.texte(W / 2, 750, "médias suivis", TITRE, 92, ENCRE, anc="m"); q = rebond((s - 1.5) / .45) if s > 1.5 else 0
        if q > 0: c = t.c; c.save(); c.translate(W / 2, 1080); u = q * (1 + .012 * math.sin(s * 6)); c.scale(u, u); t.boite(-476, -150, 952, 300, 48, NUIT); t.texte(0, -20, "L’actu à sa source.", TITRE, 78, NEON, anc="m"); t.texte(0, 74, "Gratuit, sans argent · strillo.fr", TEXTE, 48, BLANC, anc="m", gras=True); c.restore()
        t.texte(W / 2, 1330, "@strillo_fr", MONO, 44, ENCRE, doux((s - 1.9) / .3), "m", True)


def image(s, fond):
    t = Toile(W, H, True); c = t.c; c.set_source_surface(fond); c.paint(); n = max(i for i in range(NS) if s >= T[i]); L = T[n + 1] - T[n]; u = s - T[n]
    a = (doux(u / .16) if n else 1) * (1 - doux((u - L + .14) / .14) if n < NS - 1 else 1); decor(t, s, n)
    if a > .01: c.push_group(); scene(t, n, u, L); c.pop_group_to_source(); c.paint_with_alpha(min(1, a))
    logo(t, s, n); return t


def decor(t, s, n):
    c = t.c
    for x, y, r, p in ETOILES: t.coul(BLANC, .12 + .1 * math.sin(s * 2 + p)); c.arc((x - s * 9 * r) % W, y, r, 0, 7); c.fill()
    if n >= B: k = doux((s - T[B] + .05) / .55); t.coul(NEON); c.arc(W / 2, H * .62, 1500 * k, 0, 7); c.fill()     # la lumière s'allume
def logo(t, s, n):
    if n < B: t.logo(64, 232, 54)
    else: t.boite(64, 205, 54, 54, 15, ENCRE); t.texte(91, 248, "S", TITRE, 43, NEON, anc="m"); t.texte(133, 246, "STRILLO", TITRE, 39, ENCRE)


def son(chemin):
    """Première partie : nappe grave seule (sujet grave). Seconde : accords clairs et notes piquées."""
    R = 44100; N = int(T[-1] * R); x = np.arange(N) / R; o = np.zeros((N, 2)); g = np.random.default_rng(3); f = lambda m: 440 * 2 ** ((m - 69) / 12)
    def pose(d, y, v=1., pan=0.): i = max(0, int(d * R)); y = y[:max(0, N - i)]; o[i:i + len(y), 0] += y * v * (1 - pan); o[i:i + len(y), 1] += y * v * (1 + pan)
    def note(m, d, dec, h=(1, .35, .12)): q = np.arange(int(d * R)) / R; return sum(a * np.sin(2 * np.pi * f(m) * (k + 1) * q) for k, a in enumerate(h)) * np.exp(-q * dec) * np.minimum(1, q * 250)
    def nappe(d, M, L, v): q = np.arange(int(L * R)) / R; e = np.minimum(1, q / .8) * np.minimum(1, (q[-1] - q) / .8); [pose(d, (np.sin(2 * np.pi * f(m) * q) + np.sin(2 * np.pi * f(m) * 1.004 * q)) * e, v) for m in M]
    def coup(): q = np.arange(int(.5 * R)) / R; return np.sin(2 * np.pi * (45 * q + 9 * (1 - np.exp(-q * 22)))) * np.exp(-q * 9)
    d = 0; k = 0
    while d < T[B] - .5: L = min(4.4, T[B] - d); nappe(d, ((45, 52, 57), (41, 48, 57))[k % 2], L, .07); d += 4; k += 1
    b = 60 / 100; A = [(48, 60, 64, 67), (43, 59, 62, 67), (45, 60, 64, 69), (41, 60, 65, 69)]
    for k in range(int((T[-1] - T[B]) / b)):
        d = T[B] + k * b; a = A[k // 4 % 4]
        if d > T[-1] - .8: break
        if k % 4 == 0: nappe(d, a[1:], 4.2 * b, .03)
        pose(d, note(a[0], b * .95, 3.2, (1, .5, .25)), .18); pose(d, coup(), .22); [pose(d + h * b / 2, note(a[1 + (h + k) % 3] + 12, .5, 8), .05, .4 if h else -.4) for h in range(2)]
    for i in range(1, NS): pose(T[i], coup(), .4)
    for h in range(4): pose(T[min(B + 2, NS - 1)] + .4 + h * .3, note(76 + 3 * h, .4, 9), .07)
    for m in (72, 76, 79, 84): pose(T[B], note(m, 1.8, 2.2), .1); pose(T[NS - 1] + 1.5, note(m, 1.8, 2.2), .1)
    o *= np.minimum(1, (T[-1] - x) / .7)[:, None]; o = np.tanh(o * 1.5); o *= .8 / np.abs(o).max()
    with wave.open(chemin, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes((o * 32767).astype("<i2").tobytes())


def principal():
    polices(); fond = Toile(W, H).surf; nom = D["nom"]
    if len(sys.argv) > 3 and not VOIX:
        for a in sys.argv[3].split(","): image(float(a), fond).png(f"{S}/{nom}_{float(a):05.2f}.png")
        sys.exit()
    v = f"{S}/{nom}_muet.mp4"; ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", v + ".tmp.mp4"], stdin=subprocess.PIPE)
    for i in range(int(T[-1] * FPS)): ff.stdin.write(bytes(image(i / FPS, fond).surf.get_data()))
    ff.stdin.close(); assert ff.wait() == 0; os.replace(v + ".tmp.mp4", v); son(f"{S}/{nom}.wav"); sortie = f"{S}/{nom}.mp4"
    M = VOIX["morceaux"]; fc = "".join(f"[2:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.03,areverse,afade=t=in:d=0.06,areverse,adelay={int(d * 1000)}:all=1[v{i}];" for i, (a, b, d) in enumerate(M))
    fc += "".join(f"[v{i}]" for i in range(len(M))) + f"amix={len(M)}:normalize=0,highpass=f=75,afftdn=nr=8:nf=-60,equalizer=f=3200:t=q:w=1:g=2,acompressor=threshold=-24dB:ratio=3:attack=8:release=120:makeup=6dB,loudnorm=I=-15:TP=-2:LRA=6,aresample=44100,apad=whole_dur={T[-1]},asplit[va][vb];"
    fc += "[1:a]volume=0.42[m];[m][va]sidechaincompress=threshold=0.03:ratio=5:attack=30:release=350[md];[vb]aformat=channel_layouts=stereo[vs];[md][vs]amix=2:normalize=0,alimiter=limit=0.89[o]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", v, "-i", f"{S}/{nom}.wav", "-i", VOIX["fichier"], "-filter_complex", fc, "-map", "0:v", "-map", "[o]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", str(T[-1]), "-movflags", "+faststart", sortie], check=True)


if __name__ == "__main__": principal()
