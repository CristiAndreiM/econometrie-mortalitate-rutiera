from pathlib import Path
import io
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.diagnostic import (het_breuschpagan, het_white,
                                          acorr_breusch_godfrey, linear_reset)
from statsmodels.stats.stattools import durbin_watson
from statsmodels.stats.outliers_influence import variance_inflation_factor
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]
XLS = ROOT / "data" / "clean" / "date_proiect.xlsx"
TAB = ROOT / "output" / "tables"
FIG = ROOT / "output" / "figures"
TAB.mkdir(parents=True, exist_ok=True)
FIG.mkdir(parents=True, exist_ok=True)

OUT = io.StringIO()
def p(*a):
    s = " ".join(str(x) for x in a)
    print(s); OUT.write(s + "\n")

# ---------------- date ----------------
c = pd.read_excel(XLS, sheet_name="cross_section_2024")
d = c[c["in_model"] == 1].sort_values("geo").reset_index(drop=True)
d["pib"] = d["pib_loc_eur"] / 1000                      # mii EUR / loc.
d["ldec"] = np.log(d["decese_mil"])
d["lpib"] = np.log(d["pib_loc_eur"])
d["lcar"] = np.log(d["autoturisme_1000"])
d["ldens"] = np.log(d["densitate"])
p(f"Observatii: {len(d)} regiuni, {d['tara'].nunique()} tari, anul 2024\n")

# ---------------- modele ----------------
F = {
    "M1 liniar":           "decese_mil ~ pib + autoturisme_1000 + densitate",
    "M2 log-log":          "ldec ~ lpib + lcar + ldens",
    "M3 log-log + dummy":  "ldec ~ lpib + lcar + ldens + est + capitala",
    "M4 M3 + PIBxEst":     "ldec ~ lpib + lcar + ldens + est + capitala + lpib:est",
}
M = {k: smf.ols(f, d).fit() for k, f in F.items()}
FINAL = "M3 log-log + dummy"

# ---------------- comparatie modele ----------------
comp = pd.DataFrame({
    "variabila dependenta": ["decese_mil" if "liniar" in k else "ln(decese_mil)" for k in M],
    "R2": [m.rsquared for m in M.values()],
    "R2 ajustat": [m.rsquared_adj for m in M.values()],
    "AIC": [m.aic for m in M.values()],
    "BIC": [m.bic for m in M.values()],
    "F": [m.fvalue for m in M.values()],
    "p(F)": [m.f_pvalue for m in M.values()],
}, index=list(M)).round(4)
p("=== COMPARATIE MODELE ===")
p(comp.to_string())
p("Atentie: AIC/BIC se compara doar intre modele cu ACEEASI variabila dependenta (M2-M4).\n")
comp.to_csv(TAB / "comparatie_modele.csv", encoding="utf-8-sig")

# ---------------- diagnostice ----------------
def diagnostice(nume, m, tip_formula):
    resid, X = m.resid, m.model.exog
    jb = stats.jarque_bera(resid)
    bp = het_breuschpagan(resid, X)
    wh = het_white(resid, X)
    bg = acorr_breusch_godfrey(m, nlags=1)
    rs = linear_reset(m, power=2, use_f=True)
    vif = pd.Series([variance_inflation_factor(X, i) for i in range(1, X.shape[1])],
                    index=m.model.exog_names[1:]).round(2)
    r = pd.DataFrame([
        ["Jarque-Bera (normalitate)", jb[0], jb[1]],
        ["Breusch-Pagan (heterosc.)", bp[0], bp[1]],
        ["White (heterosc.)", wh[0], wh[1]],
        ["Breusch-Godfrey lag 1 (autocorelare)", bg[0], bg[1]],
        ["Ramsey RESET (specificare)", float(rs.statistic), float(rs.pvalue)],
    ], columns=["Test", "Statistica", "p-value"]).round(4)
    r["Ipoteza nula respinsa la 5%?"] = np.where(r["p-value"] < 0.05, "DA", "nu")
    p(f"--- Diagnostice {nume} ---")
    p(r.to_string(index=False))
    p(f"Durbin-Watson: {durbin_watson(resid):.3f} (datele sunt sortate dupa cod regiune; pe date transversale interpretarea e limitata)")
    p("VIF:"); p(vif.to_string()); p("")
    return r

p("=== IPOTEZELE CLASICE ===\n")
for k in ("M1 liniar", FINAL):
    diagnostice(k, M[k], k)

# ---------------- model final: OLS clasic + erori robuste ----------------
m = M[FINAL]
p("=== MODEL FINAL (OLS clasic) ===")
p(m.summary().as_text())
ic = m.conf_int(); ic.columns = ["IC 95% jos", "IC 95% sus"]
p("\nIntervale de incredere 95%:"); p(ic.round(4).to_string())

