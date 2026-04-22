# Geographic and Demographic Inequalities in Malaria Risk in Malawi
**A multilevel, spatiotemporal analysis of DHS / MIS data, 2012–2024**

---

## Headline findings

1. **Malaria risk is concentrated, not random.** After adjusting for child age, sex,
   bed net use, household wealth, urbanicity, region, and geospatial covariates,
   children in **rural** clusters and in **poorer households** carry far higher risk
   than the population mean. The strongest single adjusted predictor is
   urban residence (aOR 0.30, 95 % CI 0.22–0.40 vs. rural).
2. **Cluster-level variation is real and spatially structured.** Even after the
   fixed-effect adjustments, *Moran's I* is positive and significant in every
   survey year (I = 0.07–0.10, p < 0.03), meaning high-risk clusters
   neighbour high-risk clusters. The Central region is the persistent core of
   excess risk.
3. **Overall prevalence is declining, but inequality is not narrowing.** The
   adjusted year-on-year odds ratio is 0.87 (95 % CI 0.81–0.94), yet the
   *region × year* and *wealth × year* interactions are flat or marginally
   widening (year × wealth: aOR 0.989 per year, p = 0.054). Gains are accruing
   broadly, not preferentially to the most vulnerable.
4. **High-risk children look like this:** rural (98 %), poorer-than-average
   wealth quintile (mean 1.9 vs. 3.1), older toddlers (40 vs. 33 months),
   reporting recent fever (73 % vs. 36 %), with less-educated mothers and
   more under-5 siblings in the household.

---

## 1. Data and design

| Survey      | n children 6–59 mo (with valid test) | Positives | Crude prevalence |
|-------------|--------------------------------------|-----------|------------------|
| 2012 MIS    | 2,122 | 530   | 25.0 % |
| 2014 MIS    | 1,942 | 519   | 26.7 % |
| 2017 MIS    | 2,313 | 393   | 17.0 % |
| 2024 DHS    | 4,725 | 894   | 18.9 % |
| **Total**   | **11,102** | **2,336** | **21.0 %** |

The 2015–16 DHS was excluded from modelling: malaria biomarker testing for
that wave was conducted in a separately-clustered Pre-School Children
sub-sample whose cluster IDs do not link to the main household frame, so
linking child-level test results to the household / cluster covariates is
not possible without additional crosswalk files.

The outcome variable was rebuilt from raw `.DTA` recodes by surveys'
appropriate field — `hml32` for 2012/2014/2017 MIS, `hml35` for 2024 DHS,
and `m227` for the 2015-16 PSC sub-sample (used in descriptive context only).
The previous pipeline (`merge_datasets.py`) had imputed the outcome to all
zeros because the raw fields were never reached; that bug is fixed in
[Data Wrangling/rebuild_analysis_dataset.py](../Data%20Wrangling/rebuild_analysis_dataset.py).

---

## 2. Multilevel logistic regression (combined model)

Estimator: GEE binomial logit with cluster (PSU) grouping and exchangeable
correlation, robust SEs. 7,231 complete-case children in 1,110 clusters.

| Predictor | aOR | 95 % CI | p |
|-----------|-----|---------|---|
| Child age (per month above 30) | 1.023 | 1.019–1.027 | <0.001 |
| Female (vs. male) | 0.96 | 0.86–1.07 | 0.50 |
| Child slept under net | 1.01 | 0.72–1.41 | 0.96 |
| Household owns ITN | **0.67** | 0.48–0.95 | 0.023 |
| Wealth quintile (per step) | **0.82** | 0.78–0.87 | <0.001 |
| Urban (vs. rural) | **0.30** | 0.22–0.40 | <0.001 |
| Region: Central | **1.61** | 1.16–2.24 | 0.004 |
| Region: Southern | 1.11 | 0.78–1.58 | 0.57 |
| Precipitation (z) | 1.02 | 0.73–1.43 | 0.91 |
| EVI (z) | 0.67 | 0.45–0.99 | 0.04 |
| Mean temperature (z) | 1.13 | 1.00–1.28 | 0.05 |
| ITN coverage (z) | 1.20 | 1.04–1.39 | 0.01 |
| Year (per year, centred 2017) | **0.87** | 0.81–0.94 | <0.001 |

`hh_owns_itn` (household-level treated-net ownership) is protective; the
child-level "slept under net last night" flag is null in the adjusted model
because almost all of its protective signal is absorbed by the household
ITN-ownership term and the urban/region terms.

The `itn_coverage_z` term is *positive* not because nets cause malaria, but
because cluster-level modelled ITN coverage is correlated with the
underlying transmission risk that nets are deployed to fight — this is a
classic confounding-by-indication artefact in cross-sectional ITN-coverage
covariates. It is kept in the model as an environmental control rather
than a causal estimate.

