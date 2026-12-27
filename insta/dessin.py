"""STRILLO · outils de dessin des visuels Instagram (27/12/2026) : couleurs, polices, textes, courbes et LE CRIEUR,
personnage dessiné (adulte inventé : aucune étiquette « Contenu IA » à cocher, ce n'est pas une image réaliste).
Tout est tracé avec cairo (pip install cairocffi)."""
import math, os, subprocess, urllib.request
import cairocffi as cairo

NUIT, NUIT2, NEON, VIOLET, BLANC, GRIS, ENCRE = "#191523", "#24203a", "#D9F24B", "#6D4AFF", "#FFFFFF", "#A9A3BD", "#191523"
CREME, PEAU, PEAU2, BRUN = "#F6F3EA", "#F2B98F", "#DE9C70", "#5A3524"
TITRE, TEXTE, MONO = "Archivo Black", "Archivo", "IBM Plex Mono"
_G = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
_POLICES = {"ArchivoBlack-Regular.ttf": "archivoblack/ArchivoBlack-Regular.ttf", "Archivo.ttf": "archivo/Archivo%5Bwdth,wght%5D.ttf",
            "IBMPlexMono-SemiBold.ttf": "ibmplexmono/IBMPlexMono-SemiBold.ttf", "IBMPlexMono-Regular.ttf": "ibmplexmono/IBMPlexMono-Regular.ttf"}


def polices():
    d = os.path.expanduser("~/.local/share/fonts/strillo"); os.makedirs(d, exist_ok=True); neuf = False
    for n, u in _POLICES.items():
        if not os.path.exists(f"{d}/{n}"):
            urllib.request.urlretrieve(_G + u, f"{d}/{n}"); neuf = True
    if neuf: subprocess.run(["fc-cache", "-f", d], check=False)


