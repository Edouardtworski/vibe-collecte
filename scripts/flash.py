#!/usr/bin/env python3
"""FLASH plus rare et en retard (1/12/2026, décision d'Eddy) : voir supabase/flash.sql.

À chaque passage de collecte :
  1. repère le mot non sensible qui monte le plus (≥ +25 % en 1 h, ≥ 10 mentions sur 24 h), pas déjà repéré depuis 6 h ;
  2. publie le plus ancien mot repéré il y a 30 à 90 min, si aucun FLASH n'a été publié depuis 1 h.
Le joueur apprend la hausse, sans avoir le temps d'en profiter. Les données de plus de 7 jours sont effacées.
Secrets requis : SUPABASE_URL, SUPABASE_SERVICE_KEY.
"""
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase                       # noqa: E402

SEUIL, MENTIONS = 0.25, 10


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
    for x in c:
        if x["titre"] not in recents:
            sb.appel("POST", "/rest/v1/flashs", {"titre": x["titre"], "var1h": x["var1h"]}, prefer="return=minimal")
            print(f"FLASH repéré : {x['titre']} {float(x['var1h']):+.0%}")
            break
    if sb.appel("GET", "/rest/v1/flashs?select=id&publie_le=gt." + iso(now - timedelta(hours=1))):
        return
    prets = sb.appel("GET", "/rest/v1/flashs?select=id,titre&publie_le=is.null&detecte_le=lte." + iso(now - timedelta(minutes=30))
                     + "&detecte_le=gte." + iso(now - timedelta(minutes=90)) + "&order=detecte_le&limit=1") or []
    if prets:
        sb.appel("PATCH", f"/rest/v1/flashs?id=eq.{prets[0]['id']}", {"publie_le": now.isoformat()}, prefer="return=minimal")
        print(f"FLASH publié : {prets[0]['titre']}")
    sb.appel("DELETE", "/rest/v1/flashs?detecte_le=lt." + iso(now - timedelta(days=7)), prefer="return=minimal")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:                 # ne jamais bloquer la collecte
        print(f"FLASH en échec : {e}", file=sys.stderr)
