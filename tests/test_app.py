"""End-to-end smoke tests of app.py via Streamlit's AppTest.

IMPORTANT: these tests use SYNTHETIC random series, generated here, to exercise the UI code paths.
They are not FRED data and no result from them is reported as a finding."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import data_loader

APP = str(Path(__file__).resolve().parents[1] / "app.py")
PAGES = ["Overview", "PPP & Currency Misalignment", "Interest Rate Parity",
         "Carry Trade Tracker", "International Fisher Effect", "Data & Methodology"]


def synthetic_fred(first_year=1995, last_year=2024):
    """SYNTHETIC placeholder data for UI testing only."""
    rng = np.random.default_rng(42)
    daily = pd.bdate_range(f"{first_year}-01-02", f"{last_year}-12-31")
    fx = 110 * np.exp(np.cumsum(rng.normal(0, 0.005, len(daily))))
    monthly = pd.date_range(f"{first_year}-01-01", f"{last_year}-12-01", freq="MS")
    annual = pd.date_range(f"{first_year}-01-01", f"{last_year}-01-01", freq="YS")
    us_rate = 3 + rng.normal(0, 0.2, len(monthly))
    jp_rate = 0.5 + rng.normal(0, 0.05, len(monthly))
    us_infl = 2.5 + rng.normal(0, 0.3, len(annual))
    jp_infl = 0.5 + rng.normal(0, 0.3, len(annual))
    cpi = 100 * np.cumprod(np.full(len(monthly), 1.002))
    fx_m = pd.Series(fx, index=daily).resample("MS").mean().reindex(monthly).to_numpy()
    return {
        "DEXJPUS": pd.DataFrame({"date": daily, "value": fx}),
        "EXJPUS": pd.DataFrame({"date": monthly, "value": fx_m}),
        "IR3TIB01USM156N": pd.DataFrame({"date": monthly, "value": us_rate}),
        "IR3TIB01JPM156N": pd.DataFrame({"date": monthly, "value": jp_rate}),
        "FPCPITOTLZGUSA": pd.DataFrame({"date": annual, "value": us_infl}),
        "FPCPITOTLZGJPN": pd.DataFrame({"date": annual, "value": jp_infl}),
        "CPIAUCSL": pd.DataFrame({"date": monthly, "value": cpi}),
    }


@pytest.fixture
def workdir(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)  # app writes data/processed relative to cwd
    st.cache_data.clear()
    yield tmp_path
    st.cache_data.clear()


def _no_exceptions(at, context):
    assert not at.exception, (context, [e.value for e in at.exception])


def test_all_pages_render_with_synthetic_full_history(workdir, monkeypatch):
    monkeypatch.setattr(data_loader, "load_all_data", synthetic_fred)
    at = AppTest.from_file(APP, default_timeout=180).run()
    _no_exceptions(at, "initial load")
    for page in PAGES:
        at.sidebar.radio[0].set_value(page).run()
        _no_exceptions(at, page)
    assert (workdir / "data" / "processed" / "ppp_analysis.csv").exists()


def test_all_pages_survive_short_and_insufficient_history(workdir, monkeypatch):
    monkeypatch.setattr(data_loader, "load_all_data", lambda: synthetic_fred(2000, 2001))
    at = AppTest.from_file(APP, default_timeout=180).run()
    _no_exceptions(at, "short history")
    for page in PAGES:
        at.sidebar.radio[0].set_value(page).run()
        _no_exceptions(at, f"short history: {page}")


def test_fetch_failure_shows_upload_fallback_without_crashing(workdir, monkeypatch):
    def fail():
        raise RuntimeError("simulated network block")
    monkeypatch.setattr(data_loader, "load_all_data", fail)
    at = AppTest.from_file(APP, default_timeout=180).run()
    _no_exceptions(at, "fetch failure")
    assert any("FRED data retrieval failed" in e.value for e in at.error)
