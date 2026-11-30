import datetime as dt

import numpy as np
import pandas as pd
import streamlit as st
from pathlib import Path

from data_loader import SERIES, load_all_data, parse_fred_csv, prepare_monthly_spot, prepare_annual_spot
from calculations import build_ppp, build_irp_uip_carry, build_ife, carry_summary, ife_regression
from visualisations import line_chart, misalignment_chart, scatter_chart, carry_chart
from validation import data_quality_report

st.set_page_config(page_title="USD/JPY International Finance Dashboard", page_icon="📊", layout="wide")

st.markdown("""
<style>
.stApp { background: #0b1220; color: #edf2f7; }
[data-testid="stMetric"] { background: #142238; padding: 14px; border-radius: 10px; }
section[data-testid="stSidebar"] { background: #101b2d; }
</style>
""", unsafe_allow_html=True)

st.title("USD/JPY | International Financial Management")
st.caption("PPP • Interest Rate Parity • Carry Trade • International Fisher Effect")
st.info("Analytical dashboard using historical FRED data. Results are educational estimates, not investment advice. Exchange rate quoted as JPY per USD.")


@st.cache_data(ttl=3600, show_spinner="Downloading and preparing FRED datasets...")
def get_data():
    retrieved = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return retrieved, load_all_data()


try:
    retrieved_at, data = get_data()
    source_note = f"FRED CSV endpoints, retrieved {retrieved_at}"
except Exception as exc:
    st.error(f"FRED data retrieval failed: {exc}")
    st.markdown("Upload the seven FRED CSV files below. Keep the original FRED column headers, for example `observation_date,DEXJPUS`.")
    uploads = {}
    for sid in SERIES:
        f = st.file_uploader(f"Upload {sid}.csv", type="csv", key=sid)
        if f is not None:
            try:
                uploads[sid] = parse_fred_csv(f.getvalue())
            except Exception as parse_exc:
                st.error(f"{sid}.csv could not be parsed: {parse_exc}")
    if len(uploads) != len(SERIES):
        st.stop()
    data = uploads
    source_note = "user-uploaded FRED CSV files"

# ---- Full-sample calculations (base year and regressions never depend on the period filter) ----
Path("data/processed").mkdir(parents=True, exist_ok=True)
spot_m = prepare_monthly_spot(data["DEXJPUS"])
spot_y = prepare_annual_spot(data["DEXJPUS"])
ppp_all = build_ppp(data["FPCPITOTLZGUSA"], data["FPCPITOTLZGJPN"], spot_y)
irp_all = build_irp_uip_carry(data["IR3TIB01USM156N"], data["IR3TIB01JPM156N"], spot_m)
ife_all = build_ife(data["IR3TIB01USM156N"], data["IR3TIB01JPM156N"], data["FPCPITOTLZGUSA"], data["FPCPITOTLZGJPN"])

for name, df in [("ppp_analysis.csv", ppp_all), ("irp_carry_analysis.csv", irp_all), ("ife_analysis.csv", ife_all)]:
    if not df.empty:
        df.to_csv(Path("data/processed") / name, index=False)


def latest_row(df, col):
    if df.empty or col not in df.columns:
        return None
    valid = df.dropna(subset=[col])
    return None if valid.empty else valid.iloc[-1]


def last_obs(sid):
    s = data[sid].dropna(subset=["value"])
    if s.empty:
        return None, float("nan")
    r = s.iloc[-1]
    return pd.Timestamp(r["date"]).strftime("%Y-%m-%d"), float(r["value"])


def fmt(v, pattern):
    return pattern.format(v) if v is not None and pd.notna(v) else "N/A"


def in_period(df, lo, hi, col):
    if df.empty:
        return df
    years = df[col].dt.year if pd.api.types.is_datetime64_any_dtype(df[col]) else df[col]
    return df[years.between(lo, hi)]


# ---- Sidebar: navigation and analysis period ----
page = st.sidebar.radio("Navigate", [
    "Overview", "PPP & Currency Misalignment", "Interest Rate Parity",
    "Carry Trade Tracker", "International Fisher Effect", "Data & Methodology",
])
first_year = int(data["DEXJPUS"]["date"].dt.year.min())
last_year = int(data["DEXJPUS"]["date"].dt.year.max())
if first_year < last_year:
    lo, hi = st.sidebar.slider("Analysis period (calendar years)", first_year, last_year, (first_year, last_year))
