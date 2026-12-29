"""STRILLO · quatre rendez-vous Instagram (28/12/2026, exemples à juger par Eddy, rien n'est publié) : carrousels 1080 × 1350.
Usage : python3 insta/rendez_vous.py contenu.json dossier. Le contenu (textes vérifiés, courbes) est dans le json, le dessin ici."""
import json, sys
from dessin import *
W, H = 1080, 1350
PAPIER, SEPIA = "#EFE6D2", "#3a2c1c"
C, S = json.load(open(sys.argv[1])), sys.argv[2]


def page(rub, i, n):
    t = Toile(W, H); t.logo(64, 98, 60); t.pastille(W - 64, 70, f"{i}/{n}", 30, anc="d"); t.texte(64, 226, rub, MONO, 36, NEON, gras=True, maxi=W - 128); return t
def suite(t, x="Fais glisser →"): t.texte(W - 64, H - 60, x, MONO, 30, NEON, anc="d", gras=True)
def source(t, x): t.texte(64, H - 60, x, MONO, 24, GRIS, maxi=W - 460)
def titre(t, y, L, maxi=150, coul=BLANC):
    ta = min(t.texte(0, 0, l, TITRE, maxi, BLANC, 0, maxi=W - 128) for l in L)
    for l in L: y += ta * 1.04; t.texte(60, y, l, TITRE, ta, coul)
    return y
def jeu(t, y, x="Tu l’avais vu venir ?"):
    t.boite(64, y, W - 128, 190, 36, NEON); t.texte(104, y + 82, x, TITRE, 46, ENCRE, maxi=W - 210)
    t.texte(104, y + 142, "Joue l’actu gratuitement · lien dans la bio", TEXTE, 36, ENCRE, gras=True)
def png(t, n): t.png(f"{S}/{n}.png")


def pourquoi(d):
    r, n = "POURQUOI TOUT LE MONDE EN PARLE", (5 if d.get("lire") else 4) + bool(d.get("jeu"))  # « jeu » : dernière image des sujets graves ; « lire » : [[journal, titre exact, 15 mots au plus]], un par journal
    t = page(r, 1, n); y = titre(t, 240, d["mot"], 300); y = t.bloc(64, y + 90, d["accroche"], TEXTE, 54, W - 128, 3, gras=True)
    t.courbe(d["v"], 64, 850, 590, 300, ep=10); t.texte(W - 64, 1010, d["fois"], TITRE, 150, NEON, anc="d"); t.texte(W - 64, 1070, d["duree"], TEXTE, 36, anc="d")
    source(t, d["note"]); suite(t); png(t, "1_pourquoi_1")
    t = page(r, 2, n); y = titre(t, 240, ["Ce qui s’est passé"], 110) + 90
    for j, x in d["faits"]:
        t.pastille(64, y - 10, j, 30, VIOLET, BLANC); y = t.bloc(64, y + 100, x, TEXTE, 43, W - 128, 4, 1.25, gras=True) + 34
    source(t, d["src"]); suite(t); png(t, "1_pourquoi_2")
    t = page(r, 3, n); y = titre(t, 240, d.get("t3", ["Pourquoi c’est", "important"]), 100) + 90   # « t3 » : autre titre (« Qui dit quoi »)
    for a, x in d["enjeu"]:
        t.texte(64, y + 50, a, TITRE, 84, NEON, maxi=W - 128); y = t.bloc(64, y + 112, x, TEXTE, 40, W - 128, 4, 1.25, gras=True) + 34
    source(t, d["src"]); suite(t); png(t, "1_pourquoi_3")
    t = page(r, 4, n); y = titre(t, 250, ["Et maintenant ?"], 110) + 100; t.bloc(64, y, d["suite"], TEXTE, 50, W - 128, 7, 1.28, gras=True)
    def fin(t):
        if d.get("jeu"): suite(t, "Sur STRILLO →")
        elif d.get("sobre"):  # sujet grave : aucune invitation à jouer
            t.texte(64, H - 120, "Comprendre l’actu, chaque jour.", TITRE, 46, NEON, maxi=W - 128)
        else: jeu(t, 1060)
    if not d.get("lire"): fin(t); png(t, "1_pourquoi_4"); courbe_jeu(d, n); return
    suite(t, "À lire →"); png(t, "1_pourquoi_4")
    t = page(r, 5, n); y = titre(t, 240, ["À lire"], 110) + 70
    for j, x in d["lire"]:
        L = t.couper(f"« {x} »", TEXTE, 40, W - 210, True); h = 96 + len(L) * 50; t.boite(64, y, W - 128, h, 30, CREME)
        t.texte(104, y + 56, j, TITRE, 32, VIOLET); t.bloc(104, y + 108, f"« {x} »", TEXTE, 40, W - 210, 4, 1.25, coul=ENCRE, gras=True); y += h + 26
    fin(t); png(t, "1_pourquoi_5"); courbe_jeu(d, n)


