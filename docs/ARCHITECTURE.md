
# HELA - architektūros dokumentas

## 1. Projekto paskirtis

HELA - namų išlaidų analizės ir prognozavimo sistema, skirta kelioms
šeimoms. Sistema leidžia registruoti išlaidas, analizuoti jų pasiskirstymą,
prognozuoti mėnesio išlaidas, aptikti anomalijas ir planuoti biudžetą.

Pagrindinis kokybės atributas - našumas.
Papildomas kokybės atributas - plečiamumas.

## 2. Projektavimas galutinėje sistemoje

### Naudotojo veiksmas

Šeimos A administratorius prisijungia prie sistemos, pasirenka medianos
prognozavimo metodą ir nustato 400 EUR mėnesio biudžetą.

Paskutinių trijų užbaigtų mėnesių išlaidos:

- Rugsėjis – 550 EUR.
- Spalis – 1600 EUR.
- Lapkritis – 194,99 EUR.

Sistemos rezultatas:

- Gruodžio prognozė – 550 EUR.
- Biudžetas – 400 EUR.
- Prognozuojamas likutis – -150 EUR.
- Prognozuojamas viršijimas – 150 EUR.
- Biudžeto panaudojimas – 137,5 %.

Šie rezultatai buvo gauti rankiniu būdu išbandant sistemą.

### Sistemos schema

```mermaid
flowchart TD
    U[Naudotojas] -->|Prisijungimas ir nustatymai| UI[Frontend]
    UI -->|HTTP, JSON, JWT| API[FastAPI]
    API -->|JWT tikrinimas| SEC[Security]
    API -->|Duomenu validavimas| SCH[Schemas]
    API -->|client_id| DB[Database]
    DB <-->|SQL uzklausos ir rezultatai| SQL[(SQLite)]
    DB -->|Islaidos ir nustatymai| API
    API -->|Islaidos, metodas, biudzetas| AN[Analysis]
    AN -->|Menesiu sumos| F[Forecast Strategy]
    F -->|Papildomi algoritmai| P[Forecast Plugins]
    F -->|Prognoze| AN
    AN -->|Analizes rezultatas| API
    API -->|JSON atsakymas| UI
    UI -->|Suvestine ir grafikai| U
```

### Komponentų atsakomybės

| Komponentas | Atsakomybė | Vieta kode |
|---|---|---|
| Frontend | Duomenų įvedimas, API užklausos ir rezultatų rodymas | [frontend/script.js](../frontend/script.js) |
| Grafikai | Finansinių rezultatų atvaizdavimas | [frontend/charts.js](../frontend/charts.js) |
| API | Užklausų apdorojimas ir teisių tikrinimas | [main.py](../backend/main.py) |
| Security | Slaptažodžių maiša ir JWT tikrinimas | [security.py](../backend/security.py) |
| Schemas | Gaunamų duomenų validavimas | [schemas.py](../backend/schemas.py) |
| Database | Duomenų saugojimas ir gavimas | [database.py](../backend/database.py) |
| Analysis | Išlaidų analizė, anomalijos ir biudžetas | [analysis.py](../backend/analysis.py) |
| Forecast | Prognozavimo algoritmai ir MAE | [forecast.py](../backend/forecast.py) |
| Plugins | Papildomų algoritmų realizacijos | [forecast_plugins](../backend/forecast_plugins/) |

### Duomenų kelias

1. Administratorius pasirenka prognozavimo metodą ir biudžetą.
2. Frontendas siunčia PUT užklausą į `/settings/1` su JWT.
3. Serveris patikrina naudotojo tapatybę, rolę ir šeimos ID.
4. Nustatymai išsaugomi SQLite duomenų bazėje.
5. Frontendas siunčia GET užklausą į `/forecast/1`.
6. API gauna šeimos išlaidas ir nustatymus iš duomenų bazės.
7. `forecast_expenses()` atrenka užbaigtus nuoseklius mėnesius.
8. Iš algoritmų registro pasirenkama atitinkama strategija.
9. Apskaičiuojama prognozė ir grąžinamas JSON atsakymas.
10. Frontendas atvaizduoja rezultatą naudotojui.

## 3. Projektavimo sprendimas

### Strategy projektavimo šablonas

Prognozavimo algoritmai realizuoti naudojant Strategy projektavimo
šabloną.

Visi algoritmai paveldi abstrakčią `ForecastStrategy` klasę
ir realizuoja bendrą metodą `predict(values)`.