else:
    lo = hi = first_year
st.sidebar.caption("The period filter changes what is displayed. PPP base year and regression inputs use the full sample.")

ppp = in_period(ppp_all, lo, hi, "year")
irp = in_period(irp_all, lo, hi, "date")
ife = in_period(ife_all, lo, hi, "year")
spot_view = in_period(spot_m, lo, hi, "date")

if page == "Overview":
    st.header("Executive Overview")
    st.caption(f"Source: {source_note}. All figures are historical observations, not live market quotes.")
    spot_d, spot_v = last_obs("DEXJPUS")
    us_d, us_v = last_obs("IR3TIB01USM156N")
    jp_d, jp_v = last_obs("IR3TIB01JPM156N")
    dr = latest_row(irp_all, "rate_diff_pp")
    pr = latest_row(ppp_all, "misalignment_pct")
    cr = latest_row(irp_all, "carry_return_pct")
    full_reg = ife_regression(ife_all) if not ife_all.empty else None

    a, b, c, d = st.columns(4)
    a.metric("USD/JPY spot (JPY per USD)", fmt(spot_v, "{:,.3f}"))
    a.caption(f"Last daily observation: {spot_d or 'n/a'}")
    b.metric("US 3M interbank rate", fmt(us_v, "{:.2f}%"))
    b.caption(f"Observation: {us_d or 'n/a'}")
    c.metric("Japan 3M interbank rate", fmt(jp_v, "{:.2f}%"))
    c.caption(f"Observation: {jp_d or 'n/a'}")
    d.metric("US minus Japan differential", fmt(dr["rate_diff_pp"] if dr is not None else None, "{:+.2f} pp"))
    d.caption(f"Common month: {dr['date'].strftime('%Y-%m') if dr is not None else 'n/a'}")

    e, f, g = st.columns(3)
    e.metric("PPP misalignment (latest year)", fmt(pr["misalignment_pct"] if pr is not None else None, "{:+.2f}%"))
    e.caption(f"Year {int(pr['year']) if pr is not None else 'n/a'}; base year {int(ppp_all['year'].iloc[0]) if not ppp_all.empty else 'n/a'}. Positive = JPY per USD above PPP.")
    f.metric("Latest 3M carry return (one period)", fmt(cr["carry_return_pct"] if cr is not None else None, "{:+.2f}%"))
    if cr is not None:
        f.caption(f"Period {cr['date'].strftime('%Y-%m-%d')} to {cr['future_date_3m'].strftime('%Y-%m-%d')}")
    else:
        f.caption("No completed three-month period.")
    g.metric("IFE slope, full sample", fmt(full_reg["slope"] if full_reg else None, "{:.2f}"))
    g.caption(f"95% CI {full_reg['slope_ci_low']:.2f} to {full_reg['slope_ci_high']:.2f}; n = {full_reg['n']}" if full_reg else "Fewer than 3 aligned years.")

    st.subheader("Historical USD/JPY (month-end, JPY per USD)")
    st.plotly_chart(line_chart(spot_view, "date", ["spot"], ["Month-end spot (JPY per USD)"],
                               "USD/JPY month-end spot exchange rate"), width="stretch")

    st.subheader("Interpretation")
    st.caption("The sentences below are rule-based text written from the calculated values above. They are interpretation and add no new calculations.")
    notes = []
    if pr is not None:
        m = pr["misalignment_pct"]
        side = "above" if m > 0 else "below"
        notes.append(f"In {int(pr['year'])}, the actual JPY per USD rate sat {abs(m):.1f}% {side} the relative-PPP benchmark, so the USD was {'relatively stronger' if m > 0 else 'relatively weaker'} than PPP implies against the yen.")
    if dr is not None:
        gap = dr["rate_diff_pp"]
        notes.append(f"In {dr['date'].strftime('%Y-%m')}, US short-term rates were {abs(gap):.2f} pp {'above' if gap > 0 else 'below'} Japan's. A positive gap is the carry incentive of a JPY-funded USD position, before exchange-rate risk.")
    if cr is not None:
        notes.append(f"The latest single three-month carry return was {cr['carry_return_pct']:+.2f}%. One period says nothing about cumulative performance; see the Carry Trade Tracker.")
    if full_reg:
        inside = full_reg["slope_ci_low"] <= 1 <= full_reg["slope_ci_high"]
        notes.append(f"Across all aligned years, the IFE slope is {full_reg['slope']:.2f}. The 95% confidence interval {'includes' if inside else 'excludes'} the theoretical value of 1. This is an ex-post diagnostic using realised inflation.")
    for line in notes:
        st.write(f"- {line}")

    st.subheader("Data coverage")
    coverage = pd.DataFrame([{
        "Series": sid,
        "First observation": pd.Timestamp(data[sid]["date"].min()).strftime("%Y-%m-%d"),
        "Last observation": pd.Timestamp(data[sid]["date"].max()).strftime("%Y-%m-%d"),
        "Observations": int(len(data[sid])),
        "Missing values": int(data[sid]["value"].isna().sum()),
    } for sid in SERIES])
    st.dataframe(coverage, width="stretch", hide_index=True)