def rgb(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


class Toile:
    def __init__(s, w, h, transparent=False):
        s.w, s.h = w, h; s.surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); s.c = cairo.Context(s.surf)
        if not transparent: s.fond()

    def fond(s):
        g = cairo.LinearGradient(0, 0, s.w * .4, s.h); g.add_color_stop_rgb(0, *rgb(NUIT)); g.add_color_stop_rgb(1, *rgb("#2b2350"))
        s.c.set_source(g); s.c.paint()

    def coul(s, h, a=1.): s.c.set_source_rgba(*rgb(h), a)

    def police(s, f, t, gras=False): s.c.select_font_face(f, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if gras else cairo.FONT_WEIGHT_NORMAL); s.c.set_font_size(t)

    def larg(s, x): return s.c.text_extents(x)[4]

    def texte(s, x, y, t, f=TEXTE, taille=40, coul=BLANC, a=1., anc="g", gras=False, maxi=None):
        """Texte posé sur la ligne de base y ; maxi : largeur à ne pas dépasser (la taille baisse). Renvoie la taille."""
        s.police(f, taille, gras)
        while maxi and taille > 12 and s.larg(t) > maxi: taille -= 1; s.police(f, taille, gras)
        l = s.larg(t); s.coul(coul, a); s.c.move_to(x - (l / 2 if anc == "m" else l if anc == "d" else 0), y); s.c.show_text(t); s.c.new_path()
        return taille

    def couper(s, t, f, taille, larg, gras=False):
        s.police(f, taille, gras); L, l = [], ""
        for m in t.split(" "):
            if l and s.larg(l + " " + m) > larg: L.append(l); l = m
            else: l = (l + " " + m).strip()
        return L + [l]

    def bloc(s, x, y, t, f=TEXTE, taille=40, larg=900, lignes=4, inter=1.22, coul=BLANC, a=1., anc="g", gras=False):
        while True:
            L = s.couper(t, f, taille, larg, gras)
            if len(L) <= lignes or taille <= 22: break
            taille -= 2
        for i, l in enumerate(L): s.texte(x, y + i * taille * inter, l, f, taille, coul, a, anc, gras)
        return y + len(L) * taille * inter

    def rond(s, x, y, w, h, r):
        c = s.c; c.new_sub_path()
        for cx, cy, a in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
            c.arc(cx, cy, r, math.radians(a), math.radians(a + 90))
        c.close_path()

    def boite(s, x, y, w, h, r, coul, a=1.): s.rond(x, y, w, h, r); s.coul(coul, a); s.c.fill()

    def pastille(s, x, y, t, taille=30, fond=NEON, coul=ENCRE, anc="g", a=1.):
        s.police(MONO, taille, True); l = s.larg(t); w, h = l + taille * 1.3, taille * 1.95
        if anc == "m": x -= w / 2
        if anc == "d": x -= w
        s.boite(x, y, w, h, h / 2, fond, a); s.texte(x + taille * .65, y + h * .5 + taille * .34, t, MONO, taille, coul, a, gras=True)
        return x + w, y + h

    def logo(s, x, y, t=54, nom=True, a=1.):
        """Pastille S vert-jaune + STRILLO ; y = centre."""
        s.boite(x, y - t / 2, t, t, t * .28, NEON, a); s.texte(x + t / 2, y + t * .29, "S", TITRE, t * .8, ENCRE, a, "m")
        if nom: s.texte(x + t * 1.28, y + t * .26, "STRILLO", TITRE, t * .72, BLANC, a)

    def courbe(s, v, x, y, w, h, part=1., ep=9, coul=NEON, marque=True, aire=True, a=1., gris=None):
        """v : valeurs ; part : portion déjà tracée (0 à 1). Renvoie la position du bout."""
        mn, mx = min(v), max(v); e = (mx - mn) or 1; n = len(v)
        P = [(x + i / (n - 1) * w, y + h - (q - mn) / e * h) for i, q in enumerate(v)]
        k = max(0., min(1., part)) * (n - 1); i = int(k); Q = P[:i + 1]
        if i < n - 1: f = k - i; Q.append((P[i][0] + (P[i + 1][0] - P[i][0]) * f, P[i][1] + (P[i + 1][1] - P[i][1]) * f))
        c = s.c; c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
        def trace():
            c.new_path(); c.move_to(*Q[0]); [c.line_to(*p) for p in Q[1:]]
        if len(Q) < 2: return Q[0]
        if aire:
            trace(); c.line_to(Q[-1][0], y + h + 14); c.line_to(Q[0][0], y + h + 14); c.close_path()
            g = cairo.LinearGradient(0, y, 0, y + h + 14); g.add_color_stop_rgba(0, *rgb(coul), .30 * a); g.add_color_stop_rgba(1, *rgb(coul), 0); c.set_source(g); c.fill()
        trace(); s.coul(coul, .22 * a); c.set_line_width(ep * 2.6); c.stroke(); trace(); s.coul(coul, a); c.set_line_width(ep); c.stroke()
        if marque: s.point(*Q[-1], ep * 1.7, coul, a)
        return Q[-1]

    def point(s, x, y, r, coul=NEON, a=1.):
        s.coul(coul, .25 * a); s.c.arc(x, y, r * 2, 0, 7); s.c.fill(); s.coul(BLANC, a); s.c.arc(x, y, r, 0, 7); s.c.fill()

    def image(s, chemin_ou_surf, x, y, w, r=0, a=1.):
        im = cairo.ImageSurface.create_from_png(chemin_ou_surf) if isinstance(chemin_ou_surf, str) else chemin_ou_surf
        k = w / im.get_width(); h = im.get_height() * k; c = s.c; c.save()
        if r: s.rond(x, y, w, h, r); c.clip()
        c.translate(x, y); c.scale(k, k); c.set_source_surface(im, 0, 0); c.get_source().set_filter(cairo.FILTER_BEST); c.paint_with_alpha(a); c.restore(); return h

    def png(s, chemin): s.surf.write_to_png(chemin)


def _forme(t, pts, coul, ferme=True, ep=None):
    """pts : [(x,y) | (x1,y1,x2,y2,x3,y3)] ; ligne ou courbe de Bézier."""
    c = t.c; c.new_path(); c.move_to(*pts[0])
    for p in pts[1:]: c.line_to(*p) if len(p) == 2 else c.curve_to(*p)
    if ferme: c.close_path()
    t.coul(coul)
    if ep: c.set_line_width(ep); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    else: c.fill()


