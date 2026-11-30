"""Calculation tests. All inputs are hand-built small fixtures (no FRED data), and
expected values are computed by hand in the assertions, not by re-running the code."""
import numpy as np
import pandas as pd
import pytest

from calculations import build_ppp, build_irp_uip_carry, build_ife, carry_summary, ife_regression
from data_loader import parse_fred_csv


def _annual(years, values):
    return pd.DataFrame({"date": pd.to_datetime([f"{y}-01-01" for y in years]), "value": values})


def _monthly_rates(start, values):
    return pd.DataFrame({"date": pd.date_range(start, periods=len(values), freq="MS"), "value": values})


def _month_end_spot(start, values):
    # Same normalisation as data_loader.prepare_monthly_spot: month-start timestamps.
    idx = pd.date_range(start, periods=len(values), freq="ME")
    return pd.DataFrame({"date": idx.to_period("M").to_timestamp(), "spot": values})


# 1. Relative PPP + 2. Currency misalignment (shared base year and JPY-per-USD convention)
def test_ppp_base_year_and_formula():
    annual_spot = pd.DataFrame({"year": [2000, 2001, 2002],
                                "date": pd.to_datetime(["2000-12-31", "2001-12-31", "2002-12-31"]),
                                "actual_spot": [100.0, 100.0, 100.0]})
    us = _annual([2000, 2001, 2002], [9.0, 2.0, 2.0])   # 2000 value unused in index, needed for alignment
    jp = _annual([2000, 2001, 2002], [9.0, 0.0, -1.0])
    out = build_ppp(us, jp, annual_spot).set_index("year")

    # Base year: indices = 100 and PPP-implied rate equals S(0) exactly, so misalignment is 0.
    assert out.loc[2000, "ppp_spot"] == pytest.approx(100.0)
    assert out.loc[2000, "misalignment_pct"] == pytest.approx(0.0)
    # US index 2002 = 100*1.02*1.02 = 104.04; JP index 2002 = 100*1.00*0.99 = 99.
    # PPP = S0 * (JP/JP0) / (US/US0) = 100 * 0.99 / 1.0404
    expected_ppp = 100 * 0.99 / 1.0404
    assert out.loc[2002, "ppp_spot"] == pytest.approx(expected_ppp)
    # Misalignment = (actual - PPP) / PPP * 100
    assert out.loc[2002, "misalignment_pct"] == pytest.approx((100 - expected_ppp) / expected_ppp * 100)


def test_misalignment_sign_follows_jpy_per_usd_convention():
    annual_spot = pd.DataFrame({"year": [2000, 2001], "date": pd.to_datetime(["2000-12-31", "2001-12-31"]),
                                "actual_spot": [100.0, 110.0]})  # yen weakens: more JPY per USD
    us = _annual([2000, 2001], [1.0, 1.0])
    jp = _annual([2000, 2001], [1.0, 1.0])
    out = build_ppp(us, jp, annual_spot).set_index("year")
    # Inflation equal, so PPP stays at 100; actual 110 > PPP -> positive misalignment (USD stronger).
    assert out.loc[2001, "ppp_spot"] == pytest.approx(100.0)
    assert out.loc[2001, "misalignment_pct"] == pytest.approx(10.0)


def test_ppp_does_not_bridge_missing_inflation_year():
    annual_spot = pd.DataFrame({"year": [2000, 2001, 2002], "date": pd.to_datetime(["2000-12-31", "2001-12-31", "2002-12-31"]),
                                "actual_spot": [100.0, 100.0, 100.0]})
    us = _annual([2000, 2002], [1.0, 1.0])          # 2001 inflation missing
    jp = _annual([2000, 2001, 2002], [1.0, 1.0, 1.0])
    out = build_ppp(us, jp, annual_spot).set_index("year")
    assert out.loc[2000, "ppp_spot"] == pytest.approx(100.0)
    assert np.isnan(out.loc[2002, "ppp_spot"])      # chain broken by the gap: left missing, not bridged


