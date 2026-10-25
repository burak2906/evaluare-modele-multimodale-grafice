"""
Extrage un esantion aleator de intrebari din ChartQAPro, FARA clasificare automata.
Categoria se stabileste ulterior, la validare.

Criterii de eligibilitate:
- Question Type == "Factoid" (raspuns scurt, deschis);
- o singura tura (fara conversatii);
- raspunsul nu e "Unanswerable" (intrebarile fara raspuns le construim separat);
- cel mult o intrebare per grafic (identificat prin hash-ul imaginii).

Iesire:
- candidati/<id>.png              imaginile
- metadata_candidati.json         toate campurile (inclusiv Paragraph)
- pentru_validare.json            doar id, intrebare, raspuns (fisierul de trimis la validare)
"""
import base64
import hashlib
import io
import json
import os
import random

from datasets import load_dataset
from PIL import Image

SEED = 42
N_SAMPLE = 819
OUT_DIR = "candidati"
METADATA_FILE = "metadata_candidati.json"
VALIDATION_FILE = "pentru_validare.json"


def to_bytes(img):
    """Imaginile din ChartQAPro apar in formate diferite; le aducem la bytes."""
    if isinstance(img, dict) and img.get("bytes"):
        return img["bytes"]
    if isinstance(img, (bytes, bytearray)):
        return bytes(img)
    if isinstance(img, list):
        return bytes(img)
    if isinstance(img, str):
        return base64.b64decode(img)
    if isinstance(img, Image.Image):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    raise TypeError(f"Format de imagine necunoscut: {type(img)}")


def main():
    print("Se incarca ChartQAPro...")
    ds = load_dataset("ahmed-masry/ChartQAPro")["test"]

    qtypes = ds["Question Type"]
    questions = ds["Question"]
    answers = ds["Answer"]
    print("Valori Question Type:", sorted(set(qtypes)))

    pool = [
        i for i in range(len(ds))
        if qtypes[i] == "Factoid"
        and len(questions[i]) == 1
        and str(answers[i][0]).strip().lower() != "unanswerable"
    ]
    random.Random(SEED).shuffle(pool)
    print(f"Intrebari eligibile: {len(pool)}")

    os.makedirs(OUT_DIR, exist_ok=True)
    selected, seen_charts = [], set()

    for order, i in enumerate(pool):
        if len(selected) >= N_SAMPLE:
            break
        row = ds[i]
        try:
            img_bytes = to_bytes(row["image"])
        except Exception as e:
            print(f"Imagine ilizibila la indexul {i}: {e}")
            continue
        chart_hash = hashlib.md5(img_bytes).hexdigest()[:12]
        if chart_hash in seen_charts:
            continue
        seen_charts.add(chart_hash)

        cid = f"q{len(selected) + 1:03d}"
        path = os.path.join(OUT_DIR, f"{cid}.png")
        Image.open(io.BytesIO(img_bytes)).save(path)

        selected.append({
            "id": cid,
            "order": order,                 # pozitia in ordinea amestecata (seed fix)
            "source_index": i,              # indexul original in split-ul test
            "chart_hash": chart_hash,
            "path": path,
            "question": row["Question"][0],
            "answer": str(row["Answer"][0]),
            "year_flag": row["Year"][0] if row["Year"] else None,
            "paragraph": row["Paragraph"] or "",
            # completate la validare:
            "category": None,
            "decision": None,
            "reject_reason": None,
            "labels_visible": None,
            "notes": "",
        })

    with open(METADATA_FILE, "w", encoding="utf-8") as f:
        json.dump(selected, f, ensure_ascii=False, indent=2)

    light = [{"id": s["id"], "question": s["question"], "answer": s["answer"]}
             for s in selected]
    with open(VALIDATION_FILE, "w", encoding="utf-8") as f:
        json.dump(light, f, ensure_ascii=False, indent=1)

    print(f"\nSalvat: {len(selected)} intrebari")
    print(f"  {METADATA_FILE}  (complet)")
    print(f"  {VALIDATION_FILE}  (de trimis la validare)")
    print(f"  imagini in {OUT_DIR}/")


if __name__ == "__main__":
    main()