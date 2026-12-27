---
title: "Clima locală"
---

# Clima locală

**Echipa:** Echipa 4 — GitNova

## Întrebarea studiului

Exista o tendinta in media anuala a temperaturii si in numarul zilelor tropicale?

## Datele

Analiza folosește înregistrările meteorologice zilnice ale stației **0-20000-0-15014** (Baia Mare), stocate în depozitul echipei ca [`data/0-20000-0-15014.csv`](https://github.com/dariusm2003-abc/dctc-gitnova/blob/main/data/0-20000-0-15014.csv). Setul brut conține **51.000 de înregistrări zilnice** din perioada **1875-01-06 – 2026-11-19**, incluzând temperatura medie (`ta`), minimă (`tn`), maximă (`tx`), precipitațiile, presiunea și vântul. Pentru a evita distorsiunile date de anii incompleți, au fost păstrați doar anii cu cel puțin **330 de zile valide** (**112 ani** între 1897 și 2025 pentru `ta`, respectiv **90 de ani** între 1922 și 2025 pentru `tx`).

## Rezultate

![Evoluția temperaturii medii anuale în Baia Mare (1897–2025)](figura-1.png)

Pe cei 112 ani compleți (1897–2025), temperatura medie anuală din Baia Mare are o valoare medie de **9,77 °C** (deviație standard 1,04 °C) și urmează o tendință liniară crescătoare de **+0,18 °C/deceniu**, între minimul de **7,75 °C** (1902) și maximul de **12,88 °C** (2024). Numărul anual de zile tropicale (`tx >= 30 °C`), calculat pe cei 90 de ani compleți (1922–2025), prezintă o tendință crescătoare de **+0,78 zile/deceniu**, cu o medie de **23,09 zile/an** (deviație standard 14,36 zile/an) și un maxim de **66 de zile** în 2012. În ansamblu, ambii indicatori confirmă o tendință de încălzire locală pe termen lung, pe fondul unor variații interanuale pronunțate.

## Extensia aplicației (`src/clima`)

În paralel cu analiza reproductibilă din notebook și raport, echipa dezvoltă pe ramura de lucru `feature/langraph` o aplicație backend containerizată (FastAPI, Docker Compose, migrații Alembic și agent LangGraph cu unelte climatice și suport multi-provider LLM) pentru interogarea datelor meteorologice și a tendințelor în limbaj natural.

## Materiale

- [Raportul proiectului (PDF)](https://github.com/dariusm2003-abc/dctc-gitnova/blob/main/report/raport.pdf)
- [Notebook-ul de analiză (Open in Colab)](https://colab.research.google.com/github/dariusm2003-abc/dctc-gitnova/blob/main/notebooks/analiza.ipynb)
- [Depozitul GitHub (cod, date, documentație)](https://github.com/dariusm2003-abc/dctc-gitnova)

## Contribuții

### Marchis Darius
De completat de autor.

### Maryna Ivan
M-am ocupat de notebook-ul de explorare (`notebooks/ShupoShupoShrimp-explorare.ipynb`) și de notebook-ul final al echipei (`notebooks/analiza.ipynb`), definind curățarea datelor zilnice, filtrul de acoperire anuală (minim 330 de zile valide), formulele, statisticile descriptive și generarea celor trei figuri din `report/figures/`. Am pregătit de asemenea pagina proiectului din `docs/` (`_config.yml`, `index.md`, `figura-1.png`) și lucrez la extensia aplicației backend `src/clima` (API FastAPI, strat de date și agent LangGraph pentru interogarea datelor climatice).

### Rajna Mihai
De completat de autor.

### Sabou Oana
De completat de autor.
