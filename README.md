
# HELA – III etapas

Namų išlaidų analizės ir prognozavimo sistema.

Sistema leidžia registruoti šeimos išlaidas, analizuoti
jų istoriją, prognozuoti mėnesio išlaidas, aptikti anomalijas
ir planuoti biudžetą.

Technologijos: Python, FastAPI, SQLite, HTML, CSS,
JavaScript ir Docker.

## 1. Projekto paruošimas

Atsisiųskite projektą:

```powershell
git clone https://github.com/Klemensas220/HELA.git
cd HELA
```

Sukurkite Python virtualią aplinką ir įdiekite bibliotekas:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe setup_env.py
```

Skriptas `setup_env.py` sukuria `.env` failą su JWT
raktu ir demonstracinių paskyrų slaptažodžiu.

Jeigu `.env` jau egzistuoja, jis nėra perrašomas.

Slaptažodis nurodytas `HELA_DEMO_PASSWORD` kintamajame.
Jis naudojamas kuriant naujas demonstracines paskyras.

`.env` failas neturi būti keliamas į GitHub.

## 2. Sistemos paleidimas

### Paleidimas su Docker

Įdiekite ir paleiskite Docker Desktop su Linux konteineriais.
Atlikę pradinį projekto paruošimą, projekto šaknyje vykdykite:

```powershell
docker compose up --build -d
```

Svetainė: http://127.0.0.1:8000/app

API dokumentacija: http://127.0.0.1:8000/docs

Konteinerio būsenos patikrinimas:

```powershell
docker compose ps
docker compose logs --tail=50
```

Sistemos sustabdymas:

```powershell
docker compose down
```

Docker naudoja Python 3.13 aplinką. Konfigūracija
perduodama iš `.env` failo, o duomenų bazė saugoma
atskirame `hela_data` tome.

Nenaudokite `docker compose down -v`, jeigu norite
išsaugoti duomenų bazę.

### Paleidimas be Docker

Programavimo ir testavimo metu galima naudoti:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --env-file .env
```

Vietinis ir Docker serveriai neturi veikti vienu metu
tame pačiame 8000 prievade.

Vietinė ir Docker duomenų bazės yra atskiros.

## 3. Demonstracinės paskyros

| Naudotojas | Šeima | Rolė |
|---|---|---|
| admin_a | A | admin |
| member_a | A | member |
| admin_b | B | admin |
| member_b | B | member |

Visų naujai sukurtų demonstracinių paskyrų slaptažodis
nurodytas `.env` faile.

Administratorius gali registruoti, redaguoti ir trinti
išlaidas bei keisti šeimos nustatymus.

Šeimos narys gali registruoti ir redaguoti išlaidas,
tačiau negali jų trinti arba keisti šeimos nustatymų.

Kiekvienas naudotojas gali pasiekti tik savo šeimos duomenis.

### Demonstraciniai duomenys

Vietiniam paleidimui:

```powershell
.\.venv\Scripts\python.exe seed_demo.py
```

Docker aplinkai:

```powershell
docker compose exec hela python seed_demo.py
```

Skriptas užpildo tuščias šeimas sintetiniais duomenimis.
Jau išlaidų turinčios šeimos nėra perrašomos.

## 4. Sistemos funkcionalumas

- Prisijungimas naudojant JWT autentifikaciją.
- Šeimų duomenų izoliacija.
- Administratoriaus ir šeimos nario rolės.
- Išlaidų pridėjimas, redagavimas ir trynimas.
- Išlaidų paieška ir filtravimas pagal kategoriją.
- Bendros ir mėnesinės išlaidų suvestinės.
- Išlaidų grafikai pagal mėnesius ir kategorijas.
- Mėnesio išlaidų prognozavimas.
- Prognozavimo algoritmų palyginimas pagal MAE.
- Automatinis prognozavimo metodo pasirinkimas.
- Neįprastų išlaidų aptikimas.
- Šeimos biudžeto analizė.
- Individualūs šeimos nustatymai.
- Mobiliesiems ekranams pritaikyta interneto sąsaja.

