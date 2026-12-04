#!/usr/bin/env python3
"""Clôture des saisons mensuelles (2/12/2026, décisions d'Eddy) : voir supabase/saisons.sql.

À chaque passage de collecte : toute saison finie (fin <= maintenant) et pas encore clôturée est clôturée
(résultats figés, trophées, palmarès ; remise à 10 000 pts si la saison suivante est en mode « remise »).
Secrets requis : SUPABASE_URL, SUPABASE_SERVICE_KEY.
"""
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase                       # noqa: E402


def main():
    url, cle = os.environ.get("SUPABASE_URL", ""), os.environ.get("SUPABASE_SERVICE_KEY", "")
    if not url or not cle:
        print("Supabase non configuré."); return
    sb = Supabase(url, cle)
    now = datetime.now(timezone.utc).isoformat().replace("+", "%2B")
    for s in sb.appel("GET", f"/rest/v1/saisons?select=id&cloturee=is.false&fin=lte.{now}&order=debut") or []:
        try:                                       # 4/12 : palmarès des ligues d'abord (elles lisent la saison encore ouverte)
            print(f"Ligues clôturées : {sb.appel('POST', '/rest/v1/rpc/cloturer_ligues', {'s': s['id']})}")
        except Exception as e:
            print(f"Ligues non clôturées : {e}")
        r = sb.appel("POST", "/rest/v1/rpc/cloturer_saison", {"s": s["id"]})
        print(f"Saison {s['id']} clôturée : {r}")


if __name__ == "__main__":
    main()
