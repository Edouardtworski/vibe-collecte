#!/usr/bin/env python3
"""Étude ponctuelle (2/12/2026, décision d'Eddy, cas DISIZ / JUL) : noms propres cités dans un an de presse
(release « archive » GDELT, sites français seulement comme les cours) qui ne sont pas encore dans le jeu.

Même repérage que decouverte.py (séquences en capitales, sans prénoms seuls, médias, régions…), mais sur un an et
compté en **sites différents**. Écarte les noms déjà cotés (ou en attente, ou refusés), ceux qui contiennent un mot
déjà coté (« Emmanuel Macron » → MACRON existe), la liste noire. Part de titres « drame » comme à l'admission.
Ne modifie rien : rapport dans le journal (RAPPORT-DEBUT … RAPPORT-FIN) et fichier noms.json (artefact du workflow).
"""
import glob
import gzip
import json
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from presse import Supabase, norm                                   # noqa: E402
from sources import exclu                                           # noqa: E402
import decouverte as d                                              # noqa: E402

DOSSIER = sys.argv[1] if len(sys.argv) > 1 else "archive"


def toutes(sb, chemin):
    res, k = [], 0
    while True:
        page = sb.appel("GET", f"{chemin}&limit=1000&offset={k}") or []
        res += page
        if len(page) < 1000:
            return res
        k += 1000


def main():
    sb = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
    exist = set()
    for t in toutes(sb, "/rest/v1/titres?select=expressions&order=titre"):
        exist.update(e for e in (t.get("expressions") or []))
    noire = [x["expression"] for x in toutes(sb, "/rest/v1/liste_noire?select=expression&order=expression")]
    drame = {x["mot"].strip() for x in toutes(sb, "/rest/v1/mots_drame?select=mot&order=mot")}
    drame1 = {m for m in drame if " " not in m}
    print(f"{len(exist)} expressions déjà dans le jeu, {len(noire)} en liste noire, {len(drame1)} mots de drame")

    sites_id, total, tete, suivi, bas = {}, Counter(), Counter(), Counter(), Counter()
    sites, dram, dernier = defaultdict(set), Counter(), {}
    vus_titres, n_titres = set(), 0
    fichiers = sorted(glob.glob(os.path.join(DOSSIER, "titres-*.tsv.gz")))
    print(f"{len(fichiers)} jours d'archive")
    for i, fch in enumerate(fichiers):
        jour = fch[-17:-7]
        with gzip.open(fch, "rt", encoding="utf-8", errors="replace") as f:
            for ligne in f:
                p = ligne.rstrip("\n").split("\t")
                if len(p) < 4 or not p[3] or exclu(p[1]):
                    continue
                cle = (p[1], norm(p[3]))
                h = hash(cle)
                if h in vus_titres:
                    continue
                vus_titres.add(h); n_titres += 1
                sid = sites_id.setdefault(p[1], len(sites_id))
                t = p[3]
                if t.lower() == t or t.upper() == t:
                    continue
                t = re.sub(r"\s+[-–|]\s+[^-–|]{2,40}$", "", t)
                mots_t = set(norm(t).split())
                est_drame = bool(mots_t & drame1)
                for w in d.TOKEN.findall(t):
                    if not d.maj(w):
                        bas[norm(w).strip()] += 1
                for i_seg, seg in enumerate(re.split(r"[:;,.!?«»()\[\]\"“”…/]|\s[-–—]\s", t)):
                    toks = d.TOKEN.findall(seg)
                    k = 0
                    while k < len(toks):
                        if d.maj(toks[k]) and toks[k].lower() not in d.STOP:
                            seq, m = [toks[k]], k + 1
                            while m < len(toks):
                                if d.maj(toks[m]) and toks[m].lower() not in d.STOP:
                                    seq.append(toks[m]); m += 1
                                elif toks[m].lower() in d.LIENS and m + 1 < len(toks) and d.maj(toks[m + 1]) and toks[m + 1].lower() not in d.STOP:
                                    seq += [toks[m], toks[m + 1]]; m += 2
                                else:
                                    break
                            seq[0] = re.sub(r"^[dlDL]['’]", "", seq[0])
                            if len(seq) > 1:
                                suivi[norm(seq[0]).strip()] += 1
                            if len(seq) <= 4:
                                c = norm(" ".join(seq))
                                total[c] += 1; sites[c].add(sid); dernier[c] = jour
                                if est_drame:
                                    dram[c] += 1
                                if k == 0 and i_seg == 0:
                                    tete[c] += 1
                            k = m
                        else:
                            k += 1
        if i % 30 == 0:
            print(f"  {jour} : {n_titres} titres, {len(total)} candidats", flush=True)
            # ménage : les candidats vus une seule fois depuis longtemps ne passeront jamais le seuil
            if i and i % 60 == 0:
                for c in [c for c, n in total.items() if n == 1]:
                    del total[c]; sites.pop(c, None); dernier.pop(c, None); tete.pop(c, None); dram.pop(c, None)

    res = []
    for c, n in total.items():
        s = len(sites[c])
        if s < 10:
            continue
        nc = c.strip()
        if len(nc) < 3 or c in d.EXCLUS or tete[c] > 0.8 * n or nc in d.PRENOMS:
            continue
        if any(len(w) <= 1 for w in nc.split()):
            continue
        if " " not in nc and (bas[nc] > 0.25 * n or suivi[nc] > 0.6 * n):
            continue
        if c in exist or any(e.strip() and len(e.strip()) >= 4 and e in c for e in exist if e.count(" ") <= c.count(" ")):
            continue
        if any(b in c or c in b for b in noire):
            continue
        res.append({"nom": nc, "sites": s, "articles": n, "drame": round(dram[c] / n, 2), "dernier": dernier[c]})
    # un nom contenu dans un autre nom retenu (« disiz » / « disiz la peste ») : on garde le plus court
    retenus = {r["nom"] for r in res}
    res = [r for r in res if not any(o != r["nom"] and f" {o} " in f" {r['nom']} " for o in retenus)]
    res.sort(key=lambda r: -r["sites"])
    json.dump(res, open("noms.json", "w", encoding="utf-8"), ensure_ascii=False)

    print("RAPPORT-DEBUT")
    print(f"{n_titres} titres français sur {len(fichiers)} jours")
    for seuil in (10, 15, 20, 30, 50, 100):
        sel = [r for r in res if r["sites"] >= seuil]
        print(f"≥ {seuil} sites : {len(sel)} noms dont {sum(1 for r in sel if r['drame'] >= 0.3)} souvent avec des mots de drame")
    for nom in ("disiz", "jul", "ninho", "aya nakamura", "orelsan", "soprano", "gims", "vianney", "pierre niney", "omar sy"):
        r = next((r for r in res if r["nom"] == nom), None)
        print(f"  test {nom} : {r if r else 'absent (déjà coté, filtré ou trop peu cité)'}")
    print("--- 150 premiers")
    for r in res[:150]:
        print(f"  {r['sites']:4d} sites · {r['articles']:5d} art. · drame {r['drame']:.2f} · {r['dernier']} · {r['nom']}")
    print("--- autour de 20 sites (exemples)")
    for r in [r for r in res if 20 <= r["sites"] <= 22][:60]:
        print(f"  {r['sites']:4d} · {r['nom']}")
    print("RAPPORT-FIN")


if __name__ == "__main__":
    main()
