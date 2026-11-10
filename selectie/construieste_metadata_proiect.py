"""
Construieste metadata_proiect.json (setul final de 45 de itemi: 3 x (12 + 3)) din:
  - metadata_candidati.json   intrebarile originale ChartQAPro (question, answer, path, source_index)
  - validare_categorii.json   deciziile (category, decision, notes, question_original/question_rewritten)
  - intrebarile fara raspuns, din una sau ambele surse:
      * native: id-urile u... cu decision "pastrat" din validare_categorii.json,
        cu textul din metadata_fara_raspuns.json si imaginile din candidati_u/
      * scrise de noi: fara_raspuns.json (pe grafice din set; fisierul poate lipsi)
  - tabele/<id>.csv           tabelele finale (q... si u...)

Split-ul dev/test se face pe grafice, cu seed fix: pe fiecare tip, in dev intra
DEV_ANSWERED_PER_TYPE intrebari cu raspuns si DEV_UNANSWERABLE_PER_TYPE fara raspuns.
Toti itemii unui grafic ajung in acelasi split.

Rulare:
    python3 construieste_metadata_proiect.py
"""
import json
import os
import random
from collections import Counter

SEED = 42
DEV_ANSWERED_PER_TYPE = 2    # 2 + 1 pe tip -> 9 itemi dev / 36 test
DEV_UNANSWERABLE_PER_TYPE = 1
CATEGORIES = ("comparatie", "tendinta", "calcul")
N_ANSWERED, N_UNANSWERABLE = 12, 3

META_FILE = "metadata_candidati.json"
VAL_FILE = "validare_categorii.json"
UNANS_FILE = "fara_raspuns.json"
UNANS_META_FILE = "metadata_fara_raspuns.json"
UNANS_IMAGE_DIR = "candidati_u"
TABLE_DIR = "tabele"
IMAGE_DIR = "candidati"
OUT_FILE = "metadata_proiect.json"


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


meta = {m["id"]: m for m in load(META_FILE)}
val = {v["id"]: v for v in load(VAL_FILE)}
unans = load(UNANS_FILE) if os.path.exists(UNANS_FILE) else []
unans_meta = {m["id"]: m for m in load(UNANS_META_FILE)} if os.path.exists(UNANS_META_FILE) else {}
errors = []

# 1. Itemii cu raspuns
items = []
for cid, v in sorted(val.items()):
    if v.get("decision") != "pastrat" or not cid.startswith("q"):
        continue
    if v.get("image_check") != "ok":
        errors.append(f"{cid}: pastrat, dar image_check = {v.get('image_check')}")
    m = meta.get(cid)
    if m is None:
        errors.append(f"{cid}: lipseste din {META_FILE}")
        continue
    rewritten = v.get("question_rewritten")
    items.append({
        "id": cid,
        "chart_id": cid,
        "category": v["category"],
        "question": rewritten or m["question"],
        "question_original": m["question"] if rewritten else None,
        "answer": m["answer"],
        "answerable": True,
        "paired_with": None,
        "source": "chartqapro",
        "source_index": m["source_index"],
        "image": os.path.join(IMAGE_DIR, f"{cid}.png"),
        "table": os.path.join(TABLE_DIR, f"{cid}.csv"),
        "notes": v.get("notes", ""),
    })

chart_cat = {it["chart_id"]: it["category"] for it in items}
answered_by_id = {it["id"]: it for it in items}

# 2a. Intrebarile native fara raspuns (u..., pastrate in validare)
for uid, v in sorted(val.items()):
    if not uid.startswith("u") or v.get("decision") != "pastrat":
        continue
    if v.get("image_check") != "ok":
        errors.append(f"{uid}: pastrat, dar image_check = {v.get('image_check')}")
    m = unans_meta.get(uid)
    if m is None:
        errors.append(f"{uid}: lipseste din {UNANS_META_FILE}")
        continue
    rewritten = v.get("question_rewritten")
    items.append({
        "id": uid,
        "chart_id": uid,
        "category": v["category"],
        "question": rewritten or m["question"],
        "question_original": m["question"] if rewritten else None,
        "answer": "Unanswerable",
        "answerable": False,
        "paired_with": None,
        "missing_info": v.get("missing_info", ""),
        "source": "chartqapro",
        "source_index": m["source_index"],
        "image": os.path.join(UNANS_IMAGE_DIR, f"{uid}.png"),
        "table": os.path.join(TABLE_DIR, f"{uid}.csv"),
        "notes": v.get("notes", ""),
    })

