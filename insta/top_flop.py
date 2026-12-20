"""Visuels Instagram « Top & flop » d'Alice (couverture, top, flop), 1080 × 1350.
Usage : python3 top_flop.py donnees.json dossier_sortie
donnees.json : {"mois": "DÉCEMBRE", "top": [["MOT", "+723 %"], ...5], "flop": [...5],
  "fonds": {"couverture": "a.jpg", "top": "b.jpg", "flop": "c.jpg"}, "logo": "modele_top.png"}
Le logo est découpé dans le visuel « top » d'Alice (carré 132 px en 474,1169)."""
import json, sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import urllib.request
ICI = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(ICI, 'fonts') + '/'
os.makedirs(F, exist_ok=True)
for nom, url in [('ArchivoBlack-Regular.ttf', 'ofl/archivoblack/ArchivoBlack-Regular.ttf'),
                 ('IBMPlexMono-Regular.ttf', 'ofl/ibmplexmono/IBMPlexMono-Regular.ttf'),
                 ('Archivo[wdth,wght].ttf', 'ofl/archivo/Archivo%5Bwdth,wght%5D.ttf')]:
    if not os.path.exists(F + nom):   # polices libres Google Fonts, téléchargées au premier lancement
        urllib.request.urlretrieve('https://raw.githubusercontent.com/google/fonts/main/' + url, F + nom)
NOIR = F + 'ArchivoBlack-Regular.ttf'
MONO = F + 'IBMPlexMono-Regular.ttf'
VERT, ROSE, GRIS, CITRON = (193, 255, 114), (255, 109, 133), (43, 43, 43), (217, 242, 75)
W, H = 1080, 1350
VAR = F + 'Archivo[wdth,wght].ttf'
def f(p, t, largeur=None):
    police = ImageFont.truetype(p, t)
    if largeur: police.set_variation_by_axes([900, largeur])
    return police
def fit(s, largeur_px, larg=82, maxi=220):
    t = maxi
    while t > 20 and f(VAR, t, larg).getlength(s) > largeur_px: t -= 2
    return f(VAR, t, larg)

def fond(chemin, flou=16, sombre=0.78):
    im = Image.open(chemin).convert('RGB'); r = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
    im = im.crop((x, y, x + W, y + H)).filter(ImageFilter.GaussianBlur(flou))
    return ImageEnhance.Brightness(im).enhance(sombre)

def calque(): return Image.new('RGBA', (W, H), (0, 0, 0, 0))
def poser(im, c, angle):
    c = c.rotate(angle, resample=Image.BICUBIC, center=(W / 2, H / 2)); im.paste(c, (0, 0), c)

def texte_centre(d, xy, s, police, coul, ombre=None):
    if ombre: d.text((xy[0] + ombre[0], xy[1] + ombre[1]), s, font=police, fill=ombre[2], anchor='mm')
    d.text(xy, s, font=police, fill=coul, anchor='mm')

def ajuster(s, taille, largeur, p=NOIR):
    while taille > 20 and f(p, taille).getlength(s) > largeur: taille -= 2
    return f(p, taille)

def bulle(im, mot, coul):
    c = calque(); d = ImageDraw.Draw(c)
    d.rounded_rectangle((313, 196, 713, 366), radius=72, fill=coul)
    d.polygon([(352, 340), (412, 356), (362, 412)], fill=coul)
    texte_centre(d, (513, 276), mot, ajuster(mot, 130, 330), (20, 20, 20))
    poser(im, c, 4)

def lignes(im, items, coul):
    d = ImageDraw.Draw(im)
    for i, (m, v) in enumerate(items):
        y = 471 + 128 * i; s = f"{m} : {v}"
        d.rounded_rectangle((151, y, 929, y + 103), radius=16, fill=GRIS, outline=(240, 240, 240), width=3)
        d.text((212, y + 54), str(i + 1), font=f(NOIR, 92), fill=coul, anchor='mm')
        d.text((271, y + 52), s, font=ajuster(s, 38, 640, MONO), fill=(245, 245, 245), anchor='lm')

def liste(donnees, cle, mot, coul, logo, sortie):
    im = fond(donnees['fonds'][cle]); bulle(im, mot, coul); lignes(im, donnees[cle], coul)
    im.paste(logo, (474, 1169)); im.save(sortie)

def couverture(donnees, logo, sortie):
    im = fond(donnees['fonds']['couverture'], sombre=0.9)
    im.paste(logo.resize((130, 130), Image.LANCZOS), (42, 51))
    d = ImageDraw.Draw(im); pill = 'RÉCAP ' + donnees['mois']; p = f(NOIR, 40)
    lg = p.getlength(pill); d.rounded_rectangle((548 - lg / 2 - 34, 90, 548 + lg / 2 + 34, 168), radius=39, fill=(18, 19, 21))
    d.text((548, 129), pill, font=p, fill='white', anchor='mm')
    c = calque(); dc = ImageDraw.Draw(c)
    dc.polygon([(10, 350), (1058, 296), (1068, 500), (18, 556)], fill=CITRON)
    texte_centre(dc, (540, 420), 'TOP & FLOP', fit('TOP & FLOP', 900), 'white', (4, 4, (60, 60, 60, 120)))
    poser(im, c, 0)
    c = calque(); dc = ImageDraw.Draw(c)
    texte_centre(dc, (560, 625), 'DES MOTS', fit('DES MOTS', 920), (18, 18, 18), (5, 6, (225, 225, 225, 230)))
    texte_centre(dc, (545, 790), 'QUI ONT FAIT', fit('QUI ONT FAIT', 960), (18, 18, 18), (5, 6, (225, 225, 225, 230)))
    poser(im, c, 3)
    c = calque(); dc = ImageDraw.Draw(c)
    dc.rounded_rectangle((165, 915, 940, 1205), radius=120, fill=GRIS)
    dc.polygon([(250, 1150), (330, 1190), (262, 1282)], fill=GRIS)
    texte_centre(dc, (553, 1005), "l’actu cette", fit("l’actu cette", 690, 90), 'white')
    texte_centre(dc, (553, 1115), 'semaine', fit("l’actu cette", 690, 90), 'white')
    poser(im, c, 4)
    im.save(sortie)

if __name__ == '__main__':
    donnees = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    logo = Image.open(donnees['logo']).convert('RGB').crop((474, 1169, 606, 1301))
    couverture(donnees, logo, os.path.join(out, '1_couverture.png'))
    liste(donnees, 'top', 'top', VERT, logo, os.path.join(out, '2_top.png'))
    liste(donnees, 'flop', 'flop', ROSE, logo, os.path.join(out, '3_flop.png'))
