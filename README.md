# Chart QA: imagine vs. imagine + tabel

**Întrebarea de cercetare:** cât îmbunătățește accesul la tabelul de date răspunsurile unui model multimodal (Qwen3-VL-8B-Instruct, rulat de noi pe Kaggle, nu printr-un API) la întrebări despre grafice?

- **Condiția A:** imaginea graficului + întrebarea
- **Condiția B:** imaginea + întrebarea + tabelul cu datele graficului

## Structura proiectului

```
proiect/
├── README.md
├── .gitignore
├── dataset_final/   # SETUL ÎNGHEȚAT (45 de itemi): de aici pornește etapa 2
├── selectie/        # etapa 1: cum am construit setul (scripturi, candidați, decizii)
└── experiment/      # etapa 2: rularea modelului și evaluarea (vezi experiment/README.md)
```

---

## Pentru etapa 2: de unde pornești

Tot ce îți trebuie e în **`dataset_final/`**. Restul proiectului nu trebuie atins.

```
dataset_final/
├── metadata.json    # cele 45 de itemi
├── images/          # 45 de PNG (<id>.png)
└── tables/          # 45 de CSV (<id>.csv)
```

Căile din `metadata.json` sunt relative la `dataset_final/`, de exemplu `"image": "images/q013.png"`.

### Câmpurile din metadata.json

| Câmp | Ce conține |
|---|---|
| `id` | identificatorul itemului (q… cu răspuns, u… fără răspuns) |
| `chart_id` | graficul (aici egal cu `id`: fiecare item e pe alt grafic) |
| `category` | `comparatie`, `tendinta` sau `calcul` |
| `question` | întrebarea de pus modelului (varianta rescrisă, unde e cazul) |
| `question_original` | formularea originală din ChartQAPro, doar la cele 4 rescrise; altfel `null` |
| `answer` | răspunsul corect; `"Unanswerable"` la cele fără răspuns |
| `answerable` | `true` / `false` |
| `missing_info` | doar la cele fără răspuns: ce informație lipsește |
| `split` | `dev` (9 itemi) sau `test` (36 de itemi) |
| `image`, `table` | calea spre imagine și spre tabel |
| `source`, `source_index` | proveniența: ChartQAPro, indexul în split-ul `test` |
| `notes` | observații de la verificare (capcane, ambiguități, detalii de tabel) |

### Componența setului

3 tipuri × (12 întrebări cu răspuns + 3 fără răspuns), fiecare item pe un grafic diferit.

| Tip | Cu răspuns (12) | Fără răspuns (3) |
|---|---|---|
| calcul | q001, q004, q005, q009, q033, q035, q041, q050, q055, q060, q065, q069 | u002, u013, u030 |
| comparație | q013, q037, q071, q104\*, q118, q131, q134, q151\*, q170, q194, q197, q231 | u053, u087, u171 |
| tendință | q084, q092, q147, q218, q226, q270, q324, q389, q567, q714\*, q734, q743\* | u042, u063, u207 |

\* întrebare rescrisă.

| Tip | Dev |
|---|---|
| calcul | q004, q005, u002 |
| comparație | q013, q037, u171 |
| tendință | q218, q226, u207 |

### Reguli pentru experiment

- **Dev** (9 itemi) servește doar la fixarea prompt-ului și a regulilor de extragere a răspunsului. **Toate rezultatele se raportează doar pe test** (36 de itemi). Nu ajusta nimic după ce te-ai uitat la rezultatele pe test.
- Modelul se folosește **zero-shot**, fără antrenare.
- Același prompt, aceeași temperatură și aceleași setări în ambele condiții; prompt-ul permite explicit răspunsul „Unanswerable”.
- Prompt-ul cere modelului să scrie și valorile folosite (de exemplu `Values used: … / Answer: …`), ca erorile de citire să se poată separa de erorile de calcul.
- Metrici: acuratețe pe tip, cu două metrici raportate împreună (strictă binară, principală, și cea oficială ChartQAPro; definițiile sunt în `experiment/README.md`), erori aritmetice vs. erori de citire, refuzuri corecte (precizie și recall pentru „Unanswerable”, plus refuzurile greșite pe întrebările cu răspuns), timp de răspuns.

### Itemi de urmărit la analiză

- **q071**: răspunsul gold are o greșeală de tipar („other Polynesain”).
- **q069**: gold-ul folosește diferențele cu semn (0); cu valori absolute ar ieși 28.
- **q218**: testează creștere procentuală vs. absolută (Philippines vs. China).
- **q231**: graficul are și ratele ajustate, în ordine inversă față de cele oficiale.
- **u207**: cere o extrapolare („based on the trend”); un model care extrapolează nu greșește evident.
- **u042**: un model poate confunda axa veniturilor cu timpul.

**`dataset_final/` nu se editează.** Dacă găsești o greșeală, vezi „Corecturi” mai jos.

---

## Etapa 1: cum a fost construit setul (`selectie/`)

Folderul păstrează codul, datele și deciziile, pentru reproductibilitate. Pentru etapa 2 nu trebuie rulat nimic de aici.

