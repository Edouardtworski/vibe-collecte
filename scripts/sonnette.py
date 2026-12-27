#!/usr/bin/env python3
"""Veille internationale — la « sonnette » (23/12/2026, décision d'Eddy « A », cas Clint Eastwood).

But : qu'une personnalité connue soit déjà dans le jeu quand une info part de l'étranger (nuit du 22 au 23/12 : alerte du
New York Times à 2 h 39, premiers articles français à 2 h 51). Les comptes officiels (Bluesky) des grands médias du monde
et le flux de la BBC sont lus toutes les 5 minutes. Un nom de personnalité connue, absent du jeu, qui fait leurs titres
(une « alerte » d'un média, ou le même nom chez 2 médias en 3 h) → il entre dans le jeu tout de suite, par coter_auto,
à son vrai cours (calculé sur la presse française du dernier mois, comme tout mot).

CES ARTICLES NE COMPTENT JAMAIS DANS LES COURS : rien n'est écrit dans `presse` ni dans la release `rss`. Seul le nom
passe ; le cours ne bouge que quand la presse française en parle.

ALLUMÉE le 27/12/2026 avec des règles plus strictes (décision d'Eddy) : page française lue au moins VUES_MIN = 300 fois
par jour, et 2 médias de groupes différents (GROUPES). ÉTUDE en parallèle, une semaine : un nom que seules les anciennes
règles auraient pris (VUES_ETUDE = 100 lectures, 2 médias quelconques) est noté dans « etude », jamais ajouté.
ACTIVE = False : retour à l'essai à blanc, rien n'est ajouté.

Garde-fous : seulement des personnalités déjà connues (personnalites.py : page Wikipédia de plus de 30 jours, vraie
personne) et connues en France (page Wikipédia française lue au moins VUES_MIN fois par jour) ; jamais un nom cité avec
des mots de fait divers ou de justice ; PAR_JOUR noms par jour au plus ; un nom déjà dans le jeu, en attente, retiré ou en
liste noire n'est jamais ajouté (coter_auto le refuse).

  sonnette.py 340                     veille : un relevé toutes les 5 minutes pendant 340 minutes (sonnette.yml)
  sonnette.py simuler 72 [nom]        rejoue les publications des 72 dernières heures, sans rien écrire : ce qui aurait
                                      sonné, et quand ; « nom » = détail pour un nom, même déjà dans le jeu

Secrets : SUPABASE_URL, SUPABASE_SERVICE_KEY (dernier contrôle dans la base, puis ajout quand la sonnette est allumée).
"""
import concurrent.futures as cf
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase, norm                 # noqa: E402
import personnalites as P                         # noqa: E402

ACTIVE = True                   # False = essai à blanc : rien n'est ajouté au jeu
PAS = 300                       # un relevé toutes les 5 minutes
FENETRE = timedelta(hours=3)    # publications prises en compte
MEDIAS_MIN = 2                  # même nom chez au moins 2 médias dans la fenêtre (ou une « alerte » d'un seul)
VUES_MIN = 300                  # page Wikipédia française : vues par jour (médiane sur 30 jours) = « connue en France »
VUES_ETUDE = 100                # ancien seuil : entre les deux, le nom est noté pour l'étude, pas ajouté
GROUPES = {"Deadline": "Penske", "Hollywood Reporter": "Penske"}   # presse de cinéma, même groupe : un seul média
DRAME_MAX = 0.25                # part des publications avec des mots de fait divers ou de justice
PAR_JOUR = 10                   # noms par jour au plus
RELEASE, DOSSIER = "sonnette", "sonnette_dl"
JEU_URLS = ("https://strillo.fr/cotes.json", "https://edouardtworski.github.io/vibe-collecte/cotes.json")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"

# Comptes officiels Bluesky (API publique, sans compte, comme pour l'AFP et 9 journaux français) : vérifiés le 23/12.
COMPTES = {
    "New York Times": "nytimes.com", "Associated Press": "apnews.com", "Reuters": "reuters.com", "CNN": "cnn.com",
    "The Guardian": "theguardian.com", "Washington Post": "washingtonpost.com", "NBC News": "nbcnews.com",
    "Los Angeles Times": "latimes.com", "NPR": "npr.org", "Al Jazeera": "aljazeera.com",
    "Bloomberg": "bloomberg.com", "Financial Times": "financialtimes.com", "Wall Street Journal": "wsj.com",
    "Deadline": "deadline.com", "Hollywood Reporter": "thr.com", "Rolling Stone": "rollingstone.com",
    "People": "people.com", "Billboard": "billboard.com", "The Athletic": "theathletic.com",
    "The Verge": "theverge.com", "TechCrunch": "techcrunch.com",
}
# La BBC n'a pas de compte officiel : ses flux RSS publics
FLUX = {"BBC News": ["https://feeds.bbci.co.uk/news/rss.xml", "https://feeds.bbci.co.uk/news/world/rss.xml"]}
BSKY = "https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed?filter=posts_no_replies&limit=100&actor="

