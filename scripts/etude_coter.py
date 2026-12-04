"""Étude ponctuelle (4/12) : pourquoi coter un mot dépasse le délai (cas HANDBALL). Lit seulement, n'écrit rien.
Mesure le temps des lectures que fait coter() : compte des articles du mot, analyse, taille de la table presse."""
import os, sys, time, json, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase  # noqa: E402

U, K = os.environ["SUPABASE_URL"].rstrip("/"), os.environ["SUPABASE_SERVICE_KEY"]
sb = Supabase(U, K)
MOT = os.environ.get("MOT", "handball")

def chrono(nom, f):
    t = time.time()
    try:
        r = f(); print(f"{nom} : {time.time()-t:.1f} s -> {str(r)[:200]}")
    except Exception as e:
        print(f"{nom} : {time.time()-t:.1f} s -> ERREUR {str(e)[:200]}")

def compte(chemin, mode="exact"):
    h = {"apikey": K, "Prefer": f"count={mode}", "Range": "0-0"}
    if K.startswith("eyJ"): h["Authorization"] = "Bearer " + K
    with urllib.request.urlopen(urllib.request.Request(U + chemin, headers=h), timeout=120) as r:
        return r.headers.get("Content-Range")

print("RAPPORT-DEBUT")
chrono("presse : lignes (estimation)", lambda: compte("/rest/v1/presse?select=id", "planned"))
chrono("presse_lots : lignes", lambda: compte("/rest/v1/presse_lots?select=lot"))
chrono(f"articles contenant « {MOT} »", lambda: compte(f"/rest/v1/presse?select=id&texte=like.*%20{MOT}%20*"))
chrono(f"articles contenant « {MOT}s »", lambda: compte(f"/rest/v1/presse?select=id&texte=like.*%20{MOT}s%20*"))
chrono(f"titre existant pour « {MOT} »", lambda: sb.appel("GET", f"/rest/v1/titres?select=titre,statut,motif&expressions=cs.%7B%22%20{MOT}%20%22%7D"))
for t in ["$PSG", "$FOOTBALL", "$RUGBY"]:
    chrono(f"analyser_mot({t})", lambda t=t: sb.appel("POST", "/rest/v1/rpc/analyser_mot", {"t": t}))
chrono("taille de la base", lambda: sb.appel("POST", "/rest/v1/rpc/taille_base", {}))
print("RAPPORT-FIN")
