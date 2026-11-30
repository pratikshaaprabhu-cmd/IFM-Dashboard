# Three-minute presentation script: USD/JPY dashboard

**[Opening, about 20 seconds]**
My dashboard analyses the USD/JPY exchange rate through three International Financial Management frameworks: purchasing power parity, interest rate parity with a carry trade, and the International Fisher Effect. I chose USD/JPY because the two economies have very different inflation and interest rate histories. The exchange rate is quoted as Japanese yen per US dollar, so an increase means the yen weakened.

**[Data, about 25 seconds]**
All inputs come from FRED: daily USD/JPY spot, US and Japanese three-month interbank rates, and annual CPI inflation for both countries. Each series is aligned at its own frequency. Month-end and year-end rates come from the last valid daily observation, and missing values are never filled. The binding constraint is the Japanese rate series, which starts in April 2002. So the carry and IFE analysis covers 2002 onward, and PPP covers 1971 to 2024.

**[PPP, about 35 seconds]**
PPP compares the actual rate with a relative-price benchmark. Price indices come from annual inflation, with the base year 1971 set to 100, and the benchmark uses the 1971 rate as its starting point. In 2024 the actual rate was 157.37 yen per dollar and the PPP-implied rate was 133.84. That is a misalignment of +17.6%, meaning the dollar was relatively strong against the yen. PPP is a long-run benchmark, not a forecast, and it can persist for years.

**[Interest rate parity and carry, about 45 seconds]**
The theoretical covered-interest-parity forward is calculated from the rate differential, but the dataset has no observed forward quotes, so I cannot test arbitrage. In September 2026 the US three-month rate was 3.94% and Japan's was 1.68%, a differential of +2.26 percentage points. A JPY-funded, USD-invested strategy, run over non-overlapping three-month periods from April 2002 to May 2026, gives a cumulative return of +85.8% before transaction costs, with a maximum drawdown of −33.3%. That result is a simplified historical proxy, not an executable return.

**[IFE, about 35 seconds]**
The International Fisher Effect says the nominal rate differential should move one-for-one with the inflation differential. Over 23 years from 2002 to 2024, the estimated slope is 0.12, with a 95% confidence interval of −0.40 to 0.63. The interval excludes the theoretical value of 1. I use realised inflation as a proxy for expected inflation, so this is an ex-post diagnostic. Two years are partial in the data, 2002 and 2020, and excluding them gives a slope of 0.10 with the same conclusion.

**[Closing, about 20 seconds]**
The dashboard shows how inflation, interest rates and exchange rates connect. It also shows the limits of these relationships: a long-run PPP benchmark, a theoretical forward with no market quote, a carry return before costs, and an ex-post IFE test. The main finding is that, over this sample, the nominal rate differential has not tracked the inflation differential one-for-one. The reasons could be the realised-inflation proxy, data limits, or a real departure from the theory, and this dataset cannot separate them.
