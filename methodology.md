# Methodology: USD/JPY International Financial Management Dashboard

## 1. Objective and currency quotation
The project examines the USD/JPY exchange rate using three international finance frameworks: relative Purchasing Power Parity (PPP), interest-rate parity and carry-trade relationships, and the International Fisher Effect (IFE). The exchange rate is consistently quoted as Japanese yen per one U.S. dollar (JPY per USD).

## 2. Data and sample construction
Duplicate observation dates cause the load to stop with an explicit message rather than being silently dropped. Non-numeric values and FRED's "." marker are treated as missing and counted in the data quality report. Historical observations are retrieved from Federal Reserve Economic Data (FRED): DEXJPUS (daily spot), EXJPUS (monthly average spot, supplementary), IR3TIB01USM156N (U.S. three-month interbank rate), IR3TIB01JPM156N (Japanese three-month interbank rate), FPCPITOTLZGUSA and FPCPITOTLZGJPN (annual CPI inflation), and CPIAUCSL (supplementary U.S. CPI index). Daily spot observations are aggregated to the last available observation in each month or calendar year. Interest-rate series are aligned by calendar month. Annual inflation series are aligned by calendar year. Missing observations are not fabricated or silently forward-filled.

## 2a. Sample period and coverage (FRED files retrieved 2026-11-30)
- PPP: annual spot and inflation, 1971 to 2024. Limited by US inflation (FPCPITOTLZGUSA), which ends in 2024. Base year 1971.
- Interest rate parity and carry trade: April 2002 to September 2026 for rates, and spot to November 2026. Limited by the Japanese 3M series, which starts 2002-04. Carry periods run April 2002 to May 2026 (97 non-overlapping periods).
- IFE: 2002 to 2024 (23 years). 2002 averages nine Japanese months and 2020 averages eleven US months; both are disclosed as partial years.
- Missing observations: DEXJPUS holidays (572, FRED "."), one US 3M month (April 2020), one CPI month (October 2025, supplementary only).

## 3. PPP and currency misalignment
The base year is the first year in which the year-end spot and both inflation series are all available. S(0) and both price indices (equal to 100) refer to that same year, so misalignment is zero in the base year. A gap in the annual chain leaves later years missing rather than bridging it.
Annual price-level indices are constructed from a common base year of 100:
P_t = P_(t-1) × (1 + π_t/100).
Relative PPP is estimated as:
S_t^PPP = S_0 × (P_JP,t/P_JP,0) / (P_US,t/P_US,0).
Misalignment is:
[(S_actual − S_PPP)/S_PPP] × 100.
A positive value means actual JPY per USD exceeds the PPP-implied rate, indicating relative USD overvaluation against JPY under this benchmark. PPP is interpreted as a long-run benchmark, not a short-term forecast. The dashboard's default ±2% tolerance is a user-selected classification threshold, not a theoretical rule.

## 4. Interest-rate parity and carry trade
The theoretical three-month CIP forward rate is:
F = S × (1 + i_JP T)/(1 + i_US T), where rates are decimals and T = 0.25 (90/360). The available FRED inputs do not include observed USD/JPY forward quotations, so the calculation is theoretical and does not constitute an empirical CIP deviation test.

UIP-implied expected exchange-rate movement is approximated as:
Expected %ΔS = (i_JP − i_US) × T × 100.
This is compared with the subsequent realised change:
Realised %ΔS = [(S_t+3m/S_t) − 1] × 100.
The starting-period interest rates are used, and the first available month-end observation on or after the three-calendar-month target is selected. If a month is missing, that match can fall later than three months; the dashboard reports how many periods matched exactly. The return formula still uses T = 0.25, so a longer matched interval is a disclosed approximation, not corrected.

The simplified JPY-funded USD carry return is:
[(S_t+3m/S_t) × (1 + i_US T)/(1 + i_JP T) − 1] × 100.
It excludes transaction costs, bid-ask spreads, funding spreads, taxes, collateral and liquidity constraints. Cumulative results use non-overlapping holding periods.

## 5. International Fisher Effect diagnostic
The Fisher equation is (1+i) = (1+R)(1+π), giving:
R = (1+i)/(1+π) − 1.
Monthly nominal rates are averaged within each calendar year and aligned with annual inflation. Approximate real rates are ex-post because realised inflation is used.

The diagnostic regression is:
(i_US − i_JP)_t = α + β(π_US − π_JP)_t + ε_t.
The dashboard reports the slope with its 95% confidence interval, the intercept, R², the p-value for H0: β = 0 and the number of annual observations. The IFE prediction β ≈ 1 is assessed through the confidence interval, because the p-value tests against zero, not against one. A slope near one is consistent with the equal-real-interest-rate version of the relationship, but this regression is not a conclusive forward-looking IFE test. Expected inflation and expected exchange-rate changes are not available in the selected data.

## 6. AI interpretation logic
Any optional AI-generated narrative must use only validated calculated outputs. Python performs all numerical calculations. AI may explain the direction and limitations of results but may not invent values, change calculations or present theoretical CIP values as market quotations. The application remains functional without an AI API key.

## 7. Limitations
Results depend on the coverage and definitions of the selected FRED series. Annual inflation and monthly interest rates have different frequencies and are aligned only at annual level for IFE. PPP price indices are constructed from annual inflation rates. Carry returns are simplified historical proxies, not executable strategy returns. Regression findings are descriptive diagnostics and should not be interpreted as causal evidence.
