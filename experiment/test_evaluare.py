"""Teste pentru prompt, extragere si scor. Rulare: python -m pytest -q

Raspunsurile sunt inventate, nu luate din rulari: dev nu contine intervale, trimestre sau
unitati, deci regulile pentru ele se verifica aici, nu pe test.
"""

import pytest

import evalueaza as ev
from comun import AICI, CONDITII, citeste_json, citeste_text, construieste_prompt, itemi
from ruleaza_model import e_degenerat, plan_apeluri

ITEMI = {i["id"]: i for i in itemi()}
REGULI = citeste_json(AICI / "reguli_raspuns.json")
SABLON = citeste_text(AICI / citeste_json(AICI / "config.json")["prompt"])


def strict(id_, raspuns):
    return ev.corect_strict(raspuns, ITEMI[id_], REGULI.get(id_))


# ---------------------------------------------------------------- set si prompt

def test_fiecare_item_cu_raspuns_are_regula():
    assert {k for k in REGULI if k != "_descriere"} == {i for i, x in ITEMI.items() if x["answerable"]}
    assert all(r["tip"] in ("numar", "an", "interval", "text")
               for k, r in REGULI.items() if k != "_descriere")


def test_tipul_an_corespunde_cu_year_flag():
    sursa = {m["id"]: m for m in citeste_json(AICI.parent / "selectie" / "metadata_candidati.json")}
    for id_, r in REGULI.items():
        if id_ != "_descriere":
            assert (r["tip"] == "an") == (sursa[id_]["year_flag"].upper() == "YES"), id_


def test_gold_ul_este_corect_dupa_ambele_metrici():
    for i in ITEMI.values():
        assert strict(i["id"], i["answer"]), i["id"]
        an = REGULI.get(i["id"], {}).get("tip") == "an"
        assert ev.scor_oficial(i["answer"], i["answer"], an) == 1, i["id"]


def test_promptul_difera_doar_prin_tabel():
    for i in ITEMI.values():
        a, b = (construieste_prompt(SABLON, i, c) for c in CONDITII)
        tabel = citeste_text(AICI.parent / "dataset_final" / i["table"]).strip()
        assert "TABLE" not in a and "<<" not in b and "{table}" not in b and "{question}" not in a
        assert tabel in b and tabel not in a
        # fara blocul de tabel, B este exact A
        assert b[:b.index("The data table")] + b[b.index("Question: "):] == a


def test_ordinea_conditiilor_este_echilibrata():
    apeluri = [(i["id"], c, r) for i, c, r in plan_apeluri(itemi("test"), 2)]
    assert len(apeluri) == len(set(apeluri)) == 36 * 2 * 2
    prima = apeluri[::2]
    assert sum(c == "A" for _, c, _ in prima) == len(prima) // 2


def test_text_degenerat():
    assert e_degenerat("!" * 50) and not e_degenerat("Answer: 3")


# ---------------------------------------------------------------- extragere

def test_extragere_format_cerut():
    c = ev.extrage_campuri("Values used: A = 1\nB = 2\nCalculation: 1 + 2 = 3\nAnswer: 3")
    assert (c["values"], c["calculation"], c["answer"], c["format_ok"]) == ("A = 1\nB = 2", "1 + 2 = 3", "3", True)


@pytest.mark.parametrize("brut,raspuns,ok", [
    ("**Values used:** x\n**Answer:** 2014", "2014", True),
    ("Answer:\n2014\nBecause...", "2014", True),
    ("Answer: 5\nWait.\nAnswer: 6", "6", True),
    ("The answer is 2014", "The answer is 2014", False),
    ("Values used: a\nCalculation: 1 + 1", "Calculation: 1 + 1", False),
    ("", "", False),
])
def test_extragere_variante(brut, raspuns, ok):
    c = ev.extrage_campuri(brut)
    assert (c["answer"], c["format_ok"]) == (raspuns, ok)


# ---------------------------------------------------------------- metrica stricta