def courbe_jeu(d, n):
    """Dernière image des sujets graves (choix d'Eddy, 29/12) : la courbe du mot, jamais d'invitation à investir dessus.
    d["jeu"] = {"i": rang du point repère dans v, "avant": "5 400", "quand": "avant les frappes", "apres": "28 300"}."""
    j = d.get("jeu")
    if not j: return
    v, x0, w = d["v"], 64, W - 170; t = page(f"{' '.join(d['mot'])} SUR STRILLO", n, n); titre(t, 265, ["Quand la presse", "s’emballe, ça se voit."], 96)
    t.courbe(v, x0, 600, w, 300, ep=11); x = x0 + j["i"] / (len(v) - 1) * w; t.point(x, 900 - 300 * (v[j["i"]] - min(v)) / (max(v) - min(v)), 10, VIOLET)
    t.texte(x - 30, 780, j["avant"], TITRE, 50, anc="d"); t.texte(x - 30, 820, j["quand"], MONO, 28, anc="d"); t.texte(W - 190, 650, j["apres"], TITRE, 64, NEON, anc="d")
    t.bloc(64, 1000, "Sur STRILLO, chaque mot de l’actu a sa courbe : elle suit la place qu’il prend dans la presse.", TEXTE, 36, W - 128, 2, 1.3, gras=True)
    t.boite(64, 1110, W - 128, 170, 36, CREME); t.texte(104, 1182, "Suis les mots de l’actu", TITRE, 42, ENCRE); t.texte(104, 1240, "strillo.fr · gratuit · lien dans la bio", TEXTE, 34, ENCRE, gras=True); png(t, f"1_pourquoi_{n}")


def devine(d):
    r, n = "DEVINE LE MOT", 3
    t = page(r, 1, n); titre(t, 250, ["De quoi", "parle la presse", "aujourd’hui ?"], 130)
    t.courbe(d["v"], 64, 800, W - 170, 330, ep=11); t.boite(64, 720, 300, 96, 26, VIOLET); t.texte(214, 790, "? ? ?", TITRE, 60, BLANC, anc="m")
    source(t, d["note"]); suite(t, "3 indices →"); png(t, "2_devine_1")
    t = page(r, 2, n); y = 300
    for i, x in enumerate(d["indices"]):
        L = t.couper(x, TEXTE, 48, W - 330, True); h = max(210, 90 + len(L) * 60); t.boite(64, y, W - 128, h, 36, CREME)
        t.texte(140, y + h / 2 + 36, str(i + 1), TITRE, 100, VIOLET, anc="m"); t.bloc(226, y + h / 2 - len(L) * 30 + 44, x, TEXTE, 48, W - 330, 4, 1.25, coul=ENCRE, gras=True); y += h + 34
    t.bloc(64, y + 70, "Écris ta réponse en commentaire avant de regarder la suite.", TEXTE, 44, W - 128, 2, gras=True); suite(t, "La réponse →"); png(t, "2_devine_2")
    t = page(r, 3, n); y = titre(t, 230, d["mot"], 140); y = t.bloc(64, y + 80, d["reponse"], TEXTE, 42, W - 128, 6, 1.28, gras=True)
    t.texte(60, y + 90, d["pct"], TITRE, 130, NEON); t.texte(64, y + 145, "dans la presse en 24 heures", TEXTE, 38); jeu(t, 1060, "Tu avais trouvé ?"); source(t, d["src"]); png(t, "2_devine_3")


def siecle(d):
    def papier(i, n):
        t = Toile(W, H); t.coul(PAPIER); t.c.paint(); t.c.set_line_width(5); t.coul(SEPIA); t.c.rectangle(40, 40, W - 80, H - 80); t.c.stroke(); t.c.set_line_width(2); t.c.rectangle(50, 50, W - 100, H - 100); t.c.stroke()
        t.texte(W / 2, 128, "IL Y A 100 ANS DANS LE JOURNAL", MONO, 34, SEPIA, anc="m", gras=True); t.texte(W / 2, 182, d["date"], SERIF, 36, SEPIA, anc="m")
        for y in (208, 216): t.c.rectangle(90, y, W - 180, 2); t.c.fill()
        return t
    t = papier(1, 3); y = 372
    for l in d["titre"]: ta = t.texte(W / 2, y, l, SERIF, 124, SEPIA, anc="m", gras=True, maxi=W - 180); y += ta * 1.08
    t.bloc(W / 2, y - 24, d["sous"], SERIF, 46, W - 200, 3, 1.25, SEPIA, anc="m"); patineur(t, W / 2, 1170); t.texte(W / 2, H - 82, "Fais glisser →", MONO, 28, SEPIA, anc="m", gras=True); png(t, "3_il_y_a_100_ans_1")
    t = papier(2, 3); y = 320
    for a, x in d["faits"]:
        t.texte(96, y + 40, a, SERIF, 88, "#9c2f22", gras=True); y = t.bloc(96, y + 104, x, SERIF, 45, W - 192, 4, 1.26, SEPIA) + 46
    t.texte(W / 2, H - 82, d["src"], MONO, 24, SEPIA, anc="m", maxi=W - 200); png(t, "3_il_y_a_100_ans_2")
    t = page("ET AUJOURD’HUI ?", 3, 3); y = titre(t, 250, d["auj"], 130); t.bloc(64, y + 100, d["auj2"], TEXTE, 48, W - 128, 6, 1.28, gras=True); jeu(t, 1060, "Et toi, l’actu, tu la joues ?"); png(t, "3_il_y_a_100_ans_3")


