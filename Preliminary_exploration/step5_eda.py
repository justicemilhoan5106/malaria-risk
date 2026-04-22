import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# Setup directories
base_dir = Path(__file__).parent
vis_dir = base_dir / "visualizations"
vis_dir.mkdir(parents=True, exist_ok=True)
data_file = base_dir.parent / "Data Wrangling" / "analysis_dataset.csv"

print("Loading data...")
df = pd.read_csv(data_file, low_memory=False)

# Clean up variables for analysis
# Drop rows without malaria status or coordinates (for mapping)
df['malaria_status'] = pd.to_numeric(df['malaria_status'], errors='coerce')
df['year'] = pd.to_numeric(df['year'], errors='coerce')
df['region'] = pd.to_numeric(df['region'], errors='coerce')
# Urban/Rural usually 1=Urban, 2=Rural in DHS
df['urban_rural_label'] = np.where(df['urban_rural'] == 1, 'Urban', 
                                np.where(df['urban_rural'] == 2, 'Rural', 'Unknown'))


print("Computing prevalence...")
# 1. By Year
prev_year = df.groupby('year')['malaria_status'].mean().reset_index()
prev_year['year'] = prev_year['year'].astype(int)

# 2. By Region
prev_region = df.groupby('region')['malaria_status'].mean().reset_index()
prev_region['region'] = prev_region['region'].astype(int)

# 3. By Urban/Rural
prev_ur = df.groupby('urban_rural_label')['malaria_status'].mean().reset_index()


# Plots
sns.set_theme(style="whitegrid")

# Plot 1: By Year
plt.figure(figsize=(8, 5))
sns.barplot(data=prev_year, x='year', y='malaria_status', color='teal')
plt.title('Malaria Prevalence by Survey Year')
plt.ylabel('Prevalence')
plt.xlabel('Year')
plt.savefig(vis_dir / 'prevalence_by_year.png', bbox_inches='tight')
plt.close()

# Plot 2: By Region
plt.figure(figsize=(10, 5))
sns.barplot(data=prev_region, x='region', y='malaria_status', color='coral')
plt.title('Malaria Prevalence by Region')
plt.ylabel('Prevalence')
plt.xlabel('Region Code')
plt.savefig(vis_dir / 'prevalence_by_region.png', bbox_inches='tight')
plt.close()

# Plot 3: By Urban/Rural
plt.figure(figsize=(6, 5))
sns.barplot(data=prev_ur[prev_ur['urban_rural_label'] != 'Unknown'], x='urban_rural_label', y='malaria_status', palette='Set2')
plt.title('Malaria Prevalence by Urban/Rural')
plt.ylabel('Prevalence')
plt.xlabel('Residence Type')
plt.savefig(vis_dir / 'prevalence_by_urban_rural.png', bbox_inches='tight')
plt.close()


print("Generating Map...")
# Map of malaria prevalence by cluster
# Group by cluster to get mean prevalence and coordinates
if 'latitude' in df.columns and 'longitude' in df.columns:
    cluster_df = df.groupby(['cluster_number', 'year']).agg({
        'latitude': 'first',
        'longitude': 'first',
        'malaria_status': 'mean',
        'child_age': 'count' # use as sample size proxy
    }).reset_index()
    
    # Filter out missing coordinates
    cluster_df = cluster_df[(cluster_df['latitude'].notnull()) & (cluster_df['longitude'].notnull()) & (cluster_df['longitude'] != 0)]
    
    if len(cluster_df) > 0:
        # Plot overall map (facet by year is also possible, keeping simple for EDA)
        fig, ax = plt.subplots(figsize=(8, 10))
        # Malawi bounding box roughly
        ax.set_xlim([32, 36.5])
        ax.set_ylim([-17.5, -9])
        
        # We can plot points colored by prevalence
        sc = ax.scatter(cluster_df.longitude, cluster_df.latitude, 
                        c=cluster_df['malaria_status'], cmap='Reds', 
                        s=cluster_df['child_age']*5, alpha=0.6, edgecolors='none')
        
        plt.colorbar(sc, label='Malaria Prevalence')
        plt.title('Cluster-Level Malaria Prevalence (Size = Sample)')
        plt.xlabel('Longitude')
        plt.ylabel('Latitude')
        plt.savefig(vis_dir / 'cluster_prevalence_map.png', bbox_inches='tight')
        plt.close()

# Export findings report
report_text = f"""# Preliminary Exploration Findings - Step 5

## Methodology
- Data was loaded from the consolidated `analysis_dataset.csv`.
- Malaria prevalence was computed as the mean of the binary `malaria_status` indicator.
- Grouping was performed by survey year, DHS region code, and urban/rural classification.
- Cluster-level geographic prevalence was mapped using coordinate data.

## Malaria Prevalence Summaries

### By Year
{prev_year.to_markdown(index=False)}

### By Urban/Rural Context
{prev_ur[prev_ur['urban_rural_label'] != 'Unknown'].to_markdown(index=False)}

### By Region
{prev_region.to_markdown(index=False)}

## Key Visualizations Generated
All plots are located in `Preliminary_exploration/visualizations/`:
1. **Prevalence by Year:** `prevalence_by_year.png`
2. **Prevalence by Region:** `prevalence_by_region.png`
3. **Prevalence by Urban/Rural:** `prevalence_by_urban_rural.png`
4. **Geospatial Cluster Map:** `cluster_prevalence_map.png` - Visualizes high-risk hotspots and sample densities.
"""

with open(base_dir / "step5_findings.md", "w") as f:
    f.write(report_text)

print("Finished Step 5 Exploratory Analysis.")
