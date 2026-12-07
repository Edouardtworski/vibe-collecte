"""Étude ponctuelle (6/12, demande d'Eddy : « fais un comparatif maintenant »). Lit seulement, n'écrit rien.
Pour chaque sujet tendance (Wikipédia FR sur 30 jours, Google Trends en direct depuis le 5/12 au soir) qui correspond à un mot
coté : heure d'arrivée dans la tendance, heure du pic de presse (articles collectés), heure où le cours STRILLO décolle, et
pour les 400 mots relevés, heure où les recherches Google décollent. Rapport imprimé entre RAPPORT-DEBUT et RAPPORT-FIN."""
import os, re, sys, statistics, time, unicodedata, urllib.parse
from collections import defaultdict
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase, norm  # noqa: E402

sb = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
H = timedelta(hours=1)
MAX = int(os.environ.get("MAX_EVENEMENTS", "350"))
T1 = int(os.environ.get("MINUTES_1", "45")) * 60   # partie 1 (arrivées en tendance)
T2 = int(os.environ.get("MINUTES_2", "55")) * 60   # fin de la partie 2 (courbes Google), depuis le début
PAUSE = float(os.environ.get("PAUSE", "0.5"))       # pause entre deux lectures de la presse (ménager la base du jeu)


def dt(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def heure(d):
    return d.replace(minute=0, second=0, microsecond=0)


def tout(chemin):
    """lecture par « id suivant » ou par pages courtes (tables sans id : offset sur de petites tables seulement)"""
    out, o = [], 0
    while True:
        page = sb.appel("GET", f"{chemin}&limit=1000&offset={o}") or []
        out += page; o += 1000
        if len(page) < 1000:
            return out


def cle_sujet(s):
    s = re.sub(r"\([^)]*\)", " ", s.replace("_", " "))
    return norm(s)


# ── sujets tendance ──
tend = tout("/rest/v1/tendances?select=source,sujet,cle,premier,rang,vus&order=id")
print(f"{len(tend)} sujets tendance lus", {s: sum(1 for t in tend if t['source'] == s) for s in {t['source'] for t in tend}})

# ── mots cotés ──
mots = tout("/rest/v1/titres?select=titre,expressions,cat,sensible&statut=eq.actif&order=titre")
print(f"{len(mots)} mots actifs")
par_expr = {}
for m in mots:
    for e in m["expressions"] or []:
        par_expr.setdefault(" " + e.strip() + " ", m)


def trouver(cle):
    if cle in par_expr:
        return par_expr[cle]
    mots_cle = cle.split()
    if not mots_cle:
        return None      # sujet vide après nettoyage (ex. titre fait seulement de parenthèses)
    if len(mots_cle) <= 4:
        # nom de famille ou expression de plusieurs mots contenue dans le titre de la page (ex. « charlie kirk » → KIRK)
        for e, m in par_expr.items():
            n = e.split()
            if (len(n) >= 2 and e in cle) or (len(n) == 1 and len(n[0]) >= 6 and mots_cle[-1] == n[0] and len(mots_cle) <= 3):
                return m
    return None


debut_histo = min((dt(t["premier"]) for t in tend if t["source"] == "wikipedia"), default=None)
evts, inconnus = [], []
for t in tend:
    if t["source"] not in ("wikipedia", "google"):
        continue
    m = trouver(cle_sujet(t["sujet"]))
    p = dt(t["premier"])
    if not m:
        inconnus.append(t); continue
    # Wikipédia : on écarte les pages déjà dans le top 50 au tout début de l'historique (pas de « date d'arrivée »)
    if t["source"] == "wikipedia" and debut_histo and p < debut_histo + timedelta(days=2):
        continue
    if p > datetime.now(timezone.utc) - timedelta(hours=6):
        continue                      # trop récent pour voir la suite
    evts.append({"src": t["source"], "sujet": t["sujet"], "mot": m["titre"], "exprs": m["expressions"] or [], "t": heure(p),
                 "sensible": m.get("sensible")})
print(f"{len(evts)} arrivées en tendance rattachées à un mot coté ; {len(inconnus)} sujets sans mot coté")
evts.sort(key=lambda e: e["t"])
evts = evts[-MAX:]

# ── courbes Google des mots cotés : lues dans le fichier fait par archiver_courbes.py (7/12 : la lecture de la table triée
# par heure a bloqué les cours du jeu ; la base n'est plus lue pour ces courbes) ──
gc = defaultdict(dict)
fichier = os.environ.get("COURBES_FICHIER", "")
if fichier and os.path.exists(fichier):
    import gzip
    with gzip.open(fichier, "rt", encoding="utf-8") as f:
        for ligne in f:
            src, titre_c, h_c, val = ligne.rstrip("\n").split("\t")
            if src == "google":
                gc[titre_c][heure(dt(h_c))] = int(val)
else:
    print("Pas de fichier de courbes Google (COURBES_FICHIER) : partie 2 sautée")
print(f"courbes Google : {len(gc)} mots")


def courbe_strillo(titre):
    pts = {}
    q = urllib.parse.quote(titre)
    for c in sb.appel("GET", f"/rest/v1/courbes?titre=eq.{q}&mois=gte.2026-10-01&select=mois,pas,v") or []:
        base = datetime.fromisoformat(c["mois"]).replace(tzinfo=timezone.utc)
        pas = c["pas"] or 1
        for i, x in enumerate(c["v"] or []):
            if x is not None:
                pts[base + timedelta(hours=i * pas)] = x / 10
    return pts


def presse_heures(exprs, a, b):
    """nombre de sites différents par heure citant le mot entre a et b (lecture par id suivant)"""
    sites = defaultdict(set)
    for e in exprs[:4]:
        motif = urllib.parse.quote("*" + " " + e.strip() + " " + "*")
        dernier = 0
        for _ in range(15):
            page = sb.appel("GET", f"/rest/v1/presse?select=id,lot,source&texte=like.{motif}"
                                   f"&lot=gte.{urllib.parse.quote(a.isoformat())}&lot=lt.{urllib.parse.quote(b.isoformat())}"
                                   f"&id=gt.{dernier}&order=id&limit=1000", essais=2) or []
            time.sleep(PAUSE)
            for r in page:
                sites[heure(dt(r["lot"]))].add(r["source"])
            if len(page) < 1000:
                break
            dernier = page[-1]["id"]
    return {h: len(s) for h, s in sites.items()}


def depart(serie, t, seuil_rel, plancher, pas_h=1):
    """première heure de [t-48 h, t+48 h] où la série dépasse max(plancher, seuil_rel × niveau habituel de [t-7 j, t-2 j])"""
    avant = [v for h, v in serie.items() if t - timedelta(days=7) <= h < t - timedelta(days=2)]
    base = statistics.median(avant) if avant else 0
    seuil = max(plancher, seuil_rel * base)
    for k in range(-48, 49, pas_h):
        h = t + k * H
        if serie.get(h, 0) >= seuil:
            return h
    return None


res = []
t0 = time.time()
for i, e in enumerate(evts):
    if time.time() - t0 > T1:
        print(f"arrêt partie 1 : {T1 // 60} min"); break
    t = e["t"]
    try:
        pr = presse_heures(e["exprs"], t - timedelta(days=7), t + timedelta(days=2))
        cs = courbe_strillo(e["mot"])
    except Exception as x:
        print("  erreur", e["mot"], x); continue
    # presse : pic = heure avec au moins 3 sites et 3 fois l'habitude ; cours : +30 % sur l'habitude ; Google : 50/100 et 3 fois l'habitude
    tp = depart(pr, t, 3, 3)
    ts = depart(cs, t, 1.3, 0)
    tg = depart(gc[e["mot"]], t, 3, 50) if e["mot"] in gc else None
    res.append({**e, "tp": tp, "ts": ts, "tg": tg})
    if i % 25 == 0:
        print(f"  {i}/{len(evts)} ({time.time() - t0:.0f} s)")


def ecart(a, b):
    return None if a is None or b is None else (a - b).total_seconds() / 3600


def resume(nom, xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return f"{nom} : aucun cas"
    av = sum(1 for x in xs if x < 0); eg = sum(1 for x in xs if x == 0); ap = sum(1 for x in xs if x > 0)
    return (f"{nom} : {len(xs)} cas · médiane {statistics.median(xs):+.0f} h · "
            f"avant {av} ({100 * av // len(xs)} %) · même heure {eg} · après {ap} ({100 * ap // len(xs)} %)")


print("RAPPORT-DEBUT")
for src in ("wikipedia", "google"):
    r = [x for x in res if x["src"] == src]
    print(f"\n=== {src.upper()} : {len(r)} arrivées en tendance rattachées à un mot coté ===")
    print(resume("Pic de presse − arrivée en tendance (négatif = la presse avant)", [ecart(x["tp"], x["t"]) for x in r]))
    print(resume("Décollage du cours STRILLO − arrivée en tendance", [ecart(x["ts"], x["t"]) for x in r]))
    print(resume("Décollage du cours STRILLO − pic de presse", [ecart(x["ts"], x["tp"]) for x in r]))
    print(resume("Recherches Google − arrivée en tendance", [ecart(x["tg"], x["t"]) for x in r]))
    print(resume("Décollage du cours STRILLO − recherches Google", [ecart(x["ts"], x["tg"]) for x in r]))
    sans_p = sum(1 for x in r if x["tp"] is None); sans_s = sum(1 for x in r if x["ts"] is None)
    print(f"Sans pic de presse visible : {sans_p} ; sans décollage du cours : {sans_s}")
    print("Exemples (heure de Paris = UTC + 1) : sujet → mot | tendance | presse | cours | Google")
    f = lambda d: d.strftime("%d/%m %Hh") if d else "—"
    ex = sorted(r, key=lambda x: (x["tp"] is None, -(ecart(x["tp"], x["t"]) or 0)))
    for x in ex[:25]:
        print(f"  {x['sujet'][:40]} → {x['mot']} | {f(x['t'])} | {f(x['tp'])} | {f(x['ts'])} | {f(x['tg'])}"
              + (" (sensible)" if x["sensible"] else ""))

# 2) les 400 mots relevés sur Google : décollage des recherches vs presse vs cours, sur leur plus gros pic de presse
print("\n=== GOOGLE (courbes de recherche des mots cotés) : plus gros pic de presse de chaque mot ===")
r2 = []
for titre, serie in list(gc.items()):
    if time.time() - t0 > T2:
        print(f"arrêt partie 2 : {T2 // 60} min"); break
    m = next((m for m in mots if m["titre"] == titre), None)
    if not m or not serie:
        continue
    debut, fin = min(serie), max(serie)
    try:
        pr = presse_heures(m["expressions"] or [], debut, fin + H)
        cs = courbe_strillo(titre)
    except Exception:
        continue
    if not pr:
        continue
    pic = max(pr, key=pr.get)
    if pic < debut + timedelta(days=7):
        continue
    tp = depart(pr, pic, 3, 3); tg = depart(serie, pic, 3, 50); ts = depart(cs, pic, 1.3, 0)
    r2.append({"mot": titre, "pic": pic, "tp": tp, "tg": tg, "ts": ts})
print(f"{len(r2)} mots")
print(resume("Recherches Google − pic de presse (négatif = Google avant)", [ecart(x["tg"], x["tp"]) for x in r2]))
print(resume("Décollage du cours STRILLO − pic de presse", [ecart(x["ts"], x["tp"]) for x in r2]))
print(resume("Décollage du cours STRILLO − recherches Google", [ecart(x["ts"], x["tg"]) for x in r2]))
f = lambda d: d.strftime("%d/%m %Hh") if d else "—"
for x in sorted(r2, key=lambda x: ecart(x["tg"], x["tp"]) if ecart(x["tg"], x["tp"]) is not None else 99)[:20]:
    print(f"  {x['mot']} | presse {f(x['tp'])} | Google {f(x['tg'])} | cours {f(x['ts'])}")

# 3) tendances sans mot coté
print("\n=== Sujets tendance sans mot coté (les plus hauts) ===")
for src in ("wikipedia", "google"):
    l = sorted([t for t in inconnus if t["source"] == src], key=lambda t: (t["rang"] or 99, -(t["vus"] or 0)))
    print(f"{src} : {len(l)} sujets ; exemples : " + ", ".join(t["sujet"] for t in l[:40]))
print("RAPPORT-FIN")