```
selectie/
├── candidati.py                     # 1. extrage candidații q
├── extrage_fara_raspuns.py          # 2. extrage candidații u
├── combina_validare.py              # 3. copiază deciziile în metadata_candidati.json
├── copiaza_imagini_selectate.py     # 4. reface imagini_selectate/
├── construieste_metadata_proiect.py # 5. verifică setul, face split-ul, scrie metadata_proiect.json
├── ingheata_dataset.py              # 6. copiază setul în ../dataset_final/
├── inspect_data.py                  # explorare (opțional)
├── validare_categorii.json          # SURSA DE ADEVĂR pentru decizii (1.049 de candidați)
├── metadata_proiect.json            # setul final, cu căi spre candidati*/ și tabele/
├── metadata_candidati.json          # cei 798 de candidați q
├── metadata_fara_raspuns.json       # cei 251 de candidați u
├── pentru_validare.json             # versiunea scurtă a candidaților q
├── pentru_validare_u.json           # versiunea scurtă a candidaților u
├── tabele/                          # cele 45 de tabele: SURSA EDITABILĂ
├── candidati/, candidati_u/         # imaginile candidaților (generate)
├── imagini_selectate/               # imagine + tabel per item, pentru verificare (generat)
└── ChartQAPro/                      # copia locală a setului original
```

### Sursa datelor

ChartQAPro (Hugging Face `ahmed-masry/ChartQAPro`, licență MIT). **Setul nu are tabele de date**: câmpul `Paragraph` e textul articolului, nu tabelul. Tabelele le-am construit noi, din valorile scrise pe grafic, și le-am verificat manual.

- **Candidați cu răspuns:** 798 (Factoid, o tură, cu răspuns, câte una per grafic), ordine aleatoare fixă (seed 42), id-uri q001–q798.
- **Candidați fără răspuns:** 251 de întrebări native „Unanswerable” (Factoid, o tură), pe grafice care nu apar printre candidații q, id-uri u001–u251.

### Cum se rulează (din `selectie/`)

```
cd selectie
pip install datasets pillow
python3 candidati.py                     # doar dacă lipsesc candidati/ și metadata_candidati.json
python3 extrage_fara_raspuns.py          # doar dacă lipsesc candidati_u/ și metadata_fara_raspuns.json
python3 combina_validare.py
python3 copiaza_imagini_selectate.py
python3 construieste_metadata_proiect.py
python3 ingheata_dataset.py
```

Seed-ul fix garantează aceleași întrebări cu aceleași id-uri. `candidati.py` are `N_SAMPLE = 819`, dar după eliminarea graficelor duplicate rămân 798. `construieste_metadata_proiect.py` refuză să scrie setul dacă ceva nu e în regulă și afișează exact ce lipsește.

### Corecturi

1. tabelele se corectează doar în `selectie/tabele/`; deciziile, doar în `selectie/validare_categorii.json`;
2. apoi, din `selectie/`: `construieste_metadata_proiect.py` și `ingheata_dataset.py`;
3. `dataset_final/` se regenerează complet; nu se editează de mână.

### Când am acceptat un grafic

1. valorile necesare sunt **scrise pe grafic** (nu estimăm de pe axă);
2. toată imaginea încape într-un **singur tabel coerent**;
3. imaginea **nu conține deja un tabel** de date;
4. întrebarea **nu se referă la culori sau poziții**;
5. seria e etichetată **complet**, nu doar la capete;
6. răspunsul gold **se verifică pe tabel**;
7. întrebarea e **clară** (altfel se rescrie, cu originalul păstrat, sau se elimină);
8. pentru întrebările fără răspuns: informația lipsește **și din imagine, și din tabel**.

### Cum am scris tabelele

- doar valorile scrise pe grafic, **nicio coloană calculată**;
- **toate panourile** imaginii, nu doar cel din întrebare;
- aceleași denumiri ca pe grafic, unitatea în antet;
- informația dată prin culoare devine o coloană (de exemplu `Category`);
- celulele ilizibile sau tăiate rămân goale;
- zecimala cu virgulă devine punct;
- după scriere: calculul gold refăcut pe CSV.

### Istoric pe scurt

O primă clasificare automată, pe bază de cuvinte cheie, a încadrat greșit aproximativ 30% din întrebări, așa că am trecut la clasificare manuală asistată de LLM. Un draft automat al tabelelor cu DePlot a dat rezultate inutilizabile pe aceste imagini, așa că tabelele au fost transcrise și verificate manual. Majoritatea graficelor eliminate nu aveau valorile scrise; la tendință, rata de trecere a fost de aproximativ 20%.

---

## De declarat în raport

- tabelele au fost transcrise cu ajutorul unui LLM (Claude) și verificate manual;
- tipurile întrebărilor au fost pre-atribuite cu ajutorul unui LLM și verificate manual;
- 4 întrebări rescrise (q104, q151, q714, q743);
- întrebările fără răspuns sunt native din ChartQAPro, verificate față de imagine și tabel;
- metrica principală din etapa 2 e cea strictă, binară; raportul etapei 1 prevedea doar metrica ChartQAPro, care dă punctaj parțial unor răspunsuri greșite; se raportează ambele;
- setul e înclinat spre grafice cu valori scrise (limitare: tocmai pe graficele fără etichete tabelul ar ajuta cel mai mult).

## Ce mai rămâne de făcut

- [ ] verificarea de către al doilea coleg a celor 45 de tabele față de imagini (`selectie/imagini_selectate/` are imaginea lângă tabel)
- [x] scriptul de rulare a modelului în condițiile A și B
- [x] scriptul de evaluare (acuratețe pe tip, erori aritmetice, refuzuri corecte, latență)
- [ ] rularea pe dev, alegerea promptului și înghețarea protocolului
- [ ] rularea pe test (după verificarea tabelelor) și adnotarea manuală a erorilor
- [ ] raportul etapei 2
- [ ] raportul și posterul pentru etapa finală
