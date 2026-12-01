import datetime as dt

import numpy as np
import pandas as pd
import streamlit as st
from pathlib import Path

from data_loader import SERIES, load_all_data, parse_fred_csv, prepare_monthly_spot, prepare_annual_spot
from calculations import build_ppp, build_irp_uip_carry, build_ife, carry_summary, ife_regression
from visualisations import line_chart, misalignment_chart, scatter_chart, carry_chart, area_chart, bars_chart, globe_chart
from validation import data_quality_report
import ui

st.set_page_config(page_title="USD/JPY International Finance Dashboard", page_icon="📊", layout="wide")
ui.inject()

DISCLAIMER = "Analytical dashboard using historical FRED data. Results are educational estimates, not investment advice. Exchange rate quoted as JPY per USD."
# Page value -> (rail label, Material icon, Japanese subtitle)
PAGES = {
    "Overview": ("Overview", "space_dashboard", "概要"),
    "PPP & Currency Misalignment": ("PPP", "balance", "購買力平価"),
    "Interest Rate Parity": ("Parity", "percent", "金利平価"),
    "Carry Trade Tracker": ("Carry", "currency_exchange", "キャリートレード"),
    "International Fisher Effect": ("Fisher", "scatter_plot", "国際フィッシャー効果"),
    "Data & Methodology": ("Data", "dataset", "データと方法論"),
}
# Series id -> (description, frequency, tile code, value format)
SERIES_INFO = {
    "DEXJPUS": ("JPY per USD daily spot", "Daily", "FX", "{:,.3f}"),
    "EXJPUS": ("JPY per USD monthly average (not used for month-end rates)", "Monthly", "FX·M", "{:,.3f}"),
    "IR3TIB01USM156N": ("US 3-month interbank rate", "Monthly", "US", "{:.2f}%"),
    "IR3TIB01JPM156N": ("Japan 3-month interbank rate", "Monthly", "JP", "{:.2f}%"),
    "FPCPITOTLZGUSA": ("US annual CPI inflation", "Annual", "π·US", "{:.2f}%"),
    "FPCPITOTLZGJPN": ("Japan annual CPI inflation", "Annual", "π·JP", "{:.2f}%"),
    "CPIAUCSL": ("US CPI index (supplementary, not used in calculations)", "Monthly", "CPI", "{:,.2f}"),
}


@st.cache_data(ttl=3600, show_spinner="Downloading and preparing FRED datasets...")
def get_data():
    retrieved = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return retrieved, load_all_data()


try:
    retrieved_at, data = get_data()
    source_note = f"FRED CSV endpoints, retrieved {retrieved_at}"
except Exception as exc:
    ui.page_header("Data upload required", "データ")
    st.error(f"FRED data retrieval failed: {exc}")
    st.markdown("Upload the seven FRED CSV files below. Keep the original FRED column headers, for example `observation_date,DEXJPUS`.")
    uploads = {}
    cols = st.columns(2)
    for i, sid in enumerate(SERIES):
        with cols[i % 2]:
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


def chart(fig):
    # scrollZoom off: the wheel scrolls the page instead of zooming charts (the globe zooms on scroll by default).
    st.plotly_chart(fig, width="stretch", theme=None, config={"scrollZoom": False})


def goto(target):
    st.session_state.page = target


def methodology(text):
    with st.expander("Methodology and limits"):
        st.markdown(text)


# ---- Icon rail navigation ----
st.sidebar.markdown(ui.BRAND, unsafe_allow_html=True)
page = st.sidebar.radio("Navigate", list(PAGES), key="page", label_visibility="collapsed",
                        format_func=lambda p: f":material/{PAGES[p][1]}: {PAGES[p][0]}")

# ---- Header: page title and analysis period ----
first_year = int(data["DEXJPUS"]["date"].dt.year.min())
last_year = int(data["DEXJPUS"]["date"].dt.year.max())
head, ctrl = ui.split("head", [1.7, 1], gap="small", vertical_alignment="bottom")
with head:
    ui.page_header(page, PAGES[page][2])
with ctrl:
    if first_year < last_year:
        lo, hi = st.slider("Analysis period (calendar years)", first_year, last_year, (first_year, last_year))
    else:
        lo = hi = first_year
    st.caption("The period filter changes what is displayed. PPP base year and regression inputs use the full sample.")
ui.strip(DISCLAIMER, source_note)

ppp = in_period(ppp_all, lo, hi, "year")
irp = in_period(irp_all, lo, hi, "date")
ife = in_period(ife_all, lo, hi, "year")
spot_view = in_period(spot_m, lo, hi, "date")

