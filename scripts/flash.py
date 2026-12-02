#!/usr/bin/env python3
"""FLASH plus rare et en retard (1/12/2026, décision d'Eddy) : voir supabase/flash.sql.

À chaque passage de collecte :
  1. repère le mot non sensible qui monte le plus (≥ +25 % en 1 h, ≥ 10 mentions sur 24 h, ≥ 3 grands médias en 24 h — 2/12),
     pas déjà repéré depuis 6 h ;
  2. publie le plus ancien mot repéré il y a 30 à 90 min, si aucun FLASH n'a été publié depuis 1 h.
Le joueur apprend la hausse, sans avoir le temps d'en profiter. Les données de plus de 7 jours sont effacées.
Secrets requis : SUPABASE_URL, SUPABASE_SERVICE_KEY.
"""
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase                       # noqa: E402

SEUIL, MENTIONS, GRANDS = 0.25, 10, 3
from revue import rang                              # noqa: E402  (copie de rang_media : 1 référence, 2 grands médias, 3 autres)


def grands_medias(sb, titre, depuis):
    """Nombre de grands médias (rang 1 ou 2) parmi les articles des 24 h sur ce mot (`pourquoi` : 5 sites, grands d'abord)."""
    a = sb.appel("POST", "/rest/v1/rpc/pourquoi", {"t": titre}) or []
    return len({x["source"] for x in a if x.get("source") and rang(x["source"]) <= 2 and (x.get("lot") or "") >= depuis})


def iso(d):
    return d.isoformat().replace("+", "%2B")


def main():
    url, cle = os.environ.get("SUPABASE_URL", ""), os.environ.get("SUPABASE_SERVICE_KEY", "")
    if not url or not cle:
        print("Supabase non configuré."); return
    sb = Supabase(url, cle)
    now = datetime.now(timezone.utc)
    c = sb.appel("GET", f"/rest/v1/cotes?select=titre,var1h,mentions24h,sensible&sensible=is.false&var1h=gte.{SEUIL}"
                        f"&mentions24h=gte.{MENTIONS}&order=var1h.desc&limit=5") or []
    recents = {f["titre"] for f in sb.appel("GET", "/rest/v1/flashs?select=titre&detecte_le=gt." + iso(now - timedelta(hours=6))) or []}
    depuis = (now - timedelta(hours=24)).isoformat()
    for x in c:
        if x["titre"] in recents:
            continue
        # 2/12 (décision d'Eddy, cas IKEA : lancements de produits relayés par des sites conso) : un FLASH = un vrai
        # événement, donc au moins 3 grands médias (presse de référence, grands nationaux, grande presse régionale) en 24 h
        g = grands_medias(sb, x["titre"], depuis)
        if g < GRANDS:
            print(f"FLASH écarté : {x['titre']} ({g} grand(s) média(s) en 24 h)")
            continue
        if True:
            sb.appel("POST", "/rest/v1/flashs", {"titre": x["titre"], "var1h": x["var1h"]}, prefer="return=minimal")
            print(f"FLASH repéré : {x['titre']} {float(x['var1h']):+.0%}")
            break
    # FLASH déjà affiché qui ne passe plus la règle des grands médias (2/12, cas IKEA) : retiré aussitôt
    for f in sb.appel("GET", "/rest/v1/flashs?select=id,titre&publie_le=gt." + iso(now - timedelta(hours=1))) or []:
        if grands_medias(sb, f["titre"], depuis) < GRANDS:
            sb.appel("DELETE", f"/rest/v1/flashs?id=eq.{f['id']}", prefer="return=minimal")
            print(f"FLASH retiré : {f['titre']} (pas assez de grands médias)")
    if sb.appel("GET", "/rest/v1/flashs?select=id&publie_le=gt." + iso(now - timedelta(hours=1))):
        return
    prets = sb.appel("GET", "/rest/v1/flashs?select=id,titre&publie_le=is.null&detecte_le=lte." + iso(now - timedelta(minutes=30))
                     + "&detecte_le=gte." + iso(now - timedelta(minutes=90)) + "&order=detecte_le&limit=1") or []
    if prets and grands_medias(sb, prets[0]["titre"], depuis) < GRANDS:     # revérifié au moment de publier
        sb.appel("DELETE", f"/rest/v1/flashs?id=eq.{prets[0]['id']}", prefer="return=minimal")
        print(f"FLASH écarté à la publication : {prets[0]['titre']}")
        prets = []
    if prets:
        sb.appel("PATCH", f"/rest/v1/flashs?id=eq.{prets[0]['id']}", {"publie_le": now.isoformat()}, prefer="return=minimal")
        print(f"FLASH publié : {prets[0]['titre']}")
    sb.appel("DELETE", "/rest/v1/flashs?detecte_le=lt." + iso(now - timedelta(days=7)), prefer="return=minimal")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:                 # ne jamais bloquer la collecte
        print(f"FLASH en échec : {e}", file=sys.stderr)