## 5. Prognozavimo algoritmai

Sistema palaiko keturis prognozavimo algoritmus:

1. Paprastas trijų mėnesių vidurkis.
2. Svertinis trijų mėnesių vidurkis.
3. Tiesinė regresija.
4. Trijų mėnesių mediana.

Automatinis režimas pasirenka mažiausią istorinę
MAE paklaidą turintį algoritmą, kai pakanka duomenų.

Prognozei reikalingi bent trys iš eilės einantys
užbaigti mėnesiai.

Algoritmų istoriniam palyginimui reikia bent šešių
iš eilės einančių užbaigtų mėnesių.

Dabartinis nepabaigtas mėnuo ir ateities duomenys
prognozavimui nenaudojami.

Trūkstami mėnesiai nėra laikomi nulinėmis išlaidomis.

## 6. Pagrindinis demonstravimo scenarijus

1. Prisijunkite su `admin_a`.
2. Peržiūrėkite finansų suvestinę ir grafikus.
3. Pridėkite naują išlaidą ir pakeiskite jos sumą.
4. Patikrinkite paiešką ir kategorijų filtravimą.
5. Pasirinkite prognozavimo metodą.
6. Pakeiskite mėnesio biudžetą.
7. Peržiūrėkite biudžeto likutį ir galimą viršijimą.
8. Palyginkite algoritmų MAE paklaidas.
9. Prisijunkite su `member_a` ir patikrinkite teises.
10. Prisijunkite su `admin_b` ir patikrinkite duomenų izoliaciją.

## 7. Automatiniai testai

Testų paleidimas:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Paskutinio užfiksuoto testavimo rezultatas:
32 sėkmingai įvykdyti testai.

Tikrinama verslo logika, prognozavimas, validavimas,
autentifikacija, naudotojų teisės, šeimų izoliacija
ir plečiamumas.

Testai naudoja laikiną duomenų bazę ir nekeičia
naudotojo išlaidų.

## 8. Pagrindinis kokybės atributas – našumas

Reikalavimas: 5000 išlaidų įrašų analizė turi
būti atlikta greičiau nei per 1 sekundę.

Našumo testas:

```powershell
.\.venv\Scripts\python.exe benchmark.py
```

Matavimas atliktas naudojant autentifikuotą analizės
API užklausą per FastAPI TestClient ir SQLite.

Testuojama 5000 vienos šeimos įrašų ir 100 kitos
šeimos įrašų, tikrinant duomenų izoliaciją.

### Užfiksuoti rezultatai

Matavimo data: 2026-12-05.

Aplinka: Windows 11, Python 3.14.3.

| Bandymas | Trukmė |
|---|---:|
| 1 | 22,38 ms |
| 2 | 26,16 ms |
| 3 | 19,34 ms |
| 4 | 18,95 ms |
| 5 | 19,05 ms |
| Vidurkis | 21,17 ms |
| Maksimali trukmė | 26,16 ms |
| Reikalavimas | 1000 ms |

Visi penki bandymai atitiko nustatytą reikalavimą.

Matavimas neapima realaus tinklo, naršyklės
atvaizdavimo ir debesijos infrastruktūros.

Rezultatai saugomi `docs/benchmark-result.txt`.

## 9. Papildomas kokybės atributas – plečiamumas

Prognozavimo algoritmams naudojamas Strategy
projektavimo šablonas ir papildinių registras.

Naujas algoritmas gali būti pridėtas sukuriant
papildomą Python modulį `backend/forecast_plugins/`
kataloge ir užregistruojant algoritmą.

Papildiniai užkraunami automatiškai.

Frontend prognozavimo metodų sąrašą gauna
iš `/forecast-methods` API.

Plečiamumas praktiškai patikrintas pridedant
trijų mėnesių medianos algoritmą.

Plečiamumo patikrinimas:

```powershell
.\.venv\Scripts\python.exe verify_extensibility.py
```

