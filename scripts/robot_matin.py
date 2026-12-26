#!/usr/bin/env python3
"""Robot du matin (7/12, demande d'Eddy) : ouvre le jeu comme un nouveau visiteur et vérifie que tout s'affiche.

Chaque matin (robot.yml), dans un vrai navigateur (Chromium, Playwright) :
  - la page strillo.fr/jouer.html se charge sans erreur de script ;
  - le premier écran s'ouvre avec ses trois mots qui montent, un mot et un montant se choisissent, le formulaire
    d'inscription apparaît avec le rappel du choix ; la présentation s'ouvre encore par « Comment ça marche ? » ;
  - les fichiers publiés avec la page sont frais : cours (< 40 min, > 1 000 mots), journaux radio, vidéos ;
  - la revue de presse du jour existe ; le bandeau d'actualité et une courbe se lisent (clé publique, comme un joueur).
Rien n'est écrit dans le jeu (le visiteur robot n'est pas compté : navigator.webdriver). En cas de problème :
alerte à l'admin (notification + bandeau + écran Admin, comme les alertes de santé) et échec du workflow.
Lancé à la main avec « alerte = non » (ROBOT_ALERTE) : simple essai, l'admin n'est pas prévenu.
"""
import json
import time
import os
import sys
import urllib.request
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SITE = "https://strillo.fr/"
PUB_URL = "https://kyuryckivpqgoqqwsplv.supabase.co"
PUB_CLE = "sb_publishable_r2jd7RRvzI_VLL62Lbik_w_89Svu7pH"   # clé publique de page/config.js


def lire_json(url, entetes=None):
    req = urllib.request.Request(url, headers={"User-Agent": "STRILLO-robot", **(entetes or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def publique(chemin, corps=None):
    h = {"apikey": PUB_CLE, "Authorization": "Bearer " + PUB_CLE, "Content-Type": "application/json"}
    req = urllib.request.Request(PUB_URL + chemin, data=json.dumps(corps).encode() if corps is not None else None, headers=h)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    pb = []                                          # problèmes trouvés
    ok = []
    maintenant = datetime.now(timezone.utc)

    # 1. fichiers publiés avec la page
    try:
        c = lire_json(SITE + "cotes.json?r=" + str(int(maintenant.timestamp())))
        age = (maintenant - datetime.fromisoformat(c["genere"].replace("Z", "+00:00"))).total_seconds() / 60
        n = len(c.get("cotes") or [])
        (ok if age < 40 and n > 1000 else pb).append(f"cours publiés : {n} mots, il y a {age:.0f} min")
    except Exception as e:
        pb.append(f"cours publiés illisibles ({e})")
    for nom, f in (("journaux radio", "radio.json"), ("vidéos", "videos.json")):
        try:
            d = lire_json(SITE + f)
            n = len(d if isinstance(d, list) else (d.get("journaux") or d.get("videos") or d.get("liste") or []))
            (ok if n else pb).append(f"{nom} : {n}")
        except Exception as e:
            pb.append(f"{nom} illisibles ({e})")

    # 2. base, comme un joueur sans compte
    try:
        paris = maintenant.astimezone(ZoneInfo("Europe/Paris"))
        r = publique("/rest/v1/revues?select=cle&order=cle.desc&limit=1")
        derniere = r[0]["cle"] if r else "aucune"
        attendue = paris.strftime("%Y-%m-%d")         # après 8 h, l'édition du matin du jour doit exister
        (ok if derniere.startswith(attendue) or paris.hour < 8 else pb).append(f"revue de presse : dernière édition {derniere}")
    except Exception as e:
        pb.append(f"revue de presse illisible ({e})")
    b, err = None, None
    for essai in range(3):                       # 13/12 : un essai pendant un passage de collecte peut dépasser 3 s (erreur 500)
        try:
            b = publique("/rest/v1/rpc/bandeau", {}); err = None; break
        except Exception as e:
            err = e; time.sleep(30)
    if err:
        pb.append(f"bandeau illisible 3 fois de suite ({err})")
    else:
        (ok if b else pb).append(f"bandeau d'actualité : {len(b or [])} articles")

    # 3. la page dans un vrai navigateur
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            nav = p.chromium.launch()
            page = nav.new_page(viewport={"width": 390, "height": 844}, locale="fr-FR")
            erreurs = []
            page.on("pageerror", lambda e: erreurs.append(str(e)[:200]))
            page.goto(SITE + "jouer.html", wait_until="domcontentloaded", timeout=45000)
            # 26/12 (premier écran jouable) : un nouveau visiteur voit d'abord trois mots qui montent, lus dans la base ;
            # sans mot à proposer la page retombe sur le formulaire : c'est un problème à signaler
            page.wait_for_selector("#pe:not([hidden])", timeout=20000)
            try:
                page.wait_for_selector("#pe .pe-mot:not(.vide)", timeout=20000)
                mots = page.locator("#pe .pe-mot:not(.vide) .pe-nom").all_inner_texts()
                (ok if len(mots) == 3 else pb).append(f"premier écran : {len(mots)} mot(s) proposé(s) ({', '.join(mots)})")
                page.click("#pe .pe-mot:not(.vide)"); page.wait_for_timeout(400)
                page.click("#pe-go"); page.wait_for_selector("#pe-inv", timeout=8000)
                page.click("#pe-inv")
                page.wait_for_selector("#f-auth", state="visible", timeout=10000)
                (ok if page.is_visible("#onb-ctx") else pb).append("mot choisi, montant validé, formulaire d'inscription avec le rappel du choix")
                # la présentation s'ouvre toujours, par « Comment ça marche ? » ; on avance tant que le bouton est là (8 fois au plus)
                page.click("#onb-ret"); page.wait_for_selector("#pe-ret", timeout=8000); page.click("#pe-ret")
                page.click("#pe-regles"); page.wait_for_selector("#accueil:not([hidden])", timeout=8000)
                page.wait_for_timeout(2500)          # vrais chiffres du moment
                n = 0
                while n < 8 and page.is_visible("#acc-suivant"):
                    page.click("#acc-suivant"); page.wait_for_timeout(900); n += 1
                (ok if page.is_visible("#pe") and not page.is_visible("#accueil") else pb).append(f"présentation ouverte et refermée après {n} écrans")
            except Exception as e:
                pb.append(f"premier écran sans mot à proposer ou parcours interrompu ({str(e)[:120]})")
            if erreurs:
                pb.append("erreurs de script dans la page : " + " | ".join(erreurs[:3]))
            nav.close()
    except Exception as e:
        pb.append(f"la page ne s'ouvre pas correctement ({str(e)[:200]})")

    for x in ok:
        print("  ✅ " + x)
    for x in pb:
        print("  ❌ " + x)
    if pb:
        url, cle = os.environ.get("SUPABASE_URL", ""), os.environ.get("SUPABASE_SERVICE_KEY", "")
        if os.environ.get("ROBOT_ALERTE", "oui").strip().lower() == "non":
            print("Simple essai (alerte = non) : l'admin n'est pas prévenu.")   # lancement à la main après une modification
        elif url and cle:
            try:
                from presse import Supabase
                from sante import envoyer_alertes
                envoyer_alertes(Supabase(url, cle), [("robot-matin", "attention",
                                                      "Robot du matin : " + " ; ".join(pb)[:400])])
            except Exception as e:
                print("alerte non envoyée :", e)
        sys.exit(1)
    print("Tout s'affiche normalement.")


if __name__ == "__main__":
    main()
