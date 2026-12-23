#!/usr/bin/env python3
"""Découverte automatique des mots qui montent dans la presse (décision d'Eddy du 30/11 : sans limite).

  decouverte.py               chaque heure (collecte.yml) : lit les titres des dernières 24 h dans Supabase,
                              repère les noms propres, sigles et sujets en capitales cités par au moins
                              SITES_MIN sites différents, qui montent (au moins 2 fois plus de sites que
                              leur moyenne des 6 jours d'avant), et les cote via coter_auto (mêmes règles
                              d'admission qu'un mot tapé par un joueur).
  decouverte.py liste F.json  ajoute une liste validée par l'administrateur ([{"nom": ...}, ...]).
  decouverte.py verifier      à chaque passage : un mot tapé par un joueur et mis en attente faute d'articles
                              (« Aucun article en 30 jours », « Personne privée possible ») est cherché sur Google
                              Actualités (30 derniers jours). Au moins 5 titres de 3 sites différents qui le citent,
                              et moins de 25 % de titres de drame ou de justice → ouvert au jeu (les joueurs qui
                              l'avaient cherché sont prévenus, comme pour une validation). Sinon il reste en attente,
                              avec le résultat dans le motif. Ça ne compte pas dans le cours : ça sert à l'admission.
                              Même passage : règle « décès » (23/12) — une personnalité publique déjà connue
                              (personnalites.py) en attente pour drame seulement parce que ses titres disent
                              « mort » ou « décès » est ouverte au jeu (verifier_deces).

Garde-fou technique (pas une limite de jeu) : 60 mots par passage au plus, les plus cités d'abord.
Secrets requis : SUPABASE_URL, SUPABASE_SERVICE_KEY.
"""
import json
import os
import re
import sys
import time
import urllib.parse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase, norm                 # noqa: E402

SITES_MIN = 6           # 2/12 (décision d'Eddy) : 8 → 6 sites en 24 h
HAUSSE = 2.0
PAR_PASSAGE = 60

