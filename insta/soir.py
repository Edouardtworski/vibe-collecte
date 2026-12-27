#!/usr/bin/env python3
"""STRILLO · kit quotidien Instagram (décisions d'Eddy du 27/12) : « le mot du soir » et les deux stories du duel.

  soir.py duel DOSSIER [MOT_A MOT_B]   7 h 20 : deux mots de la revue du matin → duel_story.png (place libre pour le sondage)
                                       et duel.json (cours de départ, gardé dans la release « insta »)
  soir.py soir DOSSIER [MOT]           18 h 35 : soir_image.png (1080 × 1350), soir_video.mp4 (1080 × 1920, 9 s, sans son),
                                       resultat_story.png et soir.json (chiffres, articles, autres mots possibles)

Lecture seule : cotes.json, la revue, « pourquoi » et les courbes, avec la clé publique de la page. Rien n'est écrit dans le jeu.
La fin de la vidéo montre le VRAI écran du jeu (premier écran puis montant), ouvert avec ?equipe=1 (jamais compté comme visite)
et le mot du soir déjà rangé dans la visite ; s'il ne s'ouvre pas, un écran simple le remplace.
Écartés : mots sensibles, politique, drames, justice (liste SUJET_DUR de la page), mots déjà pris ces 7 derniers jours."""
import json, math, os, re, subprocess, sys, unicodedata, urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from dessin import *

SITE = "https://strillo.fr"
ICI = os.path.dirname(os.path.abspath(__file__)); PAGE = open(os.path.join(ICI, "../page/jouer.html"), encoding="utf-8").read()
CONF = open(os.path.join(ICI, "../page/config.js"), encoding="utf-8").read()
U, K = re.search(r'url: "(.+?)"', CONF)[1], re.search(r'cle: "(.+?)"', CONF)[1]
DUR = re.compile(re.search(r"const SUJET_DUR = /(.+)/i;", PAGE)[1], re.I)
MEDIAS = dict(re.findall(r"\['([a-z0-9.-]+\.[a-z]+)', ['\"](.+?)['\"], '", PAGE))
CATS = {"sport": "SPORT", "culture": "CULTURE", "tech": "TECH", "entreprises": "ÉCONOMIE", "société": "SOCIÉTÉ", "monde": "MONDE", "actu": "ACTU"}
LEGERS = ("sport", "culture", "tech", "entreprises")
PARIS = datetime.now(ZoneInfo("Europe/Paris"))
JOURS = "lundi mardi mercredi jeudi vendredi samedi dimanche".split(); MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
DATE = f"{JOURS[PARIS.weekday()]} {PARIS.day}{'er' if PARIS.day == 1 else ''} {MOIS[PARIS.month - 1]}"
CALENDRIER = re.compile(r"^(\d+ .*|NO[ËE]L|P[ÈE]RE NO[ËE]L|NOUVEL AN|BOXING DAY|SAINT-SYLVESTRE|R[ÉE]VEILLON|HALLOWEEN|TOUSSAINT|P[ÂA]QUES|" + "|".join(JOURS + MOIS) + ")$", re.I)
W = 1080
nom = lambda t: t.lstrip("$")
mil = lambda n: f"{round(n):,}".replace(",", " ")
pct = lambda v: ("+" if v >= 0 else "−") + mil(abs(v) * 100) + " %"
plat = lambda s: unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()


def lire(url, corps=None, base=False):
    h = {"User-Agent": "strillo-insta", "Content-Type": "application/json"}
    if base: h["apikey"] = K; url = U + url
    for essai in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, json.dumps(corps).encode() if corps is not None else None, h), timeout=25) as r: return json.load(r)
        except Exception as e:
            if essai == 5: raise
            import time; time.sleep(5 + 10 * essai)   # le site répond parfois 503 une minute


def journal(s):
    s = re.sub(r"^www\.", "", s or "")
    for k, n in MEDIAS.items():
        if s == k or s.endswith("." + k): return n
    return s