def _rond(t, x, y, rx, ry, coul, rot=0):
    c = t.c; c.save(); c.translate(x, y); c.rotate(rot); c.scale(rx, ry); c.new_path(); c.arc(0, 0, 1, 0, 7); c.restore(); t.coul(coul); c.fill()


def _membre(t, pts, ep, coul): _forme(t, pts, coul, False, ep)


def crieur(t, x, y, k=1., bras=1., bouche=1., yeux=1., penche=0.):
    """Le crieur de journaux, en buste. (x, y) : bas du buste, au milieu ; k : échelle (hauteur ~ 640 x k).
    bras 0 → 1 : le journal se lève ; bouche 0 → 1 : il crie ; yeux 0 : clin ; penche : en radians."""
    c = t.c; c.save(); c.translate(x, y); c.scale(k, k); c.rotate(penche)
    # bras gauche (à l'écran), main en porte-voix
    _membre(t, [(-118, -205), (-205, -150, -215, -235, -128, -322)], 74, CREME)
    _membre(t, [(-205, -205), (-198, -230, -178, -262, -140, -306)], 74, CREME)
    # buste : chemise, gilet, nœud
    _forme(t, [(-160, 0), (-160, -120, -168, -235, -88, -262), (88, -262), (168, -235, 160, -120, 160, 0)], CREME)
    _forme(t, [(-128, 0), (-134, -120, -132, -210, -82, -258), (0, -120), (82, -258), (132, -210, 134, -120, 128, 0)], VIOLET)
    _forme(t, [(-82, -258), (0, -120), (0, -96), (-104, -236)], "#5536d6"); _forme(t, [(82, -258), (0, -120), (0, -96), (104, -236)], "#5536d6")
    for yy in (-78, -36): _rond(t, 0, yy, 8, 8, NEON)
    # sangle de la sacoche
    _membre(t, [(-112, -236), (120, -20)], 24, BRUN)
    # cou
    _forme(t, [(-44, -300), (44, -300), (52, -246), (0, -214), (-52, -246)], PEAU2)
    # tête
    c.save(); c.translate(0, -300); c.rotate(-.07 * bras); c.translate(0, 300)
    _rond(t, -112, -384, 24, 32, PEAU2); _rond(t, 112, -384, 24, 32, PEAU2)
    _forme(t, [(-110, -440), (-116, -340, -82, -268, 0, -264), (82, -268, 116, -340, 110, -440)], PEAU)
    # barbe courte, qui rejoint les tempes
    _forme(t, [(-113, -440), (-90, -440), (-96, -380, -84, -344, -52, -348), (-24, -356, 24, -356, 52, -348), (84, -344, 96, -380, 90, -440), (113, -440),
               (118, -330, 78, -246, 0, -242), (-78, -246, -118, -330, -113, -440)], BRUN)
    # joues, yeux, sourcils
    _rond(t, -62, -364, 17, 10, "#EE9A7E"); _rond(t, 62, -364, 17, 10, "#EE9A7E")
    for q in (-1, 1): _rond(t, q * 42, -394, 11, max(2.5, 15 * yeux), ENCRE)
    if yeux > .5: _rond(t, -38, -400, 4, 4, BLANC); _rond(t, 46, -400, 4, 4, BLANC)
    _membre(t, [(-64, -424 - 6 * bouche), (-52, -434 - 8 * bouche, -34, -434 - 8 * bouche, -24, -426 - 4 * bouche)], 10, BRUN)
    _membre(t, [(64, -424 - 6 * bouche), (52, -434 - 8 * bouche, 34, -434 - 8 * bouche, 24, -426 - 4 * bouche)], 10, BRUN)
    # bouche, puis nez et moustache
    ry = 7 + 27 * bouche; _rond(t, 0, -326 + ry * .72, 34 + 4 * bouche, ry, "#7A1F2B")
    if bouche > .35:
        c.save(); c.new_path(); c.save(); c.translate(0, -326 + ry * .72); c.scale(34 + 4 * bouche, ry); c.arc(0, 0, 1, 0, 7); c.restore(); c.clip()
        _rond(t, 0, -326 + ry * 1.6, 26, ry * .6, "#E8637A"); t.coul(BLANC); c.rectangle(-40, -340, 80, 18 + 4 * bouche); c.fill(); c.restore()
    _rond(t, 0, -368, 13, 15, PEAU2)
    _forme(t, [(-46, -334), (-30, -352, -12, -350, 0, -345), (12, -350, 30, -352, 46, -334), (24, -338, 12, -336, 0, -335), (-12, -336, -24, -338, -46, -334)], "#4a2a1c")
    # casquette de crieur (large et plate, façon gavroche)
    _forme(t, [(-120, -432), (-190, -458, -168, -532, -92, -548), (-40, -572, 60, -572, 104, -544), (176, -526, 188, -458, 120, -432), (60, -458, -60, -458, -120, -432)], "#3b3266")
    for p in ([(6, -566), (-40, -540, -58, -500, -60, -452)], [(6, -566), (56, -540, 70, -500, 70, -452)], [(-4, -566), (-90, -540, -140, -500, -136, -446)], [(12, -566), (100, -538, 146, -498, 140, -446)]):
        _forme(t, p, "#2b244d", False, 6)
    _rond(t, 6, -566, 17, 9, NEON)
    _forme(t, [(-124, -450), (-60, -474, 60, -474, 124, -450), (126, -430), (60, -454, -60, -454, -126, -430)], NEON)
    _forme(t, [(-122, -432), (-66, -456, 66, -456, 122, -432), (134, -402, 70, -414, 0, -414), (-70, -414, -134, -402, -122, -432)], "#2b244d")
    c.restore()
    # main porte-voix devant la joue
    _rond(t, -122, -322, 32, 38, PEAU, .5); _forme(t, [(-108, -350), (-84, -352), (-80, -334), (-100, -322)], PEAU)
    # bras droit et journal
    a = -.25 + 1.0 * bras; ex, ey = 205, -150 - 40 * bras; mx, my = ex + 40 - 10 * bras, ey - 60 - 190 * bras
    _membre(t, [(122, -200), (150, -150, 180, -130, ex, ey)], 74, CREME); _membre(t, [(ex, ey), (mx, my)], 70, CREME)
    c.save(); c.translate(mx, my - 26); c.rotate(-.35 + .43 * bras + (penche * 2))
    _forme(t, [(-104, -210), (104, -210), (104, 30), (-104, 30)], "#DDD8C8"); _forme(t, [(-112, -218), (98, -218), (98, 22), (-112, 22)], CREME)
    t.texte(-7, -172, "STRILLO", TITRE, 38, ENCRE, anc="m"); t.coul(ENCRE); c.rectangle(-98, -160, 182, 5); c.fill()
    t.boite(-98, -144, 182, 88, 8, NUIT2); t.courbe([1, 1.2, 1.1, 1.6, 1.5, 3, 5.6], -86, -132, 154, 62, ep=8, aire=False, marque=False)
    for j in range(4): t.boite(-98, -42 + j * 15, 182 if j < 3 else 110, 7, 3, "#B9B3A2")
    c.restore()
    _rond(t, mx, my - 8, 36, 32, PEAU)
    for q in (-20, 0, 20): _rond(t, mx + q, my - 30, 11, 17, PEAU)
    c.restore()


def bulle(t, x, y, w, h, px, py, coul=BLANC, r=46):
    """Bulle de BD : boîte arrondie et pointe vers (px, py)."""
    t.boite(x, y, w, h, r, coul); bx = max(x + r + 40, min(px, x + w - r - 40))
    _forme(t, [(bx - 34, y + h - 4), (bx + 34, y + h - 4), (px, py)], coul)


polices()
if __name__ == "__main__":
    t = Toile(1500, 700)
    for i, (b, m, yy, p) in enumerate(((0, .1, 1, 0), (.5, .5, 1, .02), (1, 1, 1, -.03))): crieur(t, 240 + i * 490, 690, 1., b, m, yy, p)
    t.png("/home/claude/kit/crieur.png")
