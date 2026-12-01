#!/usr/bin/env python3
"""Flash audio STRILLO (essai du 1/12/2026, demande d'Eddy) : la dernière revue de presse lue par une voix de synthèse.

  texte  : python3 scripts/flash_audio.py texte sortie.txt   (texte à lire, fabriqué depuis la table revues)
La voix est produite par Piper (logiciel libre, voix françaises, tourne sur la machine GitHub, gratuit, sans compte) :
voir .github/workflows/audio.yml (échantillons de plusieurs voix, lancé à la main).
Sources toujours citées (« selon Le Monde ») ; seuls les titres sont lus, jamais le texte des articles.
Secrets requis : SUPABASE_URL, SUPABASE_SERVICE_KEY.
"""
import os
import re
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase                       # noqa: E402

JOURNAUX = {"lemonde.fr": "Le Monde", "lefigaro.fr": "Le Figaro", "liberation.fr": "Libération", "la-croix.com": "La Croix",
            "francetvinfo.fr": "franceinfo", "franceinfo.fr": "franceinfo", "radiofrance.fr": "Radio France",
            "humanite.fr": "L'Humanité", "lopinion.fr": "L'Opinion", "lesechos.fr": "Les Échos", "latribune.fr": "La Tribune",
            "challenges.fr": "Challenges", "capital.fr": "Capital", "lepoint.fr": "Le Point", "lexpress.fr": "L'Express",
            "nouvelobs.com": "L'Obs", "marianne.net": "Marianne", "courrierinternational.com": "Courrier international",
            "france24.com": "France 24", "rfi.fr": "RFI", "leparisien.fr": "Le Parisien", "20minutes.fr": "20 Minutes",
            "bfmtv.com": "BFM TV", "tf1info.fr": "TF1 Info", "ouest-france.fr": "Ouest-France", "leprogres.fr": "Le Progrès",
            "ledauphine.com": "Le Dauphiné", "sudouest.fr": "Sud Ouest", "ladepeche.fr": "La Dépêche",
            "lavoixdunord.fr": "La Voix du Nord", "nicematin.com": "Nice-Matin", "lequipe.fr": "L'Équipe", "telerama.fr": "Télérama",
            "lesinrocks.com": "Les Inrocks", "01net.com": "01net", "numerama.com": "Numerama", "futura-sciences.com": "Futura",
            "theconversation.com": "The Conversation", "lcp.fr": "LCP", "publicsenat.fr": "Public Sénat", "ici.fr": "ici", "sciencesetavenir.fr": "Sciences et Avenir", "huffingtonpost.fr": "le HuffPost",
            "estrepublicain.fr": "L'Est Républicain", "midilibre.fr": "Midi Libre", "letelegramme.fr": "Le Télégramme"}
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
JOURS = "lundi mardi mercredi jeudi vendredi samedi dimanche".split()


def journal(s):
    s = re.sub(r"^www\.", "", s or "")
    for k, n in JOURNAUX.items():
        if s == k or s.endswith("." + k):
            return n
    return s.split(".")[0].capitalize()


def nom(t):
    t = t[1:] if t.startswith("$") else t
    return " ".join(w if len(w) <= 4 and w.isupper() and not any(c in "AEIOUY" for c in w[1:]) else w.capitalize()
                    for w in t.split())


def phrase(t):
    t = re.sub(r"^\[[^\]]*\]\s*", "", t.strip())
    t = re.sub(r"\s*[…\.]+\s*$", "", t)
    t = t.replace("«", "").replace("»", "").replace('"', "").replace("“", "").replace("”", "")
    return t[0].upper() + t[1:] if t else t


def texte(d):
    j = date.fromisoformat(d["jour"])
    soir = d.get("edition") == "soir"
    morceaux = [f"{'Bonsoir' if soir else 'Bonjour'}. Voici la revue de presse STRILLO du {JOURS[j.weekday()]} {j.day}"
                f"{'er' if j.day == 1 else ''} {MOIS[j.month - 1]}, édition du {'soir' if soir else 'matin'}."]

    def sujet(s):
        a = sorted(s["articles"], key=lambda x: x["t"].endswith("…"))[:2]   # titres coupés en dernier
        if not a:
            return ""
        out = f"{phrase(a[0]['t'])}, selon {journal(a[0]['s'])}."
        if len(a) > 1:
            out += f" {journal(a[1]['s'])} titre : {phrase(a[1]['t'])}."
        return out

    if d.get("essentiel"):
        morceaux.append("À la une.")
        morceaux += [sujet(s) for s in d["essentiel"]]
    for r in d.get("rubriques") or []:
        morceaux.append(f"{r['nom']}.")
        morceaux += [sujet(s) for s in r["sujets"]]
    morceaux.append("C'était la revue de presse STRILLO. Prochaine édition " + ("demain matin, à 7 heures." if soir else "ce soir, à 18 heures 30."))
    return "\n".join(m for m in morceaux if m)


def main():
    sb = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
    d = (sb.appel("GET", "/rest/v1/revues?select=donnees&order=cle.desc&limit=1") or [{}])[0].get("donnees")
    t = texte(d)
    open(sys.argv[2], "w").write(t)
    print(t)
    print(f"\n{len(t)} caractères")


if __name__ == "__main__":
    main()
