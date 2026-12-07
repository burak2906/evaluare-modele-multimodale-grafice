"""
Compara scor_oficial (evalueaza.py) cu scriptul oficial ChartQAPro, pe o grila de perechi
gold-raspuns care acopera formatele din setul nostru (numere, procente, ani, intervale, text,
"Unanswerable", separatori de mii, semne, liste) si ambele valori ale flag-ului Year.

Pregatire (o singura data):
    git clone --depth 1 https://github.com/vis-nlp/ChartQAPro ../../ChartQAPro
    pip install anls

Rulare (din experiment/):
    python verifica_metrica_oficiala.py [--oficial ../../ChartQAPro/evaluate_predictions.py]

Iese cu cod 1 daca exista vreo diferenta.
"""
import argparse
import importlib.util
import itertools
import sys
from pathlib import Path

import evalueaza as ev

GOLD = ["3", "56%", "20 minutes", "1996", "other Polynesain", "2011 to 2012", "Unanswerable",
        "4769.8", "0", "Q1'13", "9.19", "Black", "12 to 17", "2019 LS", "1134", "22%", "20.2%"]
RASPUNSURI = GOLD + ["3%", "20", "1995", "Other Polynesian", "2011-2012", "unanswerable.", "4,769.8",
                     "0.0", "Q1 2013", "9.2", "Blacks", "12-17", "2019", "-1134", "21.2%", "[1, 2]",
                     "['3']", "", ".5", "3."]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--oficial", type=Path,
                   default=Path(__file__).resolve().parent.parent.parent / "ChartQAPro" / "evaluate_predictions.py")
    args = p.parse_args()
    if not args.oficial.exists():
        raise SystemExit(f"Nu gasesc {args.oficial}. Vezi pregatirea din antetul scriptului.")
    spec = importlib.util.spec_from_file_location("oficial", args.oficial)
    oficial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(oficial)

    diferente = []
    perechi = list(itertools.product(GOLD, RASPUNSURI, ("NO", "YES")))
    for gold, raspuns, an in perechi:
        o = oficial.evaluate_predictions_chartqapro(
            [{"Answer": [gold], "Question Type": "Factoid", "Year": [an], "prediction": raspuns}])["Overall"]
        m = ev.scor_oficial(raspuns, gold, an=(an == "YES"))
        if abs(o - m) > 1e-9:
            diferente.append((gold, raspuns, an, o, m))
    print(f"{len(perechi)} perechi gold-raspuns comparate, {len(diferente)} diferente")
    for d in diferente:
        print("  gold={!r} raspuns={!r} Year={} oficial={} al_nostru={}".format(*d))
    sys.exit(1 if diferente else 0)


if __name__ == "__main__":
    main()
