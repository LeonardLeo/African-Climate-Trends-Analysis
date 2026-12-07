# African Climate Trends Analysis

An investigation of historical daily temperature records from selected African countries. It examines changes in recorded temperature anomalies, monthly reporting coverage and the sensitivity of estimated trends to missing observations.

## Data and methodology

The original `Africa_climate_change.csv` contains dates, country labels, precipitation and minimum, maximum and average temperature fields. The analysis does not assume a temperature unit or an upstream licence without source documentation. Multiple records share a country and date, and there is no station identifier or geographic weight. Consequently, the daily calculation is the arithmetic mean of available recorded averages, not an area-weighted national temperature estimate.

The pipeline checks dates, country labels and numeric values, and audits inconsistent minimum, maximum and average values. It retains repeated rows because their station identity cannot be established. Each available day contributes equally to its monthly average; months require at least 80% of calendar days to have a reported daily mean. Monthly anomalies use a country- and calendar-month-specific 1981–2010 reference mean, requiring at least 15 eligible reference years. Annual anomalies require all twelve monthly anomalies. Theil–Sen slopes are descriptive, with a separate 95% monthly coverage sensitivity analysis.

The results cannot establish national warming rates independently of station coverage or sampling changes. No future climate projections are made.

## Run

```bash
python -m pip install -r requirements-analysis.txt
python -m unittest -v test_climate_trends
python climate_trends.py
```

The workflow writes monthly coverage, monthly and annual anomalies, source fingerprint, trend estimates and four figures to `results/`. The original scripts and charts remain available.

## Verified findings

The [original-data execution](https://github.com/LeonardLeo/African-Climate-Trends-Analysis/actions/runs/47805534081) processed 464,815 records across Angola, Cameroon, Egypt, Senegal and Tunisia, from 1 January 1980 to 23 August 2023. Of 70,823 observed country-days, 62,885 had multiple source rows. Average temperature was missing on 6,376 source rows, and six additional averages outside recorded bounds were excluded. The primary coverage threshold retained 2,212 of 2,418 observed country-months.

| Country | Eligible years (80%) | Slope per decade (source units) | Eligible years (95%) | Slope (95%) |
| --- | ---: | ---: | ---: | ---: |
| Angola | 0 | — | 0 | — |
| Cameroon | 21 | −0.0283 | 0 | — |
| Egypt | 43 | 0.6996 | 42 | 0.7180 |
| Senegal | 43 | 0.2032 | 39 | 0.2130 |
| Tunisia | 43 | 0.7246 | 40 | 0.6999 |

The three more complete series show positive descriptive slopes under both coverage choices. Cameroon cannot support the stricter analysis and Angola lacks sufficient reference-month coverage for annual anomalies. These are trends in the available observations, not independently validated national climate trends. The source units and station composition remain unverified; no conversion or national warming-rate claim is made. The partial final year does not qualify for the annual analysis.

Three automated tests passed, including checks of calendar coverage, equal day weighting and baseline eligibility. The [generated figures and data tables](https://github.com/LeonardLeo/African-Climate-Trends-Analysis/actions/runs/47805534081/artifacts/16053131564) record the initial verified execution.