def articles(t):
    try: return lire("/rest/v1/rpc/pourquoi", {"t": t}, True) or []
    except Exception: return []


def net(n, titres):   # un mot seul et court écrit en minuscules dans un titre est un mot courant (règle peNet de la page)
    if " " in n or len(n) >= 7: return True
    for x in titres:
        m = re.search(r"(?:^|[^a-z0-9])(" + re.sub(r"[^a-z0-9]", ".", plat(n)) + r")(?=[^a-z0-9]|$)", unicodedata.normalize("NFD", x).encode("ascii", "ignore").decode(), re.I)
        if m and not re.search(r"[A-Z0-9]", m[1]): return False
    return True


def bon(c):
    """Garde un mot et son meilleur article, ou None si le sujet est lourd ou si c'est un mot courant."""
    a = articles(c["titre"]); T = [x.get("titre") or "" for x in a]
    if not a or any(DUR.search(x) for x in T) or not net(nom(c["titre"]), T): return None
    m = min(a, key=lambda x: (plat(nom(c["titre"])) not in plat(x["titre"]), not any((x["source"] or "").endswith(k) for k in MEDIAS), len(x["titre"]) > 110))
    return {"mot": nom(c["titre"]), "t": c["titre"], "cat": c.get("cat") or "actu", "prix": float(c["prix"]), "var24h": float(c["var24h"] or 0),
            "mentions": c.get("mentions24h") or 0, "titre": re.sub(r"\s+[-|–]\s+[^-|–]{2,30}$", "", m["titre"]).strip(), "journal": journal(m["source"]), "url": m["url"],
            "articles": [f"{journal(x['source'])} : {x['titre']}" for x in a]}


def cotes():
    d = lire(SITE + "/cotes.json"); g = d.get("grands") or {}
    L = [c for c in d["cotes"] if not c.get("sensible") and c.get("prix") and (c.get("cat") or "actu") != "politique"
         and not DUR.search(nom(c["titre"])) and not CALENDRIER.match(nom(c["titre"]))]
    for c in L: c["prix"] = float(c["prix"]); c["var24h"] = float(c.get("var24h") or 0); c["g"] = (g.get(c["titre"]) or [None])[0]
    return L


def meme(a, b):   # une même histoire (règle peMeme de la page)
    return a["titre"] == b["titre"] or any(plat(x["mot"]) in plat(" ".join(y["articles"])) for x, y in ((a, b), (b, a)))


def candidats(L, deja=(), n=6):
    X = [c for c in L if c["var24h"] >= .15 and (c.get("mentions24h") or 0) >= 6 and c["prix"] >= 250 and (c["g"] is None or c["g"] >= 2) and nom(c["titre"]) not in deja]
    X.sort(key=lambda c: (c.get("cat") not in LEGERS, -(c.get("mentions24h") or 0) * math.sqrt(min(c["var24h"], 6))))
    R = []
    for c in X[:45]:
        b = bon(c)
        if b and not any(meme(b, r) for r in R) and sum(r["cat"] == b["cat"] for r in R) < 2: R.append(b)   # deux par rubrique au plus
        if len(R) >= n: break
    return R


def courbes(ts, h=49):
    d = lire("/rest/v1/rpc/courbes_mini_json", {"ts": ts, "depuis": (datetime.now(timezone.utc) - timedelta(hours=h)).isoformat()}, True) or {}
    return {t: [float(x) for x in d.get(t) or [] if x] for t in ts}


def coupe_mot(m, seuil=11):
    p = m.split()
    if len(m) <= seuil or len(p) == 1: return [m]
    k = min(range(1, len(p)), key=lambda i: max(len(" ".join(p[:i])), len(" ".join(p[i:])))); return [" ".join(p[:k]), " ".join(p[k:])]


