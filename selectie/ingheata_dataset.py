"""
Ingheata setul final intr-un folder autonom, de folosit in etapa 2.

Citeste metadata_proiect.json si copiaza DOAR cele 45 de imagini si 45 de tabele
in dataset_final/, cu caile din metadate rescrise relativ la acest folder.
Dupa rulare, dataset_final/ se poate folosi singur, fara restul proiectului.

Rulare (din folderul in care se afla metadata_proiect.json):
    python3 ingheata_dataset.py

Rezultat:
    dataset_final/
        metadata.json        cele 45 de itemi (image/table -> images/<id>.png, tables/<id>.csv)
        images/<id>.png
        tables/<id>.csv
"""
import json
import os
import shutil
from collections import Counter

SRC = "metadata_proiect.json"
OUT = "dataset_final"

with open(SRC, encoding="utf-8") as f:
    items = json.load(f)

if os.path.exists(OUT):
    shutil.rmtree(OUT)
os.makedirs(os.path.join(OUT, "images"))
os.makedirs(os.path.join(OUT, "tables"))

missing = []
for it in items:
    for key, sub, ext in (("image", "images", ".png"), ("table", "tables", ".csv")):
        src = it[key]
        dst = os.path.join(sub, f"{it['chart_id']}{ext}")
        if os.path.exists(src):
            shutil.copy(src, os.path.join(OUT, dst))
        else:
            missing.append(src)
        it[key] = dst

if missing:
    raise SystemExit("Lipsesc fisierele:\n  " + "\n  ".join(missing))

with open(os.path.join(OUT, "metadata.json"), "w", encoding="utf-8") as f:
    json.dump(items, f, ensure_ascii=False, indent=2)

print(f"Inghetat in {OUT}/: {len(items)} itemi, "
      f"{len(os.listdir(os.path.join(OUT, 'images')))} imagini, "
      f"{len(os.listdir(os.path.join(OUT, 'tables')))} tabele")
print("Pe tip si split:", dict(Counter((i["category"], i["split"]) for i in items)))