# 3. CIP-implied forward rate
def test_cip_forward_hand_computed():
    us = _monthly_rates("2024-01-01", [5.0] * 4)
    jp = _monthly_rates("2024-01-01", [1.0] * 4)
    spot = _month_end_spot("2024-01-01", [150.0, 151.0, 152.0, 153.0])
    out = build_irp_uip_carry(us, jp, spot)
    # F = S * (1 + i_JP*T) / (1 + i_US*T), T = 0.25, JPY per USD
    assert out.iloc[0]["cip_forward"] == pytest.approx(150 * (1 + 0.01 * 0.25) / (1 + 0.05 * 0.25))


# 4. UIP expected change + 5. Realised change + 9. date matching
def test_uip_expected_and_realised_change_with_exact_match():
    us = _monthly_rates("2024-01-01", [5.0] * 4)
    jp = _monthly_rates("2024-01-01", [1.0] * 4)
    spot = _month_end_spot("2024-01-01", [150.0, 151.0, 152.0, 153.0])
    out = build_irp_uip_carry(us, jp, spot).set_index("date")
    jan = out.loc[pd.Timestamp("2024-01-01")]
    assert jan["uip_expected_pct"] == pytest.approx((0.01 - 0.05) * 0.25 * 100)   # -1.0 %
    assert jan["realised_fx_change_pct"] == pytest.approx((153 / 150 - 1) * 100)  # +2.0 %
    assert jan["future_lag_months"] == 3


def test_date_matching_uses_first_later_observation_and_flags_lag():
    us = _monthly_rates("2024-01-01", [5.0] * 6)
    jp = _monthly_rates("2024-01-01", [1.0] * 6)
    # April spot missing: Jan's 3-month target (Apr) must match May, and the lag must be visible.
    spot = _month_end_spot("2024-01-01", [150.0, 151.0, 152.0, 0.0, 154.0, 155.0]).drop(index=3)
    out = build_irp_uip_carry(us, jp, spot).set_index("date")
    jan = out.loc[pd.Timestamp("2024-01-01")]
    assert jan["future_date_3m"] == pd.Timestamp("2024-05-01")
    assert jan["future_lag_months"] == 4
    assert jan["realised_fx_change_pct"] == pytest.approx((154 / 150 - 1) * 100)


# 6. Carry trade return
def test_carry_return_formula_direction():
    us = _monthly_rates("2024-01-01", [5.0] * 4)
    jp = _monthly_rates("2024-01-01", [1.0] * 4)
    spot = _month_end_spot("2024-01-01", [150.0, 151.0, 152.0, 153.0])
    out = build_irp_uip_carry(us, jp, spot).set_index("date")
    # Long USD / short JPY: (S_t+3 / S_t) * (1 + i_US T) / (1 + i_JP T) - 1
    expected = ((153 / 150) * (1 + 0.05 * 0.25) / (1 + 0.01 * 0.25) - 1) * 100
    assert out.loc[pd.Timestamp("2024-01-01"), "carry_return_pct"] == pytest.approx(expected)


def test_carry_return_negative_when_yen_appreciates_more_than_differential():
    us = _monthly_rates("2024-01-01", [5.0] * 4)
    jp = _monthly_rates("2024-01-01", [1.0] * 4)
    spot = _month_end_spot("2024-01-01", [150.0, 149.0, 148.0, 140.0])  # yen strengthens sharply
    out = build_irp_uip_carry(us, jp, spot).set_index("date")
    assert out.loc[pd.Timestamp("2024-01-01"), "carry_return_pct"] < 0


# Non-overlapping cumulative performance
def test_cumulative_carry_uses_non_overlapping_periods():
    n = 12
    us = _monthly_rates("2024-01-01", [5.0] * n)
    jp = _monthly_rates("2024-01-01", [1.0] * n)
    spot = _month_end_spot("2024-01-01", [150.0] * n)  # flat spot: every period return identical
    irp = build_irp_uip_carry(us, jp, spot)
    r = (1 * (1 + 0.05 * 0.25) / (1 + 0.01 * 0.25)) - 1
    summary = carry_summary(irp, capital=1_000_000)
    # Valid starts Jan..Sep. Non-overlapping starts: Jan, Apr, Jul -> 3 periods (overlapping would give 9).
    assert list(summary["date"].dt.month) == [1, 4, 7]
    assert len(summary) == 3
    assert summary["cumulative_index"].iloc[-1] == pytest.approx((1 + r) ** 3)


