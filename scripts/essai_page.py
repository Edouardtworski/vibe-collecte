#!/usr/bin/env python3
"""Essai local de page/jouer.html AVANT mise en ligne (24/12, compteurs et formulaire d'inscription).

La page est servie depuis le dépôt ; tout le réseau est simulé (base, Google, polices) : rien n'est écrit dans le jeu.
Pour chaque cas (première visite, retour sans compte, joueur déconnecté, notification, équipe, invitation de ligue,
navigateur d'Instagram, robot, ordinateur, écran Admin) on regarde ce que la page affiche et ce qu'elle envoie aux
compteurs. Captures dans /tmp/essai. Code de sortie 1 si une vérification échoue.

Usage : python3 scripts/essai_page.py        (il faut Playwright pour Python et un Chrome ou un Chromium)
  CHROME=/chemin/vers/chrome   navigateur à utiliser (par défaut /usr/bin/google-chrome, sinon celui de Playwright)
  SUPABASE_JS=/chemin/supabase.js   bibliothèque de la base (sinon téléchargée une fois par npm dans /tmp/essai-lib)
"""
import json, os, re, shutil, subprocess, sys, tarfile, threading, http.server, functools
from playwright.sync_api import sync_playwright

DEPOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "page")
SITE = "/tmp/site_test"
SORTIE = "/tmp/essai"
PORT = 8765
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")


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
COTES = [{"titre": "$AMANDINE PETIT", "cat": "culture", "prix": 396, "var24h": 2.57, "mentions24h": 14, "sensible": False},
         {"titre": "$BIATHLON", "cat": "sport", "prix": 210, "var24h": 0.8, "mentions24h": 9, "sensible": False}]

IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
INSTA = IPHONE.replace("Version/17.5 Mobile/15E148 Safari/604.1", "Mobile/15E148 Instagram 356.0.0.31.95 (iPhone14,5; iOS 17_5; fr_FR; fr; scale=3.00; 1170x2532; 668104345)")
ANDROID = "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36"
ROBOT = "Mozilla/5.0 (Linux; Android 6.0.1; Nexus 5X Build/MMB29P) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"


def servir():
    shutil.rmtree(SITE, ignore_errors=True); shutil.copytree(DEPOT, SITE)
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=SITE)
    class Silence(h.func):
        def log_message(self, *a): pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(Silence, directory=SITE))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def cas(nav, nom, ua, haut, stock=None, requete="", session=None, inscription="refus", geste=True, larg=390):
    """Ouvre la page dans un contexte neuf ; renvoie (page, appels notés)."""
    ctx = nav.new_context(viewport={"width": larg, "height": haut}, user_agent=ua, device_scale_factor=2, locale="fr-FR",
                          timezone_id="Europe/Paris", service_workers="block", has_touch=larg < 800, is_mobile=larg < 800)
    init = "Object.defineProperty(navigator, 'webdriver', {get: () => false});"
    for k, v in (stock or {}).items():
        init += f"try {{ if (location.hostname === '127.0.0.1') localStorage.setItem({json.dumps(k)}, {json.dumps(v)}); }} catch (e) {{}}"
    ctx.add_init_script(init)
    appels, erreurs = [], []

    def base(route):
        r = route.request; u = r.url; corps = r.post_data or ""
        m = re.search(r"/rpc/(\w+)", u)
        if m and m.group(1).startswith("noter"):
            try: appels.append((m.group(1), json.loads(corps)))
            except Exception: appels.append((m.group(1), corps))
            return route.fulfill(status=204, body="")
        if "/auth/v1/signup" in u:
            if inscription == "refus":
                return route.fulfill(status=422, content_type="application/json", body=json.dumps({"code": 422, "error_code": "user_already_exists", "msg": "User already registered"}))
        if "/auth/v1/" in u:
            return route.fulfill(status=400, content_type="application/json", body=json.dumps({"code": 400, "error_code": "invalid_credentials", "msg": "Invalid login credentials"}))
        if "/rest/v1/revues" in u:
            if "select=cle" in u: return route.fulfill(status=200, content_type="application/json", body=json.dumps([{"cle": REVUE["cle"]}]))
            return route.fulfill(status=200, content_type="application/json", body=json.dumps({"donnees": REVUE}))
        if "/rest/v1/cotes" in u: return route.fulfill(status=200, content_type="application/json", body=json.dumps(COTES))
        if m and m.group(1) == "pourquoi": return route.fulfill(status=200, content_type="application/json", body=json.dumps([{"titre": "Amandine Petit en tournée", "source": "telerama.fr", "url": "https://x/9"}]))
        if m and m.group(1) == "courbes_mini_json": return route.fulfill(status=200, content_type="application/json", body="{}")
        return route.fulfill(status=200, content_type="application/json", body="[]")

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
    page.wait_for_timeout(1800)
    return ctx, page, appels, erreurs