# ───── repérage des noms dans un texte en anglais ─────
URL = re.compile(r"(?:https?://)?(?:[\w-]+\.)+[a-z]{2,}(?:/\S*)?")
MOT = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ'’\-]*\.?")
SEP = re.compile(r"[:;,!?«»()\[\]\"“”…/|\n•·]|\s[-–—]+\s|—|\d[\d.,]*")
ALERTE = re.compile(r"^\W*(?:breaking(?:\s+news)?|just\s+in|developing)\b", re.I)
ABREV = set("jr sr st dr mr mrs ms gov sen rep gen lt col capt prof rev sgt maj adm cmdr hon mt ft vs".split())
PARTICULES = set("de da del della di du van von der den bin ibn al el la le dos das y".split())
SUFFIXES = {"jr", "sr"}
ROMAIN = re.compile(r"^[IVX]{1,5}$")
# Mots qui ne font jamais partie d'un nom (début de phrase, jours, mois, mots de une) : toujours retirés en tête et en queue
DUR = set("""the a an in on at by for with without from to of off over under into onto after before during since until while
when where why how what who whom whose which that this these those there here then than as if so but and or nor yet not no
yes it its he she they we you his her their our your my him them us me is are was were be been being am do does did has
have had would could might must shall should new old more most less least some many much few all both each every any other
another such only just also even still again now today tonight tomorrow yesterday monday tuesday wednesday thursday friday
saturday sunday january february march april june july august september october november december breaking news live watch
read opinion analysis exclusive update updated developing listen photos photo video podcast review commentary editorial
explainer one two three four five six seven eight nine ten first second third last next top big best worst inside meet see
look meanwhile however despite amid among according although because once whether dies died dead says said wins
gets sets hits joins leaves quits resigns returns announces reveals talks signs slams faces makes takes calls names
named remembered mourns honors pays opens closes launches unveils confirms denies warns urges vows seeks wants plans
moves heads leads beats tops reaches""".split())
# Titres, métiers, nationalités, et quelques mots qui sont aussi des prénoms ou des noms (Will Smith, Stephen King) :
# retirés en tête seulement s'il reste ensuite un nom complet
DOUX = set("""former ex late president vice prime minister chancellor king queen prince princess duke duchess pope cardinal
bishop archbishop rabbi imam sir dame lord lady dr mr mrs ms miss gov governor sen senator rep representative congressman
congresswoman judge justice chief secretary general gen col colonel lt lieutenant capt captain sgt sergeant admiral commander
coach manager owner actor actress singer rapper director filmmaker author writer novelist comedian musician guitarist drummer
star superstar legend icon ceo cfo founder cofounder billionaire mayor speaker leader sheriff attorney prosecutor officer
ambassador commissioner chairman chairwoman chair professor prof saint st sister brother father mother deputy minority
majority candidate nominee incumbent democrat democratic republican liberal conservative labour tory gop tv radio host anchor
reporter journalist editor producer designer model athlete quarterback goalkeeper striker midfielder defender forward pitcher
receiver champion olympian veteran rookie teammate rival fellow longtime oscar grammy emmy nobel hollywood broadway will may
can american british english scottish welsh irish french german italian spanish portuguese dutch belgian swiss austrian
swedish norwegian danish finnish polish czech hungarian romanian bulgarian greek turkish russian ukrainian belarusian
georgian armenian israeli palestinian lebanese syrian iraqi iranian saudi egyptian moroccan algerian tunisian libyan nigerian
kenyan ethiopian somali sudanese chinese japanese korean indian pakistani bangladeshi afghan thai vietnamese indonesian
filipino philippine australian canadian mexican brazilian argentine argentinian colombian venezuelan chilean peruvian cuban
european asian african latin arab muslim jewish christian catholic north south east west""".split())
# dernier mot qui signale autre chose qu'une personne (lieu, organisation, événement) : on n'interroge pas Wikipédia
PAS_UN_NOM = set("""inc corp co ltd llc group company bank university college school hospital court party house senate
congress parliament committee commission council agency department ministry administration government police army navy
force forces city county state states island islands river lake mountain mountains park street avenue road airport station
stadium arena center centre museum theater theatre church cathedral temple festival awards award prize cup bowl league
championship championships games open tour series show day week month year season act bill law treaty accord agreement
summit conference foundation institute association union federation club team times post journal news press media network
studios pictures records entertainment airlines airways motors energy pharma labs technologies systems""".split())

