"""STRILLO · sites écartés des cours (décision d'Eddy du 1/12/2026).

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


def exclu(site):
    s = (site or "").lower().strip().removeprefix("www.")
    while s:
        if s in EXCLUS:
            return True
        if "." not in s:
            return False
        s = s.split(".", 1)[1]
    return False
