from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"
CLEAN.mkdir(parents=True, exist_ok=True)
CHECK = ROOT / "output" / "checks"
CHECK.mkdir(parents=True, exist_ok=True)

UE27 = ["AT","BE","BG","CY","CZ","DE","DK","EE","EL","ES","FI","FR","HR","HU",
        "IE","IT","LT","LU","LV","MT","NL","PL","PT","RO","SE","SI","SK"]
EST = ["BG","CZ","EE","HR","HU","LT","LV","PL","RO","SI","SK"]
# regiuni NUTS2 care contin capitala (DE VERIFICAT manual in nomenclatorul NUTS 2021)
CAPITALE = ["AT13","BE10","BG41","CY00","CZ01","DE30","DK01","EE00","EL30","ES30",
            "FI1B","FR10","HR05","HU11","IE06","ITI4","LT01","LU00","LV00","MT00",
            "NL32","PL91","PT17","RO32","SE11","SI04","SK01"]

def incarca(nume, filtre, col):
    df = pd.read_csv(RAW / f"{nume}.csv")
    df = df.rename(columns={"geo\\TIME_PERIOD": "geo"})
    for k, v in filtre.items():
        df = df[df[k] == v]
    ani = [c for c in df.columns if c.isdigit()]
    lung = df.melt(id_vars="geo", value_vars=ani, var_name="an", value_name=col)
    lung["an"] = lung["an"].astype(int)
    lung[col] = pd.to_numeric(lung[col], errors="coerce")
    lung = lung[(lung["geo"].str.len() == 4) & (~lung["geo"].str.endswith("ZZ"))]
    return lung.dropna(subset=[col])[["geo", "an", col]]

y   = incarca("tran_r_acci", {"victim": "KIL", "unit": "P_MHAB"}, "decese_mil")
pib = incarca("nama_10r_2gdp", {"unit": "EUR_HAB"}, "pib_loc_eur")
pps = incarca("nama_10r_2gdp", {"unit": "PPS_EU27_2020_HAB"}, "pib_loc_pps")
car = incarca("tran_r_vehst", {"vehicle": "CAR", "unit": "P_THAB"}, "autoturisme_1000")
den = incarca("demo_r_d3dens", {"unit": "PER_KM2"}, "densitate")
pop = incarca("demo_r_d2jan", {"sex": "T", "age": "TOTAL"}, "populatie")

df = y
for t in (pib, pps, car, den):
    df = df.merge(t, on=["geo", "an"], how="inner")
df = df.merge(pop, on=["geo", "an"], how="left")

df["tara"] = df["geo"].str[:2]
df = df[df["tara"].isin(UE27)].copy()
df["est"] = df["tara"].isin(EST).astype(int)
df["capitala"] = df["geo"].isin(CAPITALE).astype(int)

cols = ["geo","tara","an","decese_mil","pib_loc_eur","pib_loc_pps",
        "autoturisme_1000","densitate","populatie","est","capitala"]
df = df[cols].sort_values(["geo", "an"]).reset_index(drop=True)

cross = df[df["an"] == 2024].copy()
panel = df[(df["an"] >= 2013) & (df["an"] <= 2024)].copy()

# panel echilibrat: regiuni cu date in toti anii 2013-2024
n_ani = panel["an"].nunique()
ok = panel.groupby("geo")["an"].nunique()
ok = ok[ok == n_ani].index
panel_ech = panel[panel["geo"].isin(ok)].copy()

with pd.ExcelWriter(CLEAN / "date_proiect.xlsx") as xw:
    cross.to_excel(xw, sheet_name="cross_section_2024", index=False)
    panel_ech.to_excel(xw, sheet_name="panel_2013_2024", index=False)
    panel.to_excel(xw, sheet_name="panel_neechilibrat", index=False)

rap = [
    f"Cross-section 2024: {len(cross)} regiuni, {cross['tara'].nunique()} tari",
    f"Panel 2013-2024 (neechilibrat): {panel['geo'].nunique()} regiuni, {len(panel)} obs.",
    f"Panel echilibrat: {len(ok)} regiuni x {n_ani} ani = {len(panel_ech)} obs.",
    "\nRegiuni per tara (cross-section 2024):",
    cross["tara"].value_counts().to_string(),
    "\nValori lipsa cross-section:",
    cross.isna().sum().to_string(),
    "\nStatistici cross-section:",
    cross[["decese_mil","pib_loc_eur","autoturisme_1000","densitate"]].describe().to_string(),
]
txt = "\n".join(rap)
print(txt)
(CHECK / "check_02_merge.txt").write_text(txt, encoding="utf-8")