Realizuoti algoritmai:

- `MovingAverage` – paprastas trijų mėnesių vidurkis.
- `WeightedAverage` – svertinis trijų mėnesių vidurkis.
- `LinearRegression` – tiesinė regresija.
- Medianos algoritmas – papildinys.

Algoritmai saugomi `STRATEGIES` registre, o jų pavadinimai – `LABELS`.

Pagrindinė analizės funkcija algoritmą iškviečia taip:

```python
prediction = max(0, STRATEGIES[selected].predict(values[-3:]))
```

Analizės moduliui nereikia žinoti pasirinkto algoritmo vidinės
realizacijos.

Šis sprendimas leidžia išvengti daugybės `if/else` sąlygų,
atskirai testuoti algoritmus ir pridėti naujus metodus nekeičiant
pagrindinės analizės logikos.

Taikomi principai:

- Abstrakcija – bendra `ForecastStrategy` klasė.
- Paveldėjimas – algoritmai paveldi bendrą klasę.
- Polimorfizmas – skirtingos `predict()` realizacijos.
- Open/Closed – naujų algoritmų pridėjimas nekeičiant esamų.
- Single Responsibility – kiekviena klasė atsakinga už savo algoritmą.
- DRY – bendrų funkcijų pakartotinis naudojimas.

Kodo vietos:

- [forecast.py](../backend/forecast.py)
- [analysis.py](../backend/analysis.py)

### Nedidelis pakeitimas ir testas

Norint suteikti didesnę svarbą naujausio mėnesio išlaidoms,
galima pakeisti svertinio vidurkio algoritmo svorius.

Dabartiniai svoriai: `(0.2, 0.3, 0.5)`.

Siūlomi svoriai: `(0.1, 0.3, 0.6)`.

Pakeitimo vieta: `forecast.py`, `WeightedAverage.predict()`.

Testo įvestis: `[100, 200, 300]`.

Dabartinis rezultatas:

100 × 0,2 + 200 × 0,3 + 300 × 0,5 = 230 EUR.

Laukiamas rezultatas po pakeitimo:

100 × 0,1 + 200 × 0,3 + 300 × 0,6 = 250 EUR.

Pakeitimui nereikėtų keisti API, duomenų bazės ar kitų algoritmų.

Tai galimo pakeitimo scenarijus. Galutinėje sistemoje palikti
originalūs svoriai.

### Funkcionalumo testavimas

II etapo testai išsaugoti ir papildyti III etapo testais.

```bash
python -m unittest discover -s tests -v
```

Paskutinio atlikto bandymo rezultatas – 32 sėkmingi testai.

Testai tikrina pagrindines analizės funkcijas, prognozavimą,
duomenų validavimą, naudotojų teises ir klientų izoliaciją.

- [Testų katalogas](../tests/)
- [Pagrindiniai testai](../tests/test_hela.py)
- [III etapo testai](../tests/test_stage3.py)
- [Kokybės testai](../tests/test_quality.py)
- [Testų rezultatai](tests-result.txt)

## 4. Pagrindinis kokybės atributas - našumas

I etape pasirinktas pagrindinis kokybės atributas - našumas.

Naudotojui svarbu greitai gauti finansų analizės rezultatus,
net kai duomenų bazėje sukaupta daug išlaidų.

Sėkmės kriterijus: 5000 išlaidų įrašų analizė turi būti
atlikta greičiau nei per 1000 ms.

### Įgyvendinti sprendimai

- Išlaidų grupavimas naudojant `defaultdict`.
- Efektyvus sumų kaupimas pagal kategorijas ir mėnesius.
- Užklausų filtravimas pagal `client_id`.
- Duomenų bazės indeksas `idx_expenses_client_date`.
- Bendrų analizės funkcijų pakartotinis naudojimas.

Kodo vietos:

- [analysis.py](../backend/analysis.py)
- [database.py](../backend/database.py)

### Pakartojamas bandymas

```bash
python benchmark.py
```

Bandymo aplinka:

- Operacinė sistema - Windows 11.
- Python versija - 3.14.3.
- Duomenų bazė - SQLite.
- API testavimas - FastAPI TestClient.
- Šeimos A įrašų skaičius - 5000.
- Šeimos B įrašų skaičius - 100.
- Atlikti penki analizės API matavimai.
- Tinklo vėlavimas neįtrauktas.

### Faktiniai rezultatai

