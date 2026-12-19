from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "tran_r_net.csv"
XLS = ROOT / "data" / "clean" / "date_proiect.xlsx"
CHECK = ROOT / "output" / "checks"
CHECK.mkdir(parents=True, exist_ok=True)

if not RAW.exists():
    raise SystemExit("Lipseste data/raw/tran_r_net.csv - ruleaza mai intai code/01b_download_extra.py")

df = pd.read_csv(RAW).rename(columns={"geo\\TIME_PERIOD": "geo"})
ani = [c for c in df.columns if str(c).isdigit()]
ids = [c for c in df.columns if c not in ani and c != "geo"]

masca = df[ids].astype(str).apply(lambda col: col == "MWAY").any(axis=1)
mw = df[masca].copy()
if mw.empty:
    raise SystemExit("Nu exista linii MWAY in tran_r_net. Vezi output/checks/check_01b_extra.txt")
if "unit" in mw.columns:
    unitati = sorted(mw["unit"].astype(str).unique())
    print("Unitati gasite pentru MWAY:", unitati)
    mw = mw[mw["unit"].astype(str) == "KM"] if "KM" in unitati else mw[mw["unit"].astype(str) == unitati[0]]

lung = mw.melt(id_vars="geo", value_vars=ani, var_name="an", value_name="autostrazi_km")
lung["an"] = lung["an"].astype(int)
lung["autostrazi_km"] = pd.to_numeric(lung["autostrazi_km"], errors="coerce")
lung = lung[(lung["geo"].str.len() == 4) & (~lung["geo"].str.endswith("ZZ"))]
lung = lung.dropna(subset=["autostrazi_km"]).drop_duplicates(["geo", "an"])

x = pd.read_excel(XLS, sheet_name=None)
rap = []
for nume in ("cross_section_2024", "panel_2013_2024", "panel_neechilibrat"):
    d = x[nume].drop(columns=["autostrazi_km", "autostrazi_1000km2"], errors="ignore")
    d = d.merge(lung, on=["geo", "an"], how="left")
    suprafata = d["populatie"] / d["densitate"]          # km2
    d["autostrazi_1000km2"] = (d["autostrazi_km"] / suprafata * 1000).round(2)
    x[nume] = d
    lips = d.loc[d["autostrazi_km"].isna(), "geo"].nunique()
    rap.append(f"{nume}: {len(d)} randuri, {lips} regiuni fara autostrazi_km")

with pd.ExcelWriter(XLS) as xw:
    for nume, d in x.items():
        d.to_excel(xw, sheet_name=nume, index=False)

c = x["cross_section_2024"]
fara = c.loc[c["autostrazi_km"].isna(), "geo"].tolist()
rap += ["", f"Cross-section 2024 - regiuni fara valoare autostrazi ({len(fara)}):", ", ".join(fara),
        "", c[["autostrazi_km", "autostrazi_1000km2"]].describe().to_string()]
txt = "\n".join(rap)
print(txt)
(CHECK / "check_03a_motorways.txt").write_text(txt, encoding="utf-8")