# 2b. Intrebarile fara raspuns scrise de noi (pe grafice din set)
for u in unans:
    cid = u["chart_id"]
    if cid not in chart_cat:
        errors.append(f"{u['id']}: graficul {cid} nu e in set")
        continue
    if u["category"] != chart_cat[cid]:
        errors.append(f"{u['id']}: tipul {u['category']} difera de al graficului ({chart_cat[cid]})")
    if not (u.get("check_image") and u.get("check_table")):
        errors.append(f"{u['id']}: lipseste confirmarea ca informatia lipseste din imagine si din tabel")
    items.append({
        "id": u["id"],
        "chart_id": cid,
        "category": u["category"],
        "question": u["question"],
        "question_original": None,
        "answer": "Unanswerable",
        "answerable": False,
        "paired_with": cid,
        "missing_info": u["missing_info"],
        "source": "authored",
        "source_index": answered_by_id[cid]["source_index"],
        "image": answered_by_id[cid]["image"],
        "table": answered_by_id[cid]["table"],
        "notes": u.get("notes", ""),
    })

# 3. Verificari de structura
for cat in CATEGORIES:
    a = [i for i in items if i["category"] == cat and i["answerable"]]
    u = [i for i in items if i["category"] == cat and not i["answerable"]]
    if len(a) != N_ANSWERED:
        errors.append(f"{cat}: {len(a)} intrebari cu raspuns (asteptat {N_ANSWERED})")
    if len(u) != N_UNANSWERABLE:
        errors.append(f"{cat}: {len(u)} intrebari fara raspuns (asteptat {N_UNANSWERABLE})")
    if len({i["chart_id"] for i in u}) != len(u):
        errors.append(f"{cat}: doua intrebari fara raspuns pe acelasi grafic")
for it in items:
    for key in ("image", "table"):
        if not os.path.exists(it[key]):
            errors.append(f"{it['id']}: lipseste fisierul {it[key]}")
dup = [k for k, n in Counter(i["id"] for i in items).items() if n > 1]
if dup:
    errors.append(f"id-uri duplicate: {dup}")

if errors:
    raise SystemExit("Setul nu se poate construi:\n  " + "\n  ".join(errors))

# 4. Split-ul dev/test pe grafice
rng = random.Random(SEED)
dev_charts = set()
for cat in CATEGORIES:
    cat_items = [i for i in items if i["category"] == cat]
    u_charts = sorted({i["chart_id"] for i in cat_items if not i["answerable"]})
    dev_charts.update(rng.sample(u_charts, DEV_UNANSWERABLE_PER_TYPE))
    # o intrebare scrisa de noi aduce in dev si perechea ei cu raspuns
    n_answered = sum(1 for i in cat_items if i["answerable"] and i["chart_id"] in dev_charts)
    free = sorted({i["chart_id"] for i in cat_items if i["answerable"]} - set(u_charts) - dev_charts)
    dev_charts.update(rng.sample(free, DEV_ANSWERED_PER_TYPE - n_answered))
for it in items:
    it["split"] = "dev" if it["chart_id"] in dev_charts else "test"

items.sort(key=lambda i: (CATEGORIES.index(i["category"]), not i["answerable"], i["chart_id"]))
with open(OUT_FILE, "w", encoding="utf-8") as f:
    json.dump(items, f, ensure_ascii=False, indent=2)

# 5. Rezumat
print(f"Scris {OUT_FILE}: {len(items)} itemi pe {len({i['chart_id'] for i in items})} grafice")
print("Split:", dict(Counter(i["split"] for i in items)))
for cat in CATEGORIES:
    dev = sorted({i["chart_id"] for i in items if i["category"] == cat and i["split"] == "dev"})
    print(f"  {cat}: dev = {', '.join(dev)}")
print("Rescrise:", [i["id"] for i in items if i["question_original"]])