def resume(appels):
    out = []
    for f, c in appels:
        if f == "noter_visite": out.append(f"visite[{c.get('p_source')},{'connecté' if c.get('p_connecte') else 'sans compte'}]")
        elif f == "noter_visiteur": out.append(f"écran{c.get('p_ecran')}")
        elif f == "noter_etape": out.append(f"étape:{c.get('p_etape')}" + (f"({c.get('p_detail')})" if c.get('p_detail') else ""))
        else: out.append(f)
    return " · ".join(out) or "rien"


GEO = """() => { const r = id => { const e = document.getElementById(id); if (!e || e.hidden || !e.offsetParent) return null; const b = e.getBoundingClientRect(); return [Math.round(b.top), Math.round(b.bottom)]; };
  return {hauteur: innerHeight, mode: document.getElementById('e-connexion').classList.contains('insc') ? 'inscription' : 'connexion', presentation: !document.getElementById('accueil').hidden,
    titre: document.getElementById('onb-t').textContent, bouton: document.getElementById('b-auth').textContent, b: r('b-auth'), google: r('g-btn'), note: r('g-note') && document.getElementById('g-note').textContent,
    pseudo: r('pseudo'), email: r('email'), mdp: r('mdp'), bascule: r('b-bascule-auth'), oubli: r('b-oubli'), legal: (() => { const e = document.querySelector('.legal-lien'); const b = e.getBoundingClientRect(); return [Math.round(b.top), Math.round(b.bottom)]; })(),
    defile: document.documentElement.scrollHeight > innerHeight + 2, prompt: window.__gsiPrompt || 0, itp: window.__gsi && window.__gsi.itp_support}; }"""