def gros(t, x, y, m, larg, maxi, coul=BLANC, anc="g", inter=1., a=1., seuil=11):
    L = coupe_mot(m, seuil); ta = min(t.texte(0, 0, l, TITRE, maxi if len(L) == 1 else maxi * .8, BLANC, 0, maxi=larg) for l in L)
    for l in L: y += ta * inter; t.texte(x, y, l, TITRE, ta, coul, a, anc)
    return y


def carte_presse(t, x, y, w, d, taille=40, lignes=4, a=1.):
    L = t.couper("« " + d["titre"] + " »", TEXTE, taille, w - 80, True)
    while len(L) > lignes and taille > 26: taille -= 2; L = t.couper("« " + d["titre"] + " »", TEXTE, taille, w - 80, True)
    h = 104 + len(L) * taille * 1.22 + 14; t.boite(x, y, w, h, 28, CREME, a); t.texte(x + 40, y + 62, d["journal"], MONO, 30, VIOLET, a, gras=True)
    t.bloc(x + 40, y + 70 + taille, "« " + d["titre"] + " »", TEXTE, taille, w - 80, lignes, coul=ENCRE, a=a, gras=True); return h


# ───────────── images ─────────────
def image_soir(d, v, chemin):
    t = Toile(W, 1350); t.logo(64, 98, 60); t.pastille(W - 64, 70, DATE, 30, anc="d")
    t.texte(64, 226, "LE MOT DU SOIR", MONO, 40, NEON, gras=True)
    y = gros(t, 58, 236, d["mot"], W - 128, 210); deux = len(coupe_mot(d["mot"])) > 1
    t.texte(58, y + (160 if deux else 196), pct(d["var24h"]), TITRE, 190, NEON, maxi=600 if deux else W - 128)
    y2 = y + (268 if deux else 300); t.texte(64, y2 - 50, "en 24 heures", TEXTE, 42, BLANC)
    hp = 104 + 3 * 46 + 14; yc = 1350 - 64 - hp
    if v and len(v) > 5: t.courbe(v, 64, y2 + 10, 560, max(110, yc - y2 - 60), ep=10)
    crieur(t, 850, yc + 14, min(.62, (yc - y - (20 if deux else 210)) / 700), 1, 1); carte_presse(t, 64, yc, W - 128, d, 38, 3); t.png(chemin)


def story_duel(a, b, chemin):
    t = Toile(W, 1920); t.logo(64, 300, 60); t.pastille(W - 64, 272, DATE, 30, anc="d")
    t.texte(W / 2, 440, "LE DUEL DU JOUR", MONO, 50, NEON, anc="m", gras=True)
    for d, y, f, c in ((a, 490, VIOLET, BLANC), (b, 830, NEON, ENCRE)):
        t.boite(64, y, W - 128, 290, 44, f); L = coupe_mot(d["mot"], 13); ta = min(t.texte(0, 0, l, TITRE, 130 if len(L) == 1 else 92, c, 0, maxi=W - 220) for l in L)
        y0 = y + (150 if len(L) == 1 else 104) + (ta * .1 if len(L) == 1 else 0)
        for i, l in enumerate(L): t.texte(W / 2, y0 + i * ta, l, TITRE, ta, c, anc="m")
        t.texte(W / 2, y + 256, f"{CATS.get(d['cat'], 'ACTU')} · {mil(d['prix'])} strilli", MONO, 32, c, .85, "m", True)
    t.c.arc(W / 2, 805, 58, 0, 7); t.coul(NUIT); t.c.fill(); t.texte(W / 2, 824, "VS", TITRE, 52, BLANC, anc="m")
    t.bloc(W / 2, 1220, "Lequel montera le plus d’ici ce soir ?", TEXTE, 52, W - 160, 2, anc="m", gras=True)
    crieur(t, 250, 1960, .62, .9, .8); t.bloc(560, 1720, "Résultat ce soir à 19\u00a0h\u00a015", MONO, 34, 420, 2, coul=GRIS); t.png(chemin)


