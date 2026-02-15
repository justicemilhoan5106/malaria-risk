"""
Generate Malaria Prevalence Heatmaps for Malawi
Creates maps showing malaria prevalence by survey cluster for each year
"""

import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from pathlib import Path
import numpy as np
import warnings
warnings.filterwarnings('ignore')

# Directories
DATA_DIR = Path(r"c:\Users\zacha\Documents\malaria-risk\Data")
OUTPUT_DIR = Path(r"c:\Users\zacha\Documents\malaria-risk\Preliminary_exploration\heatmaps")
OUTPUT_DIR.mkdir(exist_ok=True)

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


def main():
    print("=" * 60)
    print("  Generating Malaria Prevalence Heatmaps for Malawi")
    print("=" * 60)
    
    # Create individual maps
    for survey_name, survey_config in SURVEYS.items():
        try:
            create_heatmap(survey_name, survey_config)
        except Exception as e:
            print(f"  Error with {survey_name}: {e}")
    
    # Create comparison map
    try:
        create_comparison_map()
    except Exception as e:
        print(f"  Error creating comparison map: {e}")
    
    print("\n" + "=" * 60)
    print(f"  Heatmaps saved to: {OUTPUT_DIR}")
    print("=" * 60)


if __name__ == "__main__":
    main()
