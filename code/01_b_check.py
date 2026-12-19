import pandas as pd

df = pd.read_csv("data/raw/tran_r_acci.csv")
df = df[df["geo"].str.len() == 4]

print("Coloane:", list(df.columns))
print()

# cate regiuni au VALOARE (nu NaN) pe an
ok = df.dropna(subset=["OBS_VALUE"])
print(ok.groupby("TIME_PERIOD")["geo"].nunique().tail(6))