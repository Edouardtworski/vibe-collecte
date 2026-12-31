#!/usr/bin/env python3
"""Essai local de page/jouer.html AVANT mise en ligne.

24/12 : compteurs et formulaire d'inscription. 26/12 : premier écran jouable (trois mots qui montent, montant, choix gardé,
ordre passé tout seul après l'inscription), invitation de ligue qui dit qui invite (« X t'invite », entrée directe dans la
ligue, premier mot au général et dans la ligue), rappels « Inviter un ami » et « Partager sur les réseaux » (après un gain,
au bilan de saison).

La page est servie depuis le dépôt ; tout le réseau est simulé (base, Google, polices) : rien n'est écrit dans le jeu.
La base simulée garde un petit état par cas (compte créé, ordres, ligue rejointe) : on peut donc suivre un visiteur jusqu'à
son premier ordre. Pour chaque cas on regarde ce que la page affiche, ce qu'elle envoie aux compteurs et ce qu'elle demande
à la base. Captures dans /tmp/essai. Code de sortie 1 si une vérification échoue.

Usage : python3 scripts/essai_page.py        (il faut Playwright pour Python et un Chrome ou un Chromium)
  CHROME=/chemin/vers/chrome   navigateur à utiliser (par défaut /usr/bin/google-chrome, sinon celui de Playwright)
  SUPABASE_JS=/chemin/supabase.js   bibliothèque de la base (sinon téléchargée une fois par npm dans /tmp/essai-lib)
  ESSAI=A,F                    ne lancer que certains cas
"""
import base64, json, os, re, shutil, subprocess, sys, tarfile, threading, time, http.server, functools
from playwright.sync_api import sync_playwright

DEPOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "page")
SITE = "/tmp/site_test"
SORTIE = "/tmp/essai"
PORT = 8765
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
SEULS = [x for x in os.environ.get("ESSAI", "").upper().split(",") if x]
REF = "kyuryckivpqgoqqwsplv"                      # projet de page/config.js (nom de la clé de session dans le navigateur)
MOI = "11111111-2222-3333-4444-555555555555"


def bibliotheque():
    """Le fichier de la bibliothèque Supabase que la page charge d'habitude chez jsDelivr (même version)."""
    f = os.environ.get("SUPABASE_JS") or "/tmp/essai-lib/package/dist/umd/supabase.js"
    if not os.path.exists(f):
        os.makedirs("/tmp/essai-lib", exist_ok=True)
        subprocess.run(["npm", "pack", "@supabase/supabase-js@2.45.4"], cwd="/tmp/essai-lib", check=True, capture_output=True)
        with tarfile.open("/tmp/essai-lib/supabase-supabase-js-2.45.4.tgz") as t:
            t.extract("package/dist/umd/supabase.js", "/tmp/essai-lib")
    return open(f, encoding="utf-8").read()


LIB = bibliotheque()

GSI = """
window.google = {accounts: {id: {
  initialize: function (o) { window.__gsi = o; },
  renderButton: function (el, o) { window.__gsiBtn = o; el.innerHTML = '<div id="faux-google" style="height:44px;width:' + (o.width || 300) + 'px;border-radius:22px;background:#fff;color:#333;display:grid;place-items:center;font:500 14px sans-serif">Continuer avec Google</div>';
    el.firstChild.onclick = function () { if (o.click_listener) o.click_listener(); }; },
  prompt: function () { window.__gsiPrompt = (window.__gsiPrompt || 0) + 1; }
}}};
"""
REVUE = {"cle": "2026-12-24-soir", "edition": "soir", "jour": "2026-12-24", "essentiel": [
    {"titre": "$PANTIN", "cat": "société", "aussi": ["$SEINE"], "articles": [{"t": "Infanticide de Pantin : ce que l'on sait", "s": "nouvelobs.com", "u": "https://x/1"}]},
    {"titre": "$BUDGET", "cat": "politique", "aussi": [], "articles": [{"t": "Budget 2027 : le Sénat adopte le texte", "s": "lemonde.fr", "u": "https://x/2"}]},
    {"titre": "$PROCÈS X", "cat": "société", "aussi": [], "articles": [{"t": "Au tribunal, la défense plaide la relaxe", "s": "lefigaro.fr", "u": "https://x/3"}]}],
  "rubriques": [{"cat": "sport", "nom": "Sport", "sujets": [
      {"titre": "$BIATHLON", "cat": "sport", "aussi": [], "articles": [{"t": "Biathlon : les Bleues s'imposent au Grand-Bornand", "s": "lequipe.fr", "u": "https://x/4"}]},
      {"titre": "$PSG", "cat": "sport", "aussi": [], "articles": [{"t": "PSG : un joueur blessé, six semaines d'absence", "s": "lequipe.fr", "u": "https://x/5"}]}]},
    {"cat": "culture", "nom": "Culture", "sujets": [
      {"titre": "$AVATAR", "cat": "culture", "aussi": [], "articles": [{"t": "Avatar 3 dépasse les cinq millions d'entrées", "s": "telerama.fr", "u": "https://x/6"}]}]}]}
MAJ = "2026-12-26T09:30:00+00:00"


def cote(t, cat, prix, var, m24, sensible=False):
    return {"titre": t, "cat": cat, "base": prix, "prix": prix, "var24h": var, "mentions24h": m24, "maj": MAJ, "var1h": 0.01, "joueurs": 0, "sensible": sensible, "var6h": 0.05}


# dix mots en hausse : trois sujets légers sans drame (attendus), un sport blessé, un fait divers, un procès, de la politique,
# un mot court et courant cité en minuscules (« sur le fil »), et un mot qui monte plus fort que BIATHLON avec le même article
# (même histoire : c'est le plus cité des deux, BIATHLON, qui doit rester), et un mot dont l'article, différent, cite BIATHLON
# dans son titre (même histoire aussi)
COTES = [cote("$BIATHLON", "sport", 210, 0.38, 22), cote("$SOLDES D'HIVER", "entreprises", 164, 0.21, 15), cote("$GALETTE DES ROIS", "culture", 132, 0.17, 9),
         cote("$PROCÈS X", "société", 400, 0.9, 40), cote("$PANTIN", "société", 300, 0.6, 30), cote("$PSG", "sport", 500, 0.1, 50),
         cote("$BUDGET", "politique", 250, 0.12, 35), cote("$AVATAR", "culture", 140, 0.08, 7),
         cote("$FIL", "tech", 1324, 0.15, 14), cote("$GRAND-BORNAND", "sport", 180, 3.0, 10), cote("$FOURCADE", "sport", 150, 0.5, 8), cote("$JUDOKA", "sport", 300, 1.1, 32), cote("$QUIZ", "culture", 1338, 0.53, 23)]
ARTICLES = {"$BIATHLON": ("Les Bleues remportent le relais au Grand-Bornand", "lequipe.fr"), "$SOLDES D'HIVER": ("Les soldes démarrent le 6 janvier, les commerçants se préparent", "lefigaro.fr"),
            "$GALETTE DES ROIS": ("Les boulangers attendent une Épiphanie record", "ouest-france.fr"), "$PROCÈS X": ("Au tribunal, la défense plaide la relaxe", "lemonde.fr"),
            "$PANTIN": ("Infanticide de Pantin : ce que l'on sait", "nouvelobs.com"), "$PSG": ("PSG : un joueur blessé, six semaines d'absence", "lequipe.fr"),
            "$BUDGET": ("Budget 2027 : le Sénat adopte le texte", "lemonde.fr"), "$AVATAR": ("Avatar 3 dépasse les cinq millions d'entrées", "telerama.fr"),
            "$FIL": ("Présidentielle 2027 : les risques d'une stratégie sur le fil", "la-croix.com"), "$GRAND-BORNAND": ("Les Bleues remportent le relais au Grand-Bornand", "lequipe.fr"),
            "$FOURCADE": ("Biathlon : Fourcade salue le relais des Bleues", "france24.com"),
            "$JUDOKA": ("Un judoka s'interpose en pleine rue pour stopper une bagarre", "lefigaro.fr"),
            # deux articles : le premier écrit « Quiz » en tête de titre, le second « les quiz » en minuscules → mot courant, pas proposé
            "$QUIZ": [("Quiz. COP31 : 12 questions sur le climat", "nouvelobs.com"), ("Les quiz du « Nouvel Obs »", "nouvelobs.com")]}