mr = smf.ols(F[FINAL], d).fit(cov_type="HC3")
p("\n=== MODEL FINAL cu erori standard robuste (HC3) - folosit pentru inferenta ===")
tab = pd.DataFrame({"coef": mr.params, "std.err HC3": mr.bse, "t": mr.tvalues, "p-value": mr.pvalues})
tab = tab.join(mr.conf_int().rename(columns={0: "IC jos", 1: "IC sus"})).round(4)
p(tab.to_string())
tab.to_csv(TAB / "model_final_robust.csv", encoding="utf-8-sig")
pd.DataFrame({"coef": m.params, "std.err": m.bse, "t": m.tvalues, "p-value": m.pvalues,
              "IC 95% jos": ic.iloc[:, 0], "IC 95% sus": ic.iloc[:, 1]}).round(4).to_csv(
    TAB / "model_final_ols.csv", encoding="utf-8-sig")
nr_sem = int((mr.pvalues.drop("Intercept") < 0.05).sum())
p(f"\nR2 = {m.rsquared:.3f} | R2 ajustat = {m.rsquared_adj:.3f} | AIC = {m.aic:.1f} | BIC = {m.bic:.1f}")
p(f"Variabile explicative semnificative la 5% (erori robuste): {nr_sem}")
p(f"Cerinte: R2 >= 0,5 -> {'DA' if m.rsquared >= 0.5 else 'NU'}; minim 2 variabile semnificative -> {'DA' if nr_sem >= 2 else 'NU'}\n")

# robustete: erori standard grupate pe tara (regiunile din aceeasi tara pot avea erori corelate)
mc = smf.ols(F[FINAL], d).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(d["tara"])[0]})
p("\n=== ROBUSTETE: erori standard grupate pe tara (%d clustere) ===" % d["tara"].nunique())
tc = pd.DataFrame({"coef": mc.params, "std.err": mc.bse, "t": mc.tvalues, "p-value": mc.pvalues}).round(4)
p(tc.to_string())
tc.to_csv(TAB / "model_final_cluster_tara.csv", encoding="utf-8-sig")

# test de interactiune (M4)
m4 = M["M4 M3 + PIBxEst"]
p("Test interactiune PIB x Est (M4): coef = %.4f, p = %.4f" % (m4.params["lpib:est"], m4.pvalues["lpib:est"]))

# ---------------- grafice reziduuri ----------------
fig, ax = plt.subplots(1, 3, figsize=(15, 4.5))
ax[0].hist(m.resid, bins=25, color="#4C72B0", edgecolor="white"); ax[0].set_title("Histograma reziduurilor")
sm.qqplot(m.resid, line="s", ax=ax[1]); ax[1].set_title("Q-Q plot reziduuri")
ax[2].scatter(m.fittedvalues, m.resid, s=14, alpha=0.6); ax[2].axhline(0, color="red")
ax[2].set_xlabel("Valori estimate"); ax[2].set_ylabel("Reziduuri"); ax[2].set_title("Reziduuri vs. valori estimate")
fig.tight_layout(); fig.savefig(FIG / "diagnostic_reziduuri.png", dpi=150); plt.close(fig)

# ---------------- scenarii ----------------
# modificari procentuale ale variabilelor explicative (se pot edita)
SCENARII = {
    "Baza (valori reale 2024)": {"pib": 0.00, "auto": 0.00, "dens": 0.00},
    "Optimist (PIB +10%, autoturisme -5%)": {"pib": 0.10, "auto": -0.05, "dens": 0.00},
    "Pesimist (PIB -10%, autoturisme +10%)": {"pib": -0.10, "auto": 0.10, "dens": 0.00},
}
smear = np.mean(np.exp(m.resid))        # corectie pentru revenirea din logaritm (Duan)
rez = []
for nume, s in SCENARII.items():
    X = d[["est", "capitala"]].copy()
    X["lpib"] = np.log(d["pib_loc_eur"] * (1 + s["pib"]))
    X["lcar"] = np.log(d["autoturisme_1000"] * (1 + s["auto"]))
    X["ldens"] = np.log(d["densitate"] * (1 + s["dens"]))
    pred = np.exp(m.predict(X)) * smear
    rez.append([nume, pred.mean()])
sc = pd.DataFrame(rez, columns=["Scenariu", "Decese estimate / mil. loc. (media regiunilor)"])
baza = sc.iloc[0, 1]
sc["Variatie fata de baza (%)"] = (sc.iloc[:, 1] / baza - 1) * 100
sc = sc.round(2)
p("\n=== SCENARII (model final) ===")
p(sc.to_string(index=False))
sc.to_csv(TAB / "scenarii.csv", index=False, encoding="utf-8-sig")

(TAB / "rezultate_aplicatia1.txt").write_text(OUT.getvalue(), encoding="utf-8")
print("\nSalvat: output/tables/rezultate_aplicatia1.txt, comparatie_modele.csv, model_final_*.csv, scenarii.csv; output/figures/diagnostic_reziduuri.png")