def story_resultat(r, chemin):
    t = Toile(W, 1920); t.logo(64, 300, 60); t.pastille(W - 64, 272, DATE, 30, anc="d"); t.texte(W / 2, 440, "LE RÉSULTAT DU DUEL", MONO, 50, NEON, anc="m", gras=True)
    g, p = r["gagnant"], r["perdant"]; y = gros(t, W / 2, 470, g["mot"], W - 128, 190, anc="m", seuil=13)
    t.texte(W / 2, y + 190, pct(g["evolution"]), TITRE, 180, NEON, anc="m", maxi=W - 128); t.texte(W / 2, y + 250, f"depuis ce matin · {mil(g['de'])} → {mil(g['a'])} strilli", MONO, 32, BLANC, anc="m", gras=True, maxi=W - 128)
    yb = y + 310; t.boite(64, yb, W - 128, 130, 32, BLANC, .10); s = t.texte(104, yb + 82, p["mot"], TITRE, 50, BLANC, maxi=560); t.texte(W - 104, yb + 82, pct(p["evolution"]), TITRE, 50, GRIS, anc="d")
    t.bloc(W / 2, yb + 230, "Tu avais choisi lequel ?", TEXTE, 54, W - 160, 2, anc="m", gras=True); crieur(t, W / 2 - 60, 1990, .66, 1, 1); t.png(chemin)


# ───────────── le vrai écran du jeu ─────────────
def captures(d, autres, cv, dossier):
    try:
        from playwright.sync_api import sync_playwright
        props = [{"t": x["t"], "cat": x["cat"], "prix": x["prix"], "v": x["var24h"], "n": x["mentions"], "rg": 0, "media": x["journal"], "art": x["titre"], "c": cv.get(x["t"]) or []} for x in [d] + autres[:2]]
        with sync_playwright() as p:
            try: b = p.chromium.launch()
            except Exception: b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
            cx = b.new_context(viewport={"width": 390, "height": 760}, device_scale_factor=2.4, is_mobile=True, has_touch=True, locale="fr-FR", timezone_id="Europe/Paris", service_workers="block")
            cx.add_init_script("localStorage.setItem('strillo-equipe','1');sessionStorage.setItem('strillo-pe-props'," + json.dumps(json.dumps({"le": 4e12, "l": props})) + ")")
            cx.route(re.compile(r"accounts\.google|/rpc/noter"), lambda r: r.abort()); pg = cx.new_page()
            pg.goto(SITE + "/jouer.html?equipe=1", wait_until="domcontentloaded", timeout=45000); pg.wait_for_selector("#pe .pe-mot[data-pm]", timeout=20000); pg.wait_for_timeout(900)
            pg.click("#pe .pe-mot[data-pm] >> nth=0"); pg.wait_for_timeout(250); pg.screenshot(path=dossier + "/ecran1.png")
            pg.click("#pe-go"); pg.wait_for_selector("#pe-inv", timeout=5000); pg.wait_for_timeout(300); pg.screenshot(path=dossier + "/ecran2.png")
            z = pg.locator("#pe-inv").bounding_box(); b.close(); return (z["x"] + z["width"] / 2) / 390, (z["y"] + z["height"] / 2) / 390
    except Exception as e: print("Écran du jeu non capturé :", str(e)[:300]); return None


# ───────────── vidéo : 9 s, 1080 × 1920 ─────────────
def doux(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)
def rebond(x): x = max(0., min(1., x)); return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2