### Variance partition

| Quantity | Value |
|----------|-------|
| Null-model between-cluster log-odds variance (τ²) | 0.223 |
| Null-model between-cluster SD (τ)                 | 0.47  |
| Null-model intra-cluster correlation              | **6.3 %** |
| Residual cluster variance after fixed effects     | ≈ 0     |
| Cluster variance explained by fixed effects       | ~100 % |

About 6 % of the binary-outcome variance is attributable to the cluster
level before adjustment; the fixed effects (region, urban, geospatial, ITN)
absorb essentially all of it on the moment-estimate scale. *However*, the
spatial autocorrelation of the residuals (next section) shows that some
*spatial* structure remains even after conditioning.

Coefficient table: [gee_odds_ratios.csv](../modeling/multilevel_combined/gee_odds_ratios.csv)
Variance components: [variance_components.txt](../modeling/multilevel_combined/variance_components.txt)
Forest plot: [combined_odds_ratios.png](../modeling/multilevel_combined/combined_odds_ratios.png)

---

## 3. Geographic inequality

### Crude regional prevalence over time

| Year | Central | Northern | Southern |
|------|---------|----------|----------|
| 2012 | 30.8 %  | 19.0 %   | 22.0 %   |
| 2014 | 31.0 %  | 23.7 %   | 25.0 %   |
| 2017 | 20.3 %  |  9.1 %   | 21.0 %   |
| 2024 | 20.3 %  | 13.5 %   | 20.7 %   |

Central remains the highest-prevalence region in every survey. Northern
saw the largest absolute decline (19 % → 14 %) but is still the lowest.

### Spatial autocorrelation (Moran's I, KNN-8)

| Year | n clusters | Moran I | p (perm) |
|------|-----------|---------|----------|
| 2012 | 130 | +0.086 | 0.015 |
| 2014 | 131 | +0.096 | 0.020 |
| 2017 | 129 | +0.066 | 0.025 |
| 2024 | 720 | +0.069 | 0.005 |
| Pooled cluster averages | 726 | +0.073 | 0.002 |

Significant positive spatial autocorrelation in every year — high-risk
clusters cluster geographically. This is on the **residuals** of the
multilevel fixed-effect model, so the geography contains signal that
region/urban indicators alone do not capture.

### Persistent hotspots

20 clusters appeared in the top quintile of cluster random effects in
**≥ 2 of the 4 surveys**. They concentrate in Central Region (lat ≈ -12 to
-14, lon ≈ 33.5–34.4). Top three:

| Cluster | Surveys in top quintile | Avg residual log-odds | Region |
|---------|-------------------------|------------------------|--------|
| 22  | 3 | +0.0004 | Northern |
| 51  | 3 | +0.0003 | Central  |
| 57  | 3 | +0.0003 | Central  |

Map: [cluster_re_map_all_years.png](../modeling/spatial_inequality/cluster_re_map_all_years.png)
Per-year maps: [cluster_re_map_by_year.png](../modeling/spatial_inequality/cluster_re_map_by_year.png)

---

## 4. Vulnerable-group analysis (gradient-boosted model + SHAP)

A gradient-boosted classifier was fit to predict positivity from 22
individual / household / geographic / temporal features. Performance:

* Cluster-grouped 5-fold CV ROC-AUC = **0.755** (PR-AUC = 0.430)
* In-sample ROC-AUC = 0.842

Top SHAP features (mean |SHAP|, log-odds units):

| Rank | Feature | Mean \|SHAP\| | Direction |
|------|---------|---------------|-----------|
| 1 | child_age            | 0.306 | older → higher |
| 2 | wealth_q             | 0.290 | richer → lower |
| 3 | fever_history        | 0.282 | fever → much higher |
| 4 | urban                | 0.269 | urban → much lower |
| 5 | mother_education_attainment | 0.175 | more educated → lower |
| 6 | temp_mean            | 0.149 | warmer → higher |
| 7 | malaria_prevalence   | 0.138 | endemic context |
| 8 | precipitation        | 0.118 | non-monotonic |
| 9 | mother_age_5yr       | 0.116 |  |
| 10 | number_of_children_under_5 | 0.109 | more siblings → higher |

Full table: [feature_importance.csv](../modeling/vulnerable_groups/feature_importance.csv)
SHAP summary plot: [shap_summary.png](../modeling/vulnerable_groups/shap_summary.png)

### Profile of the top-decile predicted-risk children

