# Jurnal dev

Un rând pentru fiecare variantă de prompt încercată pe cei 9 itemi dev (cel mult 3-4 variante). Varianta aleasă se îngheață cu `ingheata_protocol.py`, înainte de orice rulare pe test.

| Variantă | Ce s-a schimbat și de ce | A strict | B strict | A oficial | B oficial | Format respectat (A / B) | Observații |
|---|---|---|---|---|---|---|---|
| v1, prima încercare | 4.194.304 pixeli; oprită la q037 din lipsă de memorie (CUDA OOM), după 2 din 18 apeluri | - | - | - | - | - | rezultat nefolosit |
| v1 | același prompt, limita redusă la 2.621.440 pixeli | 7/9 | 7/9 | 0.778 | 0.667 | 9/9 / 9/9 | vezi mai jos |
| v2 | linia `Calculation` cere pașii de rezolvare, nu doar aritmetica (v1 permitea „none”) | | | | | | |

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