STOP = set("""le la les un une des de du d l au aux et ou en a à pour par sur dans avec sans sous chez vers pourquoi
comment quand qui que quoi quel quelle quels quelles ce cet cette ces son sa ses leur leurs mon ma mes ton ta tes notre
nos votre vos il elle ils elles on nous vous je tu y est sont sera ont fait plus moins tout tous toute toutes après
avant depuis selon entre contre face lors alors mais donc car ni non oui si ne pas très bien encore déjà aussi comme
lundi mardi mercredi jeudi vendredi samedi dimanche janvier février mars avril mai juin juillet août septembre octobre
novembre décembre vidéo video direct live info infos exclusif exclu photos photo replay podcast interview edito édito
tribune chronique analyse enquête témoignage récit portrait débat opinion décryptage carte graphique quiz sondage météo
m mme mr dr st ste saint sainte monsieur madame président présidente ministre gouvernement état etat ville région
département france""".split())
LIENS = {"de", "du", "des", "la", "le", "d", "l", "d'", "l'"}
# médias, régions et départements, mots génériques : jamais cotés automatiquement
EXCLUS = set(norm(x) for x in """le monde;le figaro;le parisien;franceinfo;france info;bfmtv;bfm;rtl;europe 1;rmc;libération;
les echos;le point;l express;l obs;mediapart;20 minutes;ouest france;sud ouest;la croix;la depeche;le progres;afp;reuters;
france 24;rfi;tf1;france 2;france 3;france 5;france inter;france culture;lci;cnews;l equipe;huffpost;konbini;brut;actu fr;
midi libre;nice matin;var matin;la provence;le telegramme;la voix du nord;l est republicain;dna;ici;lyon capitale;01net;
futura;numerama;next;the conversation;challenges;capital;marianne;valeurs actuelles;jdd;seneweb;koaci;abidjan net;
jeune afrique;le soir;rtbf;rts;la presse;radio canada;tv5monde;apanews;linfodrome;fratmat;senego;dakaractu;paris match;
gala;voici;closer;public;tele loisirs;eurosport;rmc sport;so foot;le dauphine;la montagne;sud radio;france bleu;
ain;aisne;allier;ardeche;ardennes;ariege;aube;aude;aveyron;bouches du rhone;calvados;cantal;charente;charente maritime;
cher;correze;creuse;dordogne;doubs;drome;eure;eure et loir;finistere;gard;haute garonne;gers;gironde;herault;
ille et vilaine;indre;indre et loire;isere;jura;landes;loir et cher;loire;haute loire;loire atlantique;loiret;lot;
lot et garonne;lozere;maine et loire;manche;marne;haute marne;mayenne;meurthe et moselle;meuse;morbihan;moselle;nievre;
nord;oise;orne;pas de calais;puy de dome;pyrenees atlantiques;hautes pyrenees;pyrenees orientales;bas rhin;haut rhin;
rhone;haute saone;saone et loire;sarthe;savoie;haute savoie;seine maritime;seine et marne;yvelines;deux sevres;somme;
tarn;tarn et garonne;var;vaucluse;vendee;vienne;haute vienne;vosges;yonne;essonne;hauts de seine;seine saint denis;
val de marne;val d oise;bretagne;normandie;occitanie;alsace;lorraine;bourgogne;franche comte;provence;pyrenees;alpes;
rhin;val;champagne;picardie;limousin;auvergne;aquitaine;poitou;berry;grand est;hauts de france;ile de france;
nouvelle aquitaine;pays de la loire;pdg;ong;led;oled;gps;sms;ram;usd;fcfa;cfa;xxl;u17;u19;u20;u21;suv;vpn;pme;
europe;usa;asie;amerique;afrique;constitution;parlement;dieu;chef de l etat;office;education;enseignement;
reunions;ceremonies;messes;assemblees;permanences;grand prix;seconde guerre;grande guerre;gen z;secu;top;championnat;
mondiaux;salon;avent;edition;saison;episode;chapitre;partie;acte;tome;numero;special;bonus;breaking;urgent;alerte""".replace("\n", "").split(";"))
# prénoms courants : seuls, ils désignent n'importe qui
# 12/12 (cas BRITANNIQUE ETHEL CATERHAM) : une nationalité devant un nom n'en fait pas partie
NATIONALITES = set(norm(x).strip() for x in """Français Française Britannique Anglais Anglaise Américain Américaine Allemand Allemande
Italien Italienne Espagnol Espagnole Portugais Portugaise Belge Suisse Suissesse Néerlandais Néerlandaise Russe Ukrainien Ukrainienne
Polonais Polonaise Suédois Suédoise Norvégien Norvégienne Danois Danoise Finlandais Finlandaise Irlandais Irlandaise Écossais Écossaise
Gallois Galloise Autrichien Autrichienne Grec Grecque Turc Turque Chinois Chinoise Japonais Japonaise Coréen Coréenne Indien Indienne
Australien Australienne Canadien Canadienne Québécois Québécoise Brésilien Brésilienne Argentin Argentine Mexicain Mexicaine Colombien
Colombienne Marocain Marocaine Algérien Algérienne Tunisien Tunisienne Égyptien Égyptienne Israélien Israélienne Palestinien Palestinienne
Libanais Libanaise Iranien Iranienne Saoudien Saoudienne Sénégalais Sénégalaise Ivoirien Ivoirienne Camerounais Camerounaise Nigérian
Nigériane Sud-Africain Sud-Africaine Hongrois Hongroise Tchèque Roumain Roumaine Bulgare Serbe Croate Slovène Slovaque Néo-Zélandais
Néo-Zélandaise Kényan Kényane Éthiopien Éthiopienne Jamaïcain Jamaïcaine Vénézuélien Vénézuélienne Chilien Chilienne""".split())
PRENOMS = set(norm(x).strip() for x in """Jean Pierre Michel Philippe Alain Nicolas Christophe Patrick Daniel Bernard Eric Éric Laurent Frédéric
Pascal Thierry Olivier David Stéphane Sébastien Julien Thomas François Claude Louis Paul Jacques André Marc Guillaume
Antoine Alexandre Vincent Maxime Mathieu Matthieu Hugo Lucas Léo Gabriel Raphaël Arthur Jules Adam Nathan Théo Martin
Marie Nathalie Isabelle Sylvie Catherine Christine Sandrine Valérie Céline Sophie Julie Camille Laura Sarah Léa Emma
Chloé Manon Anne Claire Caroline Émilie Emilie Aurélie Charlotte Lucie Inès Jade Louise Alice Lina Rose Anna Mia Juliette
Ahmed Mohamed Mamadou Moussa Ibrahima Abdoulaye Ousmane Aminata Fatou Awa Mariama Cheikh Amadou Souleymane Ali Omar
John James Robert William Charles George Harry Henry Michael Peter Mark Steve Kevin Brian Elizabeth Mary Jennifer
Gérard Bruno Didier Dominique Serge Yves Gilles Henri Benoît Fabien Romain Benjamin Kevin Anthony Jérôme Arnaud Cédric""".split())
TOKEN = re.compile(r"[\wÀ-ÿ][\wÀ-ÿ'’\-]*")


def maj(w):
    return w[:1].isupper() or (w[:2].lower() in ("d'", "l'", "d’", "l’") and w[2:3].isupper())


def candidats(titres):
    """Séquences en capitales (1 à 4 mots) → {forme écrite: [(lot, site), ...]}, sans les mots courants ni les prénoms."""
    vus, bas, suivi, tete, total = defaultdict(list), Counter(), Counter(), Counter(), Counter()
    for lot, site, t in titres:
        if not t or t.lower() == t or t.upper() == t:
            continue
        t = re.sub(r"\s+[-–|]\s+[^-–|]{2,40}$", "", t)
        toks = TOKEN.findall(t)
        for w in toks:
            if not maj(w):
                bas[norm(w).strip()] += 1
        # une séquence de noms ne traverse jamais une ponctuation (1/12 : « … est Breton : Cédric Maziller couronné »
        # donnait le mot « BRETON CÉDRIC MAZILLER »)
        for i_seg, seg in enumerate(re.split(r"[:;,.!?«»()\[\]\"“”…/]|\s[-–—]\s", t)):
            toks = TOKEN.findall(seg)
            k = 0
            while k < len(toks):
                if maj(toks[k]) and toks[k].lower() not in STOP:
                    seq, m = [toks[k]], k + 1
                    while m < len(toks):
                        if maj(toks[m]) and toks[m].lower() not in STOP:
                            seq.append(toks[m]); m += 1
                        elif toks[m].lower() in LIENS and m + 1 < len(toks) and maj(toks[m + 1]) and toks[m + 1].lower() not in STOP:
                            seq += [toks[m], toks[m + 1]]; m += 2
                        else:
                            break
                    seq[0] = re.sub(r"^[dlDL]['’]", "", seq[0])
                    while len(seq) > 1 and norm(seq[0]).strip() in NATIONALITES:
                        seq.pop(0)                    # 12/12 : « la Britannique Ethel Caterham » → Ethel Caterham
                    if len(seq) > 1:
                        suivi[norm(seq[0]).strip()] += 1
                    if len(seq) <= 4:
                        c = " ".join(seq)
                        vus[c].append((lot, site)); total[c] += 1
                        if k == 0 and i_seg == 0:      # en tête du titre (majuscule de phrase)
                            tete[c] += 1
                    k = m
                else:
                    k += 1
    res = {}
    for c, occ in vus.items():
        n, nc = total[c], norm(c)
        if len(nc.strip()) < 3 or nc in EXCLUS or tete[c] > 0.8 * n or nc.strip() in PRENOMS:
            continue
        if any(len(w.strip(".&'’")) <= 1 for w in c.split()):
            continue                                  # initiale (« Yann B. » = mis en cause anonymisé, 1/12) ou sigle coupé (S&P)
        premier = c.split()[0]
        if re.search(r"\w['’]\w", premier) or re.search(r"-(vous|ce|il|elle|on|ils|elles|je|tu|nous)$", premier.lower()):
            continue                                  # « J'ai », « Qu'est-ce », « Aurez-vous »
        if " " not in nc.strip():
            if bas[nc.strip()] > 0.25 * n or suivi[nc.strip()] > 0.6 * n:
                continue
        res[c] = occ
    return res


