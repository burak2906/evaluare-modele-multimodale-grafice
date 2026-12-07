"""
Evalueaza raspunsurile salvate de ruleaza_model.py. Foloseste doar biblioteca standard.

Doua metrici, calculate pe acelasi raspuns extras:
  - corect_strict  (principala) 0/1, dupa reguli_raspuns.json
  - scor_oficial   metrica ChartQAPro: 5% la numere, an exact, ANLS (prag 0.5) la text

Pentru raspunsurile gresite propune o categorie de eroare, pe care o confirma un om.

Rulare:
    python evalueaza.py rezultate/dev/v1.jsonl

Rezultat, langa fisierul de intrare:
    <nume>_scoruri.csv   un rand pe apel
    <nume>_erori.csv     raspunsurile gresite din prima repetare; coloanele categorie_finala
                         si comentariu se completeaza de mana si se pastreaza la reevaluare
"""
import argparse
import ast
import csv
import json
import operator
import re
import unicodedata
from pathlib import Path

from comun import AICI, DATASET, citeste_json, citeste_text, diferente_protocol, itemi

TOLERANTA = 0.05
EPS = 1e-9
CATEGORII_EROARE = ("citire", "selectie", "aritmetica", "interpretare",
                    "refuz_gresit", "raspuns_inventat", "format")

NUMAR = re.compile(r"(?<![A-Za-z\d.])[-+]?(?:\d+(?:\.\d+)?|\.\d+)")


# ---------------------------------------------------------------- extragere

def curata(text):
    text = text.replace("−", "-").replace("–", "-").replace("—", "-").replace("’", "'")
    text = re.sub(r"[*`]{2,}|`", "", text)                 # markdown: **Answer:**
    return re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", text)    # 5,657 -> 5657


def extrage_campuri(brut):
    """Imparte raspunsul in values / calculation / answer. Conteaza ultimul 'Answer:'."""
    text = re.sub(r"\*\*", "", brut)
    campuri = {"values": "", "calculation": "", "answer": None}
    etichete = list(re.finditer(r"(?im)^[\s#>\-]*(values used|calculation|answer)\s*:", text))
    for k, m in enumerate(etichete):
        sfarsit = etichete[k + 1].start() if k + 1 < len(etichete) else len(text)
        continut = text[m.end():sfarsit].strip()
        nume = m.group(1).lower().split()[0]
        if nume == "answer":
            # doar prima linie: dupa raspuns poate urma o explicatie
            continut = continut.splitlines()[0].strip() if continut else ""
        campuri[nume] = continut
    campuri["format_ok"] = bool(campuri["answer"])
    if not campuri["answer"]:
        linii = [l.strip() for l in text.splitlines() if l.strip()]
        campuri["answer"] = linii[-1] if linii else ""
    return campuri


def normalizeaza(text):
    text = unicodedata.normalize("NFKD", curata(text)).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"[^a-z0-9]+", " ", text).strip()
    return re.sub(r"^the ", "", text)


def e_refuz(raspuns):
    t = normalizeaza(raspuns)
    return bool(t in ("n a", "not applicable") or re.search(
        r"\bunanswerable\b"
        r"|\b(cannot|can not|can t|could not) be (determined|answered|calculated|computed)\b"
        r"|\b(not enough|not sufficient|insufficient) (information|data)\b"
        r"|\b(not|isn t) (provided|available|shown|given)\b", t))


def numere(text):
    return [float(x) for x in NUMAR.findall(curata(text))]


# ---------------------------------------------------------------- metrica stricta

def abatere_numar(raspuns, gold, regula):
    """Abaterea relativa |v - g| / |g| a singurului numar din raspuns; None daca nu exista
    exact un numar (gold 0: 0 sau infinit)."""
    t = raspuns
    if re.search(r"[=≈]", t):
        t = re.split(r"[=≈]", t)[-1]
    if regula.get("raport"):
        m = re.fullmatch(r"\D*?(\d+(?:\.\d+)?)\s*(?::|/|to)\s*(\d+(?:\.\d+)?)\D*", t)
        if m and float(m.group(2)):
            t = repr(float(m.group(1)) / float(m.group(2)))
    gasite = numere(t)
    if len(gasite) != 1:
        return None
    v, g = gasite[0], numere(gold)[0]
    if regula.get("semn_indiferent"):
        v, g = abs(v), abs(g)
    if g == 0:
        return 0.0 if abs(v) <= EPS else float("inf")
    return abs(v - g) / abs(g)


