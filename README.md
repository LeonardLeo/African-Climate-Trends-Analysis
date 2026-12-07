# African Climate Trends Analysis

The original analysis looked at temperature fluctuations in Tunisia and Cameroon between 1980 and 2023, along with changes in the distribution of temperatures in Senegal. It was one of my earlier projects using pandas and Matplotlib.

When I returned to the dataset, I wanted to see how the amount of missing data affected the comparisons. I extended the analysis to all five countries in the file and used the available observations to calculate monthly and annual temperature anomalies.

## Temperature records from 1980 to 2023

![African climate record atlas with the 80% coverage threshold and Tunisia selected](docs/screenshots/desktop_80.jpg)

The report compares Angola, Cameroon, Egypt, Senegal and Tunisia. Each country has its own reference temperatures, calculated separately for each calendar month between 1981 and 2010. This allows me to compare how the recorded temperatures changed over time without confusing seasonal differences with longer-term changes.

The annual plots use the same vertical scale. Blue bars represent temperatures below the reference mean, red bars represent temperatures above it, and pale columns identify years for which an annual anomaly could not be calculated.

![Annual temperature anomalies for the five countries](docs/figures/atlas-annual.jpg)

Egypt, Senegal and Tunisia have 43 eligible years at the 80% monthly coverage threshold. Cameroon has 21. Angola has none, mainly because its records do not extend far enough into the reference period to calculate the required monthly means.

## How complete are the records?

![Number of months with adequate observations by country and year](docs/figures/atlas-coverage.jpg)

The dataset contains 464,815 records. Several observations are often recorded for the same country and date, but there is no station identifier. Of the 70,823 country-days represented in the file, 62,885 have more than one source row.

I first calculate an average for each country and date, then give each available day equal weight when calculating the monthly temperature. This prevents dates with more source rows from automatically receiving more weight in the monthly calculation. It does not resolve the absence of station information.

A month is included if at least 80% of its days have a valid average temperature. The reference mean for each calendar month requires at least 15 eligible years, and an annual anomaly requires all 12 monthly anomalies.

The report lets you raise the coverage requirement to 95% and examine how many years remain. The example below shows Cameroon under that stricter requirement.

![Climate record atlas at 95% coverage with Cameroon selected](docs/screenshots/desktop_95.jpg)

Cameroon has many months with sufficient observations in the later years, but several calendar months have fewer than 15 eligible years during 1981–2010. Without those reference means, a complete annual anomaly cannot be calculated. This explains why the stricter threshold leaves no eligible annual series for Cameroon.

You can select a country and inspect an individual year to see the coverage and calculated anomaly for each of its 12 months.

### Mobile

<p align="center">
  <img src="docs/screenshots/mobile_80.jpg" width="290" alt="Tunisia climate record on mobile at 80% coverage" />
  <img src="docs/screenshots/mobile_95.jpg" width="290" alt="Cameroon climate record on mobile at 95% coverage" />
</p>

## Comparing the estimated trends

I use the Theil–Sen estimator to calculate a descriptive slope for countries with at least ten eligible annual anomalies. The slope is reported per decade in the original temperature units.

| Country | Years at 80% | Slope at 80% | Years at 95% | Slope at 95% |
| --- | ---: | ---: | ---: | ---: |
| Angola | 0 | — | 0 | — |
| Cameroon | 21 | -0.0283 | 0 | — |
| Egypt | 43 | 0.6996 | 42 | 0.7180 |
| Senegal | 43 | 0.2032 | 39 | 0.2130 |
| Tunisia | 43 | 0.7246 | 40 | 0.6999 |

The three more complete series have positive slopes under both thresholds. The change in the slope is relatively small, but I wanted to understand whether it came from changing the reference means or dropping years from the analysis.

![Effect of restricting the analysis to years eligible at both thresholds](docs/figures/atlas-sensitivity.jpg)

For Egypt, Senegal and Tunisia, I recalculated both slopes using only the years that qualify at both thresholds. The slopes were identical within numerical precision. The reference means can change the level of the annual anomalies, but because each eligible annual value contains all 12 months, this amounts to a constant shift. It does not change the slope.

The differences in the table therefore come from the years removed by the stricter coverage requirement. Cameroon cannot be included in that matched-year comparison.

## Data and preparation

The [original CSV](Africa_climate_change.csv) covers 1 January 1980 to 23 August 2023. It includes country labels, dates, precipitation and minimum, maximum and average temperature fields.

I checked the date and country fields, converted the temperature values to numeric form and checked the reported averages against the minimum and maximum temperatures. There were 6,376 missing average temperature values and six additional averages excluded because they fell outside the recorded bounds. The 80% threshold retained 2,212 of the 2,418 observed country-months.

The original dataset does not establish the temperature units, station locations, station identities or redistribution licence. I have not converted the temperatures or treated these averages as area-weighted national measurements. Changes in the stations represented over time could affect the observed trends. The partial final year is excluded from the annual analysis.

## Run the analysis

```bash
python -m pip install -r requirements-analysis.txt
python -m unittest -v test_climate_trends test_climate_atlas
python climate_trends.py
python climate_atlas.py
```

Open `results/atlas.html` in a browser. The atlas works offline and does not require an API key.

The scripts also save the monthly coverage, monthly and annual anomalies, trend estimates, source fingerprint, atlas data and analytical figures to `results/`. The original [analysis script](model.py) and historical Cameroon and Tunisia charts remain in the repository.

All five tests and the desktop and mobile browser checks passed in the [validation run](https://github.com/LeonardLeo/African-Climate-Trends-Analysis/actions/runs/47918656614). The seven images above were produced in that run.
