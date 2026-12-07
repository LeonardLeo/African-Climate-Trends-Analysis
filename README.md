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

The workflow writes monthly coverage, monthly and annual anomalies, source fingerprint, trend estimates and three figures to `results/`. The original scripts and charts remain available.
