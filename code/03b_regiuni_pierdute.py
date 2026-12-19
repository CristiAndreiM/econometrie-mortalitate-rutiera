from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
XLS = ROOT / "data" / "clean" / "date_proiect.xlsx"
CHECK = ROOT / "output" / "checks"
CHECK.mkdir(parents=True, exist_ok=True)
AN = 2024

UE27 = ["AT","BE","BG","CY","CZ","DE","DK","EE","EL","ES","FI","FR","HR","HU",
        "IE","IT","LT","LU","LV","MT","NL","PL","PT","RO","SE","SI","SK"]

def incarca(nume, filtre, col):
    df = pd.read_csv(RAW / f"{nume}.csv").rename(columns={"geo\\TIME_PERIOD": "geo"})
    for k, v in filtre.items():
        df = df[df[k] == v]
    ani = [c for c in df.columns if c.isdigit()]
    lung = df.melt(id_vars="geo", value_vars=ani, var_name="an", value_name=col)
    lung["an"] = lung["an"].astype(int)
    lung[col] = pd.to_numeric(lung[col], errors="coerce")
    lung = lung[(lung["geo"].str.len() == 4) & (~lung["geo"].str.endswith("ZZ"))]
    return lung.dropna(subset=[col])[["geo", "an", col]]

tabele = {
    "decese": incarca("tran_r_acci", {"victim": "KIL", "unit": "P_MHAB"}, "v"),
    "PIB": incarca("nama_10r_2gdp", {"unit": "EUR_HAB"}, "v"),
    "autoturisme": incarca("tran_r_vehst", {"vehicle": "CAR", "unit": "P_THAB"}, "v"),
    "densitate": incarca("demo_r_d3dens", {"unit": "PER_KM2"}, "v"),
}

x = pd.read_excel(XLS, sheet_name=None)
cross = x["cross_section_2024"]
excluse = dict(zip(x["regiuni_excluse"]["geo"], x["regiuni_excluse"]["motiv_excludere"]))
in_cross = set(cross["geo"])

# 1) regiuni NUTS2 UE27 aparute in 2024 in vreun tabel, dar pierdute la unificare
cod_an = {n: set(t.loc[t["an"] == AN, "geo"]) for n, t in tabele.items()}
univers = sorted({g for s in cod_an.values() for g in s if g[:2] in UE27})
rows = []
for g in univers:
    if g in in_cross:
        continue
    lipsa = [n for n in tabele if g not in cod_an[n]]
    rows.append({"set": f"cross-section {AN}", "geo": g, "tara": g[:2],
                 "motiv": f"lipsesc date {AN} din: " + ", ".join(lipsa)
                          + " (cod absent in tabel - posibil alta versiune NUTS)"})
pierd_cross = pd.DataFrame(rows)

# 2) regiuni excluse manual din model
rows = [{"set": f"cross-section {AN}", "geo": g, "tara": g[:2], "motiv": "exclusa din model: " + m}
        for g, m in excluse.items() if g in in_cross]
excl_cross = pd.DataFrame(rows)

# 3) panel: neechilibrat -> echilibrat
pn = x["panel_neechilibrat"]
pe = x["panel_2013_2024"]
ani_tot = sorted(pn["an"].unique())
ech = set(pe["geo"])
rows = []
for g, d in pn.groupby("geo"):
    if g in ech:
        continue
    lipsa = sorted(set(ani_tot) - set(d["an"]))
    rows.append({"set": "panel 2013-2024", "geo": g, "tara": g[:2],
                 "motiv": f"serie incompleta ({d['an'].nunique()}/{len(ani_tot)} ani); lipsesc: "
                          + ", ".join(map(str, lipsa))})
pierd_panel = pd.DataFrame(rows)

# 4) in cross-section, dar nu in panelul echilibrat
rows = [{"set": "diferenta cross vs panel", "geo": g, "tara": g[:2],
         "motiv": "in cross-section 2024, dar nu in panelul echilibrat 2013-2024"}
        for g in sorted(in_cross - ech)]
dif = pd.DataFrame(rows)

tot = pd.concat([pierd_cross, excl_cross, pierd_panel, dif], ignore_index=True)

with pd.ExcelWriter(XLS, mode="a", engine="openpyxl", if_sheet_exists="replace") as xw:
    tot.to_excel(xw, sheet_name="regiuni_pierdute", index=False)

rez = [f"REGIUNI PIERDUTE / EXCLUSE (an {AN})",
       f"Univers NUTS2 UE27 gasit in tabele {AN}: {len(univers)}",
       f"In cross-section: {len(in_cross)} | in model: {int(cross['in_model'].sum())}",
       f"Pierdute la merge (date lipsa): {len(pierd_cross)}",
       f"Excluse manual: {len(excl_cross)}",
       f"Panel: {pn['geo'].nunique()} regiuni neechilibrat -> {len(ech)} echilibrat; {len(pierd_panel)} pierdute",
       f"Cross-section dar nu in panel echilibrat: {len(dif)}",
       "", "Pierdute la merge, pe tara:",
       pierd_cross["tara"].value_counts().to_string() if len(pierd_cross) else "-",
       "", "Pierdute din panel, pe tara:",
       pierd_panel["tara"].value_counts().to_string() if len(pierd_panel) else "-"]
txt = "\n".join(rez)
print(txt)
(CHECK / "check_03b_regiuni_pierdute.txt").write_text(txt, encoding="utf-8")