| Bandymas | Trukmė |
|---|---:|
| 1 | 22,38 ms |
| 2 | 26,16 ms |
| 3 | 19,34 ms |
| 4 | 18,95 ms |
| 5 | 19,05 ms |
| Vidurkis | 21,17 ms |
| Maksimumas | 26,16 ms |

| Sėkmės kriterijus | Faktinis rezultatas | Išvada |
|---|---|---|
| 5000 įrašų analizė per mažiau nei 1000 ms | Maks. 26,16 ms | PASS |
| Teisingas analizės rezultatas | Patikrintas | PASS |
| Klientų duomenų izoliacija | Patikrinta | PASS |

Pagrindinis kokybės atributas pasiektas.

Bandymas nevertina interneto vėlavimo ar didelio vienalaikių
naudotojų skaičiaus. Atskirai indekso įtaka nematuota.

Įrodymai:

- [benchmark.py](../benchmark.py)
- [Našumo rezultatai](benchmark-result.txt)

## 5. SaaS veikimas ir paleidimas

### Prisijungimas

Sistema naudoja JWT autentifikaciją.

Slaptažodžiai saugomi naudojant PBKDF2-HMAC-SHA256 algoritmą,
atsitiktinį salt ir 600 000 iteracijų.

Prisijungus sukuriamas JWT, galiojantis dvi valandas.

Kiekvienoje apsaugotoje API užklausoje serveris patikrina JWT
ir pagal naudotojo ID gauna jo duomenis iš SQLite.

Kodo vietos:

- `security.py`: `hash_password()`, `verify_password()`,
  `create_token()` ir `decode_token()`.
- `main.py`: `login()` ir `current_user()`.

### Klientų izoliacija

Sistema aptarnauja dvi demonstracines šeimas.

| Šeima | Administratorius | Narys |
|---|---|---|
| A | admin_a | member_a |
| B | admin_b | member_b |

Kiekvienas naudotojas turi `client_id`, nurodantį jo šeimą.

Serveryje naudojama funkcija `check_client()`:

```python
def check_client(user, client_id):
    if user["client_id"] != client_id:
        raise HTTPException(403, "Prieiga draudžiama")
```

Duomenų bazės skaitymo ir keitimo operacijos ribojamos pagal
kliento identifikatorių. Redagavimo ir trynimo operacijose
tikrinamas ir išlaidos identifikatorius.

Šeimos A naudotojui bandant pasiekti šeimos B duomenis
grąžinama HTTP 403 klaida.

Našumo bandymo metu klientų duomenų izoliacijos patikra
buvo sėkminga.

Papildomas demonstravimo scenarijus:

| Veiksmas su admin_a | Laukiamas rezultatas |
|---|---|
| GET /expenses/1 | 200 – leidžiama |
| GET /expenses/2 | 403 – draudžiama |
| POST /expense su client_id=2 | 403 – draudžiama |
| PUT kitos šeimos išlaidą su client_id=2 | 403 – draudžiama |
| PUT kitos šeimos išlaidą su client_id=1 | 404 – išlaida nerasta |

Paskutinio scenarijaus apsauga realizuojama duomenų bazės
užklausoje tikrinant išlaidos ID ir kliento ID.

Kodo vietos:

- [main.py](../backend/main.py)
- [database.py](../backend/database.py)
- [test_stage3.py](../tests/test_stage3.py)

### Naudotojų rolės

| Veiksmas | Administratorius | Narys |
|---|---|---|
| Peržiūrėti savo šeimos išlaidas | Taip | Taip |
| Pridėti išlaidą | Taip | Taip |
| Redaguoti išlaidą | Taip | Taip |
| Ištrinti išlaidą | Taip | Ne |
| Keisti šeimos nustatymus | Taip | Ne |
| Pasiekti kitos šeimos duomenis | Ne | Ne |

Administratoriaus teisės tikrinamos `admin_only()` funkcijoje.

```python
def admin_only(user=Depends(current_user)):
    if user["role"] != "admin":
        raise HTTPException(403, "Reikalingos administratoriaus teisės")
    return user
```

Rankinio testavimo metu administratorius galėjo keisti
nustatymus, o paprastam šeimos nariui šis veiksmas neleidžiamas.

### Individuali kliento konfigūracija

Kiekviena šeima turi atskirus nustatymus:

- Mėnesio biudžetą.
- Prognozavimo metodą.
- Anomalijų jautrumo koeficientą.