elif page == "PPP & Currency Misalignment":
    st.header("Purchasing Power Parity & Currency Misalignment")
    base_year = int(ppp_all["year"].iloc[0]) if not ppp_all.empty else None
    st.caption(f"Base year: {base_year}. S(0) is the year-end JPY per USD in {base_year}; both price indices equal 100 in {base_year}. Misalignment is zero in the base year by construction.")
    tol = st.slider("Classification tolerance (%)", 0.0, 10.0, 2.0, 0.5)
    valid = ppp.dropna(subset=["misalignment_pct"]) if not ppp.empty else ppp
    if valid.empty:
        st.warning("PPP analysis unavailable for the selected period: insufficient aligned annual data.")
    else:
        def classify(x):
            if pd.isna(x):
                return "Unavailable"
            if x > tol:
                return "USD relatively strong vs PPP"
            if x < -tol:
                return "USD relatively weak vs PPP"
            return "Within tolerance"

        ppp = ppp.copy()
        ppp["classification"] = ppp["misalignment_pct"].map(classify)
        last = valid.iloc[-1]
        x1, x2, x3 = st.columns(3)
        x1.metric(f"Actual spot, {int(last['year'])}", f'{last["actual_spot"]:.3f}')
        x2.metric(f"PPP-implied spot, {int(last['year'])}", f'{last["ppp_spot"]:.3f}')
        x3.metric("Misalignment", f'{last["misalignment_pct"]:+.2f}%')
        st.plotly_chart(line_chart(ppp, "year", ["actual_spot", "ppp_spot"],
                                   ["Actual spot", "PPP-implied spot"], "Actual vs PPP-implied USD/JPY (JPY per USD)"), width="stretch")
        st.plotly_chart(misalignment_chart(ppp), width="stretch")
        st.dataframe(ppp, width="stretch", hide_index=True)
        st.download_button("Download PPP analysis CSV (full sample)", ppp_all.to_csv(index=False), "ppp_analysis.csv", "text/csv")
        st.caption("Positive misalignment means actual JPY per USD exceeds the PPP benchmark (USD relatively strong). The tolerance is a dashboard classification choice, not a theoretical PPP threshold.")
    with st.expander("Methodology and limits"):
        st.markdown("""
- Price index: P(t) = P(t-1) × (1 + inflation(t)/100), base year = 100.
- PPP-implied rate: S(PPP,t) = S(0) × [P(JP,t)/P(JP,0)] / [P(US,t)/P(US,0)].
- Misalignment (%) = (Actual − PPP) / PPP × 100.
- PPP here is a long-run relative benchmark, not a forecast. Deviations can persist because of non-tradable goods, productivity gaps, trade barriers, capital flows and short-run volatility.
        """)

