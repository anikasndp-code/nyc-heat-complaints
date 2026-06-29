# NYC Heat Complaint Analysis

Do some NYC neighborhoods wait longer than others to get their heat fixed, and does it relate to income? I analyzed 869,935 NYC 311 heat and hot water complaints from October 2023 to June 2026 to find out.

## The Question

Every winter, thousands of NYC renters report losing heat. The city's response time isn't the same everywhere. I wanted to know whether resolution times differ by neighborhood, and whether lower-income areas are underserved.

## Key Findings

**1. Resolution time varies by borough.** A typical heat complaint takes 34 to 44 hours to resolve. Manhattan is slowest (~44 hrs) and the Bronx fastest (~34 hrs), roughly a 30% gap.

**2. Complaints are deeply seasonal and rising.** Complaints spike every January (up to ~77,000) and nearly vanish each summer (~3,000). Peak volume has climbed each year.

![Complaints over time](complaints_over_time.png)

**3. Higher-income neighborhoods wait slightly longer, not less.** Across 183 zip codes, income and resolution time show a weak positive correlation (r = 0.33). This is the opposite of what I expected.

![Resolution time vs income](resolution_vs_income.png)

**4. A simple model confirms the effect is small.** A linear regression using income and complaint volume explains about 26% of the variation in resolution times (R-squared = 0.26), with predictions typically within ~4 hours. Income and volume are real but minor factors. Most variation comes from things not measured here, like building age and inspection capacity.

## Important Caveat

Correlation is not causation. These results show a pattern, not a cause. Resolution time also doesn't capture complaint severity or complexity. The findings suggest resolution-time gaps are not primarily an income story.

## Data Sources

- NYC 311 Service Requests (filtered to heat and hot water complaints): https://data.cityofnewyork.us
- Median household income by zip code, U.S. Census ACS 2024 5-Year Estimates (table B19013): https://data.census.gov

## Tools

Python, pandas, matplotlib, scikit-learn, NumPy. Full analysis in `Project.ipynb`.