def video(d, v, dossier, doigt, fps=30, arrets=None):
    n = 9 * fps; e = [cairo.ImageSurface.create_from_png(f"{dossier}/ecran{i}.png") for i in (1, 2)] if doigt else None
    fond = Toile(W, 1920).surf; v = v if v and len(v) > 5 else [1, 1.02, 1.1, 1.3, 1.9, 2.4]; sortie = f"{dossier}/soir_video.mp4"
    ff = None if arrets else subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x1920", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", sortie + ".tmp.mp4"], stdin=subprocess.PIPE)
    for i in ([int(x * fps) for x in arrets] if arrets else range(n)):
        s = i / fps; t = Toile(W, 1920, True); t.c.set_source_surface(fond); t.c.paint()
        t.logo(64, 250, 56); t.pastille(W - 64, 223, DATE, 28, anc="d")
        crie = .55 + .45 * math.sin(s * 15) if s < 2.2 else .15
        if s < 2.5:      # 1 · le crieur annonce le mot et son chiffre, lisibles dès la première image
            q = doux((s - 2.15) / .35); t.c.save(); t.c.translate(0, -120 * q); a = 1 - q
            crieur(t, W / 2 - 40, 1960 + 700 * q, 1.28, .8 + .2 * math.sin(s * 9), crie, 0 if 1.2 < s < 1.32 else 1, .025 * math.sin(s * 7))
            if a > .02:
                t.c.push_group(); bulle(t, 64, 330, W - 128, 590, 470, 1100); y = gros(t, W / 2, 350, d["mot"], W - 220, 170, ENCRE, "m", seuil=12)
                t.texte(W / 2, y + (900 - y) * .62, pct(d["var24h"]), TITRE, 190, VIOLET, anc="m", maxi=W - 220); t.texte(W / 2, 880, "en 24 heures", TEXTE, 40, ENCRE, anc="m", gras=True); t.c.pop_group_to_source(); t.c.paint_with_alpha(a)
            t.c.restore()
        elif s < 6.8:    # 2 · la courbe monte, le chiffre défile, puis le titre de presse
            a = doux((s - 2.5) / .3) * (1 - doux((s - 6.55) / .25)); t.c.push_group(); t.texte(64, 392, "LE MOT DU SOIR", MONO, 38, NEON, gras=True); y = gros(t, 58, 400, d["mot"], W - 128, 170, seuil=12)
            m = doux((s - 2.6) / 1.9); t.texte(58, y + 180, pct(d["var24h"] * m), TITRE, 170, NEON, maxi=W - 128); t.courbe(v, 64, y + 260, W - 150, 1240 - y - 260, m, 13)
            q = rebond((s - 4.4) / .45) if s > 4.4 else 0
            if q > 0: carte_presse(t, 64, 1310 + (1 - q) * 700, W - 128, d, 46, 4)
            t.c.pop_group_to_source(); t.c.paint_with_alpha(max(a, 0))
        else:            # 3 · le vrai écran du jeu
            q = rebond((s - 6.8) / .45); t.texte(W / 2, 396, "À toi de jouer.", TITRE, 92, BLANC, doux((s - 6.8) / .3), "m")
            if e:
                w = 600; x, y = (W - w) / 2, 440 + (1 - q) * 1400; h = w * e[0].get_height() / e[0].get_width(); t.boite(x - 16, y - 16, w + 32, h + 32, 58, "#0b0912"); t.image(e[0], x, y, w, 44); f = doux((s - 7.55) / .2)
                if f > 0: t.image(e[1], x, y, w, 44, f)
                g = (s - 8.2) / .5
                if 0 < g < 1: t.coul(VIOLET, .55 * (1 - g)); t.c.arc(x + doigt[0] * w, y + doigt[1] * w, 30 + 80 * g, 0, 7); t.c.fill()
                yb = y + h + 60
            else: crieur(t, W / 2 - 40, 1400, 1.1, 1, crie); yb = 1470
            t.boite(W / 2 - 250, min(yb, 1650), 500, 108, 30, NEON, q if q <= 1 else 1); t.texte(W / 2, min(yb, 1650) + 72, "strillo.fr · gratuit", TITRE, 40, ENCRE, anc="m")
        if arrets: t.png(f"{dossier}/arret_{i:03d}.png")
        else: ff.stdin.write(bytes(t.surf.get_data()))
    if ff: ff.stdin.close(); assert ff.wait() == 0; os.replace(sortie + ".tmp.mp4", sortie)


