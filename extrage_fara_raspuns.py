"""
Extrage din ChartQAPro intrebarile native fara raspuns ("Unanswerable"),
separat de candidatii q001-q798, ca sa nu schimbe ordinea sau id-urile lor.

Criterii:
- o singura tura;
- raspunsul e "Unanswerable" (sau tipul intrebarii e "Unanswerable", daca datasetul il are);
- cel mult o intrebare per grafic;
- graficul nu apare deja printre candidatii din metadata_candidati.json (dupa chart_hash).

Iesire:
- candidati_u/<id>.png            imaginile (u001, u002, ...)
- metadata_fara_raspuns.json      toate campurile
- pentru_validare_u.json          id, tip, intrebare (de trimis la clasificare)
"""
import hashlib
import io
import json
import os
import random
from collections import Counter

from datasets import load_dataset
from PIL import Image

from candidati import to_bytes   # aceeasi conversie a imaginilor ca la candidatii q

SEED = 42
ALLOWED_QTYPES = {"Factoid"}
OUT_DIR = "candidati_u"
METADATA_FILE = "metadata_fara_raspuns.json"
VALIDATION_FILE = "pentru_validare_u.json"
EXISTING_FILE = "metadata_candidati.json"


def is_unanswerable(qtype, answer):
    return "unanswerable" in str(qtype).lower() or str(answer).strip().lower() == "unanswerable"


def main():
    with open(EXISTING_FILE, encoding="utf-8") as f:
        used_hashes = {m["chart_hash"] for m in json.load(f)}
    print(f"Grafice deja folosite (excluse): {len(used_hashes)}")

    ds = load_dataset("ahmed-masry/ChartQAPro")["test"]
    qtypes, questions, answers = ds["Question Type"], ds["Question"], ds["Answer"]

    pool = [
        i for i in range(len(ds))
        if len(questions[i]) == 1
        and is_unanswerable(qtypes[i], answers[i][0])
        and (ALLOWED_QTYPES is None or qtypes[i] in ALLOWED_QTYPES)
    ]
    print("Intrebari fara raspuns, pe tipuri:", dict(Counter(qtypes[i] for i in pool)))
    random.Random(SEED).shuffle(pool)

    os.makedirs(OUT_DIR, exist_ok=True)
    selected, seen, skipped_used = [], set(), 0
    for order, i in enumerate(pool):
        row = ds[i]
        try:
            img_bytes = to_bytes(row["image"])
        except Exception as e:
            print(f"Imagine ilizibila la indexul {i}: {e}")
            continue
        chart_hash = hashlib.md5(img_bytes).hexdigest()[:12]
        if chart_hash in used_hashes:
            skipped_used += 1
            continue
        if chart_hash in seen:
            continue
        seen.add(chart_hash)

        uid = f"u{len(selected) + 1:03d}"
        path = os.path.join(OUT_DIR, f"{uid}.png")
        Image.open(io.BytesIO(img_bytes)).save(path)
        selected.append({
            "id": uid, "order": order, "source_index": i, "chart_hash": chart_hash, "path": path,
            "question_type": row["Question Type"], "question": row["Question"][0],
            "answer": str(row["Answer"][0]), "paragraph": row["Paragraph"] or "",
        })

    with open(METADATA_FILE, "w", encoding="utf-8") as f:
        json.dump(selected, f, ensure_ascii=False, indent=2)
    with open(VALIDATION_FILE, "w", encoding="utf-8") as f:
        json.dump([{"id": s["id"], "question_type": s["question_type"], "question": s["question"]}
                   for s in selected], f, ensure_ascii=False, indent=1)

    print(f"\nSalvat: {len(selected)} intrebari fara raspuns ({skipped_used} excluse: grafic deja printre candidati)")
    print(f"  {METADATA_FILE}, {VALIDATION_FILE}, imagini in {OUT_DIR}/")


if __name__ == "__main__":
    main()