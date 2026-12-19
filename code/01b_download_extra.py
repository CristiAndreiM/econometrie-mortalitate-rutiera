from pathlib import Path
import eurostat
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CHECK = ROOT / "output" / "checks"
RAW.mkdir(parents=True, exist_ok=True)
CHECK.mkdir(parents=True, exist_ok=True)

COD = "tran_r_net"  # retele de transport pe NUTS2 (autostrazi)
df = eurostat.get_data_df(COD)
df.to_csv(RAW / f"{COD}.csv", index=False)

ani = [c for c in df.columns if str(c).isdigit()]
ids = [c for c in df.columns if c not in ani]
rap = [f"{COD}: shape={df.shape}", f"ani: {min(ani)}-{max(ani)}", f"coloane dimensiuni: {ids}"]
for c in ids:
    if c.lower().startswith("geo"):
        continue
    rap.append(f"{c} ({df[c].nunique()} valori): {sorted(df[c].astype(str).unique())[:20]}")

gcol = [c for c in ids if c.lower().startswith("geo")][0]
mw = df[df.apply(lambda r: any("MWAY" in str(v) for v in r[ids]), axis=1)]
rap.append(f"\nlinii cu 'MWAY': {len(mw)}")
if len(mw):
    n4 = mw[mw[gcol].astype(str).str.len() == 4]
    rap.append("regiuni NUTS2 cu valoare, pe an (ultimii 8 ani):")
    rap.append(n4[ani[-8:]].notna().sum().to_string())

txt = "\n".join(rap)
print(txt)
(CHECK / "check_01b_extra.txt").write_text(txt, encoding="utf-8")