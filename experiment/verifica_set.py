"""
Verifica setul inghetat (dataset_final/metadata.json) fata de etapa 1. Nu modifica nimic.

1. Cei 45 de itemi sunt exact cei cu decision "pastrat" in selectie/validare_categorii.json,
   cu acelasi tip si aceeasi intrebare (cea rescrisa, unde exista).
2. Fata de inregistrarile extrase din ChartQAPro in etapa 1 (selectie/metadata_candidati.json
   pentru itemii q, selectie/metadata_fara_raspuns.json pentru itemii u): intrebarea originala
   (question_original la cele 4 rescrise, altfel question), raspunsul si source_index.
3. Optional, --din-hub: aceeasi comparatie direct cu ChartQAPro (cere `datasets` si internet).

Rulare (din experiment/):
    python verifica_set.py
    python verifica_set.py --din-hub

Iese cu cod 1 daca gaseste o nepotrivire.
"""
import argparse
import json
import sys
from pathlib import Path

RADACINA = Path(__file__).resolve().parent.parent
SELECTIE = RADACINA / "selectie"


def citeste(cale):
    return json.loads(Path(cale).read_text(encoding="utf-8-sig"))


def norm(text):
    return " ".join(str(text).lower().split())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--din-hub", action="store_true")
    args = p.parse_args()

    itemi = citeste(RADACINA / "dataset_final" / "metadata.json")
    val = {v["id"]: v for v in citeste(SELECTIE / "validare_categorii.json")}
    surse = {m["id"]: m for m in citeste(SELECTIE / "metadata_candidati.json")}
    surse.update({m["id"]: m for m in citeste(SELECTIE / "metadata_fara_raspuns.json")})
    erori = []

    # 1. decizii de validare
    pastrate = {k for k, v in val.items() if v.get("decision") == "pastrat"}
    ids = {i["id"] for i in itemi}
    if ids != pastrate:
        erori.append(f"setul difera de deciziile de validare: in plus {sorted(ids - pastrate)}, "
                     f"lipsa {sorted(pastrate - ids)}")
    for it in itemi:
        v = val.get(it["id"], {})
        if v.get("category") != it["category"]:
            erori.append(f"{it['id']}: tip {it['category']!r}, in validare {v.get('category')!r}")
        asteptata = v.get("question_rewritten") or surse[it["id"]]["question"]
        if norm(asteptata) != norm(it["question"]):
            erori.append(f"{it['id']}: intrebarea difera de cea din validare")

    # 2. inregistrarile extrase din ChartQAPro in etapa 1
    for it in itemi:
        s = surse.get(it["id"])
        if s is None:
            erori.append(f"{it['id']}: lipseste din metadata_candidati/metadata_fara_raspuns")
            continue
        if norm(s["question"]) != norm(it["question_original"] or it["question"]):
            erori.append(f"{it['id']}: intrebarea originala difera de etapa 1")
        if norm(s["answer"]) != norm(it["answer"]):
            erori.append(f"{it['id']}: raspunsul {it['answer']!r} difera de etapa 1 ({s['answer']!r})")
        if s["source_index"] != it["source_index"]:
            erori.append(f"{it['id']}: source_index {it['source_index']} difera de etapa 1 ({s['source_index']})")

    # 3. direct din ChartQAPro (optional)
    if args.din_hub:
        from datasets import load_dataset
        ds = load_dataset("ahmed-masry/ChartQAPro", split="test").select_columns(["Question", "Answer"])
        for it in itemi:
            r = ds[it["source_index"]]
            if norm(r["Question"][-1]) != norm(it["question_original"] or it["question"]):
                erori.append(f"{it['id']}: intrebarea originala difera de ChartQAPro")
            if norm(r["Answer"][-1]) != norm(it["answer"]):
                erori.append(f"{it['id']}: raspunsul difera de ChartQAPro ({r['Answer'][-1]!r})")

    rescrise = sorted(i["id"] for i in itemi if i["question_original"])
    print(f"{len(itemi)} itemi verificati"
          + (" (si direct fata de ChartQAPro)" if args.din_hub else "")
          + f"; intrebari rescrise, comparate prin question_original: {', '.join(rescrise)}")
    for e in erori:
        print("  !", e)
    print("Nicio nepotrivire." if not erori else f"{len(erori)} nepotriviri.")
    sys.exit(1 if erori else 0)


if __name__ == "__main__":
    main()