elif page == "Interest Rate Parity":
    st.header("Interest Rate Parity")
    st.caption("Covered interest parity uses a theoretical forward. No observed forward quotations are in the dataset.")
    if irp.empty:
        st.warning("IRP analysis unavailable for the selected period: insufficient aligned monthly data.")
    else:
        valid = irp.dropna(subset=["rate_diff_pp"])
        last = valid.iloc[-1] if not valid.empty else None
        x1, x2, x3 = st.columns(3)
        x1.metric("Latest rate differential (US − JP)", fmt(last["rate_diff_pp"] if last is not None else None, "{:+.2f} pp"))
        x1.caption(f"Month {last['date'].strftime('%Y-%m') if last is not None else 'n/a'}")
        cip_valid = irp.dropna(subset=["cip_forward"])
        cl = cip_valid.iloc[-1] if not cip_valid.empty else None
        x2.metric("Theoretical CIP forward (JPY per USD)", fmt(cl["cip_forward"] if cl is not None else None, "{:.3f}"))
        x2.caption(f"Spot used: {fmt(cl['spot'] if cl is not None else None, '{:.3f}')} at {cl['date'].strftime('%Y-%m') if cl is not None else 'n/a'}; T = 0.25")
        x3.metric("Months with both rates and spot", int(irp["rate_diff_pp"].notna().sum()))
        st.subheader("Interest rates (annualised, %)")
        st.plotly_chart(line_chart(irp, "date", ["us_rate_pct", "jp_rate_pct"],
                                   ["US 3M rate (%)", "Japan 3M rate (%)"], "Short-term interest rates"), width="stretch")
        st.subheader("UIP: expected vs realised three-month change in JPY per USD (%)")
        st.plotly_chart(line_chart(irp, "date", ["uip_expected_pct", "realised_fx_change_pct"],
                                   ["UIP-implied expected change", "Subsequent realised change"], "Three-month FX change (%)"), width="stretch")
        st.download_button("Download IRP and carry CSV (full sample)", irp_all.to_csv(index=False), "irp_carry_analysis.csv", "text/csv")
    with st.expander("Methodology and limits"):
        st.markdown("""
- F = S × (1 + i_JP·T) / (1 + i_US·T), T = 0.25 (90/360), rates in decimals, S and F in JPY per USD. This is a theoretical benchmark, not an observed forward quote, so it cannot measure CIP deviations.
- UIP expected change = (i_JP − i_US) × T × 100. Realised change = (S(t+3M)/S(t) − 1) × 100, matched to the first month-end on or after the target date. The UIP is an expectation relationship and realised moves can differ substantially.
        """)

elif page == "Carry Trade Tracker":
    st.header("Carry Trade Tracker")
    st.caption("Simplified JPY-funded, USD-invested strategy. Long USD / short JPY. Historical proxy before transaction costs, bid-ask spreads, taxes, collateral, funding constraints and liquidity costs.")
    if irp.empty:
        st.warning("Carry analysis unavailable for the selected period: insufficient aligned monthly data.")
    else:
        valid = irp.dropna(subset=["carry_return_pct"])
        if valid.empty:
            st.warning("No completed three-month carry periods in the selected period.")
        else:
            last = valid.iloc[-1]
            exact = int((valid["future_lag_months"] == 3).sum())
            st.caption(f"Date matching: {exact} of {len(valid)} three-month periods matched exactly to a month three months later. The rest matched a later month because one was missing, which lengthens the holding period beyond 3 months; disclosed, not corrected.")
            capital = st.number_input("Starting notional (JPY)", min_value=1000, value=1_000_000, step=1000)
            summary = carry_summary(irp, capital)
            x1, x2, x3 = st.columns(3)
            x1.metric("Latest 3M carry return", f'{last["carry_return_pct"]:+.2f}%')
            x1.caption(f"Period {last['date'].strftime('%Y-%m-%d')} to {last['future_date_3m'].strftime('%Y-%m-%d')}")
            if not summary.empty:
                x2.metric("Cumulative return, non-overlapping", f'{(summary["cumulative_index"].iloc[-1] - 1) * 100:+.2f}%')
                x2.caption(f"{len(summary)} consecutive, non-overlapping periods within the selected years")
                x3.metric("Maximum drawdown", f'{summary["drawdown_pct"].min():.2f}%')
                st.plotly_chart(carry_chart(summary), width="stretch")
                st.dataframe(summary, width="stretch", hide_index=True)
                st.download_button("Download carry periods CSV (selected years)", summary.to_csv(index=False), "carry_periods.csv", "text/csv")
    with st.expander("Methodology and limits"):
        st.markdown("""
- Carry return (%) = {[S(t+3M)/S(t)] × [(1 + i_US·T)/(1 + i_JP·T)] − 1} × 100.
- The strategy benefits from the rate differential but is exposed to yen moves that can eliminate or reverse the gain.
- Cumulative performance chains only non-overlapping three-month periods. Overlapping returns are never compounded as independent investments.
        """)