def corect_numar(raspuns, gold, regula):
    abatere = abatere_numar(raspuns, gold, regula)
    return abatere is not None and abatere <= TOLERANTA + EPS


def fara_paranteze(raspuns):
    return re.sub(r"\([^)]*\)", " ", curata(raspuns)).strip() or curata(raspuns)


def abatere_numerica(raspuns, item, regula):
    """Pentru itemii de tip numar: abaterea relativa fata de gold (0 la o varianta acceptata),
    None la refuz sau daca raspunsul nu contine exact un numar."""
    if not regula or regula["tip"] != "numar" or e_refuz(raspuns):
        return None
    t = fara_paranteze(raspuns)
    if normalizeaza(t) in {normalizeaza(x) for x in regula.get("acceptate", [])}:
        return 0.0
    return abatere_numar(t, item["answer"], regula)


def corect_strict(raspuns, item, regula):
    if not item["answerable"]:
        return e_refuz(raspuns)
    if e_refuz(raspuns):
        return False
    t = fara_paranteze(raspuns)
    acceptate = {normalizeaza(x) for x in [item["answer"], *regula.get("acceptate", [])]}
    if normalizeaza(t) in acceptate and regula["tip"] != "numar":
        return True
    if regula["tip"] == "numar":
        # variantele scrise de noi; gold-ul numeric trece prin comparatia numerica,
        # fiindca normalizarea ar pierde semnul si punctul zecimal
        return (normalizeaza(t) in {normalizeaza(x) for x in regula.get("acceptate", [])}
                or corect_numar(t, item["answer"], regula))
    if regula["tip"] == "an":
        return re.findall(r"\b(?:1[89]|20)\d\d\b", t) == [item["answer"]]
    if regula["tip"] == "interval":
        return sorted(re.findall(r"\d+", t)) == sorted(re.findall(r"\d+", item["answer"]))
    return False


# ---------------------------------------------------------------- metrica oficiala

def levenshtein(a, b):
    rand = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        nou = [i]
        for j, cb in enumerate(b, 1):
            nou.append(min(rand[j] + 1, nou[-1] + 1, rand[j - 1] + (ca != cb)))
        rand = nou
    return rand[-1]


def anls(pred, gold, prag=0.5):
    """Ca in pachetul `anls`: distanta normalizata trebuie sa fie strict sub prag."""
    pred, gold = (" ".join(t.lower().split()) for t in (pred, gold))
    lungime = max(len(pred), len(gold))
    d = levenshtein(pred, gold) / lungime if lungime else 0.0
    return 1 - d if d < prag else 0.0


def scor_oficial(raspuns, gold, an=False):
    """Reimplementare a evaluate_predictions.py din vis-nlp/ChartQAPro pentru gold simplu
    (setul nostru nu are raspunsuri lista)."""
    gold, pred = gold.strip(".").strip("\n"), raspuns.strip(".").strip("\n")
    try:
        lista = ast.literal_eval(pred)
    except Exception:
        lista = None
    if isinstance(lista, list) and lista:
        pred = str(lista[0]).strip(" '")
    n = len(lista) if isinstance(lista, list) and lista else 1
    if an:
        return float(gold.strip().lower() == pred.strip().lower()) / n
    g, p = gold.strip().strip("%").strip(), pred.strip().strip("%").strip()
    try:
        gf, pf = float(g), float(p)
    except ValueError:
        return anls(p, g) / n
    if gf == 0:
        return float(pf == 0) / n
    return float(abs(pf - gf) / abs(gf) <= TOLERANTA) / n


# ---------------------------------------------------------------- verificare numerica

OPERATII = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
            ast.Div: operator.truediv, ast.USub: operator.neg, ast.UAdd: operator.pos}