# ───────────── commandes ─────────────
def revue(edition):
    try: r = lire(f"/rest/v1/revues?cle=eq.{PARIS:%Y-%m-%d}-{edition}&select=donnees", None, True); d = r[0]["donnees"]; return [s for s in d["essentiel"]] + [s for x in d["rubriques"] for s in x["sujets"]]
    except Exception: return []


def choisir(L, noms):
    I = {plat(nom(c["titre"])): c for c in lire(SITE + "/cotes.json")["cotes"]}; R = []
    for m in noms:
        c = I.get(plat(m)); b = c and bon({**c, "prix": float(c["prix"])})
        if not b: sys.exit(f"« {m} » : absent du jeu, ou sujet écarté (drame, justice, mot courant)")
        R.append(b)
    return R


def main():
    mode, S, mots = sys.argv[1], sys.argv[2], [m for m in sys.argv[3:] if m.strip()]; os.makedirs(S, exist_ok=True); L = cotes()
    hist = json.load(open(S + "/historique.json")) if os.path.exists(S + "/historique.json") else {}
    cle = f"{PARIS:%Y-%m-%d}"; recents = {m for j, m in hist.items() if (PARIS.date() - datetime.fromisoformat(j).date()).days in range(1, 8)}
    if mode == "duel":
        if len(mots) >= 2: R = choisir(L, mots[:2])
        else:
            ok = {c["titre"]: c for c in L}; R = [b for b in (bon(ok[s["titre"]]) for s in revue("matin") if s["titre"] in ok and (ok[s["titre"]].get("cat") in LEGERS)) if b]
            R += [c for c in candidats(L) if c["mot"] not in [r["mot"] for r in R]]
        A = R[0]; X = [r for r in R[1:] if not meme(r, A)]; B = next((r for r in X if r["cat"] != A["cat"]), X[0])
        story_duel(A, B, S + "/duel_story.png"); json.dump({"jour": cle, "a": A, "b": B, "autres": [[r["mot"], r["cat"], r["titre"]] for r in R if r not in (A, B)]}, open(S + "/duel.json", "w"), ensure_ascii=False, indent=1)
        print("RAPPORT-DEBUT"); print(open(S + "/duel.json").read()); print("RAPPORT-FIN"); return
    R = candidats(L, recents); d = choisir(L, mots[:1])[0] if mots else R[0]; autres = [r for r in R if r["mot"] != d["mot"]]
    cv = courbes([d["t"]] + [x["t"] for x in autres[:2]]); v = cv[d["t"]]
    if v: v.append(d["prix"])
    image_soir(d, v, S + "/soir_image.png"); video(d, v, S, captures(d, autres, cv, S)); res = None
    if os.path.exists(S + "/duel.json"):
        q = json.load(open(S + "/duel.json")); I = {c["titre"]: float(c["prix"]) for c in lire(SITE + "/cotes.json")["cotes"] if c.get("prix")}
        if q["jour"] == cle and all(q[k]["t"] in I for k in "ab"):
            X = sorted(({"mot": q[k]["mot"], "de": q[k]["prix"], "a": I[q[k]["t"]], "evolution": I[q[k]["t"]] / q[k]["prix"] - 1} for k in "ab"), key=lambda x: -x["evolution"])
            res = {"gagnant": X[0], "perdant": X[1]}; story_resultat(res, S + "/resultat_story.png")
    hist[cle] = d["mot"]; json.dump(dict(sorted(hist.items())[-60:]), open(S + "/historique.json", "w"), ensure_ascii=False, indent=1)
    json.dump({"jour": cle, "mot": d, "duel": res, "autres": autres}, open(S + "/soir.json", "w"), ensure_ascii=False, indent=1)
    print("RAPPORT-DEBUT"); print(open(S + "/soir.json").read()); print("RAPPORT-FIN")


if __name__ == "__main__": main()
