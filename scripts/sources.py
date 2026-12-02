"""STRILLO · sites écartés des cours (décisions d'Eddy du 1/12/2026 : sites douteux, puis « France seulement »).

GDELT ramène tout ce qui publie en français. Après étude d'une semaine de titres (67 000 titres, 567 sites),
on écarte : la propagande d'État, les sites douteux (contenus fabriqués ou publicitaires, fausses informations)
et ce qui n'est pas de l'information (pages de prénoms, communiqués, boutiques). Environ 3 % des titres.
Les fichiers bruts de GDELT (releases « donnees » / « archive ») restent complets : le tri se fait à la lecture
(presse.py, rattrapage.py). Un sous-domaine est écarté avec son domaine (ex. fr.sputniknews.africa).
"""

EXCLUS = {
    # propagande d'État
    "sana.sy", "xinhuanet.com", "peopledaily.com.cn", "people.com.cn", "china.org.cn", "beijingreview.com.cn",
    "vnanet.vn", "akp.gov.kh", "sputniknews.africa", "sputniknews.com", "rt.com", "echoroukonline.com",
    # sites douteux : contenus fabriqués, publicitaires, fausses informations
    "worldtechtoday.com", "francenetinfos.com", "sixactualites.fr", "sciencepost.fr", "zone911.com", "w3sh.com",
    "actuhightech.com", "stars-actu.fr", "francesoir.fr", "breizh-info.com", "agoravox.fr", "agoravox.tv",
    "lesmotsontunsens.com", "rezo.net",
    # pas de l'information
    "oumma.com", "apple.com", "prnewswire.com", "rueducommerce.fr", "africa-newsroom.com",
}


# Hors de France (décision d'Eddy du 1/12 : « France seulement », comme la veille RSS).
# 1) extensions de pays étrangers (les outre-mer français .nc .re .gp .mq .gf .pf .yt .pm .wf restent) ;
PAYS = {"be", "ch", "ca", "lu", "ma", "sn", "tn", "dz", "cm", "ci", "bf", "ml", "ne", "td", "cd", "cg", "ga", "gn",
        "bj", "tg", "mg", "mu", "ht", "lb", "sy", "cn", "vn", "kh", "kr", "it", "de", "hu", "gm", "dj", "bi", "rw",
        "mr", "km", "sc", "cf", "gq", "us", "uk", "es", "pt", "nl", "at", "ro", "gr", "il", "eg", "qa", "ae", "sa",
        "jp", "in", "ru", "ua", "br", "ar", "mx", "co", "cl", "pe", "au", "nz", "ie", "pl", "cz", "se", "no", "dk", "fi"}
