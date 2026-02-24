"""
Generate Malaria Prevalence Heatmaps for Malawi
Creates choropleth maps showing malaria prevalence by district for each year
"""

import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patheffects as path_effects
from pathlib import Path
import numpy as np
import warnings
warnings.filterwarnings('ignore')

# Directories
DATA_DIR = Path(r"c:\Users\zacha\Documents\malaria-risk\Data")
OUTPUT_DIR = Path(r"c:\Users\zacha\Documents\malaria-risk\Preliminary_exploration\heatmaps")
BOUNDARY_DIR = Path(r"c:\Users\zacha\Documents\malaria-risk\Preliminary_exploration\malawi_map")
OUTPUT_DIR.mkdir(exist_ok=True)

# Load district boundaries (GADM Level 1 = 28 districts)
DISTRICTS_SHP = BOUNDARY_DIR / "gadm41_MWI_1.shp"
COUNTRY_SHP = BOUNDARY_DIR / "gadm41_MWI_0.shp"

# Survey configurations
SURVEYS = {
    '2012_MIS': {
        'geo_folder': 'MW_2012_MIS_02112026_1638_241034/Geographic_Data',
        'cov_folder': 'MW_2012_MIS_02112026_1638_241034/Geospatial_Covariates',
        'shp_pattern': 'MWGE*.shp',
        'csv_pattern': 'MWGC*.csv',
        'year': 2012,
        'prevalence_col': 'Malaria_Prevalence_2010',  # Closest available year
    },
    '2014_MIS': {
        'geo_folder': 'MW_2014_MIS_02112026_1638_241034/Geographic_Data',
        'cov_folder': 'MW_2014_MIS_02112026_1638_241034/Geospatial_Covariates',
        'shp_pattern': 'MWGE*.shp',
        'csv_pattern': 'MWGC*.csv',
        'year': 2014,
        'prevalence_col': 'Malaria_Prevalence_2015',  # Closest available year
    },
    '2015-16_DHS': {
        'geo_folder': 'MW_2015-16_DHS_02112026_1643_241034/Geographic_Data',
        'cov_folder': 'MW_2015-16_DHS_02112026_1643_241034/Geospatial_Covariates',
        'shp_pattern': 'MWGE*.shp',
        'csv_pattern': 'MWGC*.csv',
        'year': 2015,
        'prevalence_col': 'Malaria_Prevalence_2015',
    },
    '2017_MIS': {
        'geo_folder': 'MW_2017_MIS_02112026_1635_241034/Geographic_Data',
        'cov_folder': 'MW_2017_MIS_02112026_1635_241034/Geospatial_Covariates',
        'shp_pattern': 'MWGE*.shp',
        'csv_pattern': 'MWGC*.csv',
        'year': 2017,
        'prevalence_col': 'Malaria_Prevalence_2015',  # Latest available
    },
    '2024_DHS': {
        'geo_folder': 'MW_2024_DHS_02112026_1644_241034/Geographic_Data',
        'cov_folder': 'MW_2024_DHS_02112026_1644_241034/Geospatial_Covariates/MWGC81FL',
        'shp_pattern': 'MWGE*.shp',
        'csv_pattern': 'MWGC*.csv',
        'year': 2024,
        'prevalence_col': 'Malaria_Prevalence_2020',  # Latest available
    },
}


def load_survey_data(survey_config):
    """Load geographic and covariate data for a survey"""
    geo_path = DATA_DIR / survey_config['geo_folder']
    cov_path = DATA_DIR / survey_config['cov_folder']
    
    # Find shapefile
    shp_files = list(geo_path.glob(survey_config['shp_pattern']))
    if not shp_files:
        shp_files = list(geo_path.glob('*.shp'))
    
    if not shp_files:
        raise FileNotFoundError(f"No shapefile found in {geo_path}")
    
    gdf = gpd.read_file(shp_files[0])
    
    # Find CSV
    csv_files = list(cov_path.glob(survey_config['csv_pattern']))
    if not csv_files:
        csv_files = list(cov_path.glob('*.csv'))
    
    if not csv_files:
        raise FileNotFoundError(f"No CSV found in {cov_path}")
    
    df = pd.read_csv(csv_files[0])
    
    return gdf, df