Nustatymai saugomi `client_settings` lentelėje pagal `client_id`.

Juos gali keisti tik tos šeimos administratorius.

Pavyzdinis demonstravimo scenarijus:

| Nustatymas | Šeima A | Šeima B |
|---|---|---|
| Biudžetas | 400 EUR | 700 EUR |
| Prognozavimo metodas | Mediana | Paprastas vidurkis |

Pakeitus šeimos A nustatymus, šeimos B nustatymai turi likti
nepakitę. Tai leidžia patikrinti konfigūracijos izoliaciją.

Kodo vietos:

- `main.py`: `read_settings()` ir `change_settings()`.
- `database.py`: `get_settings()` ir `update_settings()`.

### Stateless API

Serveris nesaugo naudotojo sesijos savo proceso atmintyje.

Pavyzdžiui, GET `/forecast/1` užklausos metu:

1. Iš HTTP antraštės gaunamas JWT.
2. JWT patikrinamas ir gaunamas naudotojo ID.
3. Naudotojo duomenys gaunami iš SQLite.
4. Patikrinama teisė pasiekti šeimos duomenis.
5. Iš SQLite gaunamos išlaidos ir nustatymai.
6. Apskaičiuojama prognozė.

Užklausai apdoroti nereikia ankstesnės užklausos būsenos.
Kitas serverio procesas, turintis tą patį JWT raktą,
konfigūraciją ir prieigą prie tos pačios duomenų bazės,
galėtų apdoroti užklausą.

### Vietinis paleidimas naudojant Docker

Pradinis aplinkos paruošimas:

```bash
python setup_env.py
```

Sistema paleidžiama viena komanda:

```bash
docker compose up --build -d
```

Naudotojo sąsaja:

http://127.0.0.1:8000/app

API dokumentacija:

http://127.0.0.1:8000/docs

Konfigūracija perduodama per `.env` failą naudojant
`env_file` parametrą Docker Compose konfigūracijoje.

SQLite duomenų bazė saugoma `/data/hela.db` faile,
naudojant `hela_data` Docker Volume.

Rankinio bandymo metu pridėta 12,34 EUR išlaida.
Pašalinus ir iš naujo sukūrus konteinerį, išlaida išliko,
o bendra suma liko 62,34 EUR.

Rezultatas – PASS.

Susiję failai:

- [Dockerfile](../Dockerfile)
- [compose.yaml](../compose.yaml)
- [setup_env.py](../setup_env.py)
- [README.md](../README.md)

## 6. Architektūros pokyčiai nuo I etapo

Pradinis projektas – I etapo HELA projektavimo dokumentas.

Kuriant sistemą pradinis projektavimo planas buvo koreguojamas
atsižvelgiant į sistemos sudėtingumą, testuojamumą ir
III etapo reikalavimus.

