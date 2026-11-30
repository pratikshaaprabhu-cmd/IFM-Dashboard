import pandas as pd

def data_quality_report(df):
    if df is None or df.empty:
        return pd.DataFrame([{"Metric": "Status", "Value": "No observations"}])
    date_col = "date" if "date" in df.columns else df.columns[0]
    value_col = "value" if "value" in df.columns else (df.columns[1] if len(df.columns)>1 else None)
    rows = [
        {"Metric": "Observations", "Value": len(df)},
        {"Metric": "Start date", "Value": str(pd.to_datetime(df[date_col]).min().date())},
        {"Metric": "End date", "Value": str(pd.to_datetime(df[date_col]).max().date())},
        {"Metric": "Duplicate dates", "Value": int(df[date_col].duplicated().sum())},
    ]
    if value_col:
        rows.append({"Metric": "Missing values", "Value": int(df[value_col].isna().sum())})
    # Mixed numbers and dates in one column break Arrow serialisation in Streamlit: keep all cells text.
    return pd.DataFrame(rows).astype(str)
