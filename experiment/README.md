# Etapa 2: rularea modelului și evaluarea

| Fișier | Rol |
|---|---|
| `config.json` | modelul (cu revizia fixată), precizia, limitele de rezoluție, `max_new_tokens`, promptul folosit |
| `prompturi/` | variantele de șablon (cea folosită e în `config.json`); blocul `<<TABLE … TABLE>>` apare doar în condiția B, restul e identic |
| `reguli_raspuns.json` | pentru fiecare item cu răspuns: tipul răspunsului și variantele acceptate |
| `ruleaza_model.py` | rulează A și B, scrie câte o linie JSON pe apel, poate fi reluat |
| `evalueaza.py` | extrage răspunsul, calculează ambele metrici, propune categoria de eroare |
| `analiza.py` | tabele, intervale, McNemar, figuri |
| `ingheata_protocol.py` | fixează protocolul înainte de test |
| `kaggle.ipynb` | notebook-ul care apelează scripturile pe GPU T4 ×2 |
| `test_evaluare.py` | teste pentru prompt, extragere și scor |
| `jurnal_dev.md` | variantele de prompt încercate pe dev |

## Pași

1. **Dev, pe Kaggle.** Importă `kaggle.ipynb`, alege GPU T4 ×2 și Internet On, rulează până la secțiunea 2. Descarcă rezultatele și completează `jurnal_dev.md`.
2. **Înghețare, local.** `python ingheata_protocol.py --motiv "..."`, apoi commit și push. De aici nu se mai schimbă promptul, configurația, regulile, codul de rulare și evaluare sau datele.
3. **Test, pe Kaggle.** `RULEAZA_TEST = True`. `ruleaza_model.py` refuză testul dacă protocolul nu e înghețat sau s-a schimbat ceva.
4. **Adnotarea erorilor, local.** În `rezultate/test/final_erori.csv` completează `categorie_finala` la fiecare rând, apoi rulează din nou `analiza.py`.

```
pip install -r requirements.txt
python -m pytest -q
python evalueaza.py rezultate/test/final.jsonl
python analiza.py rezultate/test/final_scoruri.csv
```

Dacă după test se găsește o greșeală în protocol, reînghețarea adaugă o versiune nouă în `protocol_inghetat.json`, cu motivul ei. Ambele rezultate se raportează.

## Cele două metrici

Ambele se calculează pe același răspuns extras (linia `Answer:`).

**Strictă (principală), 0 sau 1.** Este folosită la McNemar, care cere rezultate binare.

| Tip | Corect dacă |
|---|---|
| număr | un singur număr, la cel mult 5% de gold; unitățile și separatorii de mii se ignoră; gold 0 cere exact 0 |
| an | exact același an |
| interval | exact aceleași două numere, indiferent de separator |
| text | egal, după normalizare, cu gold-ul sau cu o variantă din `reguli_raspuns.json` |
| fără răspuns | modelul refuză (`Unanswerable` sau o formulare echivalentă) |

**Oficială ChartQAPro, între 0 și 1.** 5% la numere, potrivire exactă la ani, ANLS cu pragul 0.5 la text. Permite comparația cu literatura. `scor_oficial` este o reimplementare a lui `evaluate_predictions.py` din `vis-nlp/ChartQAPro`.

De ce nu ajunge metrica oficială pe acest set:

| Gold | Răspuns | Oficială | Strictă |
|---|---|---|---|
| `2011 to 2012` | `2012 to 2013` (greșit) | 0.83 | 0 |
| `20 minutes` | `30 minutes` (greșit) | 0.90 | 0 |
| `20 minutes` | `20` (corect) | 0 | 1 |
| `12 to 17` | `12-17` (corect) | 0 | 1 |

`analiza.py` listează toate răspunsurile la care cele două metrici diferă. Mai raportează:
- **acuratețea pe tipul răspunsului** (număr, text, interval, an), pe lângă tipul întrebării, pentru că cele două sunt legate: la calcul toate răspunsurile sunt numere, la tendință aproape toate sunt text;
- **răspunsurile admise de toleranța de 5%**, adică răspunsurile numerice corecte cu o abatere de peste 1% față de gold, ca să se verifice dacă metoda e cea cerută (de ex. q050 rotunjit la 21.2%). Abaterea fiecărui răspuns numeric e în coloana `abatere_relativa` din `<nume>_scoruri.csv`.

Tipul `an` vine din `year_flag` (ChartQAPro), care nu e în `dataset_final/metadata.json`: q226 și q270. Fără el, la q270 și 2015 ar fi corect în loc de 2014.

## Categoriile de eroare

`evalueaza.py` propune o categorie; decizia finală e manuală.

| Categorie | Înseamnă | Propusă automat când |
|---|---|---|
| `citire` | o valoare folosită e citită greșit | un număr din `Values used` nu apare în tabel |
| `aritmetica` | valorile sunt bune, calculul e greșit | o egalitate din `Calculation` nu se verifică la recalculare |
| `selectie` | valori reale, dar nu cele cerute | nu se poate separa automat de `interpretare` |
| `interpretare` | întrebarea e înțeleasă greșit (de ex. absolut în loc de procentual) | idem |
| `refuz_gresit` | refuză o întrebare cu răspuns | |
| `raspuns_inventat` | răspunde la o întrebare fără răspuns | |
| `format` | lipsește `Answer:` sau răspunsul e trunchiat | |

La adnotare, `refuz_gresit` și `raspuns_inventat` au prioritate față de celelalte categorii; cauza (de exemplu o comparație greșită înainte de refuz) se scrie la `comentariu`.

## Decizii

- **Decodare greedy, cerută explicit:** `generation_config.json` al modelului are `do_sample=True`, `temperature=0.7`.
- **Rezoluție de cel mult 2.621.440 pixeli** (2.560 de tokeni vizuali), aceeași în A și B. Micșorează doar q001, q037, q389 și u013. Limita inițială, 4.194.304, a depășit memoria pe T4 ×2 la q037 (dev): memoria pentru atenție crește cu pătratul numărului de tokeni. Schimbarea s-a făcut înainte de înghețare și de orice rulare pe test.
- **A și B alternate**, cu ordinea inversată de la un item la altul și de la o repetare la alta; un apel de încălzire necronometrat.
- **Acuratețea** vine din prima repetare; **latența** e media repetărilor (preprocesare + generare).

De menționat în raport: la q050 (gold 20.2%), creșterea compusă e 21.21% (abatere 5.02%) și nu intră în toleranță, dar scrisă rotunjit, 21.2% (4.95%), intră. La q009 (gold 23), 24 trece și el (4.3%).

## Verificări suplimentare

Nu intră în amprentele protocolului; se pot rula oricând.

| Script | Ce verifică | Cere |
|---|---|---|
| `verifica_set.py` | cei 45 de itemi corespund deciziilor de validare și înregistrărilor ChartQAPro din etapa 1 (la cele 4 întrebări rescrise, prin `question_original`) | nimic; `--din-hub` compară direct cu ChartQAPro (`datasets`, internet) |
| `verifica_metrica_oficiala.py` | `scor_oficial` dă același scor ca `evaluate_predictions.py` al autorilor pe 1.258 de perechi gold–răspuns (17 × 37 × 2 valori ale flag-ului Year) | o clonă a `vis-nlp/ChartQAPro` și pachetul `anls` (vezi antetul scriptului) |
