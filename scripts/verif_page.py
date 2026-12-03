"""Vérifie que les scripts de la page démarrent (pas d'erreur de syntaxe) avant publication.
3/12 : un commentaire mal placé avait cassé toute la page pendant 10 minutes.
Usage : python3 scripts/verif_page.py site/jouer.html  → code de sortie 1 si une erreur est trouvée."""
import re, subprocess, sys, tempfile, os

page = open(sys.argv[1], encoding="utf8").read()
blocs = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", page, re.S)
erreur = False
for i, code in enumerate(blocs):
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf8") as f:
        f.write(code)
    r = subprocess.run(["node", "--check", f.name], capture_output=True, text=True)
    os.unlink(f.name)
    if r.returncode:
        erreur = True
        print(f"Bloc de script n° {i} : ERREUR\n{r.stderr[:1500]}")
print(f"{len(blocs)} bloc(s) vérifié(s) : {'ERREUR, page non publiée' if erreur else 'OK'}")
sys.exit(1 if erreur else 0)