@pytest.mark.parametrize("id_,raspuns,asteptat", [
    # numere, unitati, toleranta
    ("q134", "20", 1), ("q134", "20 min", 1), ("q134", "0:20", 1), ("q134", "30 minutes", 0), ("q134", "-20", 1),
    ("q005", "1,134", 1), ("q005", "-1134", 1), ("q005", "$1,134 million", 1), ("q005", "1300", 0),
    ("q118", "17 percentage points", 1), ("q118", "51% - 34% = 17%", 1), ("q118", "-17", 0), ("q118", "18", 0),
    ("q035", "22%", 1), ("q035", "approximately 22% (66 / 3)", 1), ("q035", "20", 0),
    ("q001", "4769.8 TWh", 1), ("q001", "4,770", 1), ("q001", "5492", 0),
    ("q033", "1.84", 1), ("q033", "116:63", 1), ("q033", "1.84 to 1", 1), ("q033", "3:2", 0),
    ("q065", "9.2 times", 1), ("q065", "8.3", 0),
    ("q069", "0", 1), ("q069", "0%", 1), ("q069", "28", 0), ("q069", "0.5", 0),
    ("q131", "3rd", 1), ("q131", "Third", 1), ("q131", "1", 0), ("q131", "Russia", 0),
    ("q743", "5,657", 1), ("q743", "4419", 0),
    # ani: fara toleranta
    ("q270", "2014", 1), ("q270", "2015", 0), ("q226", "1996", 1), ("q226", "2001", 0), ("q226", "In 1996", 1),
    # intervale
    ("q084", "2011-2012", 1), ("q084", "2011 and 2012", 1), ("q084", "Between 2011 and 2012 (625 kg)", 1),
    ("q084", "2011–12", 1), ("q084", "2010 to 2011", 0), ("q084", "2012", 0),
    ("q104", "12-17", 1), ("q104", "12 to 17 years", 1), ("q104", "18 to 24", 0), ("q104", "5 to 11", 0),
    # text
    ("q092", "Q1 2013", 1), ("q092", "Q1’13", 1), ("q092", "Q4'12", 0), ("q092", "Q1'12", 0),
    ("q734", "2019", 1), ("q734", "2019 LS", 1), ("q734", "2014 LS", 0), ("q734", "2020 AC", 0),
    ("q071", "Other Polynesian", 1), ("q071", "Guamanian/Chamorro", 0),
    ("q147", "Undergraduates (-7.2%)", 1), ("q147", "Graduates", 0),
    ("q714", "Buildings", 1), ("q714", "Other emissions", 0),
    ("q218", "PHILIPPINES", 1), ("q218", "The Philippines", 1), ("q218", "China", 0),
    ("q231", "Blacks", 1), ("q231", "Asian", 0), ("q389", "AMERICAS", 1), ("q324", "Desktop PC.", 1),
    # refuzuri
    ("q118", "Unanswerable", 0), ("u053", "Unanswerable", 1), ("u053", "Unanswerable.", 1), ("u053", "243", 0),
    ("u030", "It cannot be determined", 1), ("u030", "76", 0), ("u042", "Increasing", 0), ("u087", "0%", 0),
])
def test_strict(id_, raspuns, asteptat):
    assert strict(id_, raspuns) == bool(asteptat)


# ---------------------------------------------------------------- metrica oficiala

@pytest.mark.parametrize("gold,raspuns,an,scor", [
    ("56%", "56", False, 1), ("17", "17.5", False, 1), ("17", "18", False, 0), ("0", "0%", False, 1),
    ("2014", "2015", False, 1), ("2014", "2015", True, 0),
    ("2011 to 2012", "2012 to 2013", False, 10 / 12), ("20 minutes", "20", False, 0),
    ("20 minutes", "30 minutes", False, 0.9), ("12 to 17", "12-17", False, 0),
])
def test_oficial(gold, raspuns, an, scor):
    assert ev.scor_oficial(raspuns, gold, an) == pytest.approx(scor)


# ---------------------------------------------------------------- verificare numerica