# 2) sites étrangers en .com / .net / .org / .info (relevés sur une semaine de GDELT, novembre 2026).
ETRANGERS = {
    # Afrique, Maghreb, océan Indien, Haïti, Proche-Orient
    "allafrica.com", "seneweb.com", "libnanews.com", "senego.com", "burundi-agnews.org", "senenews.com",
    "lanouvelletribune.info", "lexpressiondz.com", "africanmanager.com", "pressafrik.com", "defimedia.info",
    "cedarnews.net", "dakaractu.com", "maliactu.net", "mediacongo.net", "radiookapi.net", "lenouvelliste.com",
    "yabiladi.com", "tsa-algerie.com", "koaci.com", "bamada.net", "leral.net", "cridem.org", "bladi.net",
    "leconomistemaghrebin.com", "lemauricien.com", "lefaso.net", "webmanagercenter.com", "alwihdainfo.com",
    "abidjan.net", "fratmat.info", "sonapresse.com", "tuniscope.com", "lecourrier-dalgerie.com", "webdo.tn",
    "burkina24.com", "africaguinee.com", "rewmi.com", "malijet.com", "lavieeco.com", "lesahel.org", "guinee7.com",
    "adiac-congo.com", "realites.com.tn", "237online.com", "jeuneafrique.com", "republicoftogo.com", "xalimasn.com",
    "gabonactu.com", "afriquesenlutte.org", "ndarinfo.com", "24haubenin.info", "burkinapmepmi.com", "icilome.com",
    "lenouveaureveil.com", "lejecos.com", "investiraucameroun.com", "cameroun24.net", "lesafriques.com", "labass.net",
    "financialafrik.com", "actuniger.com", "newsmada.com", "haitilibre.com", "planeteafrique.com", "lejourguinee.com",
    "gabonews.com", "oeildafrique.com", "mondafrique.com", "africapresse.com", "lecalame.info", "agenceafrique.com",
    "afriqueitnews.com", "rnanews.com", "journaldumali.com", "journalducameroun.com", "iwacu-burundi.org",
    "ilemaurice-tourisme.info", "icihaiti.com", "ouestaf.com", "madagascar-tribune.com", "journaltahalil.com",
    "infosplusgabon.com", "alwatwan.net", "nigerdiaspora.net", "journaldebrazza.com", "leaders.com.tn",
    "tamtaminfo.com", "journaldutchad.com", "journaldebangui.com", "infosoir.com", "gaboneco.com",
    "telegramme228.com", "yawatani.com", "ivorian.net", "tunisienumerique.com", "thepoint.gm", "soirinfo.com",
    "portail242.info", "mauritiustimes.com", "maghrebnaute.com", "lexpressguinee.com", "cameroononline.org",
    "africalog.com", "afiavimagazine.com", "setal.net", "tayyar.org", "reporterbf.net", "reflexiondz.net",
    "ladepechedabidjan.info", "congopage.com", "aqlame.com", "studiotamani.org", "afriquinfos.com", "itmag-dz.com",
    "planeteafrique.com", "lnt.ma", "camer.be", "unmissions.org", "afrobarometer.org", "cres-sn.org", "bondamanjak.com",
    # Québec, Canada
    "lesaffaires.com", "lactualite.com", "lanouvelle.net", "granbyexpress.com", "lecourriersud.com",
    "lhebdojournal.com", "lhebdodustmaurice.com", "lerefletdulac.com", "lechodemaskinonge.com", "droit-inc.com",
    "canadafrancais.com", "letoiledulac.com", "journalmetro.com", "estrieplus.com", "journalducanada.com",
    "cornwallseawaynews.com", "branchez-vous.com", "journaldemontreal.com", "macquebec.com", "lelacstjean.com",
    "showbizz.net", "nightlife.ca", "lechodelaval.ca", "lequebecexpress.com", "tolerance.ca", "infopresse.com",
    "lebulletin.net", "lavoixdusud.com", "lejournaldejoliette.ca", "courrierfrontenac.qc.ca", "leveil.com",
    # Belgique, Suisse, Luxembourg, autres
    "lavenir.net", "ledevoir.com", "enbeauce.com", "journalleguide.com", "cihofm.com", "ckaj.org", "guineematin.com",
    "afrik-foot.com", "ckvmfm.com", "cfim.ca", "magnumlaradio.com", "m105.ca", "cism893.ca", "cfai.fm", "uniquefm.ca",
    "ckiafm.org", "wknd.fm", "blvd.fm", "theequity.ca", "lasentinelle.ca", "journalexpress.ca", "tremblantexpress.com",
    "macommune.info", "lessentiel.lu", "dw.com", "bbc.com", "kbs.co.kr", "philippinetimes.com", "smn-news.com",
    "finanznachrichten.de", "undp.org", "pressetext.com", "myswitzerland.com", "israelvalley.com", "armenews.com",
}
# bondamanjak.com (Martinique) est français : retiré ci-dessous ; armenews.com : site franco-arménien → gardé aussi
ETRANGERS -= {"bondamanjak.com", "armenews.com"}


def etranger(site):
    s = (site or "").lower().strip().removeprefix("www.")
    if s.rsplit(".", 1)[-1] in PAYS:
        return True
    while s:
        if s in ETRANGERS:
            return True
        if "." not in s:
            return False
        s = s.split(".", 1)[1]
    return False


def exclu(site):
    return ecarte(site) or etranger(site)


def ecarte(site):
    s = (site or "").lower().strip().removeprefix("www.")
    while s:
        if s in EXCLUS:
            return True
        if "." not in s:
            return False
        s = s.split(".", 1)[1]
    return False


# Groupes de presse (2/12/2026, décision d'Eddy) : le même article sort sur tous les sites d'un groupe (EBRA : 9 titres).
# À partir de BASCULE_GROUPES, un groupe compte comme un seul site par mot et par quart d'heure — même liste que
# groupe_media (supabase/rapide.sql), à garder identique.
BASCULE_GROUPES = "20261202203000"
GROUPES = {'ebra': 'leprogres.fr ledauphine.com estrepublicain.fr republicain-lorrain.fr lejsl.com bienpublic.com lalsace.fr vosgesmatin.fr dna.fr', 'centre-france': 'lamontagne.fr leberry.fr lyonne.fr lepopulaire.fr larep.fr lejdc.fr leveil.fr lepays.fr lajournaldelahauteloire.fr', 'sud-ouest': 'sudouest.fr charentelibre.fr larepubliquedespyrenees.fr dordognelibre.fr', 'la-depeche': 'ladepeche.fr midilibre.fr lindependant.fr centrepresseaveyron.fr nrpyrenees.fr petitbleu.fr', 'nice-matin': 'nicematin.com varmatin.com corsematin.com monacomatin.mc', 'rossel': 'lavoixdunord.fr courrier-picard.fr lunion.fr lardennais.fr lest-eclair.fr nordlittoral.fr', 'ouest-france': 'ouest-france.fr lecourrierdelouest.fr lemainelibre.fr presseocean.fr'}
_GROUPE = {d: k for k, v in GROUPES.items() for d in v.split()}


def groupe(site, lot):
    """Clé de comptage d'un site dans un quart d'heure (lot au format AAAAMMJJHHMMSS)."""
    if str(lot) < BASCULE_GROUPES:
        return site
    s = (site or "").lower().strip().removeprefix("www.")
    while s:
        if s in _GROUPE:
            return "groupe:" + _GROUPE[s]
        if "." not in s:
            return site
        s = s.split(".", 1)[1]
    return site