Bandymas tikrina, ar galima pridėti algoritmą
nekeičiant esamų sistemos kodo failų ir ar
po pakeitimo sėkmingai veikia automatiniai testai.

Rezultatai saugomi `docs/extensibility-result.txt`.

## 10. Docker testavimo rezultatai

Testavimo data: 2026-12-05.

Atlikti praktiniai bandymai:

| Bandymas | Rezultatas |
|---|---|
| Docker atvaizdo surinkimas | PASS |
| Konteinerio paleidimas | PASS |
| FastAPI inicializacija | PASS |
| Frontend pasiekiamumas | PASS |
| Prisijungimas | PASS |
| Išlaidos pridėjimas | PASS |
| Konteinerio pašalinimas ir perkūrimas | PASS |
| Duomenų išlikimas | PASS |

Duomenų išlikimui patikrinti pridėta 12,34 EUR
testinė išlaida.

Bendra išlaidų suma prieš konteinerio pašalinimą
buvo 62,34 EUR.

Pašalinus konteinerį su `docker compose down`
ir paleidus iš naujo, išlaidų suma išliko 62,34 EUR,
o testinė išlaida nebuvo prarasta.

## 11. Projekto struktūra

```text
HELA/
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── security.py
│   ├── schemas.py
│   ├── analysis.py
│   ├── forecast.py
│   └── forecast_plugins/
├── frontend/
│   ├── index.html
│   ├── style.css
│   ├── script.js
│   └── charts.js
├── tests/
├── docs/
├── benchmark.py
├── verify_extensibility.py
├── seed_demo.py
├── setup_env.py
├── requirements.txt
├── Dockerfile
├── compose.yaml
└── README.md
```

Architektūros dokumentacija:
[ARCHITECTURE.md](docs/ARCHITECTURE.md).

## 12. API

| Metodas | Kelias | Teisės |
|---|---|---|
| POST | /login | Vieša |
| GET | /me | Prisijungęs |
| GET | /clients | Prisijungęs |
| GET | /forecast-methods | Prisijungęs |
| GET | /expenses/{client_id} | Savo šeima |
| POST | /expense | Savo šeima |
| PUT | /expenses/{expense_id} | Savo šeima |
| DELETE | /expenses/{expense_id}?client_id=1 | Administratorius |
| GET | /analysis/{client_id} | Savo šeima |
| GET | /forecast/{client_id} | Savo šeima |
| GET | /anomalies/{client_id} | Savo šeima |
| GET | /budget/{client_id} | Savo šeima |
| GET | /settings/{client_id} | Savo šeima |
| PUT | /settings/{client_id} | Administratorius |

API tikrina naudotojo teises serverio pusėje.

Neautentifikuota užklausa atmetama su HTTP 401.
Neturint reikiamų teisių grąžinamas HTTP 403.

## 13. Sistemos apribojimai

Sistema skirta universitetinei demonstracijai,
o ne produkciniam finansų valdymui.

- Nėra viešos naudotojų registracijos.
- Demonstracinės paskyros turi bendrą slaptažodį.
- Nėra slaptažodžio atkūrimo funkcijos.
- Nėra produkcinio HTTPS diegimo.
- Nėra užklausų dažnio ribojimo.
- JWT laikomas naršyklės atmintyje.
- Nėra JWT atšaukimo iki galiojimo pabaigos.
- SQLite skirtas vienos vietinės paslaugos veikimui.
- Pinigų sumos DB saugomos REAL tipu, todėl produkcijai
  reikėtų tikslesnio pinigų saugojimo modelio.
- Seni ateities įrašai gali likti bendroje suvestinėje,
  tačiau naujų tokių įrašų validavimas neleidžia.
- Prognozės priklauso nuo istorinių duomenų kiekio
  ir negarantuoja faktinių būsimų išlaidų.
- Atskiros Android aplikacijos ir debesijos diegimo nėra.
- Sistemoje nėra integruoto generatyvinio AI modelio.

AI naudojimas projekto rengimo metu turi būti aprašytas
architektūros dokumentacijoje.

