"""
Analiza comparativa A vs. B pe fisierul <nume>_scoruri.csv produs de evalueaza.py.

Acuratetea, refuzurile si erorile vin din prima repetare; latenta, din toate repetarile.

Rulare:
    python analiza.py rezultate/test/final_scoruri.csv

Rezultat, in <nume>_analiza/:
    rezumat.md            toate tabelele
    acuratete.png/.pdf    figura A vs. B pe tip, ambele metrici
    erori.png/.pdf        doar dupa ce toate erorile au categorie_finala
"""
import argparse
import csv
import random
from collections import Counter, defaultdict
from math import comb
from pathlib import Path
from statistics import mean, median

from comun import CATEGORII
from evalueaza import CATEGORII_EROARE

N_BOOTSTRAP, SEED = 10_000, 42
NUME = {"comparatie": "Comparison", "tendinta": "Trend", "calcul": "Calculation", "total": "All"}
METRICI = {"corect_strict": "Strict (binary)", "scor_oficial": "ChartQAPro (official)"}
TIPURI_RASPUNS = ("numar", "text", "interval", "an")
PRAG_ROTUNJIRE = 0.01


def citeste_csv(cale):
    with open(cale, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def bootstrap(perechi, f):
    """Interval 95% percentila; se reesantioneaza itemii, cu A si B impreuna."""
    rng = random.Random(SEED)
    val = sorted(f(rng.choices(perechi, k=len(perechi))) for _ in range(N_BOOTSTRAP))
    return val[int(0.025 * N_BOOTSTRAP)], val[int(0.975 * N_BOOTSTRAP) - 1]


def mcnemar_exact(b, c):
    """b = itemi reparati de tabel, c = itemi stricati; p bilateral, binomial exact."""
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, k) for k in range(min(b, c) + 1)) / 2 ** n)


def perechi_pe_item(scoruri, coloana):
    d = defaultdict(dict)
    for s in scoruri:
        d[s["id"]][s["conditie"]] = float(s[coloana])
    incomplete = [i for i, v in d.items() if set(v) != {"A", "B"}]
    if incomplete:
        raise SystemExit(f"Lipseste o conditie la: {incomplete}. Termina rularea intai.")
    return d


def tabel(antet, randuri):
    return "\n".join(["| " + " | ".join(antet) + " |", "|" + "---|" * len(antet)]
                     + ["| " + " | ".join(str(x) for x in r) + " |" for r in randuri]) + "\n"


def acuratete(cu_raspuns, metrica, coloana="categorie", grupuri=CATEGORII):
    cat = {s["id"]: s[coloana] for s in cu_raspuns}
    per = perechi_pe_item(cu_raspuns, metrica)
    rez = {}
    for c in (*grupuri, "total"):
        p = [(v["A"], v["B"]) for i, v in per.items() if c in (cat[i], "total")]
        if not p:
            continue
        fA, fB, fd = (lambda x: mean(a for a, _ in x), lambda x: mean(b for _, b in x),
                      lambda x: mean(b - a for a, b in x))
        rez[c] = {"n": len(p), "A": fA(p), "B": fB(p), "dif": fd(p),
                  "ic_A": bootstrap(p, fA), "ic_B": bootstrap(p, fB), "ic_dif": bootstrap(p, fd)}
    return rez


def stil(ax):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#c8c8c8")
    ax.tick_params(length=0, colors="#666666")
    ax.set_axisbelow(True)


CULORI = {"A": "#257de0", "B": "#f47230"}
ETICHETE = {"A": "A: image", "B": "B: image + table"}


def salveaza(fig, cale):
    for ext in ("png", "pdf"):
        fig.savefig(f"{cale}.{ext}", dpi=300, bbox_inches="tight")


