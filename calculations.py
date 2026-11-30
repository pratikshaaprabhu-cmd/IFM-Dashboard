import numpy as np
import pandas as pd
from statsmodels.api import OLS, add_constant

def _annual_inflation(df, name):
    x = df.copy()
    x["year"] = pd.to_datetime(x["date"]).dt.year
    x = x.dropna(subset=["value"]).groupby("year", as_index=False)["value"].last()
    return x.rename(columns={"value": name})

def build_ppp(us_infl, jp_infl, annual_spot):
    us = _annual_inflation(us_infl, "us_infl_pct")
    jp = _annual_inflation(jp_infl, "jp_infl_pct")
    x = annual_spot.merge(us, on="year", how="inner").merge(jp, on="year", how="inner")
    x = x.sort_values("year").reset_index(drop=True)
    if x.empty:
        return x
    # Construct indices from the first common year. Do not bridge missing calendar years.
    x["us_index"] = np.nan
    x["jp_index"] = np.nan
    x.loc[0, ["us_index", "jp_index"]] = [100.0, 100.0]
    for i in range(1, len(x)):
        if x.loc[i, "year"] == x.loc[i-1, "year"] + 1:
            x.loc[i, "us_index"] = x.loc[i-1, "us_index"] * (1 + x.loc[i, "us_infl_pct"]/100)
            x.loc[i, "jp_index"] = x.loc[i-1, "jp_index"] * (1 + x.loc[i, "jp_infl_pct"]/100)
        else:
            x.loc[i, "us_index"] = np.nan
            x.loc[i, "jp_index"] = np.nan
    # A gap in the year chain leaves every later year NaN: the index cannot be bridged without the missing inflation.
    base = x.loc[0, "actual_spot"]
    x["ppp_spot"] = base * (x["jp_index"]/100) / (x["us_index"]/100)
    x["misalignment_pct"] = (x["actual_spot"] - x["ppp_spot"]) / x["ppp_spot"] * 100
    return x

def _monthly_rates(us, jp):
    u = us.copy(); j = jp.copy()
    u["date"] = pd.to_datetime(u["date"]).dt.to_period("M").dt.to_timestamp()
    j["date"] = pd.to_datetime(j["date"]).dt.to_period("M").dt.to_timestamp()
    u = u.rename(columns={"value": "us_rate_pct"})[["date", "us_rate_pct"]]
    j = j.rename(columns={"value": "jp_rate_pct"})[["date", "jp_rate_pct"]]
    return u.merge(j, on="date", how="inner").sort_values("date")

def build_irp_uip_carry(us_rates, jp_rates, monthly_spot):
    rates = _monthly_rates(us_rates, jp_rates)
    spot = monthly_spot.copy()
    spot["date"] = pd.to_datetime(spot["date"]).dt.to_period("M").dt.to_timestamp()
    x = rates.merge(spot, on="date", how="inner").sort_values("date").reset_index(drop=True)
    if x.empty:
        return x
    x["rate_diff_pp"] = x["us_rate_pct"] - x["jp_rate_pct"]
    T = 0.25
    us = x["us_rate_pct"] / 100
    jp = x["jp_rate_pct"] / 100
    x["cip_forward"] = x["spot"] * (1 + jp*T) / (1 + us*T)
    x["uip_expected_pct"] = (jp - us) * T * 100
    # Use the first available month-end observation on/after the 3-calendar-month target.
    ends = []
    for _, row in x.iterrows():
        target = row["date"] + pd.DateOffset(months=3)
        future = x.loc[x["date"] >= target]
        ends.append(future.iloc[0]["spot"] if not future.empty else np.nan)
    x["future_spot_3m"] = ends
    x["realised_fx_change_pct"] = (x["future_spot_3m"] / x["spot"] - 1) * 100
    x["carry_return_pct"] = ((x["future_spot_3m"] / x["spot"]) *
                              ((1 + us*T)/(1 + jp*T)) - 1) * 100
    x["future_date_3m"] = [
        (x.loc[x["date"] >= row["date"] + pd.DateOffset(months=3), "date"].iloc[0]
         if not x.loc[x["date"] >= row["date"] + pd.DateOffset(months=3)].empty else pd.NaT)
        for _, row in x.iterrows()
    ]
    # Months between the start and the matched end. Exactly 3 unless a month is missing.
    x["future_lag_months"] = [
        (f.year - d.year) * 12 + (f.month - d.month) if pd.notna(f) else np.nan
        for d, f in zip(x["date"], x["future_date_3m"])
    ]
    return x

def carry_summary(irp, capital):
    x = irp.dropna(subset=["carry_return_pct"]).copy().sort_values("date")
    if x.empty:
        return x
    # Keep non-overlapping periods; each next start must be at/after previous end.
    chosen = []
    next_allowed = pd.Timestamp.min
    for _, row in x.iterrows():
        if row["date"] >= next_allowed:
            chosen.append(row)
            next_allowed = row["future_date_3m"]
    out = pd.DataFrame(chosen).reset_index(drop=True)
    out["period_return"] = out["carry_return_pct"] / 100
    out["cumulative_index"] = (1 + out["period_return"]).cumprod()
    out["hypothetical_value_jpy"] = capital * out["cumulative_index"]
    peak = out["cumulative_index"].cummax()
    out["drawdown_pct"] = (out["cumulative_index"] / peak - 1) * 100
    return out

def build_ife(us_rates, jp_rates, us_infl, jp_infl):
    u = us_rates.copy(); j = jp_rates.copy()
    u["year"] = pd.to_datetime(u["date"]).dt.year
    j["year"] = pd.to_datetime(j["date"]).dt.year
    u = u.dropna(subset=["value"]).groupby("year", as_index=False)["value"].mean().rename(columns={"value":"us_nominal_pct"})
    j = j.dropna(subset=["value"]).groupby("year", as_index=False)["value"].mean().rename(columns={"value":"jp_nominal_pct"})
    x = u.merge(j, on="year", how="inner")
    x = x.merge(_annual_inflation(us_infl, "us_infl_pct"), on="year", how="inner")
    x = x.merge(_annual_inflation(jp_infl, "jp_infl_pct"), on="year", how="inner")
    x = x.sort_values("year").reset_index(drop=True)
    if x.empty:
        return x
    x["us_real_pct"] = (((1+x["us_nominal_pct"]/100)/(1+x["us_infl_pct"]/100))-1)*100
    x["jp_real_pct"] = (((1+x["jp_nominal_pct"]/100)/(1+x["jp_infl_pct"]/100))-1)*100
    x["nominal_diff_pp"] = x["us_nominal_pct"] - x["jp_nominal_pct"]
    x["inflation_diff_pp"] = x["us_infl_pct"] - x["jp_infl_pct"]
    x["real_diff_pp"] = x["us_real_pct"] - x["jp_real_pct"]
    return x

def ife_regression(ife):
    x = ife.dropna(subset=["nominal_diff_pp", "inflation_diff_pp"])
    if len(x) < 3:
        return None
    model = OLS(x["nominal_diff_pp"], add_constant(x["inflation_diff_pp"])).fit()
    ci_low, ci_high = model.conf_int().loc["inflation_diff_pp"]
    return {"intercept": float(model.params.iloc[0]), "slope": float(model.params.iloc[1]),
            "slope_ci_low": float(ci_low), "slope_ci_high": float(ci_high),
            "r_squared": float(model.rsquared), "p_value": float(model.pvalues.iloc[1]),
            "n": int(model.nobs)}
