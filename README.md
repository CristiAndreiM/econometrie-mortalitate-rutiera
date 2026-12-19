# Mortalitate rutieră în regiunile UE – Faza 1 (date)

**Ce face proiectul:** vrem să vedem de ce unele regiuni europene au mai multe decese în
accidente rutiere decât altele. Faza 1 doar pregătește datele; analiza vine după.

**Datele:** de pe Eurostat, pe regiuni (NUTS2), pentru 25 de țări UE.
Cross-section (un singur an, 2024): 199 de regiuni. Panel (aceleași regiuni, 2013–2024): 182.
Fișierul final de date: `data/clean/date_proiect.xlsx`.

**Cum rulezi (PowerShell, din folderul proiectului):**
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe code/01_download.py
.\.venv\Scripts\python.exe code/01b_download_extra.py
.\.venv\Scripts\python.exe code/02_clean_merge.py
.\.venv\Scripts\python.exe code/03_finalize.py
.\.venv\Scripts\python.exe code/03a_add_motorways.py
.\.venv\Scripts\python.exe code/03b_regiuni_pierdute.py
.\.venv\Scripts\python.exe code/03c_validare_faza1.py
```
Ordinea contează. Ultimul script verifică dacă totul e în regulă.

**De știut:**
- Regiunile lipsă (Grecia, Portugalia, o mare parte din Franța) nu au date complete în Eurostat. Lista și motivele sunt în foaia `regiuni_pierdute`.
- 5 regiuni au fost scoase din analiză pentru că datele lor sunt neobișnuite (foaia `regiuni_excluse`).
- Autostrăzile lipsesc pentru Germania (aproape toată), Danemarca și alte câteva, deci le folosim doar ca verificare suplimentară.

**La predare:** pune declarația despre AI pe prima pagină din Word (altfel proiectul e respins).