# 7. Ex-post real interest rate + 8. Annual aggregation
def test_annual_aggregation_and_ex_post_real_rate():
    us_rates = _monthly_rates("2024-01-01", [5.0] * 12)
    jp_rates = _monthly_rates("2024-01-01", [1.0] * 12)
    us_infl = _annual([2024], [2.0])
    jp_infl = _annual([2024], [0.5])
    out = build_ife(us_rates, jp_rates, us_infl, jp_infl).iloc[0]
    assert out["us_nominal_pct"] == pytest.approx(5.0)
    assert out["us_real_pct"] == pytest.approx((1.05 / 1.02 - 1) * 100)
    assert out["jp_real_pct"] == pytest.approx((1.01 / 1.005 - 1) * 100)
    assert out["nominal_diff_pp"] == pytest.approx(4.0)
    assert out["inflation_diff_pp"] == pytest.approx(1.5)


def test_annual_mean_ignores_missing_monthly_values():
    values = list(range(1, 13))
    values[3] = np.nan                      # drop April's value (4)
    us_rates = _monthly_rates("2024-01-01", values)
    jp_rates = _monthly_rates("2024-01-01", [1.0] * 12)
    out = build_ife(us_rates, jp_rates, _annual([2024], [2.0]), _annual([2024], [0.5])).iloc[0]
    assert out["us_nominal_pct"] == pytest.approx((78 - 4) / 11)   # not (78-4)/12, not 0-filled


# IFE regression: correct alignment and slope recovery
def test_ife_regression_recovers_known_slope():
    df = pd.DataFrame({"inflation_diff_pp": [0.0, 1.0, 2.0, 3.0, 4.0]})
    df["nominal_diff_pp"] = 2.0 + 0.5 * df["inflation_diff_pp"]   # exact, slope 0.5, intercept 2
    res = ife_regression(df)
    assert res["slope"] == pytest.approx(0.5)
    assert res["intercept"] == pytest.approx(2.0)
    assert res["r_squared"] == pytest.approx(1.0)
    assert res["n"] == 5
    assert res["slope_ci_low"] <= 0.5 <= res["slope_ci_high"]


def test_ife_regression_insufficient_sample_returns_none():
    df = pd.DataFrame({"inflation_diff_pp": [1.0, 2.0], "nominal_diff_pp": [1.0, 2.0]})
    assert ife_regression(df) is None


# 10. Missing-data handling
def test_missing_monthly_rate_gives_nan_not_crash():
    us = _monthly_rates("2024-01-01", [5.0, np.nan, 5.0, 5.0])
    jp = _monthly_rates("2024-01-01", [1.0] * 4)
    spot = _month_end_spot("2024-01-01", [150.0, 151.0, 152.0, 153.0])
    out = build_irp_uip_carry(us, jp, spot).set_index("date")
    assert np.isnan(out.loc[pd.Timestamp("2024-02-01"), "carry_return_pct"])
    assert np.isfinite(out.loc[pd.Timestamp("2024-01-01"), "carry_return_pct"])


def test_fred_parser_handles_missing_marker_and_rejects_duplicates():
    ok = b"observation_date,DEXJPUS\n2024-01-02,141.2\n2024-01-03,.\n2024-01-04,142.0\n"
    df = parse_fred_csv(ok)
    assert len(df) == 3
    assert df["value"].isna().sum() == 1
    dup = b"observation_date,DEXJPUS\n2024-01-02,141.2\n2024-01-02,141.3\n"
    with pytest.raises(ValueError, match="duplicate"):
        parse_fred_csv(dup)