COURBE = [100 + i * 1.5 + (8 if i % 7 == 0 else 0) for i in range(49)]
LIGUE = {"id": 7, "nom": "Famille", "emo": "🏠", "theme": None, "porte": "ligue", "code": "ABCD12", "debut": "2026-12-20T17:00:00+00:00", "fin": "2027-01-31T21:00:00+00:00",
         "duree": "mois", "terminee": False}
INVITATION = {**{k: LIGUE[k] for k in ("id", "nom", "emo", "theme", "porte", "debut", "fin", "duree", "terminee")}, "membres": 3, "organisateur": "Camille",
              "invite_par": "Camille", "joueurs": ["Camille", "Papa", "Mamie"], "deja": False}

IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
INSTA = IPHONE.replace("Version/17.5 Mobile/15E148 Safari/604.1", "Mobile/15E148 Instagram 356.0.0.31.95 (iPhone14,5; iOS 17_5; fr_FR; fr; scale=3.00; 1170x2532; 668104345)")
ANDROID = "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36"
ROBOT = "Mozilla/5.0 (Linux; Android 6.0.1; Nexus 5X Build/MMB29P) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"


def b64(d):
    return base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")


def session():
    """Une session comme la base la renvoie après une inscription réussie (jeton factice : rien n'est vérifié, tout est simulé)."""
    exp = int(time.time()) + 3600
    jeton = b64({"alg": "HS256", "typ": "JWT"}) + "." + b64({"sub": MOI, "role": "authenticated", "aud": "authenticated", "exp": exp}) + ".x"
    return {"access_token": jeton, "token_type": "bearer", "expires_in": 3600, "expires_at": exp, "refresh_token": "essai",
            "user": {"id": MOI, "aud": "authenticated", "role": "authenticated", "email": "essai@example.com", "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                     "app_metadata": {"provider": "email"}, "user_metadata": {"pseudo": "Essai"}}}


class Monde:
    """L'état de la base simulée pour un cas."""
    def __init__(self, inscription="refus", solde=10000, ordres=None, positions=None, ligues=None, invitation="ok", saison=None, pannes=(), muets=(), fin_dans=None):
        self.inscription, self.solde, self.invitation, self.saison, self.pannes = inscription, solde, invitation, saison, set(pannes)
        self.fin_dans = fin_dans                                        # heures avant la fin de la saison en cours (fenêtre de remise à zéro)
        self.muets, self.suspendus = set(muets), []                     # fonctions qui ne répondent jamais (base lente) : la page doit s'en passer
        self.ordres, self.positions, self.ligues = list(ordres or []), list(positions or []), list(ligues or [])
        self.appels, self.rpc, self.ordres_ligues = [], [], []          # compteurs notés, appels à la base, ordres passés dans une ligue

    def liberer(self):
        """Abandonne les demandes restées sans réponse (à appeler avant de fermer le navigateur du cas)."""
        for r in self.suspendus:
            try: r.abort()
            except Exception: pass
        self.suspendus = []

    def ligue(self, rang=None):
        return {**LIGUE, "orga": False, "solde": 10000 - sum(m for _, m in self.ordres_ligues), "final": None, "mots": [t for t, _ in self.ordres_ligues],
                "valeurs": {t: m for t, m in self.ordres_ligues}, "membres": 4, "non_lus": 0, "rang": rang}

    def detail(self):
        mb = [{"jid": "a1", "pseudo": "Camille", "avatar": None, "rang": 1, "pct": 0.041, "classe": True, "nb_mots": 3},
              {"jid": "a2", "pseudo": "Papa", "avatar": None, "rang": 2, "pct": 0.014, "classe": True, "nb_mots": 2},
              {"jid": "a3", "pseudo": "Mamie", "avatar": None, "rang": 3, "pct": -0.008, "classe": True, "nb_mots": 1},
              {"jid": MOI, "pseudo": "Essai", "avatar": None, "rang": None, "pct": 0, "classe": False, "nb_mots": 0}]
        return {"ligue": {**LIGUE, "orga": False}, "membres": mb, "moi": {"solde": 10000, "positions": []}, "cartes": {"reste": 5}}


def servir():
    shutil.rmtree(SITE, ignore_errors=True); shutil.copytree(DEPOT, SITE)
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=SITE)
    class Silence(h.func):
        def log_message(self, *a): pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(Silence, directory=SITE))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def cas(nav, ua, haut, stock=None, requete="", monde=None, larg=390, connecte=False, attente=1800):
    """Ouvre la page dans un contexte neuf ; renvoie (contexte, page, monde, erreurs de script)."""
    M = monde or Monde()
    ctx = nav.new_context(viewport={"width": larg, "height": haut}, user_agent=ua, device_scale_factor=2, locale="fr-FR",
                          timezone_id="Europe/Paris", service_workers="block", has_touch=larg < 800, is_mobile=larg < 800)
    init = "Object.defineProperty(navigator, 'webdriver', {get: () => false});"
    stock = dict(stock or {})
    if connecte:                                       # joueur déjà connecté : la session est dans le navigateur
        stock[f"sb-{REF}-auth-token"] = json.dumps(session()); stock.setdefault("strillo-deja-joueur", "1"); stock.setdefault("strillo-accueil-vu", "1")
    for k, v in stock.items():
        init += f"try {{ if (location.hostname === '127.0.0.1' && !sessionStorage.getItem('essai-pose-{len(init)}')) {{ localStorage.setItem({json.dumps(k)}, {json.dumps(v)}); sessionStorage.setItem('essai-pose-{len(init)}', '1'); }} }} catch (e) {{}}"
    ctx.add_init_script(init)
    erreurs = []
    J = lambda route, d, status=200: route.fulfill(status=status, content_type="application/json", body=json.dumps(d))

    def base(route):
        r = route.request; u = r.url; corps = r.post_data or ""
        m = re.search(r"/rpc/(\w+)", u); f = m.group(1) if m else None
        try: c = json.loads(corps) if corps else {}
        except Exception: c = {}
        if f and f.startswith("noter"):
            M.appels.append((f, c)); return route.fulfill(status=204, body="")
        if f: M.rpc.append((f, c))
        if f in M.pannes: return J(route, {"code": "PGRST202", "message": f"Could not find the function public.{f}"}, 404)
        if f in M.muets: M.suspendus.append(route); return              # la demande reste sans réponse
        if "/auth/v1/signup" in u:
            if M.inscription == "refus": return J(route, {"code": 422, "error_code": "user_already_exists", "msg": "User already registered"}, 422)
            return J(route, session())
        if "/auth/v1/token" in u and "grant_type=password" in u:
            if M.inscription == "connexion": return J(route, session())
            return J(route, {"code": 400, "error_code": "invalid_credentials", "msg": "Invalid login credentials"}, 400)
        if "/auth/v1/" in u: return J(route, {"code": 400, "error_code": "invalid_credentials", "msg": "Invalid login credentials"}, 400)
        if "/rest/v1/revues" in u:
            if "select=cle" in u: return J(route, [{"cle": REVUE["cle"]}])
            return J(route, {"donnees": REVUE})
        if "/rest/v1/cotes" in u: return J(route, [] if re.search(r"offset=[1-9]", u) else COTES)
        if "/rest/v1/joueurs" in u: return J(route, [{"pseudo": "Essai", "solde": M.solde, "avatar": None, "cree_le": "2026-12-26T09:00:00+00:00", "masque": False, "admin": False}])
        if "/rest/v1/ordres_auto" in u: return J(route, [])
        if "/rest/v1/ordres" in u: return J(route, M.ordres)
        if "/rest/v1/classement" in u: return J(route, [{"pseudo": "Essai", "total": M.solde + sum(p["valeur"] for p in M.positions), "avatar": None, "jid": MOI}])
        if "/rest/v1/saisons" in u:
            if M.fin_dans is not None and "cloturee=eq.false" in u:
                iso = lambda h: time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime(time.time() + h * 3600))
                return J(route, [{"id": "2026-12", "numero": 0, "debut": iso(M.fin_dans - 744), "fin": iso(M.fin_dans), "mode": "gain"}, {"id": "2027-01", "numero": 1, "debut": iso(M.fin_dans), "fin": iso(M.fin_dans + 744), "mode": "remise"}])
            if not M.saison: return J(route, [])
            if "cloturee=eq.true" in u: return J(route, [{"id": "2026-12", "numero": 0, "palmares": {"podium": [{"pseudo": "Camille", "pct": 0.098}]}}])
            if "cloturee=eq.false" in u: return J(route, [{"id": "2027-01", "mode": "remise"}])
            return J(route, [])
        if "/rest/v1/resultats" in u: return J(route, [M.saison] if M.saison else [])
        if f == "pourquoi":
            a = ARTICLES.get(c.get("t"))
            a = a if isinstance(a, list) else [a] if a else []
            return J(route, [{"titre": x[0], "source": x[1], "url": "https://x/9", "lot": MAJ} for x in a])
        if f == "courbes_mini_json": return J(route, {t: COURBE for t in c.get("ts", [])})
        if f == "invitation_ligue":
            ok = M.invitation == "ok" and str(c.get("p_code", "")).upper() == "ABCD12"
            return J(route, {**INVITATION, "invite_par": "Camille" if c.get("p_de") else INVITATION["organisateur"]} if ok else None)
        if f == "apercu_ligue": return J(route, INVITATION if str(c.get("p_code", "")).upper() == "ABCD12" else None)
        if f == "mon_portefeuille": return J(route, M.positions)
        if f == "investir":
            t, mt = c.get("t"), float(c.get("montant") or 0); prix = next((x["prix"] for x in COTES if x["titre"] == t), None)
            if prix is None or mt < 10 or mt > M.solde: return J(route, {"message": "Ordre refusé (essai)"}, 400)
            M.solde -= mt; M.ordres.append({"titre": t, "sens": "achat", "montant": mt, "prix": prix, "cree_le": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
            M.positions.append({"titre": t, "quantite": mt / prix, "investi": mt, "valeur": mt, "prix": prix, "bonus_entree": 0, "cat": "sport"})
            return J(route, {"montant": mt, "prix": prix, "badges": ["bapteme"]})
        if f == "mes_ligues": return J(route, M.ligues)
        if f == "ligues_acces": return J(route, True)
        if f == "rejoindre_ligue":
            if not M.ligues: M.ligues.append(M.ligue())
            return J(route, 7)
        if f == "ligue_detail": return J(route, M.detail())
        if f == "ordres_ligues":
            for k, v in (c.get("montants") or {}).items(): M.ordres_ligues.append((c.get("t"), v))
            if M.ligues: M.ligues[0] = M.ligue()
            return J(route, [{"ligue": "Famille", "ok": True, "montant": v} for v in (c.get("montants") or {}).values()])
        if f == "pointer": return J(route, {"serie": 1, "bonus": 0})
        if f == "mes_recompenses": return J(route, {"victoires": 0, "bonus": 0, "joues": []})
        if f in ("mes_reponses_non_lues",): return J(route, 0)
        return J(route, [])

    def autre(route):
        u = route.request.url
        if u.startswith(f"http://127.0.0.1:{PORT}/"): return route.continue_()
        if "supabase.co" in u: return base(route)
        if "cdn.jsdelivr.net" in u and "supabase" in u: return route.fulfill(status=200, content_type="application/javascript", body=LIB, headers={"Access-Control-Allow-Origin": "*"})
        if "accounts.google.com/gsi/client" in u: return route.fulfill(status=200, content_type="application/javascript", body=GSI)
        return route.abort()
    ctx.route("**/*", autre)
    page = ctx.new_page()
    page.on("pageerror", lambda e: erreurs.append(str(e)[:300]))
    page.goto(f"http://127.0.0.1:{PORT}/jouer.html{requete}", wait_until="domcontentloaded")
    page.wait_for_timeout(attente)
    return ctx, page, M, erreurs


def resume(appels):
    out = []
    for f, c in appels:
        if f == "noter_visite": out.append(f"visite[{c.get('p_source')},{'connecté' if c.get('p_connecte') else 'sans compte'}]")
        elif f == "noter_visiteur": out.append(f"écran{c.get('p_ecran')}")
        elif f == "noter_etape": out.append(f"étape:{c.get('p_etape')}" + (f"({c.get('p_detail')})" if c.get('p_detail') else ""))
        elif f == "noter_inscription": out.append("inscription")
        elif f == "noter": out.append("noter:" + str(c.get("p_type")).split("_")[0])
        else: out.append(f)
    return " · ".join(out) or "rien"


etapes = lambda M, e: [c for f, c in M.appels if f == "noter_etape" and c.get("p_etape") == e]
ecrans = lambda M: [c.get("p_ecran") for f, c in M.appels if f == "noter_visiteur"]
appele = lambda M, f: [c for g, c in M.rpc if g == f]

GEO = """() => { const r = id => { const e = document.getElementById(id); if (!e || e.hidden || !e.offsetParent) return null; const b = e.getBoundingClientRect(); return [Math.round(b.top), Math.round(b.bottom)]; };
  const pe = document.getElementById('pe');
  return {hauteur: innerHeight, mode: document.getElementById('e-connexion').classList.contains('insc') ? 'inscription' : 'connexion', presentation: !document.getElementById('accueil').hidden,
    premier: !pe.hidden, nuit: pe.classList.contains('nuit'), peTexte: pe.hidden ? '' : pe.innerText.replace(/\\s+/g, ' ').trim(),
    titre: document.getElementById('onb-t').textContent, sous: document.getElementById('onb-p').textContent, bouton: document.getElementById('b-auth').textContent, b: r('b-auth'), google: r('g-btn'), note: r('g-note') && document.getElementById('g-note').textContent,
    rappel: document.getElementById('onb-ctx').hidden ? '' : document.getElementById('onb-ctx').innerText.replace(/\\s+/g, ' ').trim(), logo: r('onb-logo'),
    pseudo: r('pseudo'), email: r('email'), mdp: r('mdp'), bascule: r('b-bascule-auth'), oubli: r('b-oubli'), legal: (() => { const e = document.querySelector('.legal-lien'); const b = e.getBoundingClientRect(); return [Math.round(b.top), Math.round(b.bottom)]; })(),
    defile: document.documentElement.scrollHeight > innerHeight + 2, prompt: window.__gsiPrompt || 0, itp: window.__gsi && window.__gsi.itp_support,
    choix: localStorage.getItem('strillo-choix'), inv: localStorage.getItem('strillo-inv'), ecran: location.hash, marche: !document.getElementById('e-marche').hidden}; }"""
# le bas de l'écran d'entrée : ce qui dépasse, et la place du bouton principal
PE = """() => { const z = document.getElementById('pe'), b = z.querySelector('.pe-cta'), r = b && b.getBoundingClientRect();
  const dep = [...z.querySelectorAll('.pe-in *')].filter(e => { const x = e.getBoundingClientRect(); return x.width > 0 && (x.right > innerWidth + 1 || x.left < -1); }).length;
  return {mots: [...z.querySelectorAll('.pe-mot:not(.vide) .pe-nom')].map(e => e.textContent), vides: z.querySelectorAll('.pe-mot.vide').length, cta: b ? b.textContent.replace(/\\s+/g, ' ').trim() : '', actif: b ? !b.disabled : null,
    bas: r ? Math.round(r.bottom) : null, hauteur: innerHeight, defile: z.scrollHeight > z.clientHeight + 2, deborde: dep, courbes: z.querySelectorAll('.pe-mot svg path, .pe-carte svg path').length}; }"""


def main():
    os.makedirs(SORTIE, exist_ok=True)
    srv = servir(); pb = []
    def verif(cond, texte):
        print(("  ✅ " if cond else "  ❌ ") + texte)
        if not cond: pb.append(texte)
    def veut(lettre): return not SEULS or lettre in SEULS
    photo = lambda page, nom, **k: page.screenshot(path=f"{SORTIE}/{nom}.jpg", type="jpeg", quality=80, **k)
    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"]) if os.path.exists(CHROME) else p.chromium.launch()

        if veut("A"):
            print("A. Première visite, iPhone 390 × 664 : premier écran jouable, puis inscription refusée")
            ctx, page, M, er = cas(nav, IPHONE, 664)
            g = page.evaluate(GEO); e = page.evaluate(PE); print("   à l'arrivée :", resume(M.appels)); print("   ", e)
            verif(g["premier"] and not g["presentation"], "premier écran affiché (plus la présentation)")
            verif(e["mots"] == ["BIATHLON", "SOLDES D'HIVER", "GALETTE DES ROIS"], f"trois mots légers, trois catégories ; écartés : drame, blessé, bagarre, « sur le fil », « les quiz », même histoire que BIATHLON : {e['mots']}")
            verif(e["courbes"] == 3 and "L'Équipe" in g["peTexte"] and "relais" in g["peTexte"], "courbe et titre de presse (avec le nom du journal) sous chaque mot")
            verif(e["actif"] is False and "Touche un mot" in e["cta"], "bouton grisé « Touche un mot pour le choisir »")
            verif(e["deborde"] == 0, "rien ne dépasse de l'écran en largeur")
            verif(not etapes(M, "touche") and not ecrans(M) and not etapes(M, "form"), "sans geste : ni « a touché », ni écran, ni formulaire notés (un robot s'arrête ici)")
            verif(any(c.get("p_detail") == "iphone:" for c in etapes(M, "arrivee")), "appareil iPhone noté à l'arrivée")
            photo(page, "A1-premier-ecran")
            page.tap("[data-pm='$BIATHLON']"); page.wait_for_timeout(400)
            e = page.evaluate(PE); verif(e["actif"] and e["cta"] == "Investir sur BIATHLON", f"mot choisi : bouton « {e['cta']} »")
            verif(ecrans(M) == [1, 2] and len(etapes(M, "touche")) == 1, f"premier geste : « a touché », écrans 1 puis 2 notés ({ecrans(M)})")
            photo(page, "A2-mot-choisi")
            page.tap("#pe-regles"); page.wait_for_timeout(700)
            g = page.evaluate(GEO); verif(g["presentation"], "« Comment ça marche ? » ouvre la présentation")
            for i in range(2):
                page.tap("#acc-suivant"); page.wait_for_timeout(800)
            rv = page.evaluate("[document.getElementById('acc-rv-1').innerText, document.getElementById('acc-rv-2').innerText]")
            verif(not re.search(r"PANTIN|tribunal|bless", " ".join(rv), re.I) and "BIATHLON" in rv[0] and "AVATAR" in rv[1], "écran de la revue sans fait divers (BIATHLON, AVATAR)")
            page.tap("#acc-suivant"); page.wait_for_timeout(800)
            fin = page.inner_text("#acc-suivant"); page.tap("#acc-suivant"); page.wait_for_timeout(600)
            g = page.evaluate(GEO); e = page.evaluate(PE)
            verif(fin == "Choisir mon premier mot" and g["premier"] and not g["presentation"] and e["cta"] == "Investir sur BIATHLON", "la présentation ramène au premier écran, le mot reste choisi")
            verif(ecrans(M) == [1, 2] and not etapes(M, "form"), "la présentation ne compte plus comme écran du parcours")
            page.tap("#pe-go"); page.wait_for_timeout(500)
            e = page.evaluate(PE); g = page.evaluate(GEO); print("   montant :", e)
            verif("Combien investis‑tu" in g["peTexte"] and e["cta"].startswith("Investir 1 000"), "écran du montant, 1 000 choisi au départ")
            verif(e["bas"] <= e["hauteur"] and e["deborde"] == 0, f"bouton « Investir » visible sans défiler ({e['bas']} pour {e['hauteur']} px)")
            photo(page, "A3-montant")
            page.tap("[data-m='2000']"); page.wait_for_timeout(300)
            g = page.evaluate(GEO); verif("tes 2 000" in g["peTexte"] and "en valent 2 200" in g["peTexte"], "2 000 choisi : « tes 2 000 en valent 2 200 »")
            page.tap("#pe-inv"); page.wait_for_timeout(900)
            g = page.evaluate(GEO); print("   formulaire :", {k: g[k] for k in ("mode", "titre", "sous", "bouton", "rappel", "logo", "b", "legal", "defile", "choix")})
            verif(not g["premier"] and g["mode"] == "inscription" and g["bouton"] == "Créer mon compte gratuit", "formulaire d'inscription, « Créer mon compte gratuit »")
            verif("TON CHOIX EST GARDÉ" in g["rappel"] and "BIATHLON" in g["rappel"] and "2 000" in g["rappel"] and g["logo"] is None, f"rappel du choix au-dessus du titre : « {g['rappel']} »")
            verif(g["sous"] == "Il sert à retrouver ton mot et ton classement.", "phrase « Il sert à retrouver ton mot et ton classement. »")
            verif(g["b"] and g["b"][1] <= g["hauteur"], f"bouton visible sans défiler ({g['b']} pour {g['hauteur']} px)")
            verif(ecrans(M) == [1, 2, 3, 4] and len(etapes(M, "form")) == 1, f"écrans 1 à 4 puis formulaire notés ({ecrans(M)})")
            c = json.loads(g["choix"] or "{}"); verif(c.get("t") == "$BIATHLON" and c.get("m") == 2000, "choix gardé dans le téléphone")
            verif(g["itp"] is False, "proposition Google du bas d'écran coupée sur iPhone")
            photo(page, "A4-formulaire")
            page.tap("#faux-google"); page.wait_for_timeout(300); verif(len(etapes(M, "google")) == 1, "bouton Google touché noté")
            page.fill("#pseudo", "Essai"); page.fill("#email", "essai@example.com"); page.fill("#mdp", "abcdef"); page.tap("#b-auth"); page.wait_for_timeout(900)
            msg = page.evaluate("document.getElementById('m-auth').hidden ? '' : document.getElementById('m-auth').textContent")
            verif(etapes(M, "envoi") and any(c.get("p_detail") == "deja" for c in etapes(M, "erreur")) and "déjà un compte" in msg, "inscription refusée : envoi et refus notés, message affiché")
            verif(not appele(M, "investir"), "aucun ordre envoyé sans compte")
            page.tap("#onb-ret"); page.wait_for_timeout(500)
            g = page.evaluate(GEO); e = page.evaluate(PE)
            verif(g["premier"] and e["cta"].startswith("Investir 2 000") and g["choix"] is None, "« ‹ Retour » : on revient au montant (2 000), le choix n'est plus gardé")
            page.tap("#pe-ret"); page.wait_for_timeout(300); page.tap("#pe-deja"); page.wait_for_timeout(500)
            g = page.evaluate(GEO); verif(not g["premier"] and g["mode"] == "connexion" and g["bouton"] == "Se connecter" and g["oubli"] and not g["rappel"], "« J'ai déjà un compte » : connexion, sans rappel")
            verif(not er, "aucune erreur de script" + (" : " + " | ".join(er) if er else "")); ctx.close()

        if veut("B"):
            print("B. Android 412 × 839 : choix, inscription réussie, l'ordre part tout seul, « C'est investi ! »")
            ctx, page, M, er = cas(nav, ANDROID, 839, monde=Monde(inscription="ok"), larg=412)
            page.tap("[data-pm='$GALETTE DES ROIS']"); page.wait_for_timeout(300); page.tap("#pe-go"); page.wait_for_timeout(400); page.tap("#pe-inv"); page.wait_for_timeout(900)
            g = page.evaluate(GEO); verif("GALETTE DES ROIS" in g["rappel"] and "1 000" in g["rappel"] and g["prompt"] >= 1, "formulaire avec le rappel ; proposition Google demandée sur Android seulement maintenant")
            page.fill("#pseudo", "Essai"); page.fill("#email", "essai@example.com"); page.fill("#mdp", "abcdef"); page.tap("#b-auth"); page.wait_for_timeout(3500)
            g = page.evaluate(GEO); print("   après inscription :", resume(M.appels[-4:]), "|", g["peTexte"][:230])
            inv = appele(M, "investir")
            verif(len(inv) == 1 and inv[0] == {"t": "$GALETTE DES ROIS", "montant": 1000}, f"un seul ordre, celui du choix : {inv}")
            verif(g["premier"] and g["nuit"] and "C'est investi !" in g["peTexte"] and "GALETTE DES ROIS" in g["peTexte"] and "investis à 132" in g["peTexte"], "écran « C'est investi ! » avec le mot et son cours")
            verif("Il te reste 9 000" in g["peTexte"] and "Prochaine mise à jour des cours dans" in g["peTexte"], "« Il te reste 9 000 », prochaine mise à jour")
            verif(g["choix"] is None, "choix effacé du téléphone (jamais deux ordres)")
            verif(any(f == "noter_inscription" for f, c in M.appels), "inscription reliée au visiteur")
            photo(page, "B1-cest-investi")
            page.wait_for_timeout(2500); verif(len(appele(M, "investir")) == 1, "toujours un seul ordre après le rechargement du jeu")
            page.tap("#pe-suite"); page.wait_for_timeout(1200)
            g = page.evaluate(GEO); t = page.evaluate("({bravo: !document.getElementById('m-bravo').hidden, pas: !document.getElementById('m-debut').hidden, total: document.getElementById('m-total').textContent})")
            print("   Marché :", t)
            verif(not g["premier"] and g["marche"] and t["bravo"] and not t["pas"], "« Ajouter d'autres mots » : le Marché complet, bandeau « Bravo, tu sais jouer ! », plus de carte « premier pas »")
            photo(page, "B2-marche")
            page.reload(wait_until="domcontentloaded"); page.wait_for_timeout(3000)
            verif(len(appele(M, "investir")) == 1 and not page.evaluate(GEO)["premier"], "au retour : aucun nouvel ordre, aucun écran d'entrée")
            verif(not er, "aucune erreur de script" + (" : " + " | ".join(er) if er else "")); ctx.close()

        if veut("C"):
            print("C. Retours sans compte : choix gardé → formulaire ; joueur déconnecté → « Se connecter » ; notification ; équipe ; robot")
            ctx, page, M, er = cas(nav, ANDROID, 839, stock={"strillo-accueil-vu": "1", "strillo-visiteur": "abc123def456ghi", "strillo-choix": json.dumps({"t": "$BIATHLON", "m": 500, "le": int(time.time() * 1000)})}, larg=412)
            g = page.evaluate(GEO); print("   choix gardé :", resume(M.appels), "|", g["rappel"])
            verif(not g["premier"] and g["mode"] == "inscription" and "BIATHLON · 500" in g["rappel"] and etapes(M, "form"), "visiteur qui revient avec un choix gardé : formulaire et rappel, formulaire noté")
            verif(not er, "aucune erreur de script"); ctx.close()
            ctx, page, M, er = cas(nav, ANDROID, 839, stock={"strillo-accueil-vu": "1", "strillo-visiteur": "abc123def456ghi", "strillo-choix": json.dumps({"t": "$BIATHLON", "m": 500, "le": int((time.time() - 90000) * 1000)})}, larg=412)
            g = page.evaluate(GEO); verif(g["premier"] and not g["rappel"], "choix de plus de 24 h : oublié, premier écran")
            verif(not er, "aucune erreur de script"); ctx.close()
            ctx, page, M, er = cas(nav, IPHONE, 664, stock={"strillo-accueil-vu": "1", "strillo-pas-1234": "fini"})
            g = page.evaluate(GEO); print("   joueur déconnecté :", resume(M.appels), "|", {k: g[k] for k in ("premier", "mode", "bouton")})
            verif(not g["premier"] and not g["presentation"] and g["mode"] == "connexion" and not etapes(M, "form") and not appele(M, "pourquoi"), "« Se connecter » d'office, aucune lecture des mots")
            page.fill("#email", "essai@example.com"); page.fill("#mdp", "abcdef"); page.tap("#b-auth"); page.wait_for_timeout(700)
            verif("incorrect" in page.evaluate("document.getElementById('m-auth').textContent") and not etapes(M, "envoi") and not etapes(M, "erreur"), "connexion refusée : message affiché, rien de noté côté inscription")
            verif(not er, "aucune erreur de script"); ctx.close()
            ctx, page, M, er = cas(nav, ANDROID, 839, requete="?src=notif#portefeuille", larg=412)
            page.tap("#email"); page.wait_for_timeout(500); g = page.evaluate(GEO)
            verif(not M.appels and not g["premier"] and g["mode"] == "connexion", "arrivée par une notification : rien de compté, « Se connecter »")
            verif(not er, "aucune erreur de script"); ctx.close()
            ctx, page, M, er = cas(nav, IPHONE, 664, requete="?equipe=1")
            page.tap(".pe-mot:not(.vide)"); page.wait_for_timeout(500)
            verif(not M.appels and page.evaluate("localStorage.getItem('strillo-equipe')") == "1", "appareil de l'équipe : rien de compté"); verif(not er, "aucune erreur de script"); ctx.close()
            ctx, page, M, er = cas(nav, ROBOT, 839, larg=412)
            page.tap(".pe-mot:not(.vide)"); page.wait_for_timeout(500)
            verif(not M.appels, "robot déclaré : rien de compté"); verif(not er, "aucune erreur de script"); ctx.close()

        if veut("D"):
            print("D. Base muette : le premier écran laisse la place au formulaire d'inscription")
            ctx, page, M, er = cas(nav, IPHONE, 664, monde=Monde(pannes=("pourquoi",)), attente=2500)
            g = page.evaluate(GEO); print("   ", resume(M.appels), "|", {k: g[k] for k in ("premier", "mode", "bouton")})
            verif(not g["premier"] and g["mode"] == "inscription" and g["bouton"] == "Créer mon compte gratuit", "aucun mot à proposer : formulaire d'inscription, comme avant")
            verif(not er, "aucune erreur de script"); ctx.close()
            # base lente (pendant une mise à jour des cours) : les courbes ne répondent pas → les trois mots s'affichent sans courbe au bout de 3 s
            ctx, page, M, er = cas(nav, IPHONE, 664, monde=Monde(muets=("courbes_mini_json",)), attente=1500)
            e = page.evaluate(PE); verif(len(e["mots"]) == 0 and e["vides"] > 0, f"courbes muettes, après 1,5 s : encore les cartes d'attente ({e['vides']})")
            page.wait_for_timeout(2600); e = page.evaluate(PE); g = page.evaluate(GEO)
            verif(g["premier"] and e["mots"] == ["BIATHLON", "SOLDES D'HIVER", "GALETTE DES ROIS"] and e["courbes"] == 0, f"courbes muettes : les trois mots s'affichent sans courbe au bout de 3 s ({e['mots']}, {e['courbes']} courbe)")
            photo(page, "D2-sans-courbes"); verif(not er, "aucune erreur de script"); M.liberer(); page.wait_for_timeout(200); ctx.close()
            # les articles ne répondent pas : chaque lecture est abandonnée au bout de 4 s → formulaire d'inscription, sans attendre les 9 s
            ctx, page, M, er = cas(nav, IPHONE, 664, monde=Monde(muets=("pourquoi",)), attente=5200)
            g = page.evaluate(GEO)
            verif(not g["premier"] and g["mode"] == "inscription", "articles muets : formulaire d'inscription au bout de 4 s")
            verif(not er, "aucune erreur de script"); M.liberer(); page.wait_for_timeout(200); ctx.close()

        if veut("F"):
            print("F. Lien d'invitation de ligue, iPhone 390 × 664 : « Camille t'invite », compte créé, entrée directe, premier mot")
            ctx, page, M, er = cas(nav, IPHONE, 664, requete="?ligue=abcd12&de=a1b2c3d4&src=whatsapp", monde=Monde(inscription="ok"))
            g = page.evaluate(GEO); e = page.evaluate(PE); print("   à l'arrivée :", resume(M.appels)); print("   ", g["peTexte"][:330])
            a = appele(M, "invitation_ligue")
            verif(a == [{"p_code": "ABCD12", "p_de": "a1b2c3d4"}], f"aperçu demandé avec le code et l'ami qui invite : {a}")
            verif(g["premier"] and "Camille t'invite" in g["peTexte"] and "Famille" in g["peTexte"] and "3 joueurs · toute l'actu · 1 mois" in g["peTexte"], "« Camille t'invite », la ligue, ses joueurs, sa durée")
            verif("Camille, Papa et Mamie y jouent déjà." in g["peTexte"] and "Fin de la ligue 31 janvier à 22 h" in g["peTexte"], "« Camille, Papa et Mamie y jouent déjà. », fin le 31 janvier à 22 h")
            verif(e["cta"] == "Rejoindre la ligue Famille" and e["bas"] <= e["hauteur"] and e["deborde"] == 0, f"bouton « Rejoindre la ligue Famille » visible sans défiler ({e['bas']} pour {e['hauteur']} px)")
            verif(page.evaluate("location.search") == "" and any(c.get("p_source") == "ligue" for f, c in M.appels if f == "noter_visite"), "adresse nettoyée, source « ligue »")
            photo(page, "F1-invitation")
            page.tap("#pe-rej"); page.wait_for_timeout(900)
            g = page.evaluate(GEO); print("   formulaire :", {k: g[k] for k in ("mode", "sous", "bouton", "rappel", "b")})
            verif(g["mode"] == "inscription" and g["bouton"] == "Créer mon compte et rejoindre" and "TU REJOINS" in g["rappel"] and "Famille · invité par Camille" in g["rappel"], "formulaire : « TU REJOINS · Famille · invité par Camille », « Créer mon compte et rejoindre »")
            verif(g["sous"] == "Ton pseudo s'affiche au classement de la ligue." and g["b"][1] <= g["hauteur"], f"bouton visible sans défiler ({g['b']} pour {g['hauteur']} px)")
            verif(ecrans(M) == [1, 4] and etapes(M, "form"), f"invitation vue (écran 1), « Rejoindre » (écran 4), formulaire notés ({ecrans(M)})")
            photo(page, "F2-formulaire")
            page.tap("#onb-ret"); page.wait_for_timeout(600); g = page.evaluate(GEO)
            verif(g["premier"] and "Camille t'invite" in g["peTexte"] and len(appele(M, "invitation_ligue")) == 1, "« ‹ Retour » : l'invitation revient, sans nouvelle lecture")
            page.tap("#pe-rej"); page.wait_for_timeout(600)
            page.fill("#pseudo", "Essai"); page.fill("#email", "essai@example.com"); page.fill("#mdp", "abcdef"); page.tap("#b-auth"); page.wait_for_timeout(3500)
            g = page.evaluate(GEO); e = page.evaluate(PE); print("   après inscription :", g["peTexte"][:300])
            verif(appele(M, "rejoindre_ligue") == [{"p_code": "ABCD12", "p_copie": False}], "entrée directe dans la ligue, une seule fois")
            verif(g["premier"] and g["nuit"] and "Bienvenue dans Famille" in g["peTexte"] and "Camille +4,1 %" in g["peTexte"] and "Mamie −0,8 %" in g["peTexte"] and "Toi pas encore de mot" in g["peTexte"], "« Bienvenue dans Famille », classement de la ligue, « Toi · pas encore de mot »")
            verif("Fin de la ligue le 31 janvier à 22 h" in g["peTexte"] and e["cta"] == "Choisir mon premier mot" and g["inv"] is None, "fin de la ligue rappelée, bouton « Choisir mon premier mot », invitation effacée")
            photo(page, "F3-bienvenue")
            page.tap("#pe-mot1"); page.wait_for_timeout(1500)
            e = page.evaluate(PE); g = page.evaluate(GEO); verif(e["mots"] == ["BIATHLON", "SOLDES D'HIVER", "GALETTE DES ROIS"] and "Choisis ton premier mot." in g["peTexte"], f"choix du premier mot : {e['mots']}")
            page.tap("[data-pm='$SOLDES D\\'HIVER']"); page.wait_for_timeout(300); page.tap("#pe-go"); page.wait_for_timeout(400)
            g = page.evaluate(GEO); verif("Le même montant part aussi dans ta ligue Famille." in g["peTexte"], "montant : « Le même montant part aussi dans ta ligue Famille. »")
            page.tap("[data-m='500']"); page.wait_for_timeout(200); page.tap("#pe-inv"); page.wait_for_timeout(2500)
            g = page.evaluate(GEO); print("   après l'ordre :", g["peTexte"][:260])
            verif(appele(M, "investir") == [{"t": "$SOLDES D'HIVER", "montant": 500}], "ordre au général : SOLDES D'HIVER, 500")
            verif(appele(M, "ordres_ligues") == [{"t": "$SOLDES D'HIVER", "p_sens": "investir", "montants": {"7": 500}}], "le même ordre dans la ligue Famille")
            verif("C'est investi !" in g["peTexte"] and "Aussi investi dans ta ligue Famille : 500" in g["peTexte"] and "Il te reste 9 500" in g["peTexte"], "« C'est investi ! », « Aussi investi dans ta ligue Famille : 500 », « Il te reste 9 500 »")
            photo(page, "F4-investi-ligue")
            verif(not er, "aucune erreur de script" + (" : " + " | ".join(er) if er else "")); ctx.close()

        if veut("G"):
            print("G. Invitations : lien mort ; aperçu pas encore installé ; joueur déjà connecté ; navigateur d'Instagram")
            ctx, page, M, er = cas(nav, IPHONE, 664, requete="?ligue=ZZZZ99", attente=2500)
            g = page.evaluate(GEO); e = page.evaluate(PE); toast = page.evaluate("document.getElementById('toast').hidden ? '' : document.getElementById('toast').textContent")
            verif(g["premier"] and len(e["mots"]) == 3 and g["inv"] is None and "ne marche plus" in toast, "lien mort : message, invitation oubliée, premier écran habituel")
            # le premier écran couvre toute la page : le message doit passer au-dessus de lui (26/12 : il restait caché derrière)
            dessus = page.evaluate("""() => { const m = document.getElementById('toast'), r = m.getBoundingClientRect(), x = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
                return {vu: x === m || m.contains(x), haut: Math.round(r.top), bas: Math.round(r.bottom), ecran: innerHeight}; }""")
            verif(dessus["vu"] and 0 <= dessus["haut"] and dessus["bas"] <= dessus["ecran"], f"le message est lisible par-dessus le premier écran : {dessus}")
            photo(page, "G1-lien-mort")
            verif(not er, "aucune erreur de script"); ctx.close()
            ctx, page, M, er = cas(nav, IPHONE, 664, requete="?ligue=ABCD12&de=a1b2c3d4", monde=Monde(pannes=("invitation_ligue",)), attente=2500)
            g = page.evaluate(GEO); e = page.evaluate(PE)
            verif(g["premier"] and len(e["mots"]) == 3 and g["inv"] and "ABCD12" in g["inv"], "aperçu indisponible : premier écran, l'invitation reste gardée pour après la connexion")
            verif(not er, "aucune erreur de script"); ctx.close()
            ctx, page, M, er = cas(nav, ANDROID, 839, requete="?ligue=ABCD12&de=a1b2c3d4", monde=Monde(ordres=[{"titre": "$PSG", "sens": "achat", "montant": 500, "prix": 480, "cree_le": "2026-12-20T10:00:00Z"}], solde=9500,
                                   positions=[{"titre": "$PSG", "quantite": 1.04, "investi": 500, "valeur": 520, "prix": 480, "bonus_entree": 0}]), larg=412, connecte=True, stock={"strillo-pas-" + MOI: "fini", "strillo-insta": "fait"}, attente=3500)
            g = page.evaluate(GEO); volet = page.evaluate("(document.querySelector('.feuille-v') || {innerText: ''}).innerText.replace(/\\s+/g, ' ')")
            print("   joueur connecté :", volet[:160])
            verif(not g["premier"] and "Camille t'invite dans" in volet and "Entrer dans la ligue" in volet and g["inv"] is None and not appele(M, "rejoindre_ligue"), "joueur déjà connecté : le volet habituel, avec l'ami qui invite ; rien sans son accord")
            verif(not er, "aucune erreur de script" + (" : " + " | ".join(er) if er else "")); ctx.close()
            ctx, page, M, er = cas(nav, INSTA, 600, requete="?src=insta")
            e = page.evaluate(PE); print("   Instagram 390 × 600 :", e)
            verif(len(e["mots"]) == 3 and e["deborde"] == 0, "premier écran dans le navigateur d'Instagram"); photo(page, "G1-instagram-premier")
            page.tap("[data-pm='$BIATHLON']"); page.wait_for_timeout(300); page.tap("#pe-go"); page.wait_for_timeout(400); page.tap("#pe-inv"); page.wait_for_timeout(900)
            g = page.evaluate(GEO); print("   ", {k: g[k] for k in ("mode", "bouton", "google", "note", "b", "hauteur")})
            verif(any(c.get("p_detail") == "iphone:insta" for c in etapes(M, "arrivee")) and bool(g["note"]) and "Instagram" in g["note"], "appli Instagram notée, rappel « ouvre dans Safari ou Chrome » affiché")
            verif(g["b"] and g["b"][1] <= g["hauteur"], f"bouton d'inscription visible sans défiler ({g['b']} pour {g['hauteur']} px)")
            photo(page, "G2-instagram-formulaire"); verif(not er, "aucune erreur de script"); ctx.close()

        if veut("I"):
            print("I. Ordinateur 1366 × 768 et petit téléphone 360 × 560")
            ctx, page, M, er = cas(nav, "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36", 768, larg=1366)
            page.mouse.move(300, 300); page.wait_for_timeout(300); e = page.evaluate(PE); print("   ordinateur :", e)
            verif(len(e["mots"]) == 3 and e["deborde"] == 0 and any(c.get("p_detail") == "ordi:" for c in etapes(M, "arrivee")) and ecrans(M) == [1], "premier écran, appareil ordinateur et écran 1 notés")
            photo(page, "I1-ordinateur"); verif(not er, "aucune erreur de script"); ctx.close()
            ctx, page, M, er = cas(nav, ANDROID, 560, larg=360)
            e = page.evaluate(PE); print("   360 × 560 :", e)
            verif(len(e["mots"]) == 3 and e["deborde"] == 0 and e["defile"], "petit écran : les trois mots, on fait défiler jusqu'au bouton, rien ne dépasse en largeur")
            photo(page, "I2-petit"); verif(not er, "aucune erreur de script"); ctx.close()

        if veut("J"):
            print("J. Écran Admin › Visites, avec des chiffres d'essai")
            ctx, page, M, er = cas(nav, ANDROID, 839, stock={"strillo-accueil-vu": "1", "strillo-pas-x": "fini"}, larg=412)
            html = page.evaluate("""async () => {
              const V = {depuis: '2026-12-18T23:00:00Z', total: {clics: 120, uniques: 40, nouveaux: 22}, jours: [{j: '2026-12-23', clics: 50, uniques: 20, insta: 4}, {j: '2026-12-24', clics: 70, uniques: 25, insta: 9}],
                sources: [{s: 'direct', clics: 80, uniques: 20, sans_compte: 9}, {s: 'insta', clics: 13, uniques: 8, sans_compte: 8}, {s: 'ligue', clics: 4, uniques: 3, sans_compte: 3}], inscrits: [{s: 'ligue', n: 1}], pages: []};
              const P = {depuis: V.depuis, mesure_depuis: '2026-12-24T22:10:00Z', passages: 31, personnes: 12, sans_toucher: 19, presentation: 11, ecran2: 6, fin: 4, form: 5, google: 2, envoi: 2, erreurs: 1, inscrits: 1,
                appareils: [{a: 'iphone', n: 7, i: 1}, {a: 'android', n: 4, i: 0}, {a: 'ordi', n: 1, i: 0}], applis: [{a: 'insta', n: 3, i: 0}],
                sources: [{s: 'direct', n: 6, i: 0, f: 2}, {s: 'insta', n: 3, i: 0, f: 1}, {s: 'ligue', n: 3, i: 1, f: 2}], liste_erreurs: [{e: 'deja', n: 1}]};
              sb.rpc = async f => f === 'admin_visites' ? {data: V} : f === 'admin_parcours' ? {data: P} : {data: []};
              await vAdminVisites(7);
              const avec = document.getElementById('ad-visites').innerHTML;
              document.body.innerHTML = '<div class="app" style="padding:14px;background:var(--papier);color:var(--encre)">' + avec + '</div>'; document.body.className = '';
              return {texte: document.body.innerText};
            }""")
            t = html["texte"]; print("   ", " | ".join(x for x in t.split("\n") if x.strip())[:900])
            verif("vraies personnes" in t and "Ont vu le premier écran" in t and "Ont choisi un mot" in t and "Ont validé un montant" in t and "Invitation de ligue" in t, "bloc « De la visite à l'inscription » avec les étapes du nouveau parcours")
            photo(page, "J-admin", full_page=True); verif(not er, "aucune erreur de script" + (" : " + " | ".join(er) if er else "")); ctx.close()

        if veut("K"):
            print("K. Joueur connecté : après un gain, rappel « Inviter un ami » et « Partager mon coup » (une fois par semaine)")
            pos = [{"titre": "$BIATHLON", "quantite": 5, "investi": 1000, "valeur": 1120, "prix": 200, "bonus_entree": 0}]
            ordr = [{"titre": "$BIATHLON", "sens": "achat", "montant": 1000, "prix": 200, "cree_le": "2026-12-20T10:00:00Z"}]
            avant = json.dumps({"maj": "2026-12-26T09:15:00+00:00", "total": 10000, "val": {"$BIATHLON": 1000}, "base": {x["titre"]: x["base"] for x in COTES}})
            mk = lambda: Monde(solde=9000, positions=pos, ordres=ordr)
            m1 = mk(); m1.ligues = [m1.ligue(rang=2)]
            ctx, page, M, er = cas(nav, IPHONE, 760, monde=m1, connecte=True, stock={"strillo-pas-" + MOI: "fini", "strillo-insta": "fait", "strillo-instant-" + MOI: avant}, attente=4000)
            r = page.evaluate("""() => { const f = document.querySelector('.bilan.rappel'); if (!f) return null; const b = f.querySelector('.in').getBoundingClientRect();
              return {texte: f.innerText.replace(/\\s+/g, ' ').trim(), boutons: [...f.querySelectorAll('.rap-part .g > *')].map(x => x.textContent), x: f.querySelector('a[data-rp=X]').href, wa: f.querySelector('a[data-rp=WhatsApp]').href,
                large: f.scrollWidth > f.clientWidth + 1, gong: !document.getElementById('gong').hidden, garde: localStorage.getItem('strillo-rappel')}; }""")
            print("   ", r and r["texte"][:420])
            verif(bool(r) and "Ton mot a encore monté" in r["texte"] and "BIATHLON" in r["texte"] and "+12 %" in r["texte"] and "10 120" in r["texte"] and "+120" in r["texte"], "résultat en plein écran : BIATHLON +12 %, portefeuille 10 120 · +120")
            verif(bool(r) and "Ta ligue Famille 2e sur 4" in r["texte"] and "Invite un ami dans ta ligue Famille" in r["texte"] and "Inviter un ami" in r["texte"], "ligne de la ligue et encart « Inviter un ami » dans la ligue Famille")
            verif(bool(r) and r["boutons"] == ["Instagram", "X", "WhatsApp", "Autres"] and "Partager mon coup sur les réseaux" in r["texte"], "encart « Partager mon coup sur les réseaux » : Instagram, X, WhatsApp, Autres")
            verif(bool(r) and "x.com/intent/post" in r["x"] and "src%3Dx" in r["x"] and "wa.me" in r["wa"] and "src%3Dwhatsapp" in r["wa"], "liens X et WhatsApp prêts, avec leur source")
            verif(bool(r) and not r["large"] and not r["gong"] and r["garde"] and "une fois par semaine au plus" in r["texte"], "rien ne dépasse, pas de petit gong en double, date du rappel gardée")
            photo(page, "K1-rappel-gain")
            if r:
                page.tap(".bilan.rappel [data-inv]"); page.wait_for_timeout(600)
                v = page.evaluate("(() => { const f = document.querySelector('.feuille-v'); return f ? {texte: f.innerText.replace(/\\s+/g, ' '), wa: f.querySelector('a').href, haut: f.classList.contains('haut')} : null; })()")
                print("   volet d'invitation :", v and v["texte"][:120])
                verif(bool(v) and v["haut"] and "Invite tes amis" in v["texte"] and "ABC-D12" in v["texte"], "« Inviter un ami » ouvre l'invitation de la ligue, au-dessus du rappel")
                lien = v and re.search(r"ligue%3DABCD12%26de%3D11111111", v["wa"])
                verif(bool(lien) and "Viens%20dans%20ma%20ligue" in v["wa"] and "un%20mois" in v["wa"], "message WhatsApp : « Viens dans ma ligue « Famille »… un mois… », lien avec l'ami qui invite (&de=)")
                photo(page, "K2-invitation"); page.evaluate("document.querySelector('.feuille-v').remove()")
                page.tap(".bilan.rappel [data-rp=Autres]"); page.wait_for_timeout(500)
                v = page.evaluate("(() => { const f = document.querySelector('.feuille-v.haut'); return f ? f.innerText.replace(/\\s+/g, ' ') : ''; })()")
                verif("Partager mon coup" in v and "Facebook" in v and "Copier" in v, "« Autres » ouvre le volet de partage complet"); page.evaluate("document.querySelector('.feuille-v').remove()")
                page.tap(".bilan.rappel [data-ok]"); page.wait_for_timeout(300); verif(page.evaluate("!document.querySelector('.bilan.rappel')"), "« Continuer » ferme le rappel")
            verif(not er, "aucune erreur de script" + (" : " + " | ".join(er) if er else "")); ctx.close()
            ctx, page, M, er = cas(nav, IPHONE, 760, monde=mk(), connecte=True, stock={"strillo-pas-" + MOI: "fini", "strillo-insta": "fait", "strillo-instant-" + MOI: avant, "strillo-rappel": str(int((time.time() - 2 * 86400) * 1000))}, attente=4000)
            r = page.evaluate("({rappel: !!document.querySelector('.bilan.rappel'), gong: !document.getElementById('gong').hidden, texte: document.getElementById('gong').innerText.replace(/\\s+/g, ' ')})")
            verif(not r["rappel"] and r["gong"] and "BIATHLON" in r["texte"], "rappel vu il y a 2 jours : seulement le petit résultat habituel")
            verif(not er, "aucune erreur de script" + (" : " + " | ".join(er) if er else "")); ctx.close()

        if veut("L"):
            print("L. Bilan de saison : « Inviter un ami pour janvier » et « Partager mon bilan sur les réseaux »")
            sais = {"saison": "2026-12", "joueur": MOI, "rang": 4, "nb": 12, "pct": 0.032, "valeur": 10320, "depart": 10000, "palier": "top10", "mot": "$BIATHLON", "mot_pct": 0.38}
            ctx, page, M, er = cas(nav, IPHONE, 760, monde=Monde(solde=10000, saison=sais, ordres=[{"titre": "$PSG", "sens": "achat", "montant": 500, "prix": 480, "cree_le": "2026-12-20T10:00:00Z"}]), connecte=True,
                                   stock={"strillo-pas-" + MOI: "fini", "strillo-insta": "fait"}, attente=4000)
            r = page.evaluate("""() => { const f = document.querySelector('.bilan:not(.rappel)'); if (!f) return null;
              return {texte: f.innerText.replace(/\\s+/g, ' ').trim(), boutons: [...f.querySelectorAll('.rap-part .g > *')].map(x => x.textContent), ok: f.querySelector('[data-ok]').textContent, ancien: !!f.querySelector('[data-part]'), large: f.scrollWidth > f.clientWidth + 1}; }""")
            print("   ", r and r["texte"][:520])
            verif(bool(r) and "4e sur 12" in r["texte"] and "JANVIER DÉMARRE" in r["texte"] and "On repart tous à 10 000" in r["texte"] and "Inviter un ami pour janvier" in r["texte"], "bilan : « JANVIER DÉMARRE · On repart tous à 10 000 », « Inviter un ami pour janvier »")
            verif(bool(r) and r["boutons"] == ["Instagram", "X", "WhatsApp", "Autres"] and "Partager mon bilan sur les réseaux" in r["texte"] and not r["ancien"], "encart « Partager mon bilan sur les réseaux » à la place de l'ancien bouton")
            verif(bool(r) and r["ok"] == "Démarrer janvier" and not r["large"], "bouton « Démarrer janvier », rien ne dépasse")
            photo(page, "L1-bilan", full_page=False)
            if r:
                page.evaluate("document.querySelector('.bilan:not(.rappel)').scrollTo(0, 9999)"); page.wait_for_timeout(200); photo(page, "L2-bilan-bas")
                page.tap(".bilan:not(.rappel) [data-inv]"); page.wait_for_timeout(500)
                v = page.evaluate("(() => { const f = document.querySelector('.feuille-v.haut'); return f ? f.innerText.replace(/\\s+/g, ' ') : ''; })()")
                verif("Inviter des amis" in v and "Viens jouer avec moi" in v, "sans ligue : « Inviter un ami » ouvre l'invitation au jeu"); page.evaluate("document.querySelector('.feuille-v').remove()")
                page.tap(".bilan:not(.rappel) [data-ok]"); page.wait_for_timeout(300)
                verif(page.evaluate("!document.querySelector('.bilan') && localStorage.getItem('strillo-bilan') === '2026-12'"), "« Démarrer janvier » ferme le bilan, vu une fois")
            verif(not er, "aucune erreur de script" + (" : " + " | ".join(er) if er else "")); ctx.close()

        if veut("M"):
            print("M. Fin de saison : fenêtre « on repart tous à 10 000 » (31/12)")
            o = [{"titre": "$PSG", "sens": "achat", "montant": 500, "prix": 480, "cree_le": "2026-12-20T10:00:00Z"}]
            txt = "(() => { const f = document.querySelector('.insta-p'); return f ? f.innerText.replace(/\\s+/g, ' ') : ''; })()"
            for heures, deja, attendu in ((10, None, "Ce soir à minuit, on repart tous à 10 000"), (30, None, "Demain soir à minuit"), (72, None, ""), (10, "2027-01", "")):
                st = {"strillo-pas-" + MOI: "fini", "strillo-insta": "fait"}
                if deja: st["strillo-remise"] = deja
                ctx, page, M, er = cas(nav, IPHONE, 664, monde=Monde(solde=9500, ordres=o, fin_dans=heures), connecte=True, stock=st, attente=5000)
                t = page.evaluate(txt)
                verif((attendu in t) if attendu else not t, f"fin dans {heures} h, déjà vue : {bool(deja)} → « {t[:400]} »")
                if heures == 10 and not deja:
                    photo(page, "M1-remise")
                    verif(page.evaluate("(() => { const b = document.querySelector('.insta-p .in').getBoundingClientRect(); return b.top >= 0 && b.bottom <= innerHeight; })()"), "la fenêtre tient dans l'écran")
                    page.tap(".insta-p [data-ok]"); page.wait_for_timeout(600)
                    verif(page.evaluate("!document.querySelector('.insta-p') && location.hash === '#ligue' && localStorage.getItem('strillo-remise') === '2027-01'"), "« Voir le classement » ferme la fenêtre et ouvre le Classement, vue une fois")
                verif(not er, "aucune erreur de script" + (" : " + " | ".join(er) if er else "")); ctx.close()
            ctx, page, M, er = cas(nav, IPHONE, 664, monde=Monde(solde=10000, fin_dans=10), connecte=True, stock={"strillo-insta": "fait"}, attente=5000)
            verif(not page.evaluate(txt), "joueur sans aucun ordre : pas de fenêtre"); ctx.close()
        nav.close()
    srv.shutdown()
    print("\n" + ("TOUT EST BON" if not pb else f"{len(pb)} PROBLÈME(S) : " + " ; ".join(pb)))
    sys.exit(1 if pb else 0)


if __name__ == "__main__":
    main()