def iso(t):
    return urllib.parse.quote(t.isoformat())


def lire_titres(sb, depuis):
    out, dernier = [], 0                         # lecture par « id suivant », jamais par décalage
    while True:
        page = sb.appel("GET", f"/rest/v1/presse?select=id,lot,source,titre&titre=not.is.null&lot=gt.{iso(depuis)}"
                               f"&order=id&limit=1000&id=gt.{dernier}") or []
        out += [(x["lot"], x["source"], x["titre"]) for x in page]
        if len(page) < 1000:
            return out
        dernier = page[-1]["id"]


def sites_avant(sb, nc, debut, fin):
    """Nombre moyen de sites par jour citant l'expression entre debut et fin."""
    motif = urllib.parse.quote("*" + nc + "*")
    r = sb.appel("GET", f"/rest/v1/presse?select=lot,source&texte=like.{motif}&lot=gte.{iso(debut)}&lot=lt.{iso(fin)}&limit=5000") or []
    jours = defaultdict(set)
    for x in r:
        jours[x["lot"][:10]].add(x["source"])
    return sum(len(s) for s in jours.values()) / max(1, (fin - debut).days)


def coter(sb, nom, forcer=False, sensible=False, attente=None):
    corps = {"x": nom}
    if forcer or sensible or attente:
        corps.update(forcer=forcer, sensible=sensible, motif_auto=attente)
    r = sb.appel("POST", "/rest/v1/rpc/coter_auto", corps) or {}
    return r.get("etat"), r.get("titre")


def automatique(sb):
    maintenant = datetime.now(timezone.utc)
    titres = lire_titres(sb, maintenant - timedelta(hours=24))
    print(f"{len(titres)} titres des dernières 24 h")
    cands = candidats(titres)
    retenus = []
    for c, occ in cands.items():
        sites = {s for _, s in occ}
        if len(sites) >= SITES_MIN:
            retenus.append((len(sites), c))
    retenus.sort(reverse=True)
    # une forme contenue dans une autre plus citée (Abou Dhabi / Dhabi) : on garde la plus longue si elle couvre l'essentiel
    garde = []
    for n, c in retenus:
        nc = norm(c)
        if any(nc in norm(g) and gn >= 0.7 * n for gn, g in garde):
            continue
        garde.append((n, c))
    # 13/12 (étude des données sortantes : ~250 Mo par jour) : on saute d'abord les noms que coter_auto refuserait de toute
    # façon (même règle que lui : une expression d'un mot du jeu, quel que soit son état, contient le nom ou y est contenue ;
    # ou une expression de la liste noire), sans relire 7 jours d'articles pour eux
    exprs = [e.strip() for m in _tout(sb, "/rest/v1/titres?select=titre,expressions&order=titre", "titre")
             for e in (m["expressions"] or []) if e.strip()]
    noire = [x["expression"].strip() for x in _tout(sb, "/rest/v1/liste_noire?select=expression&order=expression", "expression")
             if x["expression"].strip()]

    def refuse(nc):
        return any(e in nc or nc in e for e in exprs) or any(b in nc or nc in b for b in noire)
    avant_tri = len(garde)
    garde = [(n, c) for n, c in garde if not refuse(norm(c).strip())]
    print(f"{avant_tri - len(garde)} noms déjà dans le jeu ou en liste noire, sautés ; {len(garde)} à examiner")
    ajoutes, faits = [], 0
    for n, c in garde:
        if faits >= PAR_PASSAGE:
            break
        avant = sites_avant(sb, norm(c), maintenant - timedelta(days=7), maintenant - timedelta(days=1))
        if avant and n < HAUSSE * avant:
            continue                                  # déjà très présent : ne monte pas
        # 2/12 (cas SALAH ABDESLAM, coté automatiquement pendant son procès) : un nom souvent cité avec des mots de drame,
        # de justice ou de terrorisme dans les titres des 24 h part en attente de validation au lieu d'être coté
        # 3/12 (cas CONSEIL DE L'EUROPE, décision d'Eddy) : un titre répété mot pour mot ne compte qu'une fois,
        # et la règle ne vise que les noms de personnes (une institution, un pays ou un sujet est coté directement ;
        # l'admission habituelle le met quand même en « sensible » ou en attente s'il est souvent lié à un drame)
        nc = norm(c)
        ts = {norm(t) for _, _, t in titres if t and nc in norm(t)}
        part = sum(1 for x in ts if any(d in " " + x + " " for d in DRAME_AUTO)) / len(ts) if ts else 0
        # 23/12 (règle « décès ») : personnalité connue dont les titres ne parlent que de sa mort → pas un fait divers
        deces = part >= 0.25 and personne(c) and part_drame(ts, HORS_DECES_AUTO) < 0.25 and personnalite(c) is True
        motif = f"Ajout automatique : {round(part * 100)} % des titres des 24 h parlent de drame, de justice ou de terrorisme" \
            if part >= 0.25 and personne(c) and not deces else None
        etat, t = coter(sb, c, attente=motif)
        if deces and t and etat in ("actif", "attente"):
            try:
                etat = "actif" if ouvrir_deces(sb, t) else etat
            except Exception as e:
                print(f"  {t} : règle « décès » impossible ({str(e)[:80]})")
        if etat in ("actif", "attente"):
            faits += 1
            ajoutes.append(f"{t} ({etat}, {n} sites{', règle décès' if deces else ''})")
    print(f"Mots ajoutés automatiquement : {len(ajoutes)}" + ("\n  " + "\n  ".join(ajoutes) if ajoutes else ""))


