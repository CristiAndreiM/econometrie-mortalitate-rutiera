from pathlib import Path
import eurostat
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

tabele = {
    "tran_r_acci": "tran_r_acci",          # decese (deja descarcat)
    "nama_10r_2gdp": "nama_10r_2gdp",      # PIB regional
    "demo_r_d3dens": "demo_r_d3dens",      # densitate populatie
    "tran_r_vehst": "tran_r_vehst",        # vehicule
    #"demo_r_gind3": "demo_r_gind3",        # populatie (la 1 ianuarie, NUTS3, util pentru verificare)
    "demo_r_d2jan": "demo_r_d2jan",   # populatie la 1 ianuarie, NUTS2
}

rezumat = []
for nume, cod in tabele.items():
    try:
        df = eurostat.get_data_df(cod)
        df.to_csv(RAW / f"{nume}.csv", index=False)
        rezumat.append(f"{nume}: {df.shape}, coloane: {list(df.columns)[:10]}")
        print(rezumat[-1])
    except Exception as e:
        rezumat.append(f"{nume}: EROARE {e}")
        print(rezumat[-1])

out = ROOT / "output" / "checks" / "check_01_download.txt"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text("\n".join(rezumat), encoding="utf-8")