def patineur(t, x, y):   # silhouette inventée, en encre, sur la glace
    c = t.c; c.save(); c.translate(x, y); c.scale(.92, .92)
    for a, b, e in ((-330, 300, 5), (-200, 360, 3), (-380, 120, 3)): t.coul(SEPIA, .45); c.set_line_width(e); c.move_to(a, 20 + e * 5); c.line_to(b, 20 + e * 5); c.stroke()
    m = lambda P, ep: _m(t, P, ep)
    m([(0, -190), (40, -110), (10, 0)], 34); m([(0, -190), (-70, -130), (-170, -120)], 32); m([(-170, -120), (-196, -140)], 22)
    m([(0, -190), (60, -330)], 66); m([(56, -320), (140, -280), (200, -330)], 24); m([(48, -320), (-40, -290), (-110, -330)], 24)
    t.coul(SEPIA); c.arc(88, -400, 36, 0, 7); c.fill(); c.rectangle(42, -438, 92, 12); c.fill(); c.rectangle(58, -492, 60, 58); c.fill()
    m([(-30, 12), (56, 12)], 8); m([(-214, -170), (-180, -90)], 8); _m(t, [(72, -356), (20, -362), (-60, -396), (-130, -384)], 20, "#9c2f22"); c.restore()
def _m(t, P, ep, coul=SEPIA):
    c = t.c; c.new_path(); c.move_to(*P[0]); [c.line_to(*p) for p in P[1:]]; t.coul(coul); c.set_line_width(ep); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()


def oubli(d):
    r, n = "ON N’EN PARLE PLUS", 3
    t = page(r, 1, n); y = titre(t, 240, d["mot"], 150); y = t.bloc(64, y + 84, d["accroche"], TEXTE, 50, W - 128, 3, gras=True)
    v = d["v"]; k = v.index(max(v)); x0, y0, w, h = 64, 800, W - 170, 320; t.courbe(v, x0, y0, w, h, ep=10); px = x0 + k / (len(v) - 1) * w
    t.point(px, y0, 15, VIOLET); t.texte(px + 50, y0 + 6, d["haut"], MONO, 34, NEON, gras=True); t.texte(x0 + w + 30, y0 + h - 50, d["bas"], MONO, 34, BLANC, anc="d", gras=True)
    source(t, d["note"]); suite(t); png(t, "4_on_n_en_parle_plus_1")
    t = page(r, 2, n); y = titre(t, 250, d["t2"], 110) + 90
    for j, x in d["faits"]:
        t.pastille(64, y - 10, j, 30, VIOLET, BLANC); y = t.bloc(64, y + 100, x, TEXTE, 43, W - 128, 4, 1.25, gras=True) + 34
    source(t, d["src"]); suite(t); png(t, "4_on_n_en_parle_plus_2")
    t = page(r, 3, n); y = titre(t, 250, d["t3"], 120); t.bloc(64, y + 100, d["fin"], TEXTE, 48, W - 128, 6, 1.28, gras=True); jeu(t, 1060, "Quel sujet va retomber ensuite ?"); png(t, "4_on_n_en_parle_plus_3")


SERIF = "DejaVu Serif"
f = os.path.expanduser("~/.local/share/fonts/strillo/OldStandard-Regular.ttf")
for g, u in (("Regular", "OldStandard-Regular.ttf"), ("Bold", "OldStandard-Bold.ttf")):
    p = f.replace("Regular", g)
    try:
        if not os.path.exists(p): urllib.request.urlretrieve("https://raw.githubusercontent.com/google/fonts/main/ofl/oldstandardtt/" + u, p); subprocess.run(["fc-cache", "-f"], check=False)
    except Exception as e: print("police ancienne absente :", e)
if "Old Standard TT" in subprocess.run(["fc-list"], capture_output=True, text=True).stdout: SERIF = "Old Standard TT"
print("police :", SERIF)
for k, g in (("pourquoi", pourquoi), ("devine", devine), ("siecle", siecle), ("oubli", oubli)):
    if k in C: g(C[k])