# 3/12 : ressemble à un nom de personne (prénom + nom : « Salah Abdeslam ») ? Pas un mot seul, pas de « de / du / la… »
# (Conseil de l'Europe, Cour des comptes), pas un mot d'institution ou de lieu.
PARTICULES = {"de", "du", "des", "la", "le", "les", "l", "d", "et", "en", "au", "aux", "sur", "pour"}
INSTITUTIONS = {"conseil", "cour", "union", "assemblee", "senat", "ministere", "parti", "federation", "organisation", "comite",
                "agence", "banque", "tribunal", "commission", "conference", "fondation", "association", "societe", "groupe",
                "club", "stade", "festival", "prix", "rue", "place", "ile", "mont", "lac", "saint", "sainte", "port", "golfe",
                "republique", "royaume", "etat", "etats", "nations", "ligue", "coupe", "championnat", "universite", "ecole", "hopital"}
def personne(c):
    m = norm(c).split()
    return 2 <= len(m) <= 3 and not any(x in PARTICULES or x in INSTITUTIONS for x in m)


GOOGLE = "https://news.google.com/rss/search?q=%22{q}%22+when:30d&hl=fr&gl=FR&ceid=FR:fr"
# 10/12 (cas SOPHIE CHAUVEAU, biathlète mise en attente) : « garde a vue » et « mis en examen » étaient coupés en mots seuls,
# si bien que « a », « en », « mis », « garde », « vue » comptaient comme des mots de drame (presque tous les titres).
# Les expressions de plusieurs mots sont maintenant gardées entières.
DRAME_JUSTICE = [" " + x + " " for x in ("mort morts morte tue tuee deces victime victimes meurtre assassinat attentat viol agression "
                 "suicide noyade feminicide drame tragedie poignarde abattu enlevement proces accuse accusee condamne condamnee "
                 "assises meurtrier prison detenu suspect interpelle crime homicide disparu disparue").split()] + [" garde a vue "]
DRAME_AUTO = DRAME_JUSTICE + [" " + x + " " for x in (
    "terroriste terroristes terrorisme djihadiste djihadistes jihadiste jihadistes attentats tueur tueurs perpetuite "
    "tribunal juge juges jugement condamnation condamnes peine detention prisonnier evasion braquage "
    "trafic trafiquant narcotrafiquant gang fusillade").split()] + [" mis en examen ", " mise en examen "]

# 23/12 (décision d'Eddy « A », cas Clint Eastwood) — règle « décès » : pour une personnalité publique déjà connue
# (personnalites.py : page Wikipédia de plus de 30 jours, vraie personne), « mort » ou « décès » dans les titres n'est pas
# un fait divers. Les mots de mort naturelle ci-dessous ne comptent plus dans sa part de drame ; tous les autres (meurtre,
# attentat, victime, suicide, procès…) comptent toujours. Pour un nom qui n'est pas une personnalité connue, rien ne change.
DECES = {" mort ", " morte ", " deces ", " decede ", " decedee ", " disparu ", " disparue ", " disparition ", " obseques "}
HORS_DECES_AUTO = [d for d in DRAME_AUTO if d not in DECES]


def part_drame(textes, lexique):
    """Part des titres (normalisés, un même titre compté une fois) qui contiennent un mot du lexique."""
    ts = set(textes)
    return sum(1 for x in ts if any(d in " " + x + " " for d in lexique)) / len(ts) if ts else 0


def personnalite(nom):
    """True : personnalité publique déjà connue ; False : non ; None : Wikipédia ne répond pas (on ne sait pas)."""
    from personnalites import Panne, fiche, raison
    try:
        return raison(fiche(nom)) is None
    except Panne as e:
        print(f"  Wikipédia injoignable pour « {nom} » ({e}) : règle « décès » non appliquée")
        return None


def textes_presse(sb, expr, pages=3):
    """Titres normalisés des articles (31 jours) qui citent l'expression — lecture par « id suivant », jamais d'offset."""
    motif = urllib.parse.quote("* " + expr.strip() + " *")
    out, dernier = [], 0
    for _ in range(pages):
        page = sb.appel("GET", f"/rest/v1/presse?select=id,texte&texte=like.{motif}&id=gt.{dernier}&order=id&limit=1000",
                        essais=2) or []
        out += [r["texte"] for r in page]
        if len(page) < 1000:
            break
        dernier = page[-1]["id"]
    return out


