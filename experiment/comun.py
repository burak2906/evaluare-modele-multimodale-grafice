"""Functii comune: cai, incarcarea setului, construirea promptului, amprente (hash)."""
import hashlib
import json
import re
from pathlib import Path

AICI = Path(__file__).resolve().parent
DATASET = AICI.parent / "dataset_final"
PROTOCOL = AICI / "protocol_inghetat.json"
CONDITII = ("A", "B")   # A = imagine + intrebare; B = imagine + intrebare + tabel
CATEGORII = ("comparatie", "tendinta", "calcul")


def citeste_text(cale):
    # newline normalizat: git pune CRLF pe Windows si LF pe Kaggle, iar promptul
    # si amprentele trebuie sa fie identice pe ambele
    return Path(cale).read_text(encoding="utf-8-sig").replace("\r\n", "\n")


def citeste_json(cale):
    return json.loads(citeste_text(cale))


def itemi(split=None):
    toti = citeste_json(DATASET / "metadata.json")
    return [i for i in toti if split is None or i["split"] == split]


def construieste_prompt(sablon, item, conditie):
    """Acelasi sablon in A si B; blocul <<TABLE ... TABLE>> ramane doar in B."""
    tabel = citeste_text(DATASET / item["table"]).strip() if conditie == "B" else None
    text = re.sub(r"<<TABLE\n(.*?)TABLE>>\n",
                  lambda m: m.group(1) if conditie == "B" else "", sablon, flags=re.S)
    text = text.replace("{question}", item["question"].strip())
    if tabel is not None:
        text = text.replace("{table}", tabel)
    return text.strip()


def amprenta_text(cale):
    return hashlib.sha256(citeste_text(cale).encode("utf-8")).hexdigest()[:16]


def amprenta_dataset():
    h = hashlib.sha256()
    for cale in sorted(DATASET.rglob("*"), key=lambda c: c.relative_to(DATASET).as_posix()):
        if cale.suffix in (".json", ".csv"):
            continut = citeste_text(cale).encode("utf-8")
        elif cale.suffix == ".png":
            continut = cale.read_bytes()
        else:
            continue
        h.update(cale.relative_to(DATASET).as_posix().encode() + b"\0" + continut)
    return h.hexdigest()[:16]


def amprente(cale_config):
    """Tot ce poate schimba un rezultat: config, prompt, reguli, cod, date."""
    cfg = citeste_json(cale_config)
    return {
        "config": amprenta_text(cale_config),
        "prompt": amprenta_text(AICI / cfg["prompt"]),
        "reguli_raspuns": amprenta_text(AICI / "reguli_raspuns.json"),
        "comun.py": amprenta_text(AICI / "comun.py"),
        "ruleaza_model.py": amprenta_text(AICI / "ruleaza_model.py"),
        "evalueaza.py": amprenta_text(AICI / "evalueaza.py"),
        "dataset_final": amprenta_dataset(),
    }


def diferente_protocol(cale_config):
    """Lista componentelor schimbate fata de ultima inghetare; None daca nu exista."""
    if not PROTOCOL.exists():
        return None
    inghetat = citeste_json(PROTOCOL)["versiuni"][-1]["amprente"]
    acum = amprente(cale_config)
    return [k for k in acum if acum[k] != inghetat.get(k)]