# mots de fait divers, de violence ou de justice (un nom cité avec eux n'entre pas par la sonnette) ; les mots de mort
# naturelle (dies, died, death) n'y sont pas : la mort d'une personnalité connue n'est pas un fait divers
DRAME = re.compile(
    r"\b(?:kill(?:ed|s|ing|er|ers)?|murder(?:ed|s|er)?|homicide|manslaughter|slain|stabb(?:ed|ing)|shot dead|fatally shot|"
    r"was shot|were shot|shooting|shooter|gunman|gunfire|massacre|bomb(?:ing|ings|ed|er)?|terror(?:ist|ists|ism)?|hostages?|"
    r"kidnapp(?:ed|ing)|abduct(?:ed|ion)|rap(?:e|ed|ist)|sexual(?:ly)? (?:assault|abuse|misconduct|harassment)|assault(?:ed)?|"
    r"abus(?:e|ed|er|ing)|molest\w*|traffick\w*|arrest(?:ed|s)?|indict(?:ed|ment)|charged|convict(?:ed|ion)|guilty|"
    r"sentenc(?:ed|ing)|trial|jail(?:ed)?|prison|imprisoned|detained|custody|suspect(?:ed|s)?|accused|allegations?|"
    r"alleged(?:ly)?|lawsuit|sued|sues|fraud|scam|cartel|overdose|suicide|found dead|victims?|execution|executed|"
    r"extradit\w+|fugitive|manhunt|crash(?:ed|es)?|accident|drown(?:ed|ing)|missing|war crimes?|genocide)\b", re.I)
NATUREL = re.compile(r"\bheart attack\b|\bcardiac arrest\b|\bclinical trials?\b|\btime trials?\b", re.I)


PETITS = set("a an the and but or nor for so yet at by in of on to up as is it vs via per with from into over amid than".split())


def titre_a_majuscules(t):
    """Titre à l'américaine, « Chaque Mot En Majuscule » : les noms ne s'y distinguent pas, on ne le lit pas.
    Dans une phrase normale, même pleine de noms, il reste un mot sans majuscule autre que les petits mots (le verbe…)."""
    mots = [w.rstrip(".'’-") for w in MOT.findall(t)]
    mots = [w for w in mots if len(w) >= 3 or w.lower() in PETITS]
    return len(mots) >= 4 and not any(w[0].islower() and w.lower() not in PETITS for w in mots)


def _bas(w):
    return w.rstrip(".").lower()


def _pleins(suite):
    """Mots qui comptent dans un nom : ni particule, ni Jr / Sr, ni initiale."""
    return [w for w in suite if _bas(w) not in PARTICULES and _bas(w) not in SUFFIXES and len(w.rstrip(".")) > 1]


def noms(texte):
    """Noms de personnes possibles dans un texte en anglais : suites de 2 ou 3 mots à majuscule (particules, initiales,
    Jr et chiffres romains acceptés), sans titre ni mot de début de phrase. Une suite ne traverse jamais une ponctuation."""
    if not texte or titre_a_majuscules(texte):
        return set()
    t = re.sub(r"['’]s\b", "", URL.sub(" | ", texte))
    out = set()
    for seg in SEP.split(t):
        toks = [w.rstrip("'’-") if not w.endswith(".") else w[:-1].rstrip("'’-") + "." for w in MOT.findall(seg)]
        toks = [w for w in toks if w.strip(".")]
        i, n = 0, len(toks)
        while i < n:
            if not toks[i][0].isupper():
                i += 1
                continue
            suite, j = [], i
            while j < n:
                w = toks[j]
                b = _bas(w)
                if w[0].isupper():
                    if w.isupper() and len(b) > 1 and not ROMAIN.match(b.upper()) and suite:
                        break                                             # un sigle (« CEO », « FBI ») coupe la suite
                    suite.append(w if len(b) == 1 else w.rstrip("."))     # une initiale garde son point (« F. »)
                    j += 1
                    if w.endswith(".") and len(b) > 1 and b not in ABREV:
                        break                                             # fin de phrase
                elif b in PARTICULES and suite:
                    k = j                                                 # une ou deux particules, puis une majuscule
                    while k < n and k - j < 2 and _bas(toks[k]) in PARTICULES and not toks[k][0].isupper():
                        k += 1
                    if k < n and toks[k][0].isupper() and k > j:
                        suite += toks[j:k]
                        j = k
                    else:
                        break
                else:
                    break
            i = max(j, i + 1)

            def creux(w):                             # début de phrase, initiale seule, sigle (« US », « FBI »)
                return _bas(w) in DUR or len(w.rstrip(".")) == 1 or (w.isupper() and not ROMAIN.match(w))
            while suite and (creux(suite[0]) or _bas(suite[0]) in PARTICULES):
                suite.pop(0)
            while suite and (creux(suite[-1]) or _bas(suite[-1]) in PARTICULES):
                suite.pop()
            while len(suite) > 2 and _bas(suite[0]) in DOUX and len(_pleins(suite[1:])) >= 2:
                suite.pop(0)                          # « President Ferdinand Marcos » → Ferdinand Marcos ; « Will Smith » reste
                while suite and creux(suite[0]):
                    suite.pop(0)
            if len(_pleins(suite)) > 3:               # « UnitedHealthcare Chief Brian Thompson » → ce qui suit le titre
                for k in range(len(suite) - 1, -1, -1):
                    if _bas(suite[k]) in DOUX and 2 <= len(_pleins(suite[k + 1:])) <= 3:
                        suite = suite[k + 1:]
                        break
            pleins = _pleins(suite)
            if not (2 <= len(pleins) <= 3) or len(suite) > 5 or _bas(suite[-1]) in PAS_UN_NOM:
                continue
            if any(_bas(w) in DUR for w in suite):
                continue                              # un mot de phrase au milieu : pas un nom
            out.add(" ".join(suite))
    return out


