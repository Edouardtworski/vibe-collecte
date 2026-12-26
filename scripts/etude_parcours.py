#!/usr/bin/env python3
"""Parcours d'un nouveau visiteur (24/12/2026, demande d'Eddy : « teste tout ») : captures d'écran et temps de chargement.

Ouvre strillo.fr/jouer.html?src=insta comme quelqu'un qui arrive d'Instagram, sur plusieurs téléphones :
  - Android (Chrome), iPhone (Safari), navigateur intégré d'Instagram sur Android et sur iPhone (même page, en se
    présentant comme l'appli Instagram), Android avec un réseau mobile lent, et un ordinateur ;
  - mesure : temps avant de voir la présentation, avant les vrais chiffres, poids et nombre de fichiers chargés ;
  - capture chaque écran de la présentation, puis le formulaire d'inscription ; note si le bouton d'inscription est
    visible sans faire défiler, combien de champs il y a, et ce que donne le bouton « Continuer avec Google » ;
  - capture ce que voit un visiteur qui revient après avoir fermé la présentation.
Rien n'est écrit dans le jeu : les appels qui comptent les visites sont bloqués, aucun compte n'est créé, aucun
identifiant n'est tapé. 26/12 : le rapport liste ces appels bloqués (champ `compteurs` : nom, étape, écran, source ; jamais
l'identifiant du téléphone), pour vérifier ce que le site en ligne envoie aux compteurs. Résultat : dossier `parcours/` (captures JPEG + mesures.json) et rapport dans le journal.

  etude_parcours.py [dossier]
"""
import json
import os
import sys
import time
from collections import Counter
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

SITE = "https://strillo.fr/jouer.html?src=insta"
UA_INSTA_ANDROID = ("Mozilla/5.0 (Linux; Android 14; SM-S911B Build/UP1A.231005.007; wv) AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Version/4.0 Chrome/131.0.6778.135 Mobile Safari/537.36 Instagram 361.0.0.46.88 Android "
                    "(34/14; 480dpi; 1080x2340; samsung; SM-S911B; dm1q; qcom; fr_FR; 674675155)")
UA_INSTA_IOS = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/22B83 "
                "Instagram 361.0.0.35.82 (iPhone15,2; iOS 18_1; fr_FR; fr; scale=3.00; 1179x2556; 674117118)")
# (nom, moteur, appareil Playwright, user-agent, réseau lent, essai du bouton Google)
CAS = [
    ("android", "chromium", "Pixel 7", None, False, True),
    ("android-instagram", "chromium", "Pixel 7", UA_INSTA_ANDROID, False, True),
    ("iphone", "webkit", "iPhone 14", None, False, False),
    ("iphone-instagram", "webkit", "iPhone 14", UA_INSTA_IOS, False, True),
    ("android-reseau-lent", "chromium", "Pixel 7", None, True, False),
    ("ordinateur", "chromium", None, None, False, False),
]
FORMULAIRE = """() => {
  const r = e => { if (!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.top), Math.round(b.bottom)]; };
  return {hauteur: innerHeight, bouton: r(document.getElementById('b-auth')), texte_bouton: document.getElementById('b-auth').textContent.trim(),
          google_affiche: !document.getElementById('g-zone').hidden, google: r(document.getElementById('g-btn')),
          champs: [...document.querySelectorAll('#f-auth input')].filter(i => i.offsetParent !== null).map(i => i.id),
          defile: document.documentElement.scrollHeight > innerHeight + 4};
}"""