def figura_acuratete(rez, cale):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axe = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=True)
    for ax, (metrica, titlu) in zip(axe, METRICI.items()):
        for k, c in enumerate(NUME):
            for dx, cond in ((-0.19, "A"), (0.19, "B")):
                v = rez[metrica][c][cond]
                jos, sus = rez[metrica][c][f"ic_{cond}"]
                ax.bar(k + dx, v, 0.34, color=CULORI[cond], label=ETICHETE[cond] if k == 0 else None)
                ax.plot([k + dx] * 2, [jos, sus], color="#191919", lw=0.9)
                ax.text(k + dx, max(sus, v) + 0.02, f"{v:.0%}", ha="center", va="bottom",
                        fontsize=7, color="#191919")
        ax.set_xticks(range(len(NUME)), [f"{NUME[c]}\n(n={rez[metrica][c]['n']})" for c in NUME], fontsize=8)
        ax.set_ylim(0, 1.12)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1], ["0%", "25%", "50%", "75%", "100%"], fontsize=8)
        ax.grid(axis="y", color="#ececec", lw=0.7)
        ax.set_title(titlu, fontsize=9, loc="left", color="#191919")
        stil(ax)
    h, l = axe[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=2, frameon=False, fontsize=8, bbox_to_anchor=(0.5, 1.06))
    fig.tight_layout()
    salveaza(fig, cale)
    plt.close(fig)


def figura_erori(numar, cale):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    engleza = {"citire": "Reading", "selectie": "Value selection", "aritmetica": "Arithmetic",
               "interpretare": "Interpretation", "refuz_gresit": "Wrong refusal",
               "raspuns_inventat": "Answered unanswerable", "format": "Format"}
    cat = [c for c in CATEGORII_EROARE if numar["A"][c] + numar["B"][c]]
    fig, ax = plt.subplots(figsize=(4.6, 0.5 * len(cat) + 0.9))
    for k, c in enumerate(cat):
        for dy, cond in ((-0.19, "A"), (0.19, "B")):
            v = numar[cond][c]
            ax.barh(k + dy, v, 0.34, color=CULORI[cond], label=ETICHETE[cond] if k == 0 else None)
            ax.text(v + 0.08, k + dy, str(v), va="center", fontsize=7, color="#191919")
    ax.set_yticks(range(len(cat)), [engleza[c] for c in cat], fontsize=8)
    ax.invert_yaxis()
    ax.set_xticks([])
    ax.set_xlabel("Wrong answers (count)", fontsize=8, color="#666666")
    stil(ax)
    ax.legend(frameon=False, fontsize=7, loc="lower center", ncol=2, bbox_to_anchor=(0.4, 1.0))
    salveaza(fig, cale)
    plt.close(fig)


def sectiune_erori(cale_erori, dosar):
    erori = citeste_csv(cale_erori) if cale_erori.exists() else []
    if not erori:
        return "Nicio eroare.\n"
    gresite = {e["categorie_finala"] for e in erori} - set(CATEGORII_EROARE) - {""}
    if gresite:
        raise SystemExit(f"{cale_erori.name}: categorii necunoscute {sorted(gresite)}; "
                         f"permise: {', '.join(CATEGORII_EROARE)}")
    neadnotate = [f"{e['id']}/{e['conditie']}" for e in erori if not e["categorie_finala"]]
    coloana = "eroare_propusa" if neadnotate else "categorie_finala"
    numar = {c: Counter(e[coloana] for e in erori if e["conditie"] == c) for c in "AB"}
    cat = sorted(set(numar["A"]) | set(numar["B"]))
    text = tabel(["Categorie", "A", "B"], [[c, numar["A"][c], numar["B"][c]] for c in cat])
    if neadnotate:
        return (f"**PROVIZORIU:** categorii propuse automat; {len(neadnotate)} din {len(erori)} "
                f"nu sunt confirmate manual.\n\n" + text)
    figura_erori(numar, dosar / "erori")
    return "Categorii confirmate manual.\n\n" + text