def lexique_hors_deces(sb, justice):
    """Mots de drame de l'admission (table mots_drame), plus justice et terrorisme pour un mot ajouté automatiquement,
    sans les mots de mort naturelle. Si la table ne se lit pas : la liste large du script (prudence)."""
    try:
        base = [x["mot"] for x in sb.appel("GET", "/rest/v1/mots_drame?select=mot") or []]
    except Exception:
        base = []
    lex = base + DRAME_AUTO if (justice or not base) else base
    return [d for d in dict.fromkeys(lex) if d not in DECES]


def ouvrir_deces(sb, t, justice=True, annoncer=False):
    """Règle « décès » appliquée au mot `t` (à n'appeler que pour une personnalité connue) : s'il est en attente pour drame,
    ou coté « sensible », seulement à cause des mots de mort naturelle — moins de 25 % de ses titres de presse parlent d'un
    autre drame —, il devient jouable et n'est plus « sensible ». Renvoie True si le mot est jouable à la sortie."""
    filtre = "/rest/v1/titres?titre=eq." + urllib.parse.quote(t)
    m = (sb.appel("GET", filtre + "&select=statut,motif,sensible,expressions") or [None])[0]
    if not m:
        return False
    pour_drame = "drame" in (m.get("motif") or "")
    if not ((m["statut"] == "attente" and pour_drame) or (m["statut"] == "actif" and m.get("sensible"))):
        return m["statut"] == "actif"
    ex = [e.strip() for e in (m.get("expressions") or []) if e.strip()]
    textes = textes_presse(sb, ex[0]) if ex else []
    p = part_drame(textes, lexique_hors_deces(sb, justice))
    if p >= 0.25:
        print(f"  {t} : règle « décès » non appliquée ({round(p * 100)} % des titres parlent d'un autre drame)")
        return m["statut"] == "actif"
    corps = {"statut": "actif", "motif": None, "sensible": False}
    if annoncer:
        corps["valide_le"] = datetime.now(timezone.utc).isoformat()
    sb.appel("PATCH", filtre, corps, prefer="return=minimal")
    sb.appel("POST", "/rest/v1/rpc/avancer_titre", {"t": t})
    print(f"  {t} : règle « décès » (personnalité connue, {round(p * 100)} % d'autre drame sur {len(set(textes))} titres) → jouable")
    return True


def verifier_deces(sb):
    """Règle « décès » pour les mots déjà en attente depuis moins de 7 jours (tapés par un joueur ou ajoutés
    automatiquement) : en attente pour drame alors que c'est une personnalité connue dont on annonce la mort → ouverts ;
    les joueurs qui l'avaient cherché sont prévenus, comme pour une validation. 10 mots au plus par passage, chacun revu
    au plus une fois par 24 h (colonne verif_google) ; Wikipédia est lu par la machine GitHub, pas par la base."""
    from personnalites import Panne, fiche, raison
    maintenant = datetime.now(timezone.utc)
    depuis, vieux = iso(maintenant - timedelta(days=7)), iso(maintenant - timedelta(hours=24))
    mots = sb.appel("GET", "/rest/v1/titres?select=titre,motif,cree_par&statut=eq.attente"
                           f"&cree_le=gt.{depuis}&and=(or(motif.like.Sujet*,motif.like.Ajout*,motif.like.Tendance*),"
                           f"or(verif_google.is.null,verif_google.lt.{vieux}))&limit=10") or []
    for m in mots:
        nom = m["titre"].lstrip("$")
        try:
            connue = "drame" in (m.get("motif") or "") and raison(fiche(nom)) is None
        except Panne as e:
            print(f"  {m['titre']} : Wikipédia injoignable ({e}), revu au prochain passage"); continue
        sb.appel("PATCH", "/rest/v1/titres?titre=eq." + urllib.parse.quote(m["titre"]),
                 {"verif_google": maintenant.isoformat()}, prefer="return=minimal")
        if connue:
            try:
                ouvrir_deces(sb, m["titre"], justice=not m.get("cree_par"), annoncer=True)
            except Exception as e:
                print(f"  {m['titre']} : règle « décès » impossible ({str(e)[:80]})")