@pytest.mark.parametrize("calcul,stare", [
    ("81 - 42 = 39", "ok"), ("81 - 42 = 40", "gresita"), ("none", "neverificabila"),
    ("(28 + 20 + 18) / 3 = 66 / 3 = 22", "ok"), ("(28 + 20 + 18) / 3 = 66 / 3 = 23", "gresita"),
    ("53.3 / 5.8 ≈ 9.19", "ok"), ("53.3 / 5.8 = 9.1", "ok"), ("53.3 / 5.8 = 9.5", "gresita"),
    ("Conservative 51% − 34% = 17 percentage points", "ok"),
    ("(5.09 - 1.88) / 1.88 = 170.7%", "ok"), ("(5.09 - 1.88) / 1.88 × 100 = 170.7%", "ok"),
    ("Philippines: 5.09 - 1.88 = 3.21; China: 17.81 - 8.82 = 8.99", "ok"),
    ("15,523 - 9,866 = 5,657", "ok"), ("3:21 - 3:01 = 0:20", "neverificabila"),
    ("__import__('os') = 3", "neverificabila"),
    ("CSU 2005 = 4652", "neverificabila"), ("2014/15 = 30.7", "neverificabila"),
    ("2010-2011 = 4419", "neverificabila"),
    # raspunsuri reale din dev (q218, q005, q004)
    ("(17.81 - 8.82) / 8.82 = 1.00, (5.09 - 1.88) / 1.88 = 1.69", "gresita"),
    ("(3159 + 1493) - (3506 + 2280) = 4652 - 5786 = -1134", "ok"), ("38 / (26 - 20) = 6.333...", "ok"),
])
def test_aritmetica(calcul, stare):
    assert ev.verifica_aritmetica(calcul) == stare


@pytest.mark.parametrize("id_,raspuns,abatere", [
    ("q050", "21.2%", 1 / 20.2), ("q050", "21.21%", 1.01 / 20.2), ("q050", "20.2%", 0),
    ("q009", "24", 1 / 23), ("q005", "-1134", 0), ("q134", "0:20", 0), ("q033", "116:63", 116 / 63 / 1.84 - 1),
    ("q069", "0", 0), ("q069", "28", float("inf")), ("q118", "Unanswerable", None), ("q118", "17 or 18", None),
    ("q071", "Other Polynesian", None), ("u053", "243", None),
])
def test_abatere_numerica(id_, raspuns, abatere):
    calculat = ev.abatere_numerica(raspuns, ITEMI[id_], REGULI.get(id_))
    assert calculat == (abatere if abatere is None else pytest.approx(abatere))
    if abatere is not None and ITEMI[id_]["answerable"]:
        assert strict(id_, raspuns) == (abatere <= ev.TOLERANTA + ev.EPS)


def test_valori_negasite():
    assert ev.valori_negasite("Jamaica = 53.3, World average = 5.8 (2022)", ITEMI["q065"]) == []
    assert ev.valori_negasite("Jamaica = 55.3, World average = 5.8", ITEMI["q065"]) == [55.3]
    # raspuns real din dev: totalurile calculate nu sunt valori citite gresit
    assert ev.valori_negasite("CSU '05 total = 1,493 + 3,159 = 4,652; CSU '21 total = 2,280 + 3,506 = 5,786",
                              ITEMI["q005"]) == []


def test_adnotarile_manuale_se_pastreaza(tmp_path):
    brut = "Values used: Jamaica 55.3, World 5.0\nCalculation: 55.3 / 5.0 = 11.06\nAnswer: 11.06"
    rand = {"conditie": "A", "repetare": 1, "raspuns_brut": brut, "trunchiat": False, "tokeni_intrare": 1,
            "tokeni_vizuali": 1, "tokeni_iesire": 1, "timp_preprocesare_s": 0, "timp_generare_s": 0}
    s = ev.evalueaza(rand, ITEMI["q065"], REGULI["q065"])
    assert s["eroare_propusa"] == "citire"
    cale, brute = tmp_path / "e.csv", {("q065", "A"): brut}
    ev.scrie_erori(cale, [s], brute, ITEMI)
    cale.write_text(cale.read_text(encoding="utf-8-sig").replace(",citire,,,", ",citire,citire,verificat,"),
                    encoding="utf-8-sig")
    ev.scrie_erori(cale, [s], brute, ITEMI)
    assert ",citire,citire,verificat," in cale.read_text(encoding="utf-8-sig")
    with pytest.raises(SystemExit):
        ev.scrie_erori(cale, [s], {("q065", "A"): "altceva"}, ITEMI)


# ---------------------------------------------------------------- statistica

def test_mcnemar_exact():
    from analiza import mcnemar_exact
    assert mcnemar_exact(0, 0) == 1 and mcnemar_exact(3, 3) == 1
    assert mcnemar_exact(5, 0) == pytest.approx(0.0625)
    assert mcnemar_exact(6, 0) == pytest.approx(0.03125)
    assert mcnemar_exact(1, 8) == mcnemar_exact(8, 1) == pytest.approx(0.0390625)