def main():
    os.makedirs(SORTIE, exist_ok=True)
    srv = servir(); pb = []
    def verif(cond, texte):
        print(("  ✅ " if cond else "  ❌ ") + texte)
        if not cond: pb.append(texte)
    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"]) if os.path.exists(CHROME) else p.chromium.launch()

        print("A. Première visite, iPhone 390 × 664")
        ctx, page, ap, er = cas(nav, "A", IPHONE, 664)
        g = page.evaluate(GEO); print("   à l'arrivée :", resume(ap))
        verif(g["presentation"], "présentation affichée")
        verif(not any(f == "noter_etape" and c.get("p_etape") == "touche" for f, c in ap), "pas de « touche » sans geste")
        verif(any(f == "noter_etape" and c.get("p_etape") == "arrivee" and c.get("p_detail") == "iphone:" for f, c in ap), "appareil iPhone noté à l'arrivée")
        verif(not any(f == "noter_visiteur" for f, c in ap), "présentation pas encore notée : aucun geste (un robot s'arrête ici)")
        page.screenshot(path=f"{SORTIE}/A1-ecran1.jpg", type="jpeg", quality=80)
        for i in range(2):
            page.tap("#acc-suivant"); page.wait_for_timeout(900)
        page.screenshot(path=f"{SORTIE}/A3-ecran3.jpg", type="jpeg", quality=80)
        rv = page.evaluate("[document.getElementById('acc-rv-1').innerText, document.getElementById('acc-rv-2').innerText]")
        print("   écran revue :", [x.replace("\n", " | ") for x in rv])
        verif(not re.search(r"PANTIN|tribunal|bless", " ".join(rv), re.I), "écran de la revue sans fait divers")
        verif("BIATHLON" in rv[0] and "AVATAR" in rv[1], "sujets légers retenus dans l'ordre (BIATHLON, AVATAR)")
        page.tap("#acc-suivant"); page.wait_for_timeout(900); page.tap("#acc-suivant"); page.wait_for_timeout(900)
        g = page.evaluate(GEO); print("   après la présentation :", resume(ap)); print("   formulaire :", {k: g[k] for k in ("mode", "titre", "bouton", "google", "pseudo", "email", "mdp", "b", "bascule", "oubli", "legal", "defile", "prompt", "itp")})
        verif(g["mode"] == "inscription" and g["bouton"] == "Créer mon compte gratuit", "formulaire d'inscription, bouton « Créer mon compte gratuit »")
        verif(g["b"] and g["b"][1] <= g["hauteur"], f"bouton visible sans défiler ({g['b']} pour {g['hauteur']} px)")
        verif(any(f == "noter_etape" and c.get("p_etape") == "touche" for f, c in ap), "« a touché l'écran » noté au premier geste")
        verif(any(f == "noter_etape" and c.get("p_etape") == "form" for f, c in ap), "formulaire affiché noté")
        verif([c.get("p_ecran") for f, c in ap if f == "noter_visiteur"] == [1, 2, 3, 4], "écrans 1 à 4 notés")
        verif(g["itp"] is False, "proposition Google du bas d'écran coupée sur iPhone (itp_support false)")
        page.screenshot(path=f"{SORTIE}/A5-inscription.jpg", type="jpeg", quality=80)
        page.tap("#faux-google"); page.wait_for_timeout(400)
        verif(any(f == "noter_etape" and c.get("p_etape") == "google" for f, c in ap), "bouton Google touché noté")
        page.tap("#b-auth"); page.wait_for_timeout(400)
        verif(any(f == "noter_etape" and c.get("p_etape") == "erreur" and c.get("p_detail") == "saisie" for f, c in ap), "champ mal rempli noté")
        page.fill("#pseudo", "Essai"); page.fill("#email", "essai@example.com"); page.fill("#mdp", "abcdef"); page.tap("#b-auth"); page.wait_for_timeout(900)
        msg = page.evaluate("document.getElementById('m-auth').hidden ? '' : document.getElementById('m-auth').textContent")
        print("   après envoi :", resume(ap[-3:]), "| message :", msg)
        verif(any(f == "noter_etape" and c.get("p_etape") == "envoi" for f, c in ap), "formulaire envoyé noté")
        verif(any(f == "noter_etape" and c.get("p_etape") == "erreur" and c.get("p_detail") == "deja" for f, c in ap), "refus « e-mail déjà inscrit » noté")
        page.screenshot(path=f"{SORTIE}/A6-refus.jpg", type="jpeg", quality=80)
        page.tap("#b-bascule-auth"); page.wait_for_timeout(300)
        g = page.evaluate(GEO); print("   bascule vers connexion :", {k: g[k] for k in ("mode", "titre", "bouton", "email", "mdp", "b", "oubli")})
        verif(g["mode"] == "connexion" and g["bouton"] == "Se connecter" and g["oubli"], "mode connexion : « Se connecter », mot de passe oublié visible")
        page.screenshot(path=f"{SORTIE}/A7-connexion.jpg", type="jpeg", quality=80)
        verif(not er, "aucune erreur de script" + (" : " + " | ".join(er) if er else "")); ctx.close()

        print("B. Visiteur qui revient sans compte (présentation déjà vue), Android 412 × 839")
        ctx, page, ap, er = cas(nav, "B", ANDROID, 839, stock={"strillo-accueil-vu": "1", "strillo-visiteur": "abc123def456ghi"}, larg=412)
        g = page.evaluate(GEO); print("   ", resume(ap), "|", {k: g[k] for k in ("presentation", "mode", "bouton", "b", "prompt")})
        verif(not g["presentation"] and g["mode"] == "inscription", "formulaire d'inscription d'office")
        verif(any(f == "noter_etape" and c.get("p_etape") == "form" for f, c in ap), "formulaire affiché noté")
        verif(not any(f == "noter_visiteur" for f, c in ap), "pas de présentation notée")
        verif(g["prompt"] >= 1, "proposition Google « Continuer en tant que… » toujours demandée sur Android")
        page.screenshot(path=f"{SORTIE}/B-retour.jpg", type="jpeg", quality=80); verif(not er, "aucune erreur de script"); ctx.close()

        print("C. Joueur déconnecté (a déjà eu un compte sur ce téléphone)")
        ctx, page, ap, er = cas(nav, "C", IPHONE, 664, stock={"strillo-accueil-vu": "1", "strillo-pas-1234": "fini"})
        g = page.evaluate(GEO); print("   ", resume(ap), "|", {k: g[k] for k in ("presentation", "mode", "bouton", "titre")})
        verif(not g["presentation"] and g["mode"] == "connexion", "« Se connecter » d'office")
        verif(not any(f == "noter_etape" and c.get("p_etape") == "form" for f, c in ap), "pas de « formulaire d'inscription » noté")
        page.fill("#email", "essai@example.com"); page.fill("#mdp", "abcdef"); page.tap("#b-auth"); page.wait_for_timeout(700)
        msg = page.evaluate("document.getElementById('m-auth').textContent")
        verif("incorrect" in msg and not any(f == "noter_etape" and c.get("p_etape") in ("envoi", "erreur") for f, c in ap), "connexion refusée : message affiché, rien de noté côté inscription")
        verif(not er, "aucune erreur de script"); ctx.close()

        print("D. Arrivée par une notification, sans compte dans ce navigateur")
        ctx, page, ap, er = cas(nav, "D", ANDROID, 839, requete="?src=notif#portefeuille", larg=412)
        page.tap("#email"); page.wait_for_timeout(500)
        g = page.evaluate(GEO); print("   ", resume(ap), "|", {k: g[k] for k in ("presentation", "mode", "bouton")})
        verif(not ap, "rien de compté"); verif(not g["presentation"] and g["mode"] == "connexion", "pas de présentation, « Se connecter »")
        verif(not er, "aucune erreur de script"); ctx.close()

        print("E. Appareil de l'équipe (?equipe=1)")
        ctx, page, ap, er = cas(nav, "E", IPHONE, 664, requete="?equipe=1")
        page.tap("#acc-suivant"); page.wait_for_timeout(700)
        drap = page.evaluate("localStorage.getItem('strillo-equipe')")
        print("   ", resume(ap), "| drapeau :", drap)
        verif(not ap and drap == "1", "rien de compté, drapeau gardé dans le navigateur"); verif(not er, "aucune erreur de script"); ctx.close()

        print("F. Lien d'invitation de ligue")
        ctx, page, ap, er = cas(nav, "F", IPHONE, 664, requete="?ligue=ABCD12")
        page.touchscreen.tap(195, 300); page.wait_for_timeout(500)
        print("   ", resume(ap))
        verif(any(f == "noter_visiteur" and c.get("p_ecran") == 1 for f, c in ap), "un simple toucher de l'écran suffit à noter la présentation (écran 1)")
        verif(any(f == "noter_visite" and c.get("p_source") == "ligue" for f, c in ap), "source « ligue » (avant : « direct »)"); verif(not er, "aucune erreur de script"); ctx.close()

        print("G. Navigateur intégré d'Instagram, iPhone 390 × 600")
        ctx, page, ap, er = cas(nav, "G", INSTA, 600, requete="?src=insta")
        page.tap("#acc-direct"); page.wait_for_timeout(900)
        g = page.evaluate(GEO); print("   ", resume(ap)); print("   ", {k: g[k] for k in ("mode", "bouton", "google", "note", "b", "hauteur")})
        verif(any(f == "noter_etape" and c.get("p_etape") == "arrivee" and c.get("p_detail") == "iphone:insta" for f, c in ap), "appli Instagram notée")
        verif(bool(g["note"]) and "Instagram" in g["note"], "rappel « ouvre dans Safari ou Chrome » affiché")
        verif(g["b"] and g["b"][1] <= g["hauteur"], f"bouton visible sans défiler ({g['b']} pour {g['hauteur']} px)")
        page.screenshot(path=f"{SORTIE}/G-instagram.jpg", type="jpeg", quality=80); verif(not er, "aucune erreur de script"); ctx.close()

        print("H. Robot déclaré (Googlebot)")
        ctx, page, ap, er = cas(nav, "H", ROBOT, 839, larg=412)
        page.tap("#acc-suivant"); page.wait_for_timeout(700)
        print("   ", resume(ap)); verif(not ap, "rien de compté"); verif(not er, "aucune erreur de script"); ctx.close()

        print("I. Ordinateur 1366 × 768, première visite")
        ctx, page, ap, er = cas(nav, "I", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36", 768, larg=1366)
        page.mouse.move(300, 300); page.wait_for_timeout(300); page.click("#acc-direct"); page.wait_for_timeout(900)
        g = page.evaluate(GEO); print("   ", resume(ap)); print("   ", {k: g[k] for k in ("mode", "bouton", "b", "hauteur")})
        verif(any(f == "noter_etape" and c.get("p_detail") == "ordi:" for f, c in ap), "appareil ordinateur noté")
        page.screenshot(path=f"{SORTIE}/I-ordinateur.jpg", type="jpeg", quality=80); verif(not er, "aucune erreur de script"); ctx.close()
        print("J. Écran Admin › Visites, avec des chiffres d'essai")
        ctx, page, ap, er = cas(nav, "J", ANDROID, 839, stock={"strillo-accueil-vu": "1"}, larg=412)
        html = page.evaluate("""async () => {
          const V = {depuis: '2026-12-18T23:00:00Z', total: {clics: 120, uniques: 40, nouveaux: 22}, jours: [{j: '2026-12-23', clics: 50, uniques: 20, insta: 4}, {j: '2026-12-24', clics: 70, uniques: 25, insta: 9}],
            sources: [{s: 'direct', clics: 80, uniques: 20, sans_compte: 9}, {s: 'insta', clics: 13, uniques: 8, sans_compte: 8}, {s: 'ligue', clics: 4, uniques: 3, sans_compte: 3}], inscrits: [{s: 'ligue', n: 1}], pages: []};
          const P = {depuis: V.depuis, mesure_depuis: '2026-12-24T22:10:00Z', passages: 31, personnes: 12, sans_toucher: 19, presentation: 11, ecran2: 6, fin: 4, form: 5, google: 2, envoi: 2, erreurs: 1, inscrits: 1,
            appareils: [{a: 'iphone', n: 7, i: 1}, {a: 'android', n: 4, i: 0}, {a: 'ordi', n: 1, i: 0}], applis: [{a: 'insta', n: 3, i: 0}],
            sources: [{s: 'direct', n: 6, i: 0, f: 2}, {s: 'insta', n: 3, i: 0, f: 1}, {s: 'ligue', n: 3, i: 1, f: 2}], liste_erreurs: [{e: 'deja', n: 1}]};
          sb.rpc = async f => f === 'admin_visites' ? {data: V} : f === 'admin_parcours' ? {data: P} : {data: []};
          await vAdminVisites(7);
          const sansP = (async () => { sb.rpc = async f => f === 'admin_visites' ? {data: V} : {error: {message: 'Could not find the function public.admin_parcours'}}; await vAdminVisites(7); return document.getElementById('ad-visites').innerText.includes('VISITE À L'); });
          const avec = document.getElementById('ad-visites').innerHTML;
          document.body.innerHTML = '<div class="app" style="padding:14px;background:var(--papier);color:var(--encre)">' + avec + '</div>'; document.body.className = '';
          return {texte: document.body.innerText};
        }""")
        t = html["texte"]; print("   ", " | ".join(x for x in t.split("\n") if x.strip())[:1500])
        verif("12" in t and "vraies personnes" in t and "robots probables" in t and "Invitation de ligue" in t and "e-mail déjà inscrit" in t, "bloc « De la visite à l'inscription » affiché avec ses chiffres")
        page.screenshot(path=f"{SORTIE}/J-admin.jpg", type="jpeg", quality=80, full_page=True)
        verif(not er, "aucune erreur de script" + (" : " + " | ".join(er) if er else "")); ctx.close()
        nav.close()
    srv.shutdown()
    print("\n" + ("TOUT EST BON" if not pb else f"{len(pb)} PROBLÈME(S) : " + " ; ".join(pb)))
    sys.exit(1 if pb else 0)


if __name__ == "__main__":
    main()