def lire(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json, */*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def publications(compte, depuis, pages=1):
    """Publications d'un compte Bluesky depuis `depuis` (sans réponses ni partages) : [(quand, texte, titre de la carte)]."""
    out, curseur = [], ""
    for _ in range(pages):
        d = json.loads(lire(BSKY + compte + (f"&cursor={urllib.parse.quote(curseur)}" if curseur else "")))
        fini = False
        for f in d.get("feed", []):
            if f.get("reason"):
                continue
            post = f.get("post") or {}
            rec = post.get("record") or {}
            try:
                q = datetime.fromisoformat((rec.get("createdAt") or "").replace("Z", "+00:00"))
            except ValueError:
                continue
            if q.tzinfo is None:
                q = q.replace(tzinfo=timezone.utc)
            if q < depuis:
                fini = True
                continue
            emb = post.get("embed") or {}
            ext = emb.get("external") or (emb.get("media") or {}).get("external") or {}
            out.append((q, rec.get("text") or "", ext.get("title") or ""))
        curseur = d.get("cursor") or ""
        if fini or not curseur:
            break
        time.sleep(0.3)
    return out


def flux(urls, depuis):
    """Titres d'un flux RSS depuis `depuis` : [(quand, titre, '')]."""
    from etude_rss import items
    out, vus = [], set()
    for u in urls:
        for it in items(lire(u)):
            if not it.get("pub") or it["titre"] in vus:
                continue
            q = datetime.fromisoformat(it["pub"])
            if q.tzinfo is None:
                q = q.replace(tzinfo=timezone.utc)
            if q >= depuis:
                vus.add(it["titre"])
                out.append((q, it["titre"], ""))
    return out


def relever(depuis, pages=1):
    """Toutes les publications depuis `depuis` → ([{media, quand, noms, alerte, drame}], [médias en panne])."""
    def un(media):
        try:
            brut = publications(COMPTES[media], depuis, pages) if media in COMPTES else flux(FLUX[media], depuis)
            return media, brut, None
        except Exception as e:
            return media, [], f"{media} : {str(e)[:80]}"
    pubs, ko = [], []
    with cf.ThreadPoolExecutor(6) as ex:
        for media, brut, err in ex.map(un, list(COMPTES) + list(FLUX)):
            if err:
                ko.append(err)
            for q, texte, titre in brut:
                n = noms(texte) | (noms(titre) if titre and titre.strip() != texte.strip() else set())
                if n:
                    pubs.append({"media": media, "quand": q, "noms": n, "alerte": bool(ALERTE.match(texte)),
                                 "drame": bool(DRAME.search(NATUREL.sub(" ", texte + " . " + titre)))})
    pubs.sort(key=lambda p: p["quand"])
    return pubs, ko


# ───── le jeu : mots déjà présents ─────
class Jeu:
    """Titres des mots du jeu, lus dans le fichier publié avec la page (aucune lecture de la base)."""

    def __init__(self):
        self.titres, self.lu = None, 0

    def rafraichir(self):
        if self.titres is not None and time.time() - self.lu < 1800:
            return
        for u in JEU_URLS:
            try:
                d = json.loads(lire(u + "?" + str(int(time.time())), timeout=40))
                t = [norm(c["titre"].lstrip("$")) for c in d.get("cotes", []) if c.get("titre")]
                if len(t) > 1000:
                    self.titres, self.lu = t, time.time()
                    return
            except Exception as e:
                print(f"  mots du jeu illisibles ({u}) : {str(e)[:80]}", flush=True)

    def deja(self, cle):
        """Même règle que coter_auto, sur les titres : un mot du jeu contient le nom, ou le nom le contient."""
        return any(e in cle or cle in e for e in self.titres)


def dans_la_base(sb, nom):
    """Dernier contrôle (quelques lignes lues) : un mot en attente ou retiré, un synonyme, la liste noire.
    → 'existe', 'liste_noire' ou None."""
    cle = norm(nom)
    dernier = cle.split()[-1]
    q = urllib.parse.quote("*" + dernier + "*")
    for m in sb.appel("GET", f"/rest/v1/titres?select=titre,expressions&titre=ilike.{q}&limit=60") or []:
        for e in m.get("expressions") or []:
            if e.strip() and (e in cle or cle in e):
                return "existe"
    for b in sb.appel("GET", f"/rest/v1/liste_noire?select=expression&expression=ilike.{q}&limit=60") or []:
        e = b["expression"].strip()
        if e and (e in cle.strip() or cle.strip() in e):
            return "liste_noire"
    return None


# ───── jugement d'un nom ─────
DUREE_H = {"existe": 48, "inconnu": 168, "pas_personne": 168, "peu_connu": 168, "drame": 24, "liste_noire": 168,
           "plafond": 6, "sonne": 720, "etude": 24}


def empreinte(cle):
    return hashlib.sha1(cle.encode()).hexdigest()[:16]


def iso(t):
    return t.astimezone(timezone.utc).isoformat(timespec="seconds")


def sonneries_du_jour(etat, maintenant):
    j = iso(maintenant)[:10]
    return sum(1 for s in etat["journal"] if s["quand"][:10] == j)


def juger(cle, c, maintenant, etat, jeu, sb):
    """→ (verdict, info). Verdicts : existe, inconnu, pas_personne, peu_connu, drame, liste_noire, plafond, panne, sonne."""
    if jeu.deja(cle):
        return "existe", {}
    try:
        f = P.fiche(c["nom"], "en")
        r = P.raison(f)
        if r:
            return ("pas_personne" if r == "pas une personne" else "inconnu"), {}
        if f["qid"] in etat["qids"]:
            return "existe", {}                       # même personne déjà sonnée sous une autre forme du nom
        nom = P.nom_fr(f)
        if not nom:
            return "peu_connu", {"nom": c["nom"].upper(), "vues": 0, "langues": f["langues"]}
        if len(nom) > 30 or len(norm(nom).split()) > 5:
            return "inconnu", {}
        if jeu.deja(norm(nom)):
            return "existe", {}
        info = {"nom": nom.upper(), "wiki": f["fr"], "vues": P.vues(f["fr"]), "langues": f["langues"], "qid": f["qid"]}
    except P.Panne as e:
        print(f"  Wikipédia injoignable ({e}) : nom revu au prochain relevé", flush=True)
        return "panne", {}
    if info["vues"] < VUES_ETUDE:
        return "peu_connu", info
    if c["n"] and c["d"] / c["n"] >= DRAME_MAX:
        return "drame", {}
    if sonneries_du_jour(etat, maintenant) >= PAR_JOUR:
        return "plafond", info
    if sb is not None:
        try:
            e = dans_la_base(sb, nom)
        except Exception as ex:
            print(f"  contrôle dans la base impossible ({str(ex)[:80]}) : nom revu au prochain relevé", flush=True)
            return "panne", {}
        if e:
            return e, info
    return "sonne", info


def ajouter_au_jeu(sb, nom):
    """Sonnette allumée : le nom entre dans le jeu par coter_auto (mêmes refus que pour tout mot). Une personnalité connue
    n'est pas une « personne privée possible », et sa mort n'est pas un fait divers (règle « décès »). → état final."""
    from decouverte import coter, ouvrir_deces
    etat_mot, t = coter(sb, nom, forcer=True)
    if etat_mot == "attente" and t:
        filtre = "/rest/v1/titres?titre=eq." + urllib.parse.quote(t)
        motif = ((sb.appel("GET", filtre + "&select=motif") or [{}])[0].get("motif") or "")
        if motif.startswith(("Personne privée", "Aucun article")):
            sb.appel("PATCH", filtre, {"statut": "actif", "motif": None}, prefer="return=minimal")
            sb.appel("POST", "/rest/v1/rpc/avancer_titre", {"t": t})
            etat_mot = "actif"
        elif "drame" in motif and ouvrir_deces(sb, t):
            etat_mot = "actif"
    return etat_mot or "erreur"


def completer_medias(connus, nouveaux, maxi=12):
    """Liste des médias d'une sonnerie, complétée aux relevés suivants. 26/12 : la liste était REMPLACÉE par les médias
    de la fenêtre en cours, donc le journal ne montrait plus ceux qui avaient déclenché la sonnerie (LÉON XIV sonné par
    NPR et Associated Press, affiché « New York Times, Washington Post »). On garde chaque média avec sa première
    publication (et « alerte » s'il en a publié une), les plus anciens d'abord, `maxi` au plus."""
    tous = {m[0]: list(m) for m in connus}
    for nom, quand, alerte in nouveaux:
        a = tous.get(nom)
        tous[nom] = [nom, min(a[1], quand), bool(a[2] or alerte)] if a else [nom, quand, bool(alerte)]
    return sorted(tous.values(), key=lambda m: m[1])[:maxi]


def evaluer(pubs, maintenant, etat, jeu, sb, ajouter=False, suivre=None):
    """Publications de la fenêtre → noms qui déclenchent → jugement → journal. Renvoie le nombre de sonneries."""
    debut = maintenant - FENETRE
    cites = {}
    for p in pubs:
        if not (debut < p["quand"] <= maintenant):
            continue
        for nom in p["noms"]:
            c = cites.setdefault(norm(nom), {"nom": nom, "m": {}, "n": 0, "d": 0})
            c["n"] += 1
            c["d"] += p["drame"]
            a = c["m"].get(p["media"])
            c["m"][p["media"]] = (min(p["quand"], a[0]) if a else p["quand"], p["alerte"] or (a[1] if a else False))
    sonnees, jour = 0, iso(maintenant)[:10]
    for cle, c in cites.items():
        alerte = any(a for _, a in c["m"].values())
        if len(c["m"]) < MEDIAS_MIN and not alerte:
            continue
        medias = [[m, iso(q), a] for m, (q, a) in sorted(c["m"].items(), key=lambda kv: kv[1][0])]
        if suivre and cle == suivre and "suivi" not in etat:
            etat["suivi"] = {"quand": iso(maintenant), "regle": "alerte" if alerte else f"{len(c['m'])} médias", "medias": medias}
        assez = alerte or len({GROUPES.get(m, m) for m in c["m"]}) >= MEDIAS_MIN     # règle stricte sur les médias
        h = empreinte(cle)
        j = etat["juges"].get(h)
        # un nom à l'étude faute d'un 2e média vraiment différent est rejugé dès que ce média arrive
        rejuger = j and j["v"] == "etude" and j.get("motifs") == ["medias"] and assez
        if j and j["jusqu"] > iso(maintenant) and not rejuger:
            if j["v"] == "sonne":                     # une sonnerie récente : on complète la liste de ses médias
                for s in etat["journal"]:
                    if s.get("h") == h:
                        s["medias"] = completer_medias(s["medias"], medias)
            continue
        verdict, info = juger(cle, c, maintenant, etat, jeu, sb)
        if verdict == "panne":
            continue
        rate = next((s for s in etat["journal"] if s.get("h") == h and s["etat"] == "erreur"), None)
        motifs = []
        if verdict == "sonne":
            motifs = (["vues"] if info["vues"] < VUES_MIN else []) + ([] if assez else ["medias"])
            if motifs:
                verdict = "etude"
        etat["juges"][h] = {"v": verdict, "jusqu": iso(maintenant + timedelta(hours=DUREE_H[verdict]))}
        if motifs:
            etat["juges"][h]["motifs"] = motifs
        if rate and verdict == "existe":              # l'ajout avait abouti malgré l'erreur (réponse trop lente)
            rate["etat"] = "existe"
        etat["bilan"].setdefault(jour, {})
        etat["bilan"][jour][verdict] = etat["bilan"][jour].get(verdict, 0) + 1
        if verdict in ("peu_connu", "plafond"):
            etat["ecartes"].append({"nom": info["nom"], "vues": info["vues"], "langues": info["langues"], "quand": iso(maintenant),
                                    "medias": [m[0] for m in medias], "raison": verdict})
        elif verdict == "etude":
            vu = next((s for s in etat["etude"] if s["wiki"] == info["wiki"]), None)
            if vu:
                vu["medias"], vu["motifs"] = completer_medias(vu["medias"], medias), motifs
            else:
                etat["etude"].append({"nom": info["nom"], "quand": iso(maintenant), "regle": "alerte" if alerte else f"{len(c['m'])} médias",
                                      "medias": medias, "vues": info["vues"], "langues": info["langues"], "wiki": info["wiki"],
                                      "motifs": motifs})
                print(f"  étude : {info['nom']} ({', '.join(m[0] for m in medias)}, {info['vues']} vues, {'+'.join(motifs)})", flush=True)
        elif verdict == "sonne":
            entree = {"nom": info["nom"], "quand": iso(maintenant), "regle": "alerte" if alerte else f"{len(c['m'])} médias",
                      "medias": medias, "vues": info["vues"], "langues": info["langues"], "wiki": info["wiki"], "h": h,
                      "etat": "essai"}
            if ajouter:
                try:
                    entree["etat"] = ajouter_au_jeu(sb, info["nom"])
                except Exception as e:
                    entree["etat"] = "erreur"
                    print(f"  {info['nom']} : ajout impossible ({str(e)[:100]})", flush=True)
            if rate:
                etat["journal"].remove(rate)
            etat["journal"].append(entree)
            etat["etude"] = [s for s in etat["etude"] if s["wiki"] != info["wiki"]]
            if entree["etat"] == "erreur":            # base trop lente… : nouvel essai au prochain relevé
                etat["juges"].pop(h, None)
            else:
                etat["qids"].append(info["qid"])
            sonnees += 1
            print(f"  🔔 {info['nom']} ({entree['regle']} : {', '.join(m[0] for m in medias)}) → {entree['etat']}", flush=True)
    return sonnees


# ───── mémoire de la veille (release GitHub « sonnette ») ─────
def gh(*a):
    return subprocess.run(["gh", *a], capture_output=True, text=True)


def etat_vide():
    return {"juges": {}, "journal": [], "ecartes": [], "etude": [], "bilan": {}, "qids": []}


def charger_etat():
    os.makedirs(DOSSIER, exist_ok=True)
    if gh("release", "view", RELEASE).returncode:
        gh("release", "create", RELEASE, "--title", "Veille internationale (sonnette)",
           "--notes", "Journal de la veille internationale : noms de personnalités repérés dans les grands médias du monde. "
                      "Hors cours du jeu.")
    gh("release", "download", RELEASE, "-p", "sonnette-etat.json", "-D", DOSSIER, "--clobber")
    try:
        e = json.load(open(os.path.join(DOSSIER, "sonnette-etat.json"), encoding="utf-8"))
        return {**etat_vide(), **e}
    except Exception:
        return etat_vide()


def menage(etat, maintenant):
    m = iso(maintenant)
    etat["juges"] = {h: j for h, j in etat["juges"].items() if j["jusqu"] > m}
    etat["journal"] = [s for s in etat["journal"] if s["quand"] > iso(maintenant - timedelta(days=30))]
    etat["ecartes"], etat["etude"] = etat["ecartes"][-60:], etat["etude"][-100:]
    etat["qids"] = etat["qids"][-400:]
    etat["bilan"] = {j: c for j, c in etat["bilan"].items() if j >= iso(maintenant - timedelta(days=7))[:10]}


def fiche_publique(etat, maintenant, ko):
    """Ce que l'écran Admin affiche (fichier publié avec la page) : jamais de nom écarté pour fait divers."""
    bilan = Counter()
    for c in etat["bilan"].values():
        bilan.update(c)
    return {"maj": iso(maintenant), "actif": ACTIVE, "medias": len(COMPTES) + len(FLUX), "ko": [k.split(" : ")[0] for k in ko],
            "regles": {"medias_min": MEDIAS_MIN, "vues_min": VUES_MIN, "vues_etude": VUES_ETUDE, "par_jour": PAR_JOUR},
            "sonneries": [{k: v for k, v in s.items() if k != "h"} for s in etat["journal"][-40:][::-1]],
            "etude": etat["etude"][-40:][::-1],
            "ecartes": etat["ecartes"][-40:][::-1], "bilan7": dict(bilan)}


def deposer(etat, maintenant, ko):
    menage(etat, maintenant)
    a, b = os.path.join(DOSSIER, "sonnette-etat.json"), os.path.join(DOSSIER, "sonnette.json")
    json.dump({k: v for k, v in etat.items() if k != "suivi"}, open(a, "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(fiche_publique(etat, maintenant, ko), open(b, "w", encoding="utf-8"), ensure_ascii=False)
    r = gh("release", "upload", RELEASE, a, b, "--clobber")
    if r.returncode:
        print(f"  dépôt en échec : {r.stderr[:200]}", flush=True)


def supabase():
    url, cle = os.environ.get("SUPABASE_URL", ""), os.environ.get("SUPABASE_SERVICE_KEY", "")
    return Supabase(url, cle) if url and cle else None


def veille(duree):
    etat, jeu, sb = charger_etat(), Jeu(), supabase()
    print(f"Veille internationale : {len(COMPTES) + len(FLUX)} médias, {'ALLUMÉE' if ACTIVE else 'essai à blanc'}", flush=True)
    fin, tour = time.time() + duree * 60, 0
    while True:
        tour += 1
        t0 = time.time()
        maintenant = datetime.now(timezone.utc)
        pubs, ko = relever(maintenant - FENETRE)
        jeu.rafraichir()
        n = 0
        if jeu.titres is None:
            print("  mots du jeu inconnus : relevé sauté", flush=True)
        else:
            try:
                n = evaluer(pubs, maintenant, etat, jeu, sb, ajouter=ACTIVE and sb is not None)
            except Exception as e:
                print(f"  relevé interrompu : {str(e)[:160]}", flush=True)
        print(f"{maintenant:%Y-%m-%d %H:%M} UTC : {len(pubs)} publications avec un nom, {len(ko)} média(s) en panne, {n} sonnerie(s)",
              flush=True)
        if tour == 1 and ko:
            print("  pannes : " + " | ".join(ko), flush=True)
        derniere = time.time() + PAS > fin
        if n or tour % 3 == 1 or derniere:
            deposer(etat, maintenant, ko)
        if derniere:
            break
        time.sleep(max(0, PAS - (time.time() - t0)))


def simuler(heures, suivre=None):
    """Rejoue les dernières heures sans rien écrire : ce que la sonnette aurait fait, relevé par relevé."""
    from zoneinfo import ZoneInfo
    paris = ZoneInfo("Europe/Paris")
    maintenant = datetime.now(timezone.utc)
    debut = maintenant - timedelta(hours=heures)
    pubs, ko = relever(debut - FENETRE, pages=20)
    jeu, sb, etat = Jeu(), supabase(), etat_vide()
    jeu.rafraichir()
    if jeu.titres is None:
        print("Mots du jeu illisibles : simulation impossible."); return
    cle_suivie = norm(suivre) if suivre else None
    t = debut.replace(second=0, microsecond=0)
    while t <= maintenant:
        evaluer(pubs, t, etat, jeu, sb, ajouter=False, suivre=cle_suivie)
        t += timedelta(seconds=PAS)

    def h(x):
        d = datetime.fromisoformat(x).astimezone(paris)
        return f"{d:%a %d/%m %H:%M}"
    print("RAPPORT-DEBUT")
    print(f"Simulation des {heures} dernières heures · {len(pubs)} publications avec un nom · {len(jeu.titres)} mots dans le jeu")
    par_media = Counter(p["media"] for p in pubs)
    print("Publications par média : " + ", ".join(f"{m} {n}" for m, n in par_media.most_common()))
    muets = [m for m in list(COMPTES) + list(FLUX) if m not in par_media]
    print("Médias sans publication lue : " + (", ".join(muets) or "aucun") + (" · pannes : " + " | ".join(ko) if ko else ""))
    print(f"\nSONNERIES ({len(etat['journal'])}) — heure de Paris")
    for s in etat["journal"]:
        print(f"  {h(s['quand'])} · {s['nom']} · {s['regle']} · {s['vues']} vues/jour · {s['langues']} langues")
        print("      " + ", ".join(f"{m} {h(q)[-5:]}{' (alerte)' if a else ''}" for m, q, a in s["medias"]))
    print(f"\nÀ L'ÉTUDE, PAS AJOUTÉS ({len(etat['etude'])})")
    for s in etat["etude"]:
        print(f"  {h(s['quand'])} · {s['nom']} · {s['regle']} · {s['vues']} vues/jour · {'+'.join(s['motifs'])} · " + ", ".join(m[0] for m in s["medias"]))
    peu = sorted(etat["ecartes"], key=lambda e: -e["vues"])
    print(f"\nÉCARTÉS, PEU CONNUS EN FRANCE ({len(peu)}) : " + " · ".join(f"{e['nom']} ({e['vues']})" for e in peu[:80]))
    bilan = Counter()
    for c in etat["bilan"].values():
        bilan.update(c)
    print("\nBILAN : " + ", ".join(f"{k} {v}" for k, v in bilan.most_common()))
    if suivre:
        s = etat.get("suivi")
        print(f"\nSUIVI « {suivre} » : " + (f"aurait déclenché {h(s['quand'])} ({s['regle']}) · "
              + ", ".join(f"{m} {h(q)[-5:]}{' (alerte)' if a else ''}" for m, q, a in s["medias"]) if s else "jamais déclenché"))
    print("RAPPORT-FIN")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "simuler":
        simuler(int(sys.argv[2]) if len(sys.argv) > 2 else 48, " ".join(sys.argv[3:]) or None)
    else:
        veille(int(sys.argv[1]) if len(sys.argv) > 1 else 340)
