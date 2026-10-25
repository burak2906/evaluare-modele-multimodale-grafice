"""
Combina deciziile de validare (validare_categorii.json) cu metadatele
candidatilor (metadata_candidati.json).

Dupa rulare, metadata_candidati.json are pentru fiecare intrebare campurile:
category, decision, reject_reason, notes.
Se face backup automat: metadata_candidati.json.bak

Rulare (ambele fisiere in acelasi folder cu scriptul):
    python3 combina_validare.py
"""
import json
import shutil
from collections import Counter

METADATA_FILE = "metadata_candidati.json"
VALIDATION_FILE = "validare_categorii.json"
FIELDS = ("category", "decision", "reject_reason", "notes")

with open(METADATA_FILE, encoding="utf-8") as f:
    meta = json.load(f)
with open(VALIDATION_FILE, encoding="utf-8") as f:
    val = {v["id"]: v for v in json.load(f)}

missing = [m["id"] for m in meta if m["id"] not in val]
if missing:
    raise SystemExit(f"Id-uri din metadate care lipsesc din validare: {missing[:10]}")

shutil.copy(METADATA_FILE, METADATA_FILE + ".bak")
for m in meta:
    for k in FIELDS:
        m[k] = val[m["id"]][k]

with open(METADATA_FILE, "w", encoding="utf-8") as f:
    json.dump(meta, f, ensure_ascii=False, indent=2)

print(f"Actualizat {METADATA_FILE} ({len(meta)} intrebari). Backup: {METADATA_FILE}.bak\n")
print("Decizii:", dict(Counter(m["decision"] for m in meta)))
for cat in ("comparatie", "tendinta", "calcul"):
    kept = [m["id"] for m in meta if m["category"] == cat and m["decision"] == "pastrat"]
    print(f"  {cat}: {len(kept)} pastrate -> {', '.join(kept)}")
