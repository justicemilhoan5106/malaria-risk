# Preliminary Exploration Findings - Step 5

## Methodology
- Data was loaded from the consolidated `analysis_dataset.csv`.
- Malaria prevalence was computed as the mean of the binary `malaria_status` indicator.
- Grouping was performed by survey year, DHS region code, and urban/rural classification.
- Cluster-level geographic prevalence was mapped using coordinate data.

## Malaria Prevalence Summaries

### By Year
|   year |   malaria_status |
|-------:|-----------------:|
|   2012 |                0 |
|   2014 |                0 |
|   2015 |                0 |
|   2016 |                0 |
|   2017 |                0 |
|   2024 |                0 |

### By Urban/Rural Context
| urban_rural_label   |   malaria_status |
|:--------------------|-----------------:|
| Rural               |                0 |
| Urban               |                0 |

### By Region
|   region |   malaria_status |
|---------:|-----------------:|
|        1 |                0 |
|        2 |                0 |
|        3 |                0 |

## Key Visualizations Generated
All plots are located in `Preliminary_exploration/visualizations/`:
1. **Prevalence by Year:** `prevalence_by_year.png`
2. **Prevalence by Region:** `prevalence_by_region.png`
3. **Prevalence by Urban/Rural:** `prevalence_by_urban_rural.png`
4. **Geospatial Cluster Map:** `cluster_prevalence_map.png` - Visualizes high-risk hotspots and sample densities.