if page == "Overview":
    st.caption(f"Source: {source_note}. All figures are historical observations, not live market quotes.")
    spot_d, spot_v = last_obs("DEXJPUS")
    us_d, us_v = last_obs("IR3TIB01USM156N")
    jp_d, jp_v = last_obs("IR3TIB01JPM156N")
    dr = latest_row(irp_all, "rate_diff_pp")
    pr = latest_row(ppp_all, "misalignment_pct")
    cr = latest_row(irp_all, "carry_return_pct")
    full_reg = ife_regression(ife_all) if not ife_all.empty else None

    # 12-month change of the month-end spot (display only; same month one year earlier).
    yoy_chip = ""
    if len(spot_m) > 12:
        prev, now = spot_m["spot"].iloc[-13], spot_m["spot"].iloc[-1]
        change = (now / prev - 1) * 100
        yoy_chip = ui.chip(f"{abs(change):.2f}% vs 12M earlier", ui.sign(change))

    left, right = ui.split("top", [2.1, 1])
    with left:
        with ui.card("hero"):
            h1, h2 = st.columns([1.25, 1], vertical_alignment="center")
            with h1:
                ui.html(f'<div class="hero-label">USD/JPY spot (JPY per USD) {ui.tag("Actual")}</div>'
                        f'<div class="hero-value">{fmt(spot_v, "{:,.3f}")}{yoy_chip}</div>'
                        f'<div class="kpi-sub">Last daily observation: {spot_d or "n/a"}</div>')
            with h2:
                window = st.segmented_control("Chart window", ["1Y", "5Y", "10Y", "20Y", "All"], default="All",
                                              key="spot_window", label_visibility="collapsed")
            view = spot_view
            if window and window != "All" and not view.empty:
                view = view[view["date"] > view["date"].max() - pd.DateOffset(years=int(window[:-1]))]
            if view.empty:
                st.info("No month-end spot observations in the selected period.")
            else:
                chart(area_chart(view, "date", "spot", "Month-end spot (JPY per USD)"))
            st.caption("Historical USD/JPY (month-end, JPY per USD) · USD/JPY month-end spot exchange rate")

        p1, p2 = st.columns([1, 1.5], gap="medium")
        with p1, ui.card("promo"):
            if pr is not None:
                m = pr["misalignment_pct"]
                ui.html(f'<div class="promo-eyebrow">PPP misalignment · {int(pr["year"])}</div>'
                        f'<div class="promo-value">{m:+.2f}%</div>'
                        f'<div class="promo-text">USD {"relatively stronger" if m > 0 else "relatively weaker"} than PPP implies against the yen</div>'
                        f'<div class="promo-sub">Year {int(pr["year"])}; base year {int(ppp_all["year"].iloc[0])}. Positive = JPY per USD above PPP.</div>')
            else:
                ui.html('<div class="promo-eyebrow">PPP misalignment</div><div class="promo-value">N/A</div>'
                        '<div class="promo-sub">Insufficient aligned annual data.</div>')
            st.button("Open PPP analysis", on_click=goto, args=("PPP & Currency Misalignment",), width="stretch")
        with p2, ui.card("bars"):
            ui.html(f'<div class="hero-label">Latest 3M carry return (one period)</div>'
                    f'<div class="hero-value" style="font-size:28px">{fmt(cr["carry_return_pct"] if cr is not None else None, "{:+.2f}%")}</div>')
            if cr is not None:
                ui.html(f'<div class="kpi-sub">Period {cr["date"].strftime("%Y-%m-%d")} to {cr["future_date_3m"].strftime("%Y-%m-%d")}</div>')
                recent = irp_all.dropna(subset=["carry_return_pct"]).tail(8)
                chart(bars_chart(recent["date"], recent["carry_return_pct"]))
                st.caption("Last 8 start months, full sample. Each bar is one three-month period; they overlap and are not compounded.")
            else:
                st.caption("No completed three-month period.")

    with right, ui.card("rates"):
        ui.section("Rate corridor", "3-month interbank rates, annualised")
        diff = dr["rate_diff_pp"] if dr is not None else None
        ui.html(f'<div class="stack">'
                f'<div class="rc rc-b2"><span>US 3M · {us_d or "n/a"}</span><b>{fmt(us_v, "{:.2f}%")}</b></div>'
                f'<div class="rc rc-b1"><span>JAPAN 3M · {jp_d or "n/a"}</span><b>{fmt(jp_v, "{:.2f}%")}</b></div>'
                f'<div class="rc rc-front"><div class="rc-top"><span>US − JP</span><span class="emv"></span></div>'
                f'<div class="rc-label">US minus Japan differential</div>'
                f'<div class="rc-value">{fmt(diff, "{:+.2f} pp")}</div>'
                f'<div class="kpi-sub">Common month: {dr["date"].strftime("%Y-%m") if dr is not None else "n/a"}</div></div></div>')
        b1, b2 = st.columns(2)
        b1.button("Parity", icon=":material/percent:", on_click=goto, args=("Interest Rate Parity",), width="stretch")
        b2.button("Carry", icon=":material/currency_exchange:", type="primary", on_click=goto,
                  args=("Carry Trade Tracker",), width="stretch")
        ui.section("Latest observations", "Last valid value per FRED series · colour = change vs previous observation")
        rows = []
        for sid, (desc, _, code, pattern) in SERIES_INFO.items():
            s = data[sid].dropna(subset=["value"])
            if s.empty:
                continue
            last = s.iloc[-1]
            tone = ui.sign(last["value"] - s["value"].iloc[-2]) if len(s) > 1 else ""
            rows.append(f'<div class="tx"><div class="tx-ic">{code}</div><div class="tx-main"><div class="tx-name">{desc.split(" (")[0]}</div>'
                        f'<div class="tx-date">{pd.Timestamp(last["date"]).strftime("%Y-%m-%d")} · {sid}</div></div>'
                        f'<div class="tx-val {tone}">{pattern.format(last["value"])}</div></div>')
        ui.html("".join(rows))

    g, n = ui.split("mid", [1, 1.5])
    with g, ui.hud("globe"):
        ui.hud_title("US ⇄ Japan corridor", "日米金利")
        chart(globe_chart(f"US {fmt(us_v, '{:.2f}%')}", f"JP {fmt(jp_v, '{:.2f}%')}"))
        if full_reg:
            ui.html(f'<div class="readouts"><div class="ro" title="IFE slope, full sample"><div>IFE slope, full sample</div><b>{full_reg["slope"]:.2f}</b></div>'
                    f'<div class="ro"><div>95% CI</div><b>{full_reg["slope_ci_low"]:.2f} to {full_reg["slope_ci_high"]:.2f}</b></div>'
                    f'<div class="ro"><div>n (years)</div><b>{full_reg["n"]}</b></div></div>')
        else:
            ui.html('<div class="readouts"><div class="ro"><div>IFE slope, full sample</div><b>N/A</b></div></div>')
            st.caption("Fewer than 3 aligned years.")
    with n, ui.hud("notes"):
        ui.hud_title("Interpretation", "解釈")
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
        ui.notes(notes)

    with ui.hud("coverage"):
        ui.hud_title("Data coverage", "データ範囲")
        coverage = pd.DataFrame([{
            "Series": sid,
            "First observation": pd.Timestamp(data[sid]["date"].min()).strftime("%Y-%m-%d"),
            "Last observation": pd.Timestamp(data[sid]["date"].max()).strftime("%Y-%m-%d"),
            "Observations": int(len(data[sid])),
            "Missing values": int(data[sid]["value"].isna().sum()),
        } for sid in SERIES])
        st.dataframe(coverage, width="stretch", hide_index=True)