elif page == "International Fisher Effect":
    st.header("International Fisher Effect Diagnostic")
    st.caption("Ex-post diagnostic. Realised annual inflation is used as a proxy for expected inflation, so this is not a conclusive forward-looking IFE test.")
    if ife.empty:
        st.warning("IFE analysis unavailable for the selected period: insufficient aligned annual observations.")
    else:
        monthly_counts = pd.concat([
            data[s].dropna(subset=["value"]).groupby(data[s]["date"].dt.year).size()
            for s in ["IR3TIB01USM156N", "IR3TIB01JPM156N"]], axis=1).min(axis=1)
        partial = [int(y) for y in ife["year"] if monthly_counts.get(y, 0) < 12]
        if partial:
            st.caption(f"Partial years: {', '.join(map(str, partial))} average fewer than 12 valid monthly rates (the Japanese 3M series starts 2002-04). Their annual means are disclosed, not corrected.")
        reg = ife_regression(ife)
        if reg is None:
            st.info("Regression needs at least 3 aligned annual observations in the selected period.")
        else:
            x1, x2, x3, x4 = st.columns(4)
            x1.metric("Slope β", f"{reg['slope']:.3f}")
            x1.caption(f"95% CI {reg['slope_ci_low']:.3f} to {reg['slope_ci_high']:.3f}")
            x2.metric("Intercept α (pp)", f"{reg['intercept']:.3f}")
            x3.metric("R²", f"{reg['r_squared']:.3f}")
            x4.metric("Observations (years)", reg["n"])
            st.caption(f"p-value for H0: β = 0 is {reg['p_value']:.4f}. IFE predicts β ≈ 1, which is what the confidence interval tests.")
            if reg["n"] < 10:
                st.warning(f"Only {reg['n']} annual observations: limited statistical power and a wide confidence interval.")
            inside = reg["slope_ci_low"] <= 1 <= reg["slope_ci_high"]
            st.write(f"- The 95% CI {'includes' if inside else 'excludes'} the theoretical slope of 1 for this period. This is a descriptive ex-post diagnostic and does not establish causation.")
        st.plotly_chart(line_chart(ife, "year", ["nominal_diff_pp", "inflation_diff_pp", "real_diff_pp"],
                                   ["Nominal differential", "Inflation differential", "Approx. real differential"],
                                   "US minus Japan differentials (percentage points)"), width="stretch")
        if len(ife) >= 3:
            st.plotly_chart(scatter_chart(ife), width="stretch")
        st.dataframe(ife, width="stretch", hide_index=True)
        st.download_button("Download IFE analysis CSV (full sample)", ife_all.to_csv(index=False), "ife_analysis.csv", "text/csv")
    with st.expander("Methodology and limits"):
        st.markdown("""
- Annual nominal rate = mean of valid monthly three-month rates in the calendar year. Real rate = (1 + nominal)/(1 + inflation) − 1, in decimals.
- Regression: (i_US − i_JP) = α + β(π_US − π_JP) + ε, all in percentage points. Under equal real rates β ≈ 1.
- Realised inflation is not expected inflation. Results are ex-post and descriptive.
        """)

elif page == "Data & Methodology":
    st.header("Data Sources & Quality")
    st.markdown(f"Source: {source_note}. Series identifiers and frequencies below match the FRED IDs in the project specification.")
    st.markdown("""
| Series | Description | Frequency |
|---|---|---|
| DEXJPUS | JPY per USD daily spot | Daily |
| EXJPUS | JPY per USD monthly average (not used for month-end rates) | Monthly |
| IR3TIB01USM156N | US 3-month interbank rate | Monthly |
| IR3TIB01JPM156N | Japan 3-month interbank rate | Monthly |
| FPCPITOTLZGUSA | US annual CPI inflation | Annual |
| FPCPITOTLZGJPN | Japan annual CPI inflation | Annual |
| CPIAUCSL | US CPI index (supplementary, not used in calculations) | Monthly |
    """)
    st.subheader("Data quality report")
    st.caption("Rules: duplicate dates are refused, not silently dropped. Non-numeric values and FRED's '.' marker are counted as missing and never filled or interpolated.")
    for sid, df in data.items():
        st.markdown(f"**{sid}**")
        st.dataframe(data_quality_report(df), width="stretch", hide_index=True)
    st.markdown("See `methodology.md` in the project folder for equations, transformations, assumptions and limitations.")
