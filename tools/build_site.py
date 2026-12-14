"""Recopie data/cv.json dans index.html (bloc <!--CV-DATA-->), pour que le générateur de CV marche sans serveur.

    python3 tools/build_site.py
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data = json.load(open(os.path.join(ROOT, "data", "cv.json"), encoding="utf-8"))
blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
p = os.path.join(ROOT, "index.html")
html = open(p, encoding="utf-8").read()
new, n = re.subn(r"<!--CV-DATA-->.*?<!--/CV-DATA-->",
                 lambda m: f'<!--CV-DATA--><script id="cv-data" type="application/json">{blob}</script><!--/CV-DATA-->',
                 html, flags=re.S)
assert n == 1, "bloc CV-DATA introuvable"
open(p, "w", encoding="utf-8").write(new)
print("index.html mis à jour,", len(blob), "caractères de données")