def create_heatmap(survey_name, survey_config):
    """Create a malaria prevalence heatmap for a survey"""
    print(f"\nProcessing {survey_name}...")
    
    try:
        gdf, df = load_survey_data(survey_config)
    except FileNotFoundError as e:
        print(f"  Skipping: {e}")
        return None
    
    # Print column info for debugging
    print(f"  GeoDF columns: {list(gdf.columns)[:10]}...")
    print(f"  CSV columns with 'CLUST' or 'ID': {[c for c in df.columns if 'CLUST' in c.upper() or 'ID' in c.upper()][:5]}")
    
    # Find merge keys
    # In GeoDataFrame, usually DHSCLUST or CLUSTER
    geo_cluster_col = None
    for col in ['DHSCLUST', 'CLUSTER', 'cluster', 'hv001', 'CLUST']:
        if col in gdf.columns:
            geo_cluster_col = col
            break
    
    # In CSV, usually DHSCLUST
    csv_cluster_col = None
    for col in ['DHSCLUST', 'CLUSTER', 'cluster']:
        if col in df.columns:
            csv_cluster_col = col
            break
    
    if not geo_cluster_col or not csv_cluster_col:
        print(f"  Could not find cluster columns. GDF: {geo_cluster_col}, CSV: {csv_cluster_col}")
        # Try merging on DHSID
        geo_cluster_col = 'DHSID' if 'DHSID' in gdf.columns else None
        csv_cluster_col = 'DHSID' if 'DHSID' in df.columns else None
    
    print(f"  Merging on: GDF.{geo_cluster_col} = CSV.{csv_cluster_col}")
    
    # Get prevalence column
    prev_col = survey_config['prevalence_col']
    if prev_col not in df.columns:
        # Try to find an alternative
        prev_cols = [c for c in df.columns if 'Prevalence' in c]
        if prev_cols:
            prev_col = prev_cols[-1]  # Use latest
            print(f"  Using alternative prevalence column: {prev_col}")
        else:
            print(f"  No prevalence column found!")
            return None
    
    # Merge data
    merged = gdf.merge(df[[csv_cluster_col, prev_col]], 
                       left_on=geo_cluster_col, 
                       right_on=csv_cluster_col, 
                       how='left')
    
    # Handle missing data (-9999 is DHS missing code)
    merged[prev_col] = merged[prev_col].replace(-9999, np.nan)
    
    # Filter out missing coordinates
    merged = merged[merged.geometry.is_valid & ~merged.geometry.is_empty]
    
    # Check for LATNUM/LONGNUM columns (some DHS files store coords separately)
    if 'LATNUM' in merged.columns and 'LONGNUM' in merged.columns:
        # Filter out 0,0 coordinates (missing)
        merged = merged[(merged['LATNUM'] != 0) & (merged['LONGNUM'] != 0)]
    
    print(f"  Records with valid data: {len(merged)}")
    print(f"  Prevalence range: {merged[prev_col].min():.3f} - {merged[prev_col].max():.3f}")
    
    # Create the figure
    fig, ax = plt.subplots(1, 1, figsize=(12, 14))
    
    # Set up colormap (red = high prevalence, green = low)
    cmap = plt.cm.RdYlGn_r  # Reversed so red = high
    
    # Normalize to 0-1 range (prevalence is already a proportion)
    vmin, vmax = 0, 0.6  # Fixed scale for comparability
    
    # Plot the points
    scatter = merged.plot(
        column=prev_col,
        ax=ax,
        legend=True,
        legend_kwds={
            'label': 'Malaria Prevalence (PfPR)',
            'orientation': 'horizontal',
            'shrink': 0.6,
            'pad': 0.05
        },
        cmap=cmap,
        vmin=vmin,
        vmax=vmax,
        markersize=50,
        alpha=0.8,
        edgecolor='black',
        linewidth=0.5
    )
    
    # Add title
    ax.set_title(f"Malaria Prevalence in Malawi\n{survey_name} (n={len(merged)} clusters)", 
                 fontsize=16, fontweight='bold')
    
    # Set axis labels
    ax.set_xlabel('Longitude', fontsize=12)
    ax.set_ylabel('Latitude', fontsize=12)
    
    # Set Malawi extent (approximate)
    ax.set_xlim(32.5, 36)
    ax.set_ylim(-17.5, -9)
    
    # Add grid
    ax.grid(True, linestyle='--', alpha=0.5)
    
    # Add annotation about data
    ax.text(0.02, 0.02, f"Data: {prev_col}\nClusters shown: {merged[prev_col].notna().sum()}",
            transform=ax.transAxes, fontsize=9, verticalalignment='bottom',
            bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
    
    plt.tight_layout()
    
    # Save
    output_file = OUTPUT_DIR / f"malaria_prevalence_{survey_name.replace('-', '_').replace(' ', '_')}.png"
    plt.savefig(output_file, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()
    
    print(f"  Saved: {output_file}")
    return output_file


def create_comparison_map():
    """Create a single figure comparing all years"""
    print("\nCreating comparison map...")
    
    fig, axes = plt.subplots(2, 3, figsize=(18, 16))
    axes = axes.flatten()
    
    cmap = plt.cm.RdYlGn_r
    vmin, vmax = 0, 0.6
    
    for idx, (survey_name, survey_config) in enumerate(SURVEYS.items()):
        if idx >= 5:
            break
        
        ax = axes[idx]
        
        try:
            gdf, df = load_survey_data(survey_config)
            
            # Find merge keys
            geo_cluster_col = None
            for col in ['DHSCLUST', 'DHSID', 'CLUSTER']:
                if col in gdf.columns:
                    geo_cluster_col = col
                    break
            
            csv_cluster_col = None
            for col in ['DHSCLUST', 'DHSID', 'CLUSTER']:
                if col in df.columns:
                    csv_cluster_col = col
                    break
            
            prev_col = survey_config['prevalence_col']
            if prev_col not in df.columns:
                prev_cols = [c for c in df.columns if 'Prevalence' in c]
                prev_col = prev_cols[-1] if prev_cols else None
            
            if not prev_col:
                ax.text(0.5, 0.5, 'No data', ha='center', va='center', transform=ax.transAxes)
                ax.set_title(survey_name)
                continue
            
            # Merge
            merged = gdf.merge(df[[csv_cluster_col, prev_col]], 
                               left_on=geo_cluster_col, 
                               right_on=csv_cluster_col, 
                               how='left')
            
            merged[prev_col] = merged[prev_col].replace(-9999, np.nan)
            
            if 'LATNUM' in merged.columns:
                merged = merged[(merged['LATNUM'] != 0) & (merged['LONGNUM'] != 0)]
            
            # Plot
            merged.plot(
                column=prev_col,
                ax=ax,
                cmap=cmap,
                vmin=vmin,
                vmax=vmax,
                markersize=20,
                alpha=0.8,
                edgecolor='black',
                linewidth=0.3
            )
            
            mean_prev = merged[prev_col].mean()
            ax.set_title(f"{survey_name}\nMean: {mean_prev:.1%}", fontsize=12, fontweight='bold')
            ax.set_xlim(32.5, 36)
            ax.set_ylim(-17.5, -9)
            ax.grid(True, linestyle='--', alpha=0.3)
            ax.set_xlabel('')
            ax.set_ylabel('')
            
        except Exception as e:
            ax.text(0.5, 0.5, f'Error: {str(e)[:30]}', ha='center', va='center', 
                    transform=ax.transAxes, fontsize=10)
            ax.set_title(survey_name)
    
    # Hide the 6th subplot
    axes[5].axis('off')
    
    # Add colorbar
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=mcolors.Normalize(vmin=vmin, vmax=vmax))
    sm.set_array([])
    cbar = fig.colorbar(sm, ax=axes, orientation='horizontal', fraction=0.05, pad=0.08, shrink=0.6)
    cbar.set_label('Malaria Prevalence (PfPR 2-10)', fontsize=12)
    
    fig.suptitle('Malaria Prevalence Across Malawi Over Time\n(DHS/MIS Survey Clusters)', 
                 fontsize=16, fontweight='bold', y=0.98)
    
    plt.tight_layout(rect=[0, 0.05, 1, 0.95])
    
    output_file = OUTPUT_DIR / "malaria_prevalence_comparison_all_years.png"
    plt.savefig(output_file, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()
    
    print(f"  Saved: {output_file}")
    return output_file


def load_district_boundaries():
    """Load Malawi district boundaries from GADM shapefile"""
    districts = gpd.read_file(DISTRICTS_SHP)
    country = gpd.read_file(COUNTRY_SHP)
    return districts, country


def create_choropleth_map(survey_name, survey_config, districts, country):
    """Create a choropleth map showing malaria prevalence by district"""
    print(f"\nProcessing choropleth for {survey_name}...")
    
    try:
        gdf, df = load_survey_data(survey_config)
    except FileNotFoundError as e:
        print(f"  Skipping: {e}")
        return None
    
    # Find merge keys
    geo_cluster_col = None
    for col in ['DHSCLUST', 'DHSID', 'CLUSTER']:
        if col in gdf.columns:
            geo_cluster_col = col
            break
    
    csv_cluster_col = None
    for col in ['DHSCLUST', 'DHSID', 'CLUSTER']:
        if col in df.columns:
            csv_cluster_col = col
            break
    
    # Get prevalence column
    prev_col = survey_config['prevalence_col']
    if prev_col not in df.columns:
        prev_cols = [c for c in df.columns if 'Prevalence' in c]
        prev_col = prev_cols[-1] if prev_cols else None
    
    if not prev_col:
        print(f"  No prevalence column found!")
        return None
    
    # Merge cluster data with prevalence
    merged = gdf.merge(df[[csv_cluster_col, prev_col]], 
                       left_on=geo_cluster_col, 
                       right_on=csv_cluster_col, 
                       how='left')
    
    # Handle missing data
    merged[prev_col] = merged[prev_col].replace(-9999, np.nan)
    
    # Filter valid coordinates
    if 'LATNUM' in merged.columns:
        merged = merged[(merged['LATNUM'] != 0) & (merged['LONGNUM'] != 0)]
    
    # Ensure CRS match
    merged = merged.set_crs(districts.crs, allow_override=True)
    
    # Spatial join: assign each cluster to a district
    clusters_with_district = gpd.sjoin(merged, districts[['NAME_1', 'geometry']], 
                                        how='left', predicate='within')
    
    # Aggregate prevalence by district (mean)
    district_prevalence = clusters_with_district.groupby('NAME_1')[prev_col].mean().reset_index()
    district_prevalence.columns = ['NAME_1', 'prevalence']
    
    # Merge back to district boundaries
    districts_data = districts.merge(district_prevalence, on='NAME_1', how='left')
    
    print(f"  Districts with data: {districts_data['prevalence'].notna().sum()}/{len(districts_data)}")
    print(f"  Prevalence range: {districts_data['prevalence'].min():.1%} - {districts_data['prevalence'].max():.1%}")
    
    # Create figure
    fig, ax = plt.subplots(1, 1, figsize=(10, 14))
    
    # Color settings
    cmap = plt.cm.RdYlGn_r  # Red = high, Green = low
    vmin, vmax = 0, 0.6
    
    # Plot country outline first (for Lake Malawi effect)
    country.plot(ax=ax, color='lightblue', edgecolor='none')
    
    # Plot districts with prevalence data
    districts_data.plot(
        column='prevalence',
        ax=ax,
        cmap=cmap,
        vmin=vmin,
        vmax=vmax,
        edgecolor='black',
        linewidth=0.5,
        legend=True,
        legend_kwds={
            'label': 'Malaria Prevalence',
            'orientation': 'horizontal',
            'shrink': 0.6,
            'pad': 0.02,
            'format': '%.0%%'
        },
        missing_kwds={'color': 'lightgray', 'label': 'No data'}
    )
    
    # Add district labels
    for idx, row in districts_data.iterrows():
        centroid = row.geometry.centroid
        ax.annotate(
            row['NAME_1'],
            xy=(centroid.x, centroid.y),
            ha='center',
            va='center',
            fontsize=6,
            fontweight='bold',
            color='black',
            path_effects=[
                path_effects.withStroke(linewidth=2, foreground='white')
            ]
        )
    
    # Title and labels
    mean_prev = districts_data['prevalence'].mean()
    ax.set_title(f"Malaria Prevalence by District\n{survey_name} (Mean: {mean_prev:.1%})", 
                 fontsize=14, fontweight='bold')
    ax.set_xlabel('Longitude', fontsize=10)
    ax.set_ylabel('Latitude', fontsize=10)
    ax.set_aspect('equal')
    
    # Remove axis for cleaner look
    ax.set_axis_off()
    
    plt.tight_layout()
    
    # Save
    output_file = OUTPUT_DIR / f"malaria_choropleth_{survey_name.replace('-', '_').replace(' ', '_')}.png"
    plt.savefig(output_file, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()
    
    print(f"  Saved: {output_file}")
    return output_file


def create_choropleth_comparison(districts, country):
    """Create comparison of all years as choropleth maps"""
    print("\nCreating choropleth comparison map...")
    
    fig, axes = plt.subplots(2, 3, figsize=(16, 18))
    axes = axes.flatten()
    
    cmap = plt.cm.RdYlGn_r
    vmin, vmax = 0, 0.6
    
    for idx, (survey_name, survey_config) in enumerate(SURVEYS.items()):
        if idx >= 5:
            break
        
        ax = axes[idx]
        
        try:
            gdf, df = load_survey_data(survey_config)
            
            # Find merge keys
            geo_cluster_col = None
            for col in ['DHSCLUST', 'DHSID', 'CLUSTER']:
                if col in gdf.columns:
                    geo_cluster_col = col
                    break
            
            csv_cluster_col = None
            for col in ['DHSCLUST', 'DHSID', 'CLUSTER']:
                if col in df.columns:
                    csv_cluster_col = col
                    break
            
            prev_col = survey_config['prevalence_col']
            if prev_col not in df.columns:
                prev_cols = [c for c in df.columns if 'Prevalence' in c]
                prev_col = prev_cols[-1] if prev_cols else None
            
            if not prev_col:
                ax.text(0.5, 0.5, 'No data', ha='center', va='center', transform=ax.transAxes)
                ax.set_title(survey_name)
                continue
            
            # Merge and process
            merged = gdf.merge(df[[csv_cluster_col, prev_col]], 
                               left_on=geo_cluster_col, 
                               right_on=csv_cluster_col, 
                               how='left')
            merged[prev_col] = merged[prev_col].replace(-9999, np.nan)
            
            if 'LATNUM' in merged.columns:
                merged = merged[(merged['LATNUM'] != 0) & (merged['LONGNUM'] != 0)]
            
            merged = merged.set_crs(districts.crs, allow_override=True)
            
            # Spatial join and aggregate
            clusters_with_district = gpd.sjoin(merged, districts[['NAME_1', 'geometry']], 
                                                how='left', predicate='within')
            district_prevalence = clusters_with_district.groupby('NAME_1')[prev_col].mean().reset_index()
            district_prevalence.columns = ['NAME_1', 'prevalence']
            districts_data = districts.merge(district_prevalence, on='NAME_1', how='left')
            
            # Plot
            country.plot(ax=ax, color='lightblue', edgecolor='none')
            districts_data.plot(
                column='prevalence',
                ax=ax,
                cmap=cmap,
                vmin=vmin,
                vmax=vmax,
                edgecolor='black',
                linewidth=0.3,
                missing_kwds={'color': 'lightgray'}
            )
            
            mean_prev = districts_data['prevalence'].mean()
            ax.set_title(f"{survey_name}\nMean: {mean_prev:.1%}", fontsize=11, fontweight='bold')
            ax.set_axis_off()
            ax.set_aspect('equal')
            
        except Exception as e:
            ax.text(0.5, 0.5, f'Error: {str(e)[:30]}', ha='center', va='center', 
                    transform=ax.transAxes, fontsize=10)
            ax.set_title(survey_name)
    
    # Hide the 6th subplot
    axes[5].axis('off')
    
    # Add colorbar
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=mcolors.Normalize(vmin=vmin, vmax=vmax))
    sm.set_array([])
    cbar = fig.colorbar(sm, ax=axes, orientation='horizontal', fraction=0.04, pad=0.06, shrink=0.6)
    cbar.set_label('Malaria Prevalence (PfPR)', fontsize=12)
    cbar.ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{x:.0%}'))
    
    fig.suptitle('Malaria Prevalence by District Across Malawi Over Time', 
                 fontsize=16, fontweight='bold', y=0.98)
    
    plt.tight_layout(rect=[0, 0.05, 1, 0.95])
    
    output_file = OUTPUT_DIR / "malaria_choropleth_comparison.png"
    plt.savefig(output_file, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()
    
    print(f"  Saved: {output_file}")
    return output_file


def main():
    print("=" * 60)
    print("  Generating Malaria Prevalence Maps for Malawi")
    print("=" * 60)
    
    # Load district boundaries
    print("\nLoading district boundaries...")
    districts, country = load_district_boundaries()
    print(f"  Loaded {len(districts)} districts")
    
    # Create choropleth maps (district-level)
    print("\n" + "-" * 40)
    print("  Creating CHOROPLETH maps (by district)")
    print("-" * 40)
    
    for survey_name, survey_config in SURVEYS.items():
        try:
            create_choropleth_map(survey_name, survey_config, districts, country)
        except Exception as e:
            print(f"  Error with {survey_name}: {e}")
            import traceback
            traceback.print_exc()
    
    # Create choropleth comparison
    try:
        create_choropleth_comparison(districts, country)
    except Exception as e:
        print(f"  Error creating choropleth comparison: {e}")
    
    # Also create point maps for reference
    print("\n" + "-" * 40)
    print("  Creating POINT maps (by cluster)")
    print("-" * 40)
    
    for survey_name, survey_config in SURVEYS.items():
        try:
            create_heatmap(survey_name, survey_config)
        except Exception as e:
            print(f"  Error with {survey_name}: {e}")
    
    try:
        create_comparison_map()
    except Exception as e:
        print(f"  Error creating point comparison: {e}")
    
    print("\n" + "=" * 60)
    print(f"  All maps saved to: {OUTPUT_DIR}")
    print("=" * 60)


if __name__ == "__main__":
    main()