elif page == "PPP & Currency Misalignment":
    base_year = int(ppp_all["year"].iloc[0]) if not ppp_all.empty else None
    st.caption(f"Base year: {base_year}. S(0) is the year-end JPY per USD in {base_year}; both price indices equal 100 in {base_year}. Misalignment is zero in the base year by construction.")
    k1, k2, k3, k4 = ui.grid("ppp", 4)
    with k4, ui.card("tolerance"):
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
        with k1:
            ui.kpi(f"Actual spot, {int(last['year'])}", f'{last["actual_spot"]:.3f}', "Year-end JPY per USD", kind="Actual")
        with k2:
            ui.kpi(f"PPP-implied spot, {int(last['year'])}", f'{last["ppp_spot"]:.3f}', "Relative-PPP benchmark", kind="Theoretical")
        with k3:
            ui.kpi("Misalignment", f'{last["misalignment_pct"]:+.2f}%', classify(last["misalignment_pct"]))
        with ui.card("ppp_line"):
            chart(line_chart(ppp, "year", ["actual_spot", "ppp_spot"], ["Actual spot", "PPP-implied spot"],
                             "Actual vs PPP-implied USD/JPY (JPY per USD)", theoretical=["ppp_spot"]))
        with ui.card("ppp_bars"):
            chart(misalignment_chart(ppp))
        st.caption("Positive misalignment means actual JPY per USD exceeds the PPP benchmark (USD relatively strong). The tolerance is a dashboard classification choice, not a theoretical PPP threshold.")
        with ui.hud("ppp_table"):
            ui.hud_title("PPP analysis", "データ表")
            st.dataframe(ppp, width="stretch", hide_index=True)
            st.download_button("Download PPP analysis CSV (full sample)", ppp_all.to_csv(index=False), "ppp_analysis.csv", "text/csv")
    methodology("""
- Price index: P(t) = P(t-1) × (1 + inflation(t)/100), base year = 100.
- PPP-implied rate: S(PPP,t) = S(0) × [P(JP,t)/P(JP,0)] / [P(US,t)/P(US,0)].
- Misalignment (%) = (Actual − PPP) / PPP × 100.
- PPP here is a long-run relative benchmark, not a forecast. Deviations can persist because of non-tradable goods, productivity gaps, trade barriers, capital flows and short-run volatility.
        """)