def main():
    p = argparse.ArgumentParser()
    p.add_argument("scoruri", type=Path)
    args = p.parse_args()
    toate = citeste_csv(args.scoruri)
    baza = str(args.scoruri).removesuffix("_scoruri.csv")
    dosar = Path(baza + "_analiza")
    dosar.mkdir(exist_ok=True)

    prima = [s for s in toate if s["repetare"] == "1"]
    cu = [s for s in prima if s["answerable"] == "1"]
    fara = [s for s in prima if s["answerable"] == "0"]
    out = [f"# Analiza: {Path(baza).name}\n",
           f"{len({s['id'] for s in cu})} itemi cu raspuns, {len({s['id'] for s in fara})} fara raspuns. "
           f"Intervale: bootstrap 95% pe itemi ({N_BOOTSTRAP} reesantionari, seed {SEED}).\n"]

    def tabel_acuratete(r_pe_grup, prima_coloana):
        return tabel(
            [prima_coloana, "n", "A", "B", "B - A", "IC 95% al diferentei"],
            [[c, r["n"], f"{r['A']:.1%}", f"{r['B']:.1%}", f"{100 * r['dif']:+.1f} pp",
              f"[{100 * r['ic_dif'][0]:+.1f}, {100 * r['ic_dif'][1]:+.1f}]"] for c, r in r_pe_grup.items()])

    rez = {m: acuratete(cu, m) for m in METRICI}
    for m, titlu in METRICI.items():
        out += [f"## Acuratete pe itemii cu raspuns: {titlu}\n", tabel_acuratete(rez[m], "Tip intrebare")]
    figura_acuratete(rez, dosar / "acuratete")

    # tipul intrebarii e amestecat cu formatul raspunsului (tendinta: aproape numai text)
    out.append("## Acuratete pe tipul raspunsului\n\nAceleasi raspunsuri, grupate dupa formatul "
               "raspunsului corect, nu dupa tipul intrebarii.\n")
    for m, titlu in METRICI.items():
        out += [f"### {titlu}\n", tabel_acuratete(
            acuratete(cu, m, "tip_raspuns", TIPURI_RASPUNS), "Tip raspuns")]
    out += ["### Tip intrebare x tip raspuns (numar de itemi)\n", tabel(
        ["Tip intrebare", *TIPURI_RASPUNS],
        [[c, *(len({s["id"] for s in cu if s["categorie"] == c and s["tip_raspuns"] == t})
               for t in TIPURI_RASPUNS)] for c in CATEGORII])]

    admise = sorted((s for s in cu if s["corect_strict"] == "1" and s["abatere_relativa"]
                     and float(s["abatere_relativa"]) > PRAG_ROTUNJIRE),
                    key=lambda s: -float(s["abatere_relativa"]))
    out += ["## Raspunsuri admise de toleranta de 5%\n",
            f"Raspunsuri numerice corecte la metrica stricta, dar cu o abatere de peste "
            f"{PRAG_ROTUNJIRE:.0%} fata de gold (sub acest prag sunt de regula rotunjiri). "
            "Fiecare se verifica: a fost folosita metoda ceruta?\n",
            tabel(["Item", "Conditie", "Gold", "Raspuns", "Abatere"],
                  [[s["id"], s["conditie"], s["gold"], s["raspuns"].replace("|", "/"),
                    f"{float(s['abatere_relativa']):.2%}"] for s in admise]) if admise else "Niciunul.\n"]

    per = perechi_pe_item(cu, "corect_strict")
    reparati = sorted(i for i, v in per.items() if v["B"] > v["A"])
    stricati = sorted(i for i, v in per.items() if v["B"] < v["A"])
    out += ["## Perechi A-B (metrica stricta)\n", tabel(["", "Itemi", "Care"], [
        ["corect in ambele", sum(v["A"] == v["B"] == 1 for v in per.values()), ""],
        ["reparati de tabel (A gresit, B corect)", len(reparati), ", ".join(reparati)],
        ["stricati de tabel (A corect, B gresit)", len(stricati), ", ".join(stricati)],
        ["gresit in ambele", sum(v["A"] == v["B"] == 0 for v in per.values()),
         ", ".join(sorted(i for i, v in per.items() if v["A"] == v["B"] == 0))]]),
        f"McNemar exact, bilateral: p = {mcnemar_exact(len(reparati), len(stricati)):.4f}\n"]

    difera = [s for s in cu if float(s["scor_oficial"]) != float(s["corect_strict"])]
    out += ["## Unde difera cele doua metrici\n", tabel(
        ["Item", "Conditie", "Gold", "Raspuns", "Strict", "Oficial"],
        [[s["id"], s["conditie"], s["gold"], s["raspuns"].replace("|", "/"), s["corect_strict"],
          s["scor_oficial"]] for s in difera]) if difera else "Nicaieri.\n"]

    randuri = []
    for c in "AB":
        tp = sum(s["refuz"] == "1" for s in fara if s["conditie"] == c)
        fp = sum(s["refuz"] == "1" for s in cu if s["conditie"] == c)
        randuri.append([c, f"{tp}/{sum(s['conditie'] == c for s in fara)}",
                        f"{fp}/{sum(s['conditie'] == c for s in cu)}",
                        f"{tp / (tp + fp):.2f}" if tp + fp else "-"])
    out += ["## Refuzuri\n", "Orientativ: foarte putini itemi fara raspuns.\n", tabel(
        ["Conditie", "Refuzuri corecte (recall)", "Refuzuri gresite", "Precizie"], randuri)]

    randuri = []
    for c in "AB":
        s = [x for x in prima if x["conditie"] == c]
        gresite, negasite = (
            ", ".join(x["id"] + ("" if x["corect_strict"] == "1" else "*") for x in lista) or "-"
            for lista in ([x for x in s if x["aritmetica"] == "gresita"],
                          [x for x in s if x["valori_negasite"]]))
        randuri.append([c, sum(x["aritmetica"] != "neverificabila" for x in s), gresite, negasite])
    out += ["## Verificare numerica (toate raspunsurile, si cele corecte)\n",
            "Un raspuns final corect poate ascunde o valoare citita gresit sau un calcul gresit. "
            "`*` = si raspunsul final e gresit. Semnalari automate, de verificat pe imagine.\n",
            tabel(["Conditie", "Raspunsuri cu calcul verificabil", "Calcul gresit",
                   "Valori care nu sunt in tabel"], randuri)]

    out += ["## Erori\n", sectiune_erori(Path(baza + "_erori.csv"), dosar)]

    def cost(c, coloane):
        pe_item = defaultdict(list)
        for s in toate:
            if s["conditie"] == c:
                pe_item[s["id"]].append(sum(float(s[k]) for k in coloane))
        return [mean(v) for v in pe_item.values()]
    randuri = []
    for nume, col in (("Latenta totala (s)", ("timp_preprocesare_s", "timp_generare_s")),
                      ("Tokeni de intrare", ("tokeni_intrare",)), ("  din care vizuali", ("tokeni_vizuali",)),
                      ("Tokeni de iesire", ("tokeni_iesire",))):
        a, b = cost("A", col), cost("B", col)
        randuri.append([nume, f"{mean(a):.1f}", f"{median(a):.1f}", f"{mean(b):.1f}", f"{median(b):.1f}"])
    n_rep = len({s["repetare"] for s in toate})
    out += ["## Cost pe item\n", f"Medie pe {n_rep} repetare/repetari, apoi pe itemi.\n",
            tabel(["", "A medie", "A mediana", "B medie", "B mediana"], randuri)]
    if n_rep > 1:
        rasp = defaultdict(set)
        for s in toate:
            rasp[s["id"], s["conditie"]].add(s["raspuns"])
        variaza = sorted(f"{i}/{c}" for (i, c), v in rasp.items() if len(v) > 1)
        out.append("Raspuns final identic in toate repetarile: "
                   + (f"nu, difera la {', '.join(variaza)}\n" if variaza else "da\n"))

    (dosar / "rezumat.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))
    print(f"Salvat in {dosar}")


if __name__ == "__main__":
    main()
