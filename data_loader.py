import pandas as pd
import requests
from pathlib import Path

SERIES = {
    "DEXJPUS": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXJPUS",
    "EXJPUS": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=EXJPUS",
    "IR3TIB01USM156N": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=IR3TIB01USM156N",
    "IR3TIB01JPM156N": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=IR3TIB01JPM156N",
    "FPCPITOTLZGUSA": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=FPCPITOTLZGUSA",
    "FPCPITOTLZGJPN": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=FPCPITOTLZGJPN",
    "CPIAUCSL": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL",
}

def parse_fred_csv(content):
    from io import BytesIO
    df = pd.read_csv(BytesIO(content), na_values=[".", ""])
    if len(df.columns) < 2:
        raise ValueError("Unexpected FRED CSV format")
    df = df.iloc[:, :2].copy()
    df.columns = ["date", "value"]
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.dropna(subset=["date"]).sort_values("date")
    # Refuse duplicates rather than silently dropping one: the quality report must be able to see them.
    dups = int(df["date"].duplicated().sum())
    if dups:
        raise ValueError(f"{dups} duplicate observation dates; resolve before analysis")
    return df.reset_index(drop=True)

def load_all_data():
    raw_dir = Path("data/raw")
    raw_dir.mkdir(parents=True, exist_ok=True)
    output = {}
    for sid, url in SERIES.items():
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        (raw_dir / f"{sid}.csv").write_bytes(response.content)
        output[sid] = parse_fred_csv(response.content)
    return output

def prepare_monthly_spot(daily):
    x = daily.dropna(subset=["value"]).copy()
    x["period"] = x["date"].dt.to_period("M")
    out = x.sort_values("date").groupby("period").tail(1).copy()
    out = out.rename(columns={"value": "spot"})
    out["date"] = out["period"].dt.to_timestamp("M")
    return out[["date", "spot"]].sort_values("date").reset_index(drop=True)

def prepare_annual_spot(daily):
    x = daily.dropna(subset=["value"]).copy()
    x["year"] = x["date"].dt.year
    out = x.sort_values("date").groupby("year").tail(1).copy()
    return out.rename(columns={"value": "actual_spot"})[["year", "date", "actual_spot"]].sort_values("year").reset_index(drop=True)