elif page == "Interest Rate Parity":
    st.caption("Covered interest parity uses a theoretical forward. No observed forward quotations are in the dataset.")
    if irp.empty:
        st.warning("IRP analysis unavailable for the selected period: insufficient aligned monthly data.")
    else:
        valid = irp.dropna(subset=["rate_diff_pp"])
        last = valid.iloc[-1] if not valid.empty else None
        cip_valid = irp.dropna(subset=["cip_forward"])
        cl = cip_valid.iloc[-1] if not cip_valid.empty else None
        x1, x2, x3 = ui.grid("irp", 3)
        with x1:
            ui.kpi("Latest rate differential (US − JP)", fmt(last["rate_diff_pp"] if last is not None else None, "{:+.2f} pp"),
                   f"Month {last['date'].strftime('%Y-%m') if last is not None else 'n/a'}", kind="Actual")
        with x2:
            ui.kpi("Theoretical CIP forward (JPY per USD)", fmt(cl["cip_forward"] if cl is not None else None, "{:.3f}"),
                   f"Spot used: {fmt(cl['spot'] if cl is not None else None, '{:.3f}')} at {cl['date'].strftime('%Y-%m') if cl is not None else 'n/a'}; T = 0.25",
                   kind="Theoretical")
        with x3:
            ui.kpi("Months with both rates and spot", int(irp["rate_diff_pp"].notna().sum()), "Aligned monthly observations")
        c1, c2 = ui.split("irp", 2)
        with c1, ui.card("irp_rates"):
            ui.section("Interest rates (annualised, %)")
            chart(line_chart(irp, "date", ["us_rate_pct", "jp_rate_pct"],
                             ["US 3M rate (%)", "Japan 3M rate (%)"], "Short-term interest rates"))
        with c2, ui.card("irp_uip"):
            ui.section("UIP: expected vs realised three-month change in JPY per USD (%)")
            chart(line_chart(irp, "date", ["uip_expected_pct", "realised_fx_change_pct"],
                             ["UIP-implied expected change", "Subsequent realised change"], "Three-month FX change (%)",
                             theoretical=["uip_expected_pct"]))
        st.download_button("Download IRP and carry CSV (full sample)", irp_all.to_csv(index=False), "irp_carry_analysis.csv", "text/csv")
    methodology("""
- F = S × (1 + i_JP·T) / (1 + i_US·T), T = 0.25 (90/360), rates in decimals, S and F in JPY per USD. This is a theoretical benchmark, not an observed forward quote, so it cannot measure CIP deviations.
- UIP expected change = (i_JP − i_US) × T × 100. Realised change = (S(t+3M)/S(t) − 1) × 100, matched to the first month-end on or after the target date. The UIP is an expectation relationship and realised moves can differ substantially.
        """)

elif page == "Carry Trade Tracker":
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
            x0, x1, x2, x3 = ui.grid("carry", 4)
            with x0, ui.card("notional"):
                capital = st.number_input("Starting notional (JPY)", min_value=1000, value=1_000_000, step=1000)
            summary = carry_summary(irp, capital)
            with x1:
                ui.kpi("Latest 3M carry return", f'{last["carry_return_pct"]:+.2f}%',
                       f"Period {last['date'].strftime('%Y-%m-%d')} to {last['future_date_3m'].strftime('%Y-%m-%d')}",
                       tone=ui.sign(last["carry_return_pct"]))
            if not summary.empty:
                cum = (summary["cumulative_index"].iloc[-1] - 1) * 100
                with x2:
                    ui.kpi("Cumulative return, non-overlapping", f"{cum:+.2f}%",
                           f"{len(summary)} consecutive, non-overlapping periods within the selected years", tone=ui.sign(cum))
                with x3:
                    ui.kpi("Maximum drawdown", f'{summary["drawdown_pct"].min():.2f}%', "Peak-to-trough on the cumulative index",
                           tone=ui.sign(summary["drawdown_pct"].min()))
                with ui.card("carry_chart"):
                    chart(carry_chart(summary))
                with ui.hud("carry_table"):
                    ui.hud_title("Carry periods", "期間")
                    st.dataframe(summary, width="stretch", hide_index=True)
                    st.download_button("Download carry periods CSV (selected years)", summary.to_csv(index=False), "carry_periods.csv", "text/csv")
    methodology("""
- Carry return (%) = {[S(t+3M)/S(t)] × [(1 + i_US·T)/(1 + i_JP·T)] − 1} × 100.
- The strategy benefits from the rate differential but is exposed to yen moves that can eliminate or reverse the gain.
- Cumulative performance chains only non-overlapping three-month periods. Overlapping returns are never compounded as independent investments.
        """)