def calculeaza(expr):
    """Evalueaza sigur o expresie cu + - * / si paranteze; None daca nu e una."""
    def ev(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in OPERATII:
            return OPERATII[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in OPERATII:
            return OPERATII[type(n.op)](ev(n.operand))
        raise ValueError
    try:
        return float(ev(ast.parse(expr.strip(), mode="eval").body))
    except (ValueError, SyntaxError, ZeroDivisionError, RecursionError):
        return None


PERIOADA = re.compile(r"(?:19|20)\d\d\s*[-/]\s*(?:(?:19|20)\d\d|\d\d)")


def _segment(text):
    """'Reform: 51% - 34%' -> ('51 - 34', are_procent)"""
    text = re.split(r":(?!\d)", text)[-1]
    procent = "%" in text
    text = re.sub(r"(?<=[\d)\s])[x×·](?=[\s\d(])", "*", text).replace("÷", "/")
    text = re.sub(r"[%$€£]|[A-Za-z][A-Za-z'.]*", " ", text)
    return text.strip().rstrip(".;,"), procent


def egalitati(calcul):
    """(corecta, rezultat) pentru fiecare egalitate a = b = c scrisa, cu un calcul in stanga."""
    gasite = []
    for bucata in re.split(r"[\n;]|,\s", curata(calcul).replace("≈", "=")):
        segmente = [_segment(s) for s in bucata.split("=")]
        for (st, _), (dr, pr) in zip(segmente, segmente[1:]):
            # 'CSU 2005 = 4652' si '2014/15 = 30.7' sunt etichete, nu calcule
            if calculeaza(st) is None or not re.search(r"[\d)]\s*[-+*/]", st) or PERIOADA.fullmatch(st):
                continue
            a, b = calculeaza(st), calculeaza(dr)
            if b is None:
                continue
            m = re.fullmatch(r"[-+]?\d*(?:\.(\d+))?", dr)
            if m:   # rezultat scris ca numar: eroare de cel mult o rotunjire la zecimalele scrise
                zec = len(m.group(1) or "")
                tol = 10 ** -zec * (1 if zec else 0.5)
            else:
                tol = 0.005 * abs(a)
            # 5.09 / 1.88 = 270.7% este corect, desi numarul scris e de 100 de ori mai mare
            variante = [(a, tol)] + ([(a * 100, tol)] if pr else [])
            gasite.append((any(abs(v - b) <= t + EPS for v, t in variante), b))
    return gasite


def verifica_aritmetica(calcul):
    """'ok', 'gresita' sau 'neverificabila'"""
    stari = [corecta for corecta, _ in egalitati(calcul)]
    if not stari:
        return "neverificabila"
    return "ok" if all(stari) else "gresita"


def valori_negasite(valori, item):
    """Numerele din 'Values used' care nu apar nici in tabel, nici in intrebare si nici nu sunt
    rezultatul unui calcul scris acolo (modelul trece uneori si totaluri: 1493 + 3159 = 4652)."""
    with open(DATASET / item["table"], encoding="utf-8-sig", newline="") as f:
        celule = " ; ".join(c for rand in csv.reader(f) for c in rand)
    cunoscute = {abs(x) for x in numere(celule) + numere(item["question"])
                  + [rezultat for _, rezultat in egalitati(valori)]}
    return [x for x in numere(valori) if abs(x) not in cunoscute]


def propune_eroare(item, campuri, trunchiat, aritmetica, negasite):
    if trunchiat or not campuri["format_ok"]:
        return "format"
    if not item["answerable"]:
        return "raspuns_inventat"
    if e_refuz(campuri["answer"]):
        return "refuz_gresit"
    if negasite:
        return "citire"
    if aritmetica == "gresita":
        return "aritmetica"
    return "selectie/interpretare"      # de decis manual


# ---------------------------------------------------------------- principal

def evalueaza(rand, item, regula):
    c = extrage_campuri(rand["raspuns_brut"])
    corect = corect_strict(c["answer"], item, regula)
    oficial = scor_oficial(c["answer"], item["answer"], an=(regula or {}).get("tip") == "an")
    aritmetica = verifica_aritmetica(c["values"] + "\n" + c["calculation"])
    negasite = valori_negasite(c["values"], item)
    abatere = abatere_numerica(c["answer"], item, regula)
    return {
        "id": item["id"], "categorie": item["category"], "answerable": int(item["answerable"]),
        "tip_raspuns": regula["tip"] if regula else "fara_raspuns",
        "conditie": rand["conditie"], "repetare": rand["repetare"],
        "gold": item["answer"], "raspuns": c["answer"],
        "corect_strict": int(corect), "scor_oficial": round(oficial, 4),
        "abatere_relativa": "" if abatere is None else f"{abatere:.6g}",
        "refuz": int(e_refuz(c["answer"])), "format_ok": int(c["format_ok"]),
        "aritmetica": aritmetica,
        "valori_negasite": " ".join(f"{x:g}" for x in negasite),
        "eroare_propusa": "" if corect else propune_eroare(
            item, c, rand["trunchiat"], aritmetica, negasite),
        **{k: rand[k] for k in ("tokeni_intrare", "tokeni_vizuali", "tokeni_iesire",
                                "timp_preprocesare_s", "timp_generare_s")},
    }


def scrie_csv(cale, randuri, coloane):
    # utf-8-sig: Excel deschide corect diacriticele si apostrofurile
    with open(cale, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, coloane)
        w.writeheader()
        w.writerows(randuri)


def scrie_erori(cale, scoruri, brute, itemi_dupa_id):
    """Pastreaza adnotarile manuale pentru raspunsurile care nu s-au schimbat."""
    vechi = {}
    if cale.exists():
        with open(cale, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                if r["categorie_finala"].strip() or r["comentariu"].strip():
                    vechi[r["id"], r["conditie"]] = r
    randuri = []
    for s in scoruri:
        if s["corect_strict"] or s["repetare"] != 1:
            continue
        brut = brute[s["id"], s["conditie"]].replace("\r\n", "\n")
        v = vechi.pop((s["id"], s["conditie"]), None)
        if v and v["raspuns_brut"].replace("\r\n", "\n") != brut:
            raise SystemExit(f"{cale.name}: raspunsul {s['id']}/{s['conditie']} s-a schimbat de la "
                             "adnotare. Muta fisierul vechi si ruleaza din nou.")
        randuri.append({
            "id": s["id"], "conditie": s["conditie"], "categorie": s["categorie"],
            "intrebare": itemi_dupa_id[s["id"]]["question"].strip(),
            "gold": s["gold"], "raspuns": s["raspuns"], "scor_oficial": s["scor_oficial"],
            "valori_negasite": s["valori_negasite"], "aritmetica": s["aritmetica"],
            "eroare_propusa": s["eroare_propusa"],
            "categorie_finala": v["categorie_finala"] if v else "",
            "comentariu": v["comentariu"] if v else "",
            "raspuns_brut": brut,
        })
    if vechi:
        raise SystemExit(f"{cale.name}: adnotari pentru raspunsuri care nu mai sunt gresite: "
                         f"{sorted(vechi)}. Muta fisierul vechi si ruleaza din nou.")
    scrie_csv(cale, randuri, ["id", "conditie", "categorie", "intrebare", "gold", "raspuns",
                              "scor_oficial", "valori_negasite", "aritmetica", "eroare_propusa",
                              "categorie_finala", "comentariu", "raspuns_brut"])
    return len(randuri)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("rezultate", type=Path)
    args = p.parse_args()

    toti = {i["id"]: i for i in itemi()}
    reguli = citeste_json(AICI / "reguli_raspuns.json")
    randuri = [json.loads(l) for l in citeste_text(args.rezultate).splitlines() if l.strip()]
    if any(toti[r["id"]]["split"] == "test" for r in randuri):
        dif = diferente_protocol(AICI / "config.json")
        if dif is None or dif:
            print("ATENTIE: rezultate pe test, dar protocolul",
                  "nu e inghetat" if dif is None else "s-a schimbat: " + ", ".join(dif))

    scoruri = [evalueaza(r, toti[r["id"]], reguli.get(r["id"])) for r in randuri]
    scoruri.sort(key=lambda s: (s["repetare"], s["categorie"], s["id"], s["conditie"]))
    baza = args.rezultate.with_suffix("")
    brute = {(r["id"], r["conditie"]): r["raspuns_brut"] for r in randuri if r["repetare"] == 1}
    n_erori = scrie_erori(Path(f"{baza}_erori.csv"), scoruri, brute, toti)
    scrie_csv(Path(f"{baza}_scoruri.csv"), scoruri, list(scoruri[0]))

    prima = [s for s in scoruri if s["repetare"] == 1]
    for c in ("A", "B"):
        s = [x for x in prima if x["conditie"] == c]
        if s:
            print(f"{c}: strict {sum(x['corect_strict'] for x in s)}/{len(s)}, "
                  f"oficial {sum(x['scor_oficial'] for x in s) / len(s):.3f}, "
                  f"format respectat {sum(x['format_ok'] for x in s)}/{len(s)}")
    for s in prima:
        if not s["corect_strict"]:
            print(f"  gresit {s['id']} {s['conditie']}: {s['raspuns']!r} (gold {s['gold']!r}) "
                  f"-> {s['eroare_propusa']}")
    print(f"{n_erori} raspunsuri gresite de verificat in {baza.name}_erori.csv")


if __name__ == "__main__":
    main()