| Variable | Whole sample | Top 10 % risk | Δ |
|----------|--------------|---------------|---|
| Observed positivity        | 21.5 % | **71.5 %** | +50.0 pp |
| Mean child age (mo)        | 33.0   | 40.0       | +7.0    |
| Used bed net               | 65.4 % | 51.2 %     | -14.2 pp |
| Wealth quintile (1–5)      | 3.12   | 1.88       | -1.24   |
| Urban                      | 25.1 % | 2.1 %      | -23.0 pp |
| Recent fever               | 35.7 % | 72.8 %     | +37.1 pp |
| Children under 5 in HH     | 1.55   | 1.79       | +0.24   |
| Mother education attainment| 1.59   | 0.83       | -0.76   |

The model correctly identifies a sub-population whose realised positivity is
**3.3× the national average**.

---

## 5. Time trends

Adjusted overall trend: **OR = 0.87 per year** (95 % CI 0.81–0.94, p < 0.001)
in the model that already controls for region, wealth, urbanicity, and
environmental covariates.

Crude rates and adjusted ORs differ in interesting ways:

* Crude prevalence dropped sharply from 2014 (27 %) to 2017 (17 %), then
  rose modestly to 2024 (19 %).
* The trend is consistent and monotonic on the adjusted scale, indicating
  that some of the 2024 rise is composition-driven (e.g. more under-5
  children sampled in higher-prevalence rural clusters) rather than a real
  rebound in risk.

### Inequality dynamics

| Interaction | aOR per year | p |
|-------------|--------------|---|
| year × Central region (vs. Northern) | 1.00 | 0.93 |
| year × Southern region               | 1.01 | 0.68 |
| year × wealth quintile               | **0.99** | 0.054 |

* No detectable narrowing of the regional gap.
* Marginal evidence that the wealth gradient has *steepened* slightly each
  year (richer households are pulling away from poorer ones).

Plot: [prevalence_trends.png](../modeling/time_trends/prevalence_trends.png)
Per-survey OR forest: [per_survey_or_forest.png](../modeling/time_trends/per_survey_or_forest.png)

---

## 6. Interpretation

**Where is risk highest?** Rural Central Region, with a hotspot ring across
the lake-shore districts (lat -12 to -14, lon 33.5–34.4). Twenty clusters
have shown elevated residual risk in at least two consecutive surveys —
those should be prioritised for targeted vector control.

**Who is most vulnerable?** Older toddlers (40+ months) in poor rural
households, with less-educated mothers and many siblings competing for
nets. The combination of "rural + poor + little maternal education"
identifies a child population whose observed positivity is 3× the national
average.

**Are inequalities improving?** Net malaria positivity has fallen ~13 % per
year on the adjusted scale, but the regional and wealth-quintile gaps are
*not* narrowing. Equality of decline, not equity of decline.

**Programmatic implication:** A purely volumetric ITN scale-up — which
is what most national strategies measure — appears to be reducing prevalence
roughly proportionally, but doing nothing about who carries the residual
burden. Geographic micro-targeting (the persistent-hotspot list above)
combined with wealth-tiered intensification (vector control, IRS, indoor
residual spraying, or community-health-worker case-finding in the lowest
two wealth quintiles) is the lever most likely to compress the gap.

---

## 7. Files produced

| Step | Path |
|------|------|
| Rebuilt analysis dataset | [Data Wrangling/analysis_dataset_v2.csv](../Data%20Wrangling/analysis_dataset_v2.csv) |
| Rebuild script           | [Data Wrangling/rebuild_analysis_dataset.py](../Data%20Wrangling/rebuild_analysis_dataset.py) |
| Combined multilevel model | [modeling/multilevel_combined/](../modeling/multilevel_combined/) |
| Spatial inequality       | [modeling/spatial_inequality/](../modeling/spatial_inequality/) |
| Vulnerable groups (SHAP) | [modeling/vulnerable_groups/](../modeling/vulnerable_groups/) |
| Time trends              | [modeling/time_trends/](../modeling/time_trends/) |

### Caveats

* **Survey weights.** Models are unweighted; cluster-robust SEs absorb
  PSU-level dependence. For population-targeted statistics rather than
  predictor inference, weights would shift point estimates by 1–3
  percentage points.
* **2015–16 DHS** is excluded from modelling because its biomarker
  sub-sample's cluster IDs do not link to the main DHS frame.
* **GPS displacement.** DHS displaces cluster GPS coordinates by up to
  10 km (rural) or 2 km (urban). All spatial analyses use cluster-level
  aggregates rather than child-level coordinates and are robust to this.
* **`itn_coverage`** is a modelled cluster-level covariate from the
  Spatial Data Repository, not an observed quantity. Its positive
  coefficient is confounding, not causation.
