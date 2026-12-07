# Analiza: v1

6 itemi cu raspuns, 3 fara raspuns. Intervale: bootstrap 95% pe itemi (10000 reesantionari, seed 42).

## Acuratete pe itemii cu raspuns: Strict (binary)

| Tip intrebare | n | A | B | B - A | IC 95% al diferentei |
|---|---|---|---|---|---|
| comparatie | 2 | 50.0% | 100.0% | +50.0 pp | [+0.0, +100.0] |
| tendinta | 2 | 50.0% | 50.0% | +0.0 pp | [+0.0, +0.0] |
| calcul | 2 | 100.0% | 100.0% | +0.0 pp | [+0.0, +0.0] |
| total | 6 | 66.7% | 83.3% | +16.7 pp | [+0.0, +50.0] |

## Acuratete pe itemii cu raspuns: ChartQAPro (official)

| Tip intrebare | n | A | B | B - A | IC 95% al diferentei |
|---|---|---|---|---|---|
| comparatie | 2 | 50.0% | 100.0% | +50.0 pp | [+0.0, +100.0] |
| tendinta | 2 | 50.0% | 50.0% | +0.0 pp | [+0.0, +0.0] |
| calcul | 2 | 100.0% | 50.0% | -50.0 pp | [-100.0, +0.0] |
| total | 6 | 66.7% | 66.7% | +0.0 pp | [-50.0, +50.0] |

## Acuratete pe tipul raspunsului

Aceleasi raspunsuri, grupate dupa formatul raspunsului corect, nu dupa tipul intrebarii.

### Strict (binary)

| Tip raspuns | n | A | B | B - A | IC 95% al diferentei |
|---|---|---|---|---|---|
| numar | 4 | 75.0% | 100.0% | +25.0 pp | [+0.0, +75.0] |
| text | 1 | 100.0% | 100.0% | +0.0 pp | [+0.0, +0.0] |
| an | 1 | 0.0% | 0.0% | +0.0 pp | [+0.0, +0.0] |
| total | 6 | 66.7% | 83.3% | +16.7 pp | [+0.0, +50.0] |

### ChartQAPro (official)

| Tip raspuns | n | A | B | B - A | IC 95% al diferentei |
|---|---|---|---|---|---|
| numar | 4 | 75.0% | 75.0% | +0.0 pp | [-75.0, +75.0] |
| text | 1 | 100.0% | 100.0% | +0.0 pp | [+0.0, +0.0] |
| an | 1 | 0.0% | 0.0% | +0.0 pp | [+0.0, +0.0] |
| total | 6 | 66.7% | 66.7% | +0.0 pp | [-50.0, +50.0] |

### Tip intrebare x tip raspuns (numar de itemi)

| Tip intrebare | numar | text | interval | an |
|---|---|---|---|---|
| comparatie | 2 | 0 | 0 | 0 |
| tendinta | 0 | 1 | 0 | 1 |
| calcul | 2 | 0 | 0 | 0 |

## Raspunsuri admise de toleranta de 5%

Raspunsuri numerice corecte la metrica stricta, dar cu o abatere de peste 1% fata de gold (sub acest prag sunt de regula rotunjiri). Fiecare se verifica: a fost folosita metoda ceruta?

Niciunul.

## Perechi A-B (metrica stricta)

|  | Itemi | Care |
|---|---|---|
| corect in ambele | 4 |  |
| reparati de tabel (A gresit, B corect) | 1 | q013 |
| stricati de tabel (A corect, B gresit) | 0 |  |
| gresit in ambele | 1 | q226 |

McNemar exact, bilateral: p = 1.0000

## Unde difera cele doua metrici

| Item | Conditie | Gold | Raspuns | Strict | Oficial |
|---|---|---|---|---|---|
| q005 | B | 1134 | -1134 | 1 | 0.0 |

## Refuzuri

Orientativ: foarte putini itemi fara raspuns.

| Conditie | Refuzuri corecte (recall) | Refuzuri gresite | Precizie |
|---|---|---|---|
| A | 3/3 | 0/6 | 1.00 |
| B | 2/3 | 0/6 | 1.00 |

## Verificare numerica (toate raspunsurile, si cele corecte)

Un raspuns final corect poate ascunde o valoare citita gresit sau un calcul gresit. `*` = si raspunsul final e gresit. Semnalari automate, de verificat pe imagine.

| Conditie | Raspunsuri cu calcul verificabil | Calcul gresit | Valori care nu sunt in tabel |
|---|---|---|---|
| A | 5 | q218 | u171, q218 |
| B | 6 | q218 | - |

## Erori

**PROVIZORIU:** categorii propuse automat; 4 din 4 nu sunt confirmate manual.

| Categorie | A | B |
|---|---|---|
| raspuns_inventat | 0 | 1 |
| selectie/interpretare | 2 | 1 |

## Cost pe item

Medie pe 1 repetare/repetari, apoi pe itemi.

|  | A medie | A mediana | B medie | B mediana |
|---|---|---|---|---|
| Latenta totala (s) | 8.3 | 6.9 | 8.2 | 6.2 |
| Tokeni de intrare | 872.0 | 698.0 | 1008.9 | 812.0 |
|   din care vizuali | 706.8 | 525.0 | 706.8 | 525.0 |
| Tokeni de iesire | 77.3 | 54.0 | 72.3 | 60.0 |
