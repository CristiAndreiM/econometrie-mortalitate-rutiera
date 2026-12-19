from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
f = ROOT / "data" / "clean" / "date_proiect.xlsx"

# regiuni excluse din model: valori aberante / neraportate corect / teritorii de peste mari
EXCLUSE = {
    "ITC2": "autoturisme/1000 loc. = 1936 (probabil efect de inmatriculare, leasing)",
    "ITH2": "autoturisme/1000 loc. = 1610 (idem)",
    "FI20": "0 decese (regiune foarte mica, insulara) - problema pentru log",
    "FRY3": "teritoriu francez de peste mari (Guyana), neomogen cu restul",
    "FRY5": "teritoriu francez de peste mari (Mayotte), neomogen cu restul",
}

sheets = pd.read_excel(f, sheet_name=None)
for nume, d in sheets.items():
    if "geo" in d.columns:
        d["in_model"] = (~d["geo"].isin(EXCLUSE)).astype(int)

nota = pd.DataFrame({"geo": list(EXCLUSE), "motiv_excludere": list(EXCLUSE.values())})
sheets["regiuni_excluse"] = nota

with pd.ExcelWriter(f) as xw:
    for nume, d in sheets.items():
        d.to_excel(xw, sheet_name=nume, index=False)

c = sheets["cross_section_2024"]
print("Cross-section: total", len(c), "| in model", int(c["in_model"].sum()))
p = sheets["panel_2013_2024"]
print("Panel echilibrat: regiuni in model", p.loc[p["in_model"] == 1, "geo"].nunique())