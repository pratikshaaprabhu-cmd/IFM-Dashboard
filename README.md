# USD/JPY International Financial Management Dashboard

A Streamlit dashboard for historical analysis of Purchasing Power Parity (PPP), interest-rate parity diagnostics, a hypothetical JPY-funded USD carry strategy, and the International Fisher Effect (IFE).

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Run tests
```bash
pytest
```
`pytest.ini` puts the project root on the import path. `tests/test_calculations.py` uses hand-built fixtures with hand-computed expected values. `tests/test_app.py` runs the real app with synthetic placeholder series to exercise every page; those series are not FRED data.

## Frontend
- `ui.py` holds the theme CSS and small HTML builders (glass cards, HUD panels, KPI tiles). It contains no financial logic.
- `visualisations.py` registers the `ifm` Plotly template; theoretical benchmarks (PPP-implied rate, UIP expected change) are drawn dashed and tagged "Theoretical" so they are never read as observed data.
- `.streamlit/config.toml` sets the base widget theme.
- All calculations stay in `calculations.py`, `data_loader.py` and `validation.py`.

## If FRED cannot be reached
The app shows the error and asks for seven uploaded CSV files (DEXJPUS, EXJPUS, IR3TIB01USM156N, IR3TIB01JPM156N, FPCPITOTLZGUSA, FPCPITOTLZGJPN, CPIAUCSL). Download each from `https://fred.stlouisfed.org/graph/fredgraph.csv?id=<SERIES_ID>` and keep FRED's original headers.

## Run in Google Colab
1. Upload this project ZIP to Google Drive or Colab.
2. Extract it in the Colab runtime.
3. Install dependencies with `!pip install -r requirements.txt`.
4. Start Streamlit using a tunnel service only if you need to view it inside Colab. For stable public hosting, deploy from GitHub to Streamlit Community Cloud.

## Deploy
1. Create a GitHub repository and upload the project files.
2. Visit https://share.streamlit.io/
3. Connect GitHub, select the repository and choose `app.py` as the entry point.
4. Deploy.

## Data
The application downloads FRED CSV series: DEXJPUS, EXJPUS, IR3TIB01USM156N, IR3TIB01JPM156N, FPCPITOTLZGUSA, FPCPITOTLZGJPN and CPIAUCSL.

## Important interpretation limits
- Exchange rate is JPY per USD.
- PPP is a long-run benchmark.
- CIP is theoretical because observed forward quotations are not included.
- UIP expected changes are compared with subsequent realised changes.
- Carry strategy is a simplified historical proxy before costs.
- IFE uses realised inflation as an ex-post proxy, not expected inflation.
