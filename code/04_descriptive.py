from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
XLS = ROOT / "data" / "clean" / "date_proiect.xlsx"
TAB = ROOT / "output" / "tables"
FIG = ROOT / "output" / "figures"
TAB.mkdir(parents=True, exist_ok=True)
FIG.mkdir(parents=True, exist_ok=True)

c = pd.read_excel(XLS, sheet_name="cross_section_2024")
d = c[c["in_model"] == 1].copy()
d["pib_mii_eur"] = d["pib_loc_eur"] / 1000

ETICHETE = {
    "decese_mil": "Decese rutiere / mil. loc.",
    "pib_mii_eur": "PIB / loc. (mii EUR)",
    "autoturisme_1000": "Autoturisme / 1000 loc.",
    "densitate": "Densitate (loc./km²)",
}
VAR = list(ETICHETE)

# 1) Statistici descriptive
desc = pd.DataFrame({
    "N": d[VAR].count(),
    "Media": d[VAR].mean(),
    "Mediana": d[VAR].median(),
    "Abatere std.": d[VAR].std(),
    "Min": d[VAR].min(),
    "Max": d[VAR].max(),
    "Asimetrie": d[VAR].skew(),
    "Boltire (exces)": d[VAR].kurt(),
}).round(2)
desc.to_csv(TAB / "statistici_descriptive.csv", encoding="utf-8-sig")
print("STATISTICI DESCRIPTIVE (cross-section 2024, regiuni in model)\n")
print(desc.to_string())
print("\nCorelatii:")
print(d[VAR].corr().round(2).to_string())

# 2) Histograme
fig, ax = plt.subplots(2, 2, figsize=(10, 7))
for a, v in zip(ax.ravel(), VAR):
    a.hist(d[v], bins=25, color="#4C72B0", edgecolor="white")
    a.axvline(d[v].mean(), color="red", ls="--", lw=1, label="media")
    a.axvline(d[v].median(), color="black", ls=":", lw=1, label="mediana")
    a.set_title(ETICHETE[v]); a.legend()
fig.tight_layout(); fig.savefig(FIG / "histograme.png", dpi=150); plt.close(fig)

# 3) Box-plot
fig, ax = plt.subplots(1, 4, figsize=(12, 4))
for a, v in zip(ax, VAR):
    a.boxplot(d[v])
    a.set_title(ETICHETE[v], fontsize=9); a.set_xticks([])
fig.tight_layout(); fig.savefig(FIG / "boxplot.png", dpi=150); plt.close(fig)

# 4) Grafice de relatie: dependenta vs fiecare explicativa (nivel si log)
def scatter(ax, x, y, xl, yl):
    ax.scatter(x, y, s=14, alpha=0.6, color="#4C72B0")
    b, a0 = np.polyfit(x, y, 1)
    xs = np.linspace(x.min(), x.max(), 100)
    ax.plot(xs, a0 + b * xs, color="red", lw=1.5)
    ax.set_xlabel(xl); ax.set_ylabel(yl)
    ax.set_title(f"corelatie = {np.corrcoef(x, y)[0, 1]:.2f}", fontsize=9)

expl = ["pib_mii_eur", "autoturisme_1000", "densitate"]
fig, ax = plt.subplots(2, 3, figsize=(14, 8))
for j, v in enumerate(expl):
    scatter(ax[0, j], d[v], d["decese_mil"], ETICHETE[v], ETICHETE["decese_mil"])
    scatter(ax[1, j], np.log(d[v]), np.log(d["decese_mil"]), "ln " + ETICHETE[v], "ln " + ETICHETE["decese_mil"])
fig.suptitle("Relația dintre decese și variabilele explicative (sus: nivel, jos: logaritm)")
fig.tight_layout(); fig.savefig(FIG / "relatii_scatter.png", dpi=150); plt.close(fig)

# 5) Medii pe grupuri (dummy-uri)
for g in ("est", "capitala"):
    print(f"\nMedia deceselor / mil. loc. dupa {g}:")
    print(d.groupby(g)["decese_mil"].agg(["count", "mean", "median"]).round(1).to_string())
print("\nFisiere salvate in output/tables si output/figures")