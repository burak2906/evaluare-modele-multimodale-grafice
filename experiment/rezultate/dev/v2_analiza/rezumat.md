# Analiza: v2

6 itemi cu raspuns, 3 fara raspuns. Intervale: bootstrap 95% pe itemi (10000 reesantionari, seed 42).

## Acuratete pe itemii cu raspuns: Strict (binary)

| Tip | n | A | B | B - A | IC 95% al diferentei |
|---|---|---|---|---|---|
| comparatie | 2 | 50.0% | 100.0% | +50.0 pp | [+0.0, +100.0] |
| tendinta | 2 | 50.0% | 50.0% | +0.0 pp | [+0.0, +0.0] |
| calcul | 2 | 100.0% | 100.0% | +0.0 pp | [+0.0, +0.0] |
| total | 6 | 66.7% | 83.3% | +16.7 pp | [+0.0, +50.0] |

## Acuratete pe itemii cu raspuns: ChartQAPro (official)

| Tip | n | A | B | B - A | IC 95% al diferentei |
|---|---|---|---|---|---|
| comparatie | 2 | 50.0% | 100.0% | +50.0 pp | [+0.0, +100.0] |
| tendinta | 2 | 50.0% | 50.0% | +0.0 pp | [+0.0, +0.0] |
| calcul | 2 | 100.0% | 100.0% | +0.0 pp | [+0.0, +0.0] |
| total | 6 | 66.7% | 83.3% | +16.7 pp | [+0.0, +50.0] |

## Perechi A-B (metrica stricta)

|  | Itemi | Care |
|---|---|---|
| corect in ambele | 4 |  |
| reparati de tabel (A gresit, B corect) | 1 | q013 |
| stricati de tabel (A corect, B gresit) | 0 |  |
| gresit in ambele | 1 | q226 |

McNemar exact, bilateral: p = 1.0000

## Unde difera cele doua metrici

Nicaieri.

## Refuzuri

Orientativ: foarte putini itemi fara raspuns.

| Conditie | Refuzuri corecte (recall) | Refuzuri gresite | Precizie |
|---|---|---|---|
| A | 3/3 | 1/6 | 0.75 |
| B | 2/3 | 1/6 | 0.67 |

## Verificare numerica (toate raspunsurile, si cele corecte)

Un raspuns final corect poate ascunde o valoare citita gresit sau un calcul gresit. `*` = si raspunsul final e gresit. Semnalari automate, de verificat pe imagine.

| Conditie | Raspunsuri cu calcul verificabil | Calcul gresit | Valori care nu sunt in tabel |
|---|---|---|---|
| A | 6 | q218 | u171, q218 |
| B | 6 | q218 | - |

## Erori

**PROVIZORIU:** categorii propuse automat; 4 din 4 nu sunt confirmate manual.

| Categorie | A | B |
|---|---|---|
| raspuns_inventat | 0 | 1 |
| refuz_gresit | 1 | 1 |
| selectie/interpretare | 1 | 0 |

## Cost pe item

Medie pe 1 repetare/repetari, apoi pe itemi.

|  | A medie | A mediana | B medie | B mediana |
|---|---|---|---|---|
| Latenta totala (s) | 15.3 | 10.1 | 15.5 | 13.1 |
| Tokeni de intrare | 881.0 | 707.0 | 1017.9 | 821.0 |
|   din care vizuali | 706.8 | 525.0 | 706.8 | 525.0 |
| Tokeni de iesire | 156.9 | 103.0 | 153.9 | 138.0 |
