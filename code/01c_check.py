import pandas as pd

df = pd.read_csv("data/raw/tran_r_acci.csv")
df = df[df["geo"].str.len() == 4].dropna(subset=["OBS_VALUE"])

print("victim:", df["victim"].unique())
print("unit:", df["unit"].unique())
print()

for an in [2024, 2025]:
    tari = df[df["TIME_PERIOD"] == an]["geo"].str[:2].value_counts()
    print(an, "-> regiuni pe țară:")
    print(tari.to_string())
    print()