| I etapo planas | Galutinis sprendimas | Pakeitimo priežastis ir pasekmė |
|---|---|---|
| React | HTML, CSS, JavaScript | Sistemos apimčiai nereikėjo papildomo karkaso. Sumažintas priklausomybių kiekis. |
| Python API | FastAPI | Supaprastintas REST API kūrimas, validavimas ir dokumentacija. |
| PostgreSQL arba SQLite | SQLite | Nedideliam projektui nereikia atskiro DB serverio. |
| OpenAI API integracija | Matematiniai algoritmai | Pakartojami rezultatai, paprastesnis testavimas ir nepriklausomybė nuo išorinių paslaugų. |
| Prognozė = vidurkis × 1,05 | Keturi prognozavimo algoritmai | Galimybė pasirinkti skirtingus metodus pagal išlaidų istoriją. |
| Fiksuota prognozavimo formulė | Strategy šablonas | Algoritmų realizacijos atskirtos nuo pagrindinės analizės. |
| Vienas prognozavimo metodas | Automatinis pasirinkimas pagal MAE | Metodas gali būti parenkamas pagal istorinių prognozių paklaidas. |
| Bent trijų mėnesių duomenys | Trys nuoseklūs užbaigti mėnesiai | Prognozavimui nenaudojami nepasibaigę mėnesiai ir nenagrinėjamos istorijos spragos kaip nuoseklūs duomenys. |
| Anomalijos pagal kategorijos vidurkį × 1,4 | Mėnesinių išlaidų mediana ir MAD | Sumažinta ekstremalių istorinių reikšmių įtaka. |
| Paprastas išlaidų registravimas | CRUD operacijos | Galima peržiūrėti, redaguoti ir trinti išlaidas. |
| Vieno naudotojo sistema | SaaS kelioms šeimoms | Įgyvendinti III etapo reikalavimai ir klientų izoliacija. |
| Nenumatytos rolės | Administratorius ir narys | Serverio pusėje kontroliuojamos naudotojų teisės. |
| Nenumatyta autentifikacija | JWT ir PBKDF2 | Apsaugota prieiga prie šeimų finansinių duomenų. |
| Bendri analizės nustatymai | Individualūs šeimų nustatymai | Kiekviena šeima gali pasirinkti savo algoritmą, biudžetą ir jautrumą. |
| Bendras biudžeto planavimo tikslas | Biudžeto analizė | Apskaičiuojamas prognozuojamas likutis, viršijimas ir panaudojimo procentas. |
| Paprastas įvesties tikrinimas | Pydantic validavimas | Netinkami duomenys atmetami serverio pusėje. |
| Paprastas rezultatų rodymas | Finansų suvestinė ir grafikai | Patogesnis išlaidų istorijos ir kategorijų rezultatų peržiūrėjimas. |
| Vietinis paleidimas | Docker Compose | Atkuriama sistemos aplinka ir nuolatinis duomenų saugojimas. |
| Našumas | Našumas ir plečiamumas | Išlaikytas pradinis atributas ir papildomai įgyvendinta plečiama algoritmų architektūra. |
| Planuojamas testavimas | 32 automatiniai testai | Patikrintos pagrindinės funkcijos, teisės ir sistemos elgesys. |

### Pagrindinio kokybės atributo pokytis

I etape pasirinktas našumas nebuvo pakeistas.

Pradinis tikslas – 5000 įrašų analizė greičiau nei per
vieną sekundę – išlaikytas.

Galutinės sistemos maksimalus išmatuotas analizės laikas
yra 26,16 ms.

Papildomai pasirinktas antras kokybės atributas – plečiamumas.

### AI integracijos atsisakymo priežastis

I etape buvo planuojama OpenAI API integracija finansinėms
prognozėms ir rekomendacijoms generuoti.

Realizacijos metu šio sprendimo atsisakyta, nes pagrindinėms
sistemos funkcijoms pakanka matematinių ir statistinių algoritmų.

Pasirinktas sprendimas leidžia:

- Gauti pakartojamus prognozavimo rezultatus.
- Paprasčiau testuoti algoritmus.
- Nepriklausyti nuo išorinių AI paslaugų.
- Išvengti papildomų API naudojimo sąnaudų.
- Nesiųsti finansinių duomenų išorinei AI paslaugai.

Vietoje AI integracijos daugiau dėmesio skirta našumui,
testavimui ir plečiamumui.

### Architektūrinių sprendimų kompromisai

- SQLite palengvina paleidimą, tačiau riboja didelio kiekio
  vienalaikių rašymo operacijų mastelį.
- JavaScript be karkaso sumažina priklausomybių kiekį,
  tačiau didėjant sistemai UI kodą gali būti sunkiau prižiūrėti.
- Matematiniai algoritmai neatsižvelgia į visus išorinius
  ekonominius veiksnius ir sezoniškumą.
- Strategy ir papildinių architektūra padidina pradinį
  kodo sudėtingumą, tačiau palengvina plėtrą.
- JWT autentifikacija neturi atskiro žetonų atšaukimo mechanizmo.
- Pinigų sumavimui naudojamas Decimal, tačiau SQLite
  piniginės reikšmės saugomos REAL tipu.
- Anomalijų aptikimas naudoja iki šešių ankstesnių mėnesių,
  kuriuose yra įrašų, tačiau netikrina jų nuoseklumo.

## 7. AI panaudojimas

ChatGPT naudotas kaip pagalbinė priemonė kuriant,
analizuojant ir tobulinant sistemą.

