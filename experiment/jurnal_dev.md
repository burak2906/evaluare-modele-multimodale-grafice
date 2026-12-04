# Jurnal dev

Un rând pentru fiecare variantă de prompt încercată pe cei 9 itemi dev (cel mult 3-4 variante). Varianta aleasă se îngheață cu `ingheata_protocol.py`, înainte de orice rulare pe test.

| Variantă | Ce s-a schimbat și de ce | A strict | B strict | A oficial | B oficial | Format respectat (A / B) | Observații |
|---|---|---|---|---|---|---|---|
| v1, prima încercare | 4.194.304 pixeli; oprită la q037 din lipsă de memorie (CUDA OOM), după 2 din 18 apeluri | - | - | - | - | - | rezultat nefolosit |
| v1 | același prompt, limita redusă la 2.621.440 pixeli | 7/9 | 7/9 | 0.778 | 0.667 | 9/9 / 9/9 | vezi mai jos |
| v2 | linia `Calculation` cere pașii de rezolvare, nu doar aritmetica (v1 permitea „none”) | 7/9 | 7/9 | 0.778 | 0.778 | 9/9 / 9/9 | **aleasă**; vezi finalul |

## Ce s-a văzut la v1

- **q226 (A și B):** toate valorile sunt corecte, dar `Calculation: none` și răspunsul 2016 (ultimul an, care nu are an următor) în loc de 1996. Formatul v1 nu lasă loc de raționament la întrebările fără aritmetică.
- **q013 A:** a luat totalul Trump (49) în loc de „Definitely” (39); cu tabelul a ales corect.
- **u171 B:** a răspuns 4.4 (puncte procentuale) la „how many more people”; fără tabel a refuzat corect. Tabelul poate încuraja un răspuns la o întrebare fără răspuns (relevant pentru H3).
- **q218 (A și B), răspuns final corect, dar cu greșeli pe drum:** A citește 3.72 în loc de 3.22 și 1.80 în loc de 1.88; în ambele condiții creșterea Chinei e calculată greșit (100%, corect 101.9%).
- **u171 A, refuz corect, dar cu valori citite greșit** (imagine de 360×270).
- **q005 B:** -1134 este corect la metrica strictă și 0 la cea oficială, care nu ignoră semnul.

Corecturi în `evalueaza.py` după v1: totalurile calculate în `Values used` nu mai sunt semnalate ca valori citite greșit, iar etichetele cu ani („CSU 2005 = 4652”) nu mai sunt tratate drept calcule. Scorurile v1 nu s-au schimbat.

## Criteriul de alegere (scris înainte de rularea v2)

Se alege v2 dacă formatul e respectat în toate cele 18 răspunsuri, niciunul nu e trunchiat și totalul strict A + B este cel puțin cel de la v1 (14 din 18). Altfel rămâne v1. Criteriul folosește suma A + B, nu diferența dintre ele, ca promptul să nu fie ales în favoarea unei condiții.

## Decizia: v2

Criteriul e îndeplinit: format respectat 18/18, niciun răspuns trunchiat (cel mai lung are 349 de tokeni din 1.024), total strict 14/18, egal cu v1.

V2 **nu a crescut acuratețea**. Sunt greșiți aceiași itemi ca la v1 (q013 A, u171 B, q226 A și B). Ce s-a schimbat:

- **q226:** modelul compară acum fiecare an, dar greșește o comparație elementară (scrie că 5.3 e mai mic decât 5.2) și ajunge la „Unanswerable” în loc de 2016. Greșeala devine vizibilă, dar se transformă într-un refuz greșit.
- **u171 A:** refuz corect, dar cu o valoare citită greșit (60.7 în loc de 30.7).
- **q218:** aceleași valori citite greșit în A (3.72, 1.80); procente ușor greșite în ambele condiții.
- **Cost:** latența medie crește de la aproximativ 8 s la 15 s, iar răspunsurile se dublează ca lungime (de la 75 la 155 de tokeni).

Nu mai încercăm alte variante: pe 9 itemi, diferențele de un item nu spun nimic, iar ajustarea promptului pe q226 ar însemna supraajustare pe dev.


Ce urmează
1. Verificările voastre, înainte de înghețare:

Ștefan compară cele 45 de tabele cu imaginile.
Amândoi citiți reguli_raspuns.json.
Dacă găsiți ceva, spuneți-mi înainte să înghețați și corectăm. După test, orice corectură trebuie declarată în raport.

2. Înghețarea, după ce ați terminat:


cd experiment
py -3.12 ingheata_protocol.py --motiv "prompt v2 ales pe dev, tabele si reguli verificate"
cd ..
git add experiment
git commit -m "Rezultate dev v2, protocol inghetat"
git push
3. Testul pe Kaggle: în prima celulă pui RULEAZA_TEST = True, apoi Run All. Sunt 216 apeluri, adică aproximativ o oră la viteza de acum. Ține sesiunea deschisă până la final, apoi descarcă rezultate.zip, dezarhivează-l în experiment/rezultate/ și scrie-mi.

Dacă vrei, îți fac o pagină locală cu fiecare imagine lângă tabelul ei și o bifă, ca verificarea celor 45 să meargă mai repede.