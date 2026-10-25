"""
Aduna intr-un singur loc imaginile si tabelele tuturor itemilor pastrati
(decision == "pastrat" in validare_categorii.json), atat cele cu raspuns (q...),
cat si cele fara raspuns (u...), impartite pe categorii.

Imaginile vin din candidati/ (q...) si candidati_u/ (u...), tabelele din tabele/.
Folderul se reface de la zero la fiecare rulare, deci un item inlocuit dispare.

Rulare:
    python3 copiaza_imagini_selectate.py

Rezultat:
    imagini_selectate/comparatie/cu_raspuns/q013.png, q013.csv ...
    imagini_selectate/comparatie/fara_raspuns/u053.png, u053.csv ...
    imagini_selectate/tendinta/..., imagini_selectate/calcul/...
    imagini_selectate/comparatie.zip, tendinta.zip, calcul.zip
"""
import json
import os
import shutil

VAL_FILE = "validare_categorii.json"
OUT_DIR = "imagini_selectate"
IMAGE_DIRS = {"q": "candidati", "u": "candidati_u"}
TABLE_DIR = "tabele"
CATEGORIES = ("comparatie", "tendinta", "calcul")

with open(VAL_FILE, encoding="utf-8") as f:
    kept = [v for v in json.load(f) if v.get("decision") == "pastrat"]

if os.path.exists(OUT_DIR):
    shutil.rmtree(OUT_DIR)

missing = []
for cat in CATEGORIES:
    for sub, prefix in (("cu_raspuns", "q"), ("fara_raspuns", "u")):
        folder = os.path.join(OUT_DIR, cat, sub)
        os.makedirs(folder)
        ids = sorted(v["id"] for v in kept if v.get("category") == cat and v["id"].startswith(prefix))
        for i in ids:
            for src in (os.path.join(IMAGE_DIRS[prefix], f"{i}.png"), os.path.join(TABLE_DIR, f"{i}.csv")):
                if os.path.exists(src):
                    shutil.copy(src, folder)
                else:
                    missing.append(src)
        print(f"{cat}/{sub}: {len(ids)} itemi -> {', '.join(ids)}")
    shutil.make_archive(os.path.join(OUT_DIR, cat), "zip", os.path.join(OUT_DIR, cat))

if missing:
    print("\nLipsesc fisierele:\n  " + "\n  ".join(missing))
else:
    print(f"\nToate imaginile si tabelele au fost copiate in {OUT_DIR}/")