def verifier(sb):
    from rss import lire
    from etude_rss import items
    depuis = iso(datetime.now(timezone.utc) - timedelta(days=7))
    vieux = iso(datetime.now(timezone.utc) - timedelta(hours=24))
    # 11/12 (cas CAMERON DIAZ, décision d'Eddy « sans rien ralentir ») : aussi les mots ajoutés automatiquement (auto),
    # 5 au plus par passage ; même lecture unique de 20 lignes de `titres`, Google lu par la machine GitHub.
    mots = sb.appel("GET", "/rest/v1/titres?select=titre,expressions,motif,cree_par,auto&statut=eq.attente"
                           f"&cree_le=gt.{depuis}&and=(or(cree_par.not.is.null,auto.is.true),"
                           f"or(verif_google.is.null,verif_google.lt.{vieux}))&limit=20") or []
    autos = 0
    for m in mots:
        if not (m.get("motif") or "").startswith(("Aucun article", "Personne privée", "Google")):
            continue
        auto = not m.get("cree_par")
        if auto:
            if autos >= 5:
                continue
            autos += 1
        ex = [e for e in m["expressions"] if e.strip()]
        try:
            its = items(lire(GOOGLE.format(q=urllib.parse.quote(ex[0].strip()))))
        except Exception as e:
            print(f"  {m['titre']} : Google Actualités injoignable ({str(e)[:60]})"); continue
        bons = []
        for it in its:
            t = it["titre"]; site = t.rsplit(" - ", 1)[-1] if " - " in t else "?"
            nt = norm(t.rsplit(" - ", 1)[0] if " - " in t else t)
            if any(e in nt for e in ex):
                bons.append((nt, site))
        sites = {s for _, s in bons}
        mots_drame = DRAME_AUTO if auto else DRAME_JUSTICE      # ajout automatique : liste plus large (justice, terrorisme)
        drame = sum(1 for nt, _ in bons if any(d in " " + nt + " " for d in mots_drame)) / len(bons) if bons else 0
        maintenant = datetime.now(timezone.utc).isoformat()
        filtre = "/rest/v1/titres?titre=eq." + urllib.parse.quote(m["titre"])
        if len(bons) >= 5 and len(sites) >= 3 and drame < 0.25:
            sb.appel("PATCH", filtre, {"statut": "actif", "motif": None, "valide_le": maintenant, "verif_google": maintenant},
                     prefer="return=minimal")
            sb.appel("POST", "/rest/v1/rpc/avancer_titre", {"t": m["titre"]})
            print(f"  {m['titre']} : ouvert ({len(bons)} titres Google, {len(sites)} sites)")
        else:
            motif = (f"Google Actualités : {len(bons)} titre(s) sur 30 jours, {len(sites)} site(s)"
                     + (f", {round(drame * 100)} % drame ou justice" if bons else ""))
            sb.appel("PATCH", filtre, {"motif": motif, "verif_google": maintenant}, prefer="return=minimal")
            print(f"  {m['titre']} : reste en attente ({motif})")
    try:                                              # 23/12 : règle « décès » (personnalité connue en attente pour drame)
        verifier_deces(sb)
    except Exception as e:
        print(f"  règle « décès » : vérification impossible ({str(e)[:100]})")


PAGE_ATTENTE = "https://edouardtworski.github.io/vibe-collecte/google-attente.json"