def parcours(p, sortie, nom, moteur, appareil, ua, lent, google):
    res = {"cas": nom}
    nav = getattr(p, moteur).launch()
    opts = dict(p.devices[appareil]) if appareil else {"viewport": {"width": 1366, "height": 768}}
    opts.pop("default_browser_type", None)
    opts.update(device_scale_factor=2, locale="fr-FR", timezone_id="Europe/Paris", service_workers="block")
    if ua:
        opts["user_agent"] = ua
    ctx = nav.new_context(**opts)
    # Sur strillo.fr seulement, la page est vue comme par un vrai visiteur (sinon elle cache le bouton Google aux robots) ;
    # les pages de Google, elles, voient bien un robot : on ne cherche pas à passer leurs contrôles.
    ctx.add_init_script("if (/(^|\\.)strillo\\.fr$/.test(location.hostname)) Object.defineProperty(navigator, 'webdriver', {get: () => false});")
    # Rien n'est compté dans le jeu : ni la visite, ni l'ouverture de la présentation (sinon Eddy recevrait une alerte), ni rien d'autre
    # 26/12 : on note au passage ce que la page voulait envoyer aux compteurs (nom de l'appel, étape, écran, source),
    # jamais l'identifiant du téléphone : c'est la preuve, sur le site en ligne, que les compteurs reçoivent bien un visiteur.
    appels = []

    def compteur(route):
        try:
            d = route.request.post_data_json or {}
        except Exception:
            d = {}
        det = [str(d[k]) for k in ("p_etape", "p_detail", "p_ecran", "p_source", "p_page", "p_type") if d.get(k) not in (None, "")]
        appels.append(urlparse(route.request.url).path.rsplit("/", 1)[-1] + ("(" + ", ".join(det) + ")" if det else ""))
        route.fulfill(status=204, body="")
    ctx.route("**/rest/v1/rpc/noter*", compteur)
    page = ctx.new_page()
    erreurs, echecs, poids, nb = [], [], Counter(), [0]
    page.on("pageerror", lambda e: erreurs.append(str(e)[:160]))
    page.on("console", lambda m: erreurs.append("console : " + m.text[:140]) if m.type == "error" else None)
    page.on("requestfailed", lambda r: echecs.append(urlparse(r.url).hostname or r.url[:60]))
    # 24/12 : quelle adresse répond en erreur (une erreur 500 vue deux fois sans savoir d'où elle venait) ; sans les paramètres
    refus = []
    page.on("response", lambda r: refus.append(f"{r.status} {(urlparse(r.url).hostname or '')}{urlparse(r.url).path[-70:]}") if r.status >= 400 else None)

    def fini(r):
        try:
            s = r.sizes()
            poids[urlparse(r.url).hostname or "?"] += s["responseBodySize"] + s["responseHeadersSize"]
            nb[0] += 1
        except Exception:
            pass
    page.on("requestfinished", fini)

    def photo(etiquette):
        page.screenshot(path=os.path.join(sortie, f"{nom}_{etiquette}.jpg"), type="jpeg", quality=68)

    try:
        if lent:                                      # réseau mobile lent (≈ 1,6 Mbit/s, 150 ms) et téléphone 4 fois plus lent
            cdp = ctx.new_cdp_session(page)
            cdp.send("Network.enable")
            cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 150,
                                                         "downloadThroughput": 1.6 * 1024 * 1024 / 8, "uploadThroughput": 750 * 1024 / 8})
            cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
        t0 = time.time()
        page.goto(SITE, wait_until="commit", timeout=120000)
        attente = 0
        while True:                                   # ce que le visiteur voit en attendant la présentation
            try:
                page.wait_for_selector("#accueil:not([hidden])", timeout=1000)
                break
            except Exception:
                attente += 1
                if attente in (1, 3, 6, 10):
                    photo(f"0-attente-{attente}s")
                if attente > 90:
                    raise
        res["presentation_s"] = round(time.time() - t0, 1)
        res["chargement_ms"] = page.evaluate("""() => { const n = performance.getEntriesByType('navigation')[0] || {};
            const p = Object.fromEntries(performance.getEntriesByType('paint').map(e => [e.name, Math.round(e.startTime)]));
            return Object.assign({premier_octet: Math.round(n.responseStart || 0), page_lue: Math.round(n.domContentLoadedEventEnd || 0),
                                  page_ko: Math.round((n.transferSize || 0) / 1024)}, p); }""")
        photo("1-ecran1-a-l-arrivee")
        try:
            page.wait_for_function("document.getElementById('acc-mot').textContent !== 'SAINTELYON'", timeout=20000)
            res["vrais_chiffres_s"] = round(time.time() - t0, 1)
        except Exception:
            res["vrais_chiffres_s"] = None
        page.wait_for_timeout(1500)
        photo("1-ecran1")
        res["mot_du_jour"] = page.inner_text("#acc-mot")
        res["bas_ecran1"] = page.evaluate("""() => { const b = e => { const x = document.getElementById(e); if (!x) return null; const r = x.getBoundingClientRect();
            return {haut: Math.round(r.top), bas: Math.round(r.bottom), visible: !x.hidden && r.bottom <= innerHeight && r.height > 0, texte: x.textContent.trim().slice(0, 40)}; };
            return {hauteur: innerHeight, suivant: b('acc-suivant'), direct: b('acc-direct'), passer: b('acc-passer')}; }""")
        res["poids_ko_ecran1"] = round(sum(poids.values()) / 1024)
        res["fichiers_ecran1"] = nb[0]
        res["poids_par_site_ko"] = {h: round(v / 1024) for h, v in poids.most_common(8)}
        n = 1
        while n < 8 and page.inner_text("#acc-suivant").strip() == "Suivant":
            page.click("#acc-suivant")
            page.wait_for_timeout(1800)
            n += 1
            photo(f"{n}-ecran{n}")
        res["ecrans"] = n
        res["dernier_bouton"] = page.inner_text("#acc-suivant").strip()
        page.click("#acc-suivant")
        page.wait_for_selector("#f-auth", state="visible", timeout=15000)
        page.wait_for_timeout(4500)                   # le bouton Google met un moment à s'afficher
        photo(f"{n + 1}-inscription")
        res["inscription"] = page.evaluate(FORMULAIRE)
        if google and res["inscription"]["google_affiche"]:
            try:                                      # que donne « Continuer avec Google » ? (on ne tape rien : on regarde seulement la fenêtre)
                with page.expect_popup(timeout=15000) as pop:
                    page.frame_locator("#g-btn iframe").locator("div[role=button]").first.click(timeout=8000)
                f = pop.value
                f.wait_for_load_state("domcontentloaded", timeout=20000)
                f.wait_for_timeout(3500)
                f.screenshot(path=os.path.join(sortie, f"{nom}_{n + 2}-google.jpg"), type="jpeg", quality=68)
                res["google"] = {"adresse": f.url[:110], "texte": " ".join(f.inner_text("body").split())[:300]}
                f.close()
            except Exception as e:
                res["google"] = {"erreur": str(e)[:200]}
                photo(f"{n + 2}-google-rien")
        page.reload(wait_until="domcontentloaded")    # le visiteur revient plus tard, présentation déjà fermée
        page.wait_for_timeout(5000)
        photo(f"{n + 3}-retour")
        res["retour"] = page.evaluate("""() => ({presentation: !document.getElementById('accueil').hidden,
            bouton: (document.getElementById('b-auth') || {}).textContent, pseudo_demande: !document.getElementById('bloc-pseudo').hidden})""")
    except Exception as e:
        res["erreur"] = str(e)[:300]
        try:
            photo("erreur")
        except Exception:
            pass
    res["erreurs_page"] = erreurs[:6]
    res["fichiers_en_echec"] = dict(Counter(echecs).most_common(6))
    res["reponses_en_erreur"] = dict(Counter(refus).most_common(8))
    res["compteurs"] = appels[:60]
    res["poids_total_ko"] = round(sum(poids.values()) / 1024)
    nav.close()
    return res


def main():
    sortie = sys.argv[1] if len(sys.argv) > 1 else "parcours"
    os.makedirs(sortie, exist_ok=True)
    tout = []
    with sync_playwright() as p:
        for cas in CAS:
            r = parcours(p, sortie, *cas)
            tout.append(r)
            print(f"  {cas[0]} : fait", flush=True)
    json.dump(tout, open(os.path.join(sortie, "mesures.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("RAPPORT-DEBUT")
    for r in tout:
        print(json.dumps(r, ensure_ascii=False))
    print("RAPPORT-FIN")


if __name__ == "__main__":
    main()
