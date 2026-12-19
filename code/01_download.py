import requests, pandas as pd, io, pathlib

RAW = pathlib.Path("data/raw")
RAW.mkdir(parents=True, exist_ok=True)

code = "tran_r_acci"
url = f"https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/{code}?format=SDMX-CSV&compressed=false"

r = requests.get(url, timeout=120)
r.raise_for_status()
(RAW / f"{code}.csv").write_bytes(r.content)

df = pd.read_csv(io.BytesIO(r.content))
print("Coloane:", list(df.columns))

df = df[df["geo"].str.len() == 4]   # doar regiuni NUTS2
print(df.groupby("TIME_PERIOD")["geo"].nunique())