elif page == "International Fisher Effect":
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
            x1, x2, x3, x4 = ui.grid("ife", 4)
            with x1:
                ui.kpi("Slope β", f"{reg['slope']:.3f}", f"95% CI {reg['slope_ci_low']:.3f} to {reg['slope_ci_high']:.3f}")
            with x2:
                ui.kpi("Intercept α (pp)", f"{reg['intercept']:.3f}", "OLS constant")
            with x3:
                ui.kpi("R²", f"{reg['r_squared']:.3f}", "Share of variance explained")
            with x4:
                ui.kpi("Observations (years)", reg["n"], "Aligned annual observations")
            st.caption(f"p-value for H0: β = 0 is {reg['p_value']:.4f}. IFE predicts β ≈ 1, which is what the confidence interval tests.")
            if reg["n"] < 10:
                st.warning(f"Only {reg['n']} annual observations: limited statistical power and a wide confidence interval.")
            inside = reg["slope_ci_low"] <= 1 <= reg["slope_ci_high"]
            st.write(f"- The 95% CI {'includes' if inside else 'excludes'} the theoretical slope of 1 for this period. This is a descriptive ex-post diagnostic and does not establish causation.")
        cols = ui.split("ife", 2) if len(ife) >= 3 else [st.container()]
        with cols[0], ui.card("ife_lines"):
            chart(line_chart(ife, "year", ["nominal_diff_pp", "inflation_diff_pp", "real_diff_pp"],
                             ["Nominal differential", "Inflation differential", "Approx. real differential"],
                             "US minus Japan differentials (percentage points)"))
        if len(ife) >= 3:
            with cols[1], ui.card("ife_scatter"):
                chart(scatter_chart(ife))
        with ui.hud("ife_table"):
            ui.hud_title("IFE analysis", "データ表")
            st.dataframe(ife, width="stretch", hide_index=True)
            st.download_button("Download IFE analysis CSV (full sample)", ife_all.to_csv(index=False), "ife_analysis.csv", "text/csv")
    methodology("""
- Annual nominal rate = mean of valid monthly three-month rates in the calendar year. Real rate = (1 + nominal)/(1 + inflation) − 1, in decimals.
- Regression: (i_US − i_JP) = α + β(π_US − π_JP) + ε, all in percentage points. Under equal real rates β ≈ 1.
- Realised inflation is not expected inflation. Results are ex-post and descriptive.
        """)

elif page == "Data & Methodology":
    st.markdown(f"Source: {source_note}. Series identifiers and frequencies below match the FRED IDs in the project specification.")
    with ui.hud("series"):
        ui.hud_title("FRED series", "系列")
        ui.html('<table class="hud-table"><tr><th>Series</th><th>Description</th><th>Frequency</th></tr>'
                + "".join(f"<tr><td>{sid}</td><td>{d}</td><td>{f}</td></tr>" for sid, (d, f, _, _) in SERIES_INFO.items())
                + "</table>")
    ui.section("Data quality report")
    st.caption("Rules: duplicate dates are refused, not silently dropped. Non-numeric values and FRED's '.' marker are counted as missing and never filled or interpolated.")
    cols = ui.grid("dq", 4)
    for i, (sid, df) in enumerate(data.items()):
        with cols[i % 4], ui.hud(f"dq_{sid}"):
            ui.hud_title(sid)
            st.dataframe(data_quality_report(df), width="stretch", hide_index=True)
    st.markdown("See `methodology.md` in the project folder for equations, transformations, assumptions and limitations.")

ui.footer(["USD/JPY | International Financial Management", "PPP • Interest Rate Parity • Carry Trade • International Fisher Effect",
           f"Source: {source_note}", "Historical data · not investment advice"])
