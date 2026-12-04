"""
Ingheata protocolul dupa lucrul pe dev: salveaza amprentele configuratiei, promptului,
regulilor de raspuns, codului si datelor in protocol_inghetat.json.

ruleaza_model.py refuza --split test daca protocolul lipseste sau s-a schimbat ceva.
O reinghetare nu sterge istoricul: se adauga o versiune noua, cu motivul ei.

Rulare:
    python ingheata_protocol.py --motiv "prompt v1 ales pe dev"
"""
import argparse
import json
from datetime import datetime, timezone

from comun import AICI, PROTOCOL, amprente, citeste_json

p = argparse.ArgumentParser()
p.add_argument("--motiv", required=True)
args = p.parse_args()

istoric = citeste_json(PROTOCOL) if PROTOCOL.exists() else {"versiuni": []}
istoric["versiuni"].append({
    "data": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "motiv": args.motiv,
    "amprente": amprente(AICI / "config.json"),
})
PROTOCOL.write_text(json.dumps(istoric, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Protocol inghetat (versiunea {len(istoric['versiuni'])}): {PROTOCOL.name}")