def google_attente(sb, sortie, par_passage=25):
    """Quelques titres Google Actualités pour chaque mot en attente, affichés dans l'écran Admin (demande d'Eddy du 1/12).
    Les titres sont lus par les machines GitHub (jamais par la base du jeu ni par le téléphone) et publiés avec la page
    (fichier google-attente.json). Chaque mot n'est cherché qu'une fois ; 25 nouveaux mots au plus par passage."""
    from rss import lire
    from etude_rss import items
    import urllib.request
    try:
        cache = json.load(urllib.request.urlopen(PAGE_ATTENTE, timeout=20))
    except Exception:
        cache = {}
    mots, dernier = [], ""
    while True:                                   # lecture par « titre suivant »
        page = sb.appel("GET", "/rest/v1/titres?select=titre,expressions&statut=eq.attente&order=titre&limit=1000"
                               + (f"&titre=gt.{urllib.parse.quote(dernier)}" if dernier else "")) or []
        mots += page
        if len(page) < 1000:
            break
        dernier = page[-1]["titre"]
    garde, faits = {}, 0
    for m in mots:
        t = m["titre"]
        if t in cache:
            garde[t] = cache[t]; continue
        if faits >= par_passage:
            continue
        nomaff = t.lstrip("$")
        try:
            its = items(lire(GOOGLE.format(q=urllib.parse.quote(nomaff))))
        except Exception as e:
            print(f"  {t} : Google Actualités injoignable ({str(e)[:60]})"); continue
        faits += 1
        lignes = []
        for it in its[:6]:
            titre = it["titre"]; site = titre.rsplit(" - ", 1)[-1] if " - " in titre else ""
            lignes.append({"titre": titre.rsplit(" - ", 1)[0] if " - " in titre else titre, "site": site,
                           "date": (it.get("pub") or "")[:10]})
        garde[t] = {"vu": datetime.now(timezone.utc).isoformat()[:16], "articles": lignes}
    json.dump(garde, open(sortie, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"Titres Google des mots en attente : {len(garde)} mots ({faits} cherchés ce passage)")


# 8/12 (décision d'Eddy, « option 1 ») : sujets en tendance sur Wikipédia FR ou Google Trends (veille tendances, § 6 bis) qui ne
# sont pas encore dans le jeu → proposés à l'admission habituelle, s'ils sont cités par au moins 3 sites de presse en 30 jours.
# 20 ajouts par heure au plus, 40 recherches dans la presse au plus (lecture par « id suivant », jamais d'offset).
# Un sujet examiné n'est pas réexaminé avant 3 jours (fichier tendances-vus.json publié avec la page).
PAGE_TVUS = "https://edouardtworski.github.io/vibe-collecte/tendances-vus.json"
T_AJOUTS, T_RECHERCHES, T_SITES = 20, 40, 3
T_ECARTER = re.compile(r"^(liste |listes |chronologie |saison \d|\d{4}( |$)|janvier|fevrier|mars|avril|mai|juin|juillet|aout|"
                       r"septembre|octobre|novembre|decembre|deces en|mort en|portail|annexe|meteo|programme tv|resultat|horoscope)")
T_DRAME = re.compile(r"\b(affaire|attentat|attentats|meurtre|meurtres|assassinat|massacre|fusillade|tuerie|accident|catastrophe|"
                     r"naufrage|crash|disparition|disparus|disparue|viol|viols|enlevement|incendie|effondrement|explosion|"
                     r"seisme|inondations?|noyade|suicide|feminicide|infanticide|pedocriminalite|proces|mort|deces)\b")


def _tout(sb, chemin, cle):
    out, dernier = [], None
    while True:
        page = sb.appel("GET", chemin + "&limit=1000" + (f"&{cle}=gt.{urllib.parse.quote(str(dernier))}" if dernier is not None else "")) or []
        out += page
        if len(page) < 1000:
            return out
        dernier = page[-1][cle]


def tendances(sb, sortie):
    import urllib.request
    maintenant = datetime.now(timezone.utc)
    try:
        vus = json.load(urllib.request.urlopen(PAGE_TVUS, timeout=20))
    except Exception:
        vus = {}
    limite = (maintenant - timedelta(days=3)).isoformat()
    vus = {k: v for k, v in vus.items() if v.get("le", "") > limite}
    if maintenant.minute >= 15:                       # une fois par heure, au passage de :00 ; sinon on recopie le fichier
        json.dump(vus, open(sortie, "w", encoding="utf-8"), ensure_ascii=False); return
    depuis = (maintenant - timedelta(hours=24)).isoformat()
    tend = _tout(sb, "/rest/v1/tendances?select=id,source,sujet,vus,rang&source=in.(wikipedia,google)"
                     f"&dernier=gte.{urllib.parse.quote(depuis)}&order=id", "id")
    mots = _tout(sb, "/rest/v1/titres?select=titre,expressions&order=titre", "titre")
    noire = {" " + x["expression"].strip() + " " for x in _tout(sb, "/rest/v1/liste_noire?select=expression&order=expression", "expression")}
    par_expr, seuls = set(), set()
    for m in mots:
        for e in m["expressions"] or []:
            e = " " + e.strip() + " "
            par_expr.add(e)
            if len(e.split()) == 1 and len(e.strip()) >= 3:
                seuls.add(e.strip())

    def connu(cle):
        if " " + cle + " " in par_expr:
            return True
        w = cle.split()
        if any(x in seuls for x in w):                # contient un mot déjà coté (EMMANUEL MACRON → MACRON) : on n'ajoute pas
            return True
        return any(len(e.split()) >= 2 and e in " " + cle + " " for e in par_expr)

    try:                                              # un mot courant seul (« président ») n'est pas un sujet à coter
        from wordfreq import zipf_frequency
    except Exception:
        zipf_frequency = None
    MOIS = {"janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout", "septembre", "octobre", "novembre", "decembre"}
    cands = {}
    for t in tend:
        nom = re.sub(r"\s+", " ", re.sub(r"\([^)]*\)", " ", (t["sujet"] or "").replace("_", " "))).strip()
        cle = norm(nom).strip()
        if len(cle) < 3 or cle in vus or len(cle.split()) > 4:
            continue
        if T_ECARTER.search(cle) or T_DRAME.search(cle) or " vs " in f" {cle} " or connu(cle) or MOIS & set(cle.split()):
            continue
        if len(cle.split()) == 1 and (zipf_frequency is None or zipf_frequency(cle, "fr") >= 3.5):
            continue
        if " " + cle + " " in noire or any(e in " " + cle + " " for e in noire if len(e.split()) >= 2):
            continue
        c = cands.setdefault(cle, {"nom": nom, "vus": 0, "sources": set()})
        c["vus"] += t["vus"] or 1; c["sources"].add(t["source"])
    ordre = sorted(cands.items(), key=lambda kv: (-len(kv[1]["sources"]), -kv[1]["vus"]))
    ajoutes, cherches = [], 0
    for cle, c in ordre:
        if len(ajoutes) >= T_AJOUTS or cherches >= T_RECHERCHES:
            break
        cherches += 1
        motif = urllib.parse.quote("* " + cle + " *")
        sites, textes, dernier = set(), [], 0
        try:
            for _ in range(3):
                page = sb.appel("GET", f"/rest/v1/presse?select=id,source,texte&texte=like.{motif}&id=gt.{dernier}&order=id&limit=1000",
                                essais=2) or []
                for r in page:
                    sites.add(r["source"]); textes.append(r["texte"])
                if len(page) < 1000:
                    break
                dernier = page[-1]["id"]
        except Exception as e:
            print(f"  {c['nom']} : recherche impossible ({str(e)[:80]})"); continue
        time.sleep(0.3)
        vus[cle] = {"le": maintenant.isoformat()[:16], "sites": len(sites)}
        if len(sites) < T_SITES:
            continue
        ts = set(textes)
        part = sum(1 for x in ts if any(d in " " + x + " " for d in DRAME_AUTO)) / len(ts) if ts else 0
        # 23/12 (règle « décès ») : personnalité connue dont les titres ne parlent que de sa mort → pas un fait divers
        deces = (part >= 0.25 and personne(c["nom"]) and part_drame(ts, HORS_DECES_AUTO) < 0.25
                 and personnalite(c["nom"]) is True)
        motif_a = f"Tendance {'/'.join(sorted(c['sources']))} : {round(part * 100)} % des titres parlent de drame, de justice ou de terrorisme" \
            if part >= 0.25 and personne(c["nom"]) and not deces else None
        try:
            etat, t = coter(sb, c["nom"], attente=motif_a)
            if deces and t and etat in ("actif", "attente") and ouvrir_deces(sb, t):
                etat = "actif"
        except Exception as e:
            print(f"  {c['nom']} : {str(e)[:80]}"); continue
        vus[cle]["etat"] = etat
        if etat in ("actif", "attente"):
            ajoutes.append(f"{t} ({etat}, {len(sites)} sites, {'/'.join(sorted(c['sources']))})")
    json.dump(vus, open(sortie, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"Tendances : {len(cands)} sujets hors du jeu, {cherches} examinés, {len(ajoutes)} ajoutés"
          + ("\n  " + "\n  ".join(ajoutes) if ajoutes else ""))


def liste(sb, chemin):
    mots = [x if isinstance(x, dict) else {"nom": x} for x in json.load(open(chemin, encoding="utf-8"))]
    bilan = Counter()
    for m in mots:
        nom = m["nom"]
        try:
            etat, t = coter(sb, nom, m.get("forcer", False), m.get("drame", 0) >= 0.25 and m.get("forcer", False), m.get("attente"))
        except Exception as e:                        # un mot qui échoue n'arrête pas les autres
            etat, t = "erreur", str(e)[:120]
        if etat == "attente" and t and m.get("public"):
            # 2/12 : nom public déjà vérifié (≥ 20 sites sur l'année, ou Google Actualités) : la règle « personne privée
            # possible » (peu d'articles ces 30 derniers jours) ne s'applique pas ; l'attente pour drame reste
            try:
                mo = (sb.appel("GET", "/rest/v1/titres?select=motif&titre=eq." + urllib.parse.quote(t)) or [{}])[0].get("motif") or ""
                if mo.startswith(("Personne privée", "Aucun article")):
                    sb.appel("PATCH", "/rest/v1/titres?titre=eq." + urllib.parse.quote(t), {"statut": "actif", "motif": None},
                             prefer="return=minimal")
                    sb.appel("POST", "/rest/v1/rpc/avancer_titre", {"t": t})
                    etat = "actif"
            except Exception as e:
                print(f"  {t} : réouverture impossible ({str(e)[:80]})")
        bilan[etat] += 1
        if etat in ("actif", "attente") and t:      # ajout en masse : pas dans la liste Admin des nouveautés (1/12)
            try:
                sb.appel("PATCH", "/rest/v1/titres?titre=eq." + urllib.parse.quote(t), {"en_masse": True}, prefer="return=minimal")
            except Exception:
                pass
        print(f"  {nom} → {etat} {t or ''}")
    print("Bilan :", dict(bilan))


def revoir(sb, appliquer):
    """10/12 : mots ajoutés automatiquement et mis en attente pour « drame, justice ou terrorisme » avec l'ancienne liste
    (où « a », « en », « mis »… comptaient comme mots de drame). Part recalculée sur les titres de `presse` (30 j) ;
    sous 25 % → le mot est ouvert comme l'aurait fait l'ajout automatique. Sans `appliquer` : aperçu seulement."""
    mots = _tout(sb, "/rest/v1/titres?select=titre,expressions,motif&statut=eq.attente&order=titre", "titre")
    mots = [m for m in mots if (m.get("motif") or "").startswith(("Ajout automatique :", "Tendance "))
            and "drame, de justice" in (m.get("motif") or "")]
    print(f"Mots en attente pour drame (ajout automatique) : {len(mots)}")
    ouverts, gardes = [], []
    for m in mots:
        ex = [e.strip() for e in (m["expressions"] or []) if e.strip()]
        if not ex:
            continue
        motif = urllib.parse.quote("* " + ex[0] + " *")
        textes, dernier = [], 0
        try:
            for _ in range(3):
                page = sb.appel("GET", f"/rest/v1/presse?select=id,texte&texte=like.{motif}&id=gt.{dernier}&order=id&limit=1000",
                                essais=2) or []
                textes += [r["texte"] for r in page]
                if len(page) < 1000:
                    break
                dernier = page[-1]["id"]
        except Exception as e:
            print(f"  {m['titre']} : recherche impossible ({str(e)[:80]})"); continue
        time.sleep(0.5)
        ts = set(textes)
        part = sum(1 for x in ts if any(d in " " + x + " " for d in DRAME_AUTO)) / len(ts) if ts else 0
        if part < 0.25:
            ouverts.append(f"{m['titre']} ({round(part * 100)} %, {len(ts)} titres)")
            if appliquer:
                maintenant = datetime.now(timezone.utc).isoformat()
                sb.appel("PATCH", "/rest/v1/titres?titre=eq." + urllib.parse.quote(m["titre"]),
                         {"statut": "actif", "motif": None, "valide_le": maintenant}, prefer="return=minimal")
                sb.appel("POST", "/rest/v1/rpc/avancer_titre", {"t": m["titre"]})
        else:
            gardes.append(f"{m['titre']} ({round(part * 100)} %)")
    print(f"{'Ouverts' if appliquer else 'À ouvrir'} : {len(ouverts)}\n  " + "\n  ".join(ouverts))
    print(f"Restent en attente (vrai drame) : {len(gardes)}\n  " + "\n  ".join(gardes))


def main():
    url, cle = os.environ.get("SUPABASE_URL", ""), os.environ.get("SUPABASE_SERVICE_KEY", "")
    if not url or not cle:
        print("Supabase non configuré."); return
    sb = Supabase(url, cle)
    if len(sys.argv) > 2 and sys.argv[1] == "liste":
        liste(sb, sys.argv[2])
    elif len(sys.argv) > 1 and sys.argv[1] == "verifier":
        verifier(sb)
    elif len(sys.argv) > 2 and sys.argv[1] == "tendances":
        tendances(sb, sys.argv[2])
    elif len(sys.argv) > 1 and sys.argv[1] == "revoir":
        revoir(sb, len(sys.argv) > 2 and sys.argv[2] == "oui")
    elif len(sys.argv) > 2 and sys.argv[1] == "google_attente":
        google_attente(sb, sys.argv[2])
    else:
        automatique(sb)


if __name__ == "__main__":
    main()
