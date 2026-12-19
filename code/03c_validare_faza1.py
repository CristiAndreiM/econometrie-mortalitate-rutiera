from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
XLS = ROOT / "data" / "clean" / "date_proiect.xlsx"
CHECK = ROOT / "output" / "checks"
CHECK.mkdir(parents=True, exist_ok=True)

x = pd.read_excel(XLS, sheet_name=None)
c, p = x["cross_section_2024"], x["panel_2013_2024"]
cm = c[c["in_model"] == 1]
pm = p[p["in_model"] == 1]
VAR = ["decese_mil", "pib_loc_eur", "autoturisme_1000", "densitate"]

# regiuni prezente si in cross-section (in model), si in panelul echilibrat (in model)
comune = set(cm["geo"]) & set(pm["geo"])
for nume in ("cross_section_2024", "panel_2013_2024"):
    x[nume]["in_ambele"] = x[nume]["geo"].isin(comune).astype(int)
with pd.ExcelWriter(XLS) as xw:
    for nume, d in x.items():
        d.to_excel(xw, sheet_name=nume, index=False)

ani = sorted(p["an"].unique())
echilibrat = pm.groupby("geo")["an"].nunique().eq(len(ani)).all()
teste = [
    ("An cross-section = 2024 sau 2025", set(c["an"]) <= {2024, 2025}),
    ("Cross-section: minim 80 regiuni in model", len(cm) >= 80),
    ("Cross-section: fara valori lipsa la variabilele de baza", cm[VAR].isna().sum().sum() == 0),
    ("Cross-section: fara dubluri de regiune", not c["geo"].duplicated().any()),
    ("Panel: format long (geo, an) fara dubluri", not p.duplicated(["geo", "an"]).any()),
    ("Panel: echilibrat (toate regiunile au toti anii)", echilibrat),
    ("Panel: ani 2013-2024", ani == list(range(2013, 2025))),
    ("Foaia regiuni_excluse exista", "regiuni_excluse" in x),
    ("Foaia regiuni_pierdute exista", "regiuni_pierdute" in x),
    ("Autostrazi adaugate (optional)", "autostrazi_km" in c.columns),
]
rap = [("[OK]    " if ok else "[LIPSA] ") + nume for nume, ok in teste]
rap += ["", f"Regiuni cross-section in model: {len(cm)} | panel in model: {pm['geo'].nunique()} | comune: {len(comune)}",
        f"Tari in cross-section (in model): {cm['tara'].nunique()}"]
if "autostrazi_km" in c.columns:
    rap.append(f"Regiuni cu autostrazi_km in cross-section (in model): {int(cm['autostrazi_km'].notna().sum())}/{len(cm)}")
txt = "\n".join(rap)
print(txt)
(CHECK / "check_03c_validare_faza1.txt").write_text(txt, encoding="utf-8")