| Įrankis ir užduotis | Kas sugeneruota ir panaudota | Kas atmesta arba perrašyta | Kaip patikrinta |
|---|---|---|---|
| ChatGPT – programavimas | API, analizės, autentifikacijos ir prognozavimo kodo pasiūlymai | Atsisakyta viso projekto perrašymo, pakeitimai integruoti į esamą kodą | Automatiniai testai ir rankinis testavimas |
| ChatGPT – architektūra | Strategy ir papildinių registravimo sprendimai | Sprendimai supaprastinti pagal projekto apimtį | Medianos papildinio bandymas |
| ChatGPT – testavimas | Funkcionalumo, našumo ir plečiamumo testų kodas | Testai pritaikyti esamai projekto struktūrai | 32 sėkmingi testai, benchmark ir plečiamumo rezultatai |
| ChatGPT – frontend | HTML, CSS ir JavaScript pasiūlymai | Sąsaja koreguota pagal sistemos funkcionalumą | Rankinis naudojimas naršyklėje |
| ChatGPT – dokumentacija | README ir architektūros dokumento tekstas | Tekstas koreguotas pagal faktinę realizaciją | Palyginimas su kodu, reikalavimais ir testų rezultatais |

### AI kaip sistemos funkcija

AI nėra veikiančios sistemos funkcionalumo dalis.

Sistema nesiunčia užklausų į OpenAI API ir nenaudoja AI
finansinėms prognozėms generuoti.

Prognozės ir anomalijos apskaičiuojamos deterministiniais
matematiniais bei statistiniais algoritmais.

## 8. Papildomų balų įrodymas – plečiamumas

### Kokybės atributas

Papildomas kokybės atributas – plečiamumas.

Jis svarbus, nes ateityje sistemą gali reikėti papildyti
naujais prognozavimo algoritmais.

### Sėkmės kriterijus

Pridėti naują prognozavimo algoritmą nekeičiant esamų
sistemos realizacijos failų ir išlaikant ankstesnį funkcionalumą.

### Įgyvendintas sprendimas

- Abstrakti `ForecastStrategy` klasė.
- Bendras `predict()` metodas.
- Algoritmų registras `STRATEGIES`.
- Registravimo funkcija `register_method()`.
- Automatinis papildinių užkrovimas `load_plugins()`.
- Dinaminis metodų sąrašas `available_methods()`.
- Dinaminis metodų validavimas `schemas.py`.

Naujas algoritmas pridedamas sukuriant Python failą
`forecast_plugins` kataloge.

Plečiamumo demonstracijai realizuotas medianos algoritmas:

[median_method.py](../backend/forecast_plugins/median_method.py)

### Pakartojamas bandymas

```bash
python verify_extensibility.py
```

Bandymo eiga:

1. Patikrinama pradinė sistema be medianos papildinio.
2. Užfiksuojamos esamų realizacijos failų kontrolinės sumos.
3. Pridedamas medianos algoritmo failas.
4. Patikrinamas naujo algoritmo registravimas.
5. Patikrinamas prognozavimo algoritmo veikimas.
6. Patikrinama klientų izoliacija.
7. Palyginamos esamų failų kontrolinės sumos.
8. Paleidžiami automatiniai testai.

### Faktinis rezultatas

| Sėkmės kriterijus | Faktinis rezultatas |
|---|---|
| Pridėtas naujas algoritmas | Mediana |
| Naujų realizacijos failų skaičius | 1 |
| Patikrintų nepakitusių failų skaičius | 16 |
| Pakeisti esami realizacijos failai | 0 |
| Automatiniai testai | 32 sėkmingi |
| Galutinis rezultatas | PASS |

Medianos algoritmo įvesties pavyzdys: `[100, 200, 900]`.

Laukiamas rezultatas – 200 EUR.

Bandymas patvirtina, kad naują algoritmą galima pridėti
nekeičiant pagrindinės analizės funkcijos, API, duomenų
validavimo ar kitų algoritmų realizacijų.

Papildomas kokybės atributas pasiektas.

Įrodymai:

- [verify_extensibility.py](../verify_extensibility.py)
- [test_extensibility.py](../tests/test_extensibility.py)
- [Plečiamumo bandymo rezultatai](extensibility-result.txt)

## 9. Išvada

Galutinė HELA sistema išlaiko I etape numatytą namų išlaidų
analizės ir prognozavimo paskirtį.

Sistema papildyta autentifikacija, naudotojų rolėmis,
šeimų duomenų izoliacija, individualiais nustatymais,
biudžeto analize ir Docker paleidimu.

Pagrindinis našumo atributas pasiektas: 5000 įrašų analizė
maksimaliai truko 26,16 ms.

Papildomas plečiamumo atributas įrodytas pridedant medianos
algoritmą nekeičiant esamų realizacijos failų.

Paskutinio automatinio testavimo rezultatas – 32 sėkmingi testai.
