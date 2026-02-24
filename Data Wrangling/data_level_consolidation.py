"""
Data Level Consolidation Script for Malaria Risk Study
========================================================
This script consolidates DHS/MIS survey data into three analytical levels:
- Level 1: Individual/Child risk (Individual Recode + Children's Recode)
- Level 2: Household risk (Household Recode + Household Member Recode)
- Level 3: Geographic/Cluster risk (Geographic Data + Geospatial Covariates)

Outputs CSV files for each level and each survey year.
"""

import os
import pandas as pd
import geopandas as gpd
import pyreadstat
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# Base paths
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "Data"

# Survey configurations - maps survey name to folder and file prefix patterns
SURVEYS = {
    "2012_MIS": {
        "folder": "MW_2012_MIS_02112026_1638_241034",
        "ir": "MWIR6AFL", "kr": "MWKR6AFL",
        "hr": "MWHR6AFL", "pr": "MWPR6AFL",
        "ge": "MWGE6AFL", "gc": "MWGC6BFL"
    },
    "2014_MIS": {
        "folder": "MW_2014_MIS_02112026_1638_241034",
        "ir": "MWIR72FL", "kr": "MWKR72FL",
        "hr": "MWHR72FL", "pr": "MWPR72FL",
        "ge": "MWGE71FL", "gc": "MWGC72FL"
    },
    "2015-16_DHS": {
        "folder": "MW_2015-16_DHS_02112026_1643_241034",
        "ir": "MWIR7AFL", "kr": "MWKR7AFL",
        "hr": "MWHR7AFL", "pr": "MWPR7AFL",
        "ge": "MWGE7AFL", "gc": "MWGC7BFL"
    },
    "2017_MIS": {
        "folder": "MW_2017_MIS_02112026_1635_241034",
        "ir": "MWIR7IFL", "kr": "MWKR7IFL",
        "hr": "MWHR7IFL", "pr": "MWPR7IFL",
        "ge": "MWGE7IFL", "gc": "MWGC7JFL"
    },
    "2024_DHS": {
        "folder": "MW_2024_DHS_02112026_1644_241034",
        "ir": "MWIR81FL", "kr": "MWKR81FL",
        "hr": "MWHR81FL", "pr": "MWPR81FL",
        "ge": "MWGE81FL", "gc": "MWGC81FL"
    }
}

# Output directories
OUTPUT_L1 = BASE_DIR / "Data Wrangling" / "Level1_individual"
OUTPUT_L2 = BASE_DIR / "Data Wrangling" / "Level2_household"
OUTPUT_L3 = BASE_DIR / "Data Wrangling" / "Level3_geography"


def find_dta_file(folder_path, prefix):
    """Find DTA file regardless of case (.DTA or .dta)"""
    for ext in ['.DTA', '.dta']:
        path = folder_path / f"{prefix}{ext}"
        if path.exists():
            return path
    return None


def find_csv_file(folder_path, prefix):
    """Find CSV file in folder or subfolder"""
    # Direct file
    path = folder_path / f"{prefix}.csv"
    if path.exists():
        return path
    # Subfolder (like 2024 DHS)
    subfolder = folder_path / prefix
    if subfolder.exists() and subfolder.is_dir():
        csv_files = list(subfolder.glob("*.csv"))
        if csv_files:
            return csv_files[0]
    return None


def load_dta_file(file_path, columns=None):
    """Load DTA file with optional column selection"""
    if file_path is None or not file_path.exists():
        return None
    
    try:
        if columns:
            # First get metadata to filter columns that exist
            _, meta = pyreadstat.read_dta(file_path, metadataonly=True)
            existing_cols = [c for c in columns if c in meta.column_names]
            if existing_cols:
                df, _ = pyreadstat.read_dta(file_path, usecols=existing_cols)
            else:
                df, _ = pyreadstat.read_dta(file_path)
        else:
            df, _ = pyreadstat.read_dta(file_path)
        return df
    except Exception as e:
        print(f"Error loading {file_path}: {e}")
        return None


# ============================================================================
# LEVEL 1: Individual/Child Risk Variables
# ============================================================================

# Core identification and sampling variables
CORE_ID_VARS = [
    'caseid', 'v001', 'v002', 'v003',  # Case ID, cluster, household, line number
    'v005', 'v006', 'v007', 'v008',     # Weight, month, year, CMC
    'v021', 'v022', 'v023', 'v024', 'v025',  # PSU, stratum, domain, region, urban/rural
]

# Individual demographic variables
INDIVIDUAL_DEMO_VARS = [
    'v012', 'v013',  # Age, age groups
    'v101', 'v102',  # Region, urban/rural (residence)
    'v106', 'v107',  # Education level, years
    'v130', 'v131',  # Religion, ethnicity
    'v133',          # Education in single years
    'v149',          # Educational attainment
    'v150', 'v151',  # Relationship to head, sex of head
    'v190', 'v191',  # Wealth index
    'v201',          # Total children ever born
    'v501', 'v502',  # Marital status
]

# Child-specific variables (from Children's Recode)
CHILD_DEMO_VARS = [
    'caseid', 'v001', 'v002', 'v003',
    'v005', 'v006', 'v007', 'v008',
    'v021', 'v022', 'v024', 'v025',
    'bidx', 'bord',  # Birth index, birth order
    'b4',            # Sex of child
    'b5',            # Child is alive
    'b8',            # Current age of child (if alive)
    'hw1',           # Child's age in months
    'hw2', 'hw3',    # Weight/height
    'hw70', 'hw71', 'hw72',  # Height-for-age, weight-for-age, weight-for-height
]

# Malaria-specific variables for children
CHILD_MALARIA_VARS = [
    # RDT testing
    'hc1',           # Age of child in months
    'hc53', 'hc55', 'hc56', 'hc57',  # Hemoglobin level, result, adjusted, anemia level
    'hml1',          # Number of mosquito nets
    'hml12',         # Child slept under net  
    'hml16', 'hml17', 'hml18', 'hml19', 'hml20', 'hml21',  # Net treatment/type
    'hml32',         # RDT result
    'hml35',         # Microscopy result
    'ml0', 'ml1',    # Anemia testing consent
    'ml13',          # Drug given for fever
    # Fever treatment
    'h22', 'h22a', 'h22b', 'h22c', 'h22d',  # Fever in last 2 weeks, days
    'h32', 'h32a', 'h32b', 'h32c', 'h32d', 'h32e', 'h32f', 'h32g', 'h32h', 'h32i', 'h32j', 'h32k', 'h32l', 'h32m', 'h32n', 'h32o',  # Antimalarial drugs
    'h37', 'h37a', 'h37b', 'h37c', 'h37d', 'h37e', 'h37f', 'h37g', 'h37h', 'h37i',  # Treatment source
    # Prevention during pregnancy
    'ml101',         # During pregnancy, took drugs for malaria
    'm49a', 'm49b', 'm49c', 'm49d', 'm49e', 'm49f', 'm49g', 'm49x', 'm49y', 'm49z',  # Drugs during pregnancy
]

# Individual malaria knowledge/behavior variables
INDIVIDUAL_MALARIA_VARS = [
    's214', 'sb214',  # Blood test result (country specific)
    'v460', 'v461', 'v462', 'v463', 'v464', 'v465',  # Mosquito net variables
]


def consolidate_level1_individual(survey_name, config):
    """
    Consolidate Individual Recode data focusing on malaria-relevant variables
    """
    print(f"  Processing Individual Recode for {survey_name}...")
    
    folder = DATA_DIR / config["folder"]
    ir_path = find_dta_file(folder / "Individual_Recode", config["ir"])
    
    if ir_path is None:
        print(f"    WARNING: Individual Recode not found for {survey_name}")
        return None
    
    # Define columns to select
    columns = CORE_ID_VARS + INDIVIDUAL_DEMO_VARS + INDIVIDUAL_MALARIA_VARS
    
    df = load_dta_file(ir_path, columns)
    if df is not None:
        df['survey'] = survey_name
        print(f"    Loaded {len(df)} records with {len(df.columns)} columns")
    
    return df


def consolidate_level1_children(survey_name, config):
    """
    Consolidate Children's Recode data focusing on malaria testing variables
    """
    print(f"  Processing Children's Recode for {survey_name}...")
    
    folder = DATA_DIR / config["folder"]
    kr_path = find_dta_file(folder / "Childrens_Recode", config["kr"])
    
    if kr_path is None:
        print(f"    WARNING: Children's Recode not found for {survey_name}")
        return None
    
    # Define columns to select
    columns = CHILD_DEMO_VARS + CHILD_MALARIA_VARS
    
    df = load_dta_file(kr_path, columns)
    if df is not None:
        df['survey'] = survey_name
        print(f"    Loaded {len(df)} records with {len(df.columns)} columns")
    
    return df


# ============================================================================
# LEVEL 2: Household Risk Variables
# ============================================================================

# Household identification variables
HH_ID_VARS = [
    'hhid', 'hv001', 'hv002',  # Household ID, cluster, household number
    'hv005',  # Sample weight
    'hv006', 'hv007', 'hv008',  # Month, year, CMC
    'hv021', 'hv022', 'hv023', 'hv024', 'hv025',  # PSU, stratum, domain, region, urban/rural
]

# Household characteristics
HH_CHAR_VARS = [
    'hv009',  # Number of household members
    'hv010', 'hv011', 'hv012',  # Number eligible women, men, children
    'hv013', 'hv014',  # De jure residents, de facto children
    'hv201', 'hv202', 'hv204', 'hv205', 'hv206',  # Water source, toilet, electricity
    'hv207', 'hv208', 'hv209', 'hv210', 'hv211', 'hv212',  # Assets
    'hv213', 'hv214', 'hv215', 'hv216',  # Floor, wall, roof materials
    'hv217',  # Relationship structure
    'hv219', 'hv220',  # Sex and age of head
    'hv221',  # Phone
    'hv226', 'hv227',  # Cooking fuel, has mosquito bed net for sleeping
    'hv228',  # Children under 5 slept under net
    'hv239', 'hv240', 'hv241', 'hv242', 'hv243', 'hv244', 'hv245', 'hv246', 'hv247',  # Various assets
    'hv270', 'hv271',  # Wealth index
]

# Household malaria prevention variables
HH_MALARIA_VARS = [
    'hv227',  # Has mosquito bed net for sleeping
    'hv228',  # Children under 5 slept under net
    'hv253', 'hv253a', 'hv253b', 'hv253c', 'hv253d', 'hv253e', 'hv253f', 'hv253g', 'hv253h',  # IRS (indoor residual spraying)
    # Mosquito net details (hml* series)
    'hml1',  # Number of nets
    'hml2', 'hml3', 'hml4', 'hml5', 'hml6', 'hml7', 'hml8', 'hml9', 'hml10',  # Net age, brand, treatment
]

# Household member identification (for individual-household link)
HH_MEMBER_ID_VARS = [
    'hhid', 'hvidx', 'hv001', 'hv002',
    'hv003',  # Relationship to head
    'hv004',  # Ultimate area unit
    'hv005',  # Sample weight
    'hv104', 'hv105',  # Sex, age
    'hv106', 'hv107', 'hv108', 'hv109',  # Education
    'hv111', 'hv112', 'hv113', 'hv114', 'hv115', 'hv116', 'hv117',  # Parents alive, eligibility
]

# Household member malaria variables
HH_MEMBER_MALARIA_VARS = [
    'hv227',  # Has mosquito bed net for sleeping
    'hml16', 'hml17', 'hml18', 'hml19', 'hml20', 'hml21',  # Net type/treatment
    'hml32',  # Blood smear result
    'hml35',  # Microscopy result
    'hc1',    # Child's age in months
    'hc53', 'hc55', 'hc56', 'hc57',  # Hemoglobin
    'ha1', 'ha2', 'ha3', 'ha53', 'ha55', 'ha56', 'ha57',  # Women's measurements
]


def consolidate_level2_household(survey_name, config):
    """
    Consolidate Household Recode data focusing on malaria-relevant variables
    """
    print(f"  Processing Household Recode for {survey_name}...")
    
    folder = DATA_DIR / config["folder"]
    hr_path = find_dta_file(folder / "Household_Recode", config["hr"])
    
    if hr_path is None:
        print(f"    WARNING: Household Recode not found for {survey_name}")
        return None
    
    # Define columns to select
    columns = HH_ID_VARS + HH_CHAR_VARS + HH_MALARIA_VARS
    
    df = load_dta_file(hr_path, columns)
    if df is not None:
        df['survey'] = survey_name
        print(f"    Loaded {len(df)} records with {len(df.columns)} columns")
    
    return df


def consolidate_level2_members(survey_name, config):
    """
    Consolidate Household Member Recode data
    """
    print(f"  Processing Household Member Recode for {survey_name}...")
    
    folder = DATA_DIR / config["folder"]
    pr_path = find_dta_file(folder / "Household_Member_Recode", config["pr"])
    
    if pr_path is None:
        print(f"    WARNING: Household Member Recode not found for {survey_name}")
        return None
    
    # Define columns to select
    columns = HH_MEMBER_ID_VARS + HH_MEMBER_MALARIA_VARS
    
    df = load_dta_file(pr_path, columns)
    if df is not None:
        df['survey'] = survey_name
        print(f"    Loaded {len(df)} records with {len(df.columns)} columns")
    
    return df


# ============================================================================
# LEVEL 3: Geographic/Cluster Risk Variables
# ============================================================================

def consolidate_level3_geography(survey_name, config):
    """
    Consolidate Geographic Data (cluster coordinates and admin info)
    """
    print(f"  Processing Geographic Data for {survey_name}...")
    
    folder = DATA_DIR / config["folder"] / "Geographic_Data"
    shp_path = folder / f"{config['ge']}.shp"
    
    if not shp_path.exists():
        print(f"    WARNING: Geographic Shapefile not found for {survey_name}")
        return None
    
    try:
        gdf = gpd.read_file(shp_path)
        # Convert geometry to lat/long columns for CSV output
        gdf['latitude'] = gdf.geometry.y
        gdf['longitude'] = gdf.geometry.x
        # Drop geometry for CSV output
        df = pd.DataFrame(gdf.drop(columns='geometry'))
        df['survey'] = survey_name
        print(f"    Loaded {len(df)} clusters with {len(df.columns)} columns")
        return df
    except Exception as e:
        print(f"    Error loading geographic data: {e}")
        return None


def consolidate_level3_geospatial(survey_name, config):
    """
    Consolidate Geospatial Covariates (environmental variables per cluster)
    """
    print(f"  Processing Geospatial Covariates for {survey_name}...")
    
    folder = DATA_DIR / config["folder"] / "Geospatial_Covariates"
    csv_path = find_csv_file(folder, config["gc"])
    
    if csv_path is None:
        print(f"    WARNING: Geospatial Covariates not found for {survey_name}")
        return None
    
    try:
        df = pd.read_csv(csv_path)
        df['survey'] = survey_name
        print(f"    Loaded {len(df)} clusters with {len(df.columns)} columns")
        return df
    except Exception as e:
        print(f"    Error loading geospatial covariates: {e}")
        return None


# ============================================================================
# Main Consolidation Functions
# ============================================================================

def run_level1_consolidation():
    """Run Level 1 Individual/Child consolidation for all surveys"""
    print("\n" + "="*60)
    print("LEVEL 1: INDIVIDUAL/CHILD RISK CONSOLIDATION")
    print("="*60)
    
    OUTPUT_L1.mkdir(parents=True, exist_ok=True)
    
    all_individual = []
    all_children = []
    
    for survey_name, config in SURVEYS.items():
        print(f"\nProcessing {survey_name}...")
        
        # Individual Recode
        ir_df = consolidate_level1_individual(survey_name, config)
        if ir_df is not None:
            output_path = OUTPUT_L1 / f"individual_recode_{survey_name}.csv"
            ir_df.to_csv(output_path, index=False)
            print(f"    Saved: {output_path.name}")
            all_individual.append(ir_df)
        
        # Children's Recode
        kr_df = consolidate_level1_children(survey_name, config)
        if kr_df is not None:
            output_path = OUTPUT_L1 / f"children_recode_{survey_name}.csv"
            kr_df.to_csv(output_path, index=False)
            print(f"    Saved: {output_path.name}")
            all_children.append(kr_df)
    
    # Create combined datasets across all surveys
    if all_individual:
        combined = pd.concat(all_individual, ignore_index=True, sort=False)
        combined.to_csv(OUTPUT_L1 / "individual_recode_ALL.csv", index=False)
        print(f"\nCombined Individual Recode: {len(combined)} total records")
    
    if all_children:
        combined = pd.concat(all_children, ignore_index=True, sort=False)
        combined.to_csv(OUTPUT_L1 / "children_recode_ALL.csv", index=False)
        print(f"Combined Children's Recode: {len(combined)} total records")


def run_level2_consolidation():
    """Run Level 2 Household consolidation for all surveys"""
    print("\n" + "="*60)
    print("LEVEL 2: HOUSEHOLD RISK CONSOLIDATION")
    print("="*60)
    
    OUTPUT_L2.mkdir(parents=True, exist_ok=True)
    
    all_household = []
    all_members = []
    
    for survey_name, config in SURVEYS.items():
        print(f"\nProcessing {survey_name}...")
        
        # Household Recode
        hr_df = consolidate_level2_household(survey_name, config)
        if hr_df is not None:
            output_path = OUTPUT_L2 / f"household_recode_{survey_name}.csv"
            hr_df.to_csv(output_path, index=False)
            print(f"    Saved: {output_path.name}")
            all_household.append(hr_df)
        
        # Household Member Recode
        pr_df = consolidate_level2_members(survey_name, config)
        if pr_df is not None:
            output_path = OUTPUT_L2 / f"household_member_{survey_name}.csv"
            pr_df.to_csv(output_path, index=False)
            print(f"    Saved: {output_path.name}")
            all_members.append(pr_df)
    
    # Create combined datasets across all surveys
    if all_household:
        combined = pd.concat(all_household, ignore_index=True, sort=False)
        combined.to_csv(OUTPUT_L2 / "household_recode_ALL.csv", index=False)
        print(f"\nCombined Household Recode: {len(combined)} total records")
    
    if all_members:
        combined = pd.concat(all_members, ignore_index=True, sort=False)
        combined.to_csv(OUTPUT_L2 / "household_member_ALL.csv", index=False)
        print(f"Combined Household Member Recode: {len(combined)} total records")


def run_level3_consolidation():
    """Run Level 3 Geographic consolidation for all surveys"""
    print("\n" + "="*60)
    print("LEVEL 3: GEOGRAPHIC/CLUSTER RISK CONSOLIDATION")
    print("="*60)
    
    OUTPUT_L3.mkdir(parents=True, exist_ok=True)
    
    all_geography = []
    all_geospatial = []
    
    for survey_name, config in SURVEYS.items():
        print(f"\nProcessing {survey_name}...")
        
        # Geographic Data (cluster coordinates)
        geo_df = consolidate_level3_geography(survey_name, config)
        if geo_df is not None:
            output_path = OUTPUT_L3 / f"geographic_data_{survey_name}.csv"
            geo_df.to_csv(output_path, index=False)
            print(f"    Saved: {output_path.name}")
            all_geography.append(geo_df)
        
        # Geospatial Covariates (environmental variables)
        gc_df = consolidate_level3_geospatial(survey_name, config)
        if gc_df is not None:
            output_path = OUTPUT_L3 / f"geospatial_covariates_{survey_name}.csv"
            gc_df.to_csv(output_path, index=False)
            print(f"    Saved: {output_path.name}")
            all_geospatial.append(gc_df)
    
    # Create combined datasets
    if all_geography:
        combined = pd.concat(all_geography, ignore_index=True, sort=False)
        combined.to_csv(OUTPUT_L3 / "geographic_data_ALL.csv", index=False)
        print(f"\nCombined Geographic Data: {len(combined)} total clusters")
    
    if all_geospatial:
        combined = pd.concat(all_geospatial, ignore_index=True, sort=False)
        combined.to_csv(OUTPUT_L3 / "geospatial_covariates_ALL.csv", index=False)
        print(f"Combined Geospatial Covariates: {len(combined)} total clusters")


def main():
    """Main function to run all consolidations"""
    print("="*60)
    print("MALARIA RISK DATA CONSOLIDATION")
    print("Geographic and Demographic Inequalities in Malaria Risk in Malawi")
    print("="*60)
    
    # Run all three levels
    run_level1_consolidation()
    run_level2_consolidation()
    run_level3_consolidation()
    
    print("\n" + "="*60)
    print("CONSOLIDATION COMPLETE!")
    print("="*60)
    print(f"\nOutput directories:")
    print(f"  Level 1 (Individual/Child): {OUTPUT_L1}")
    print(f"  Level 2 (Household):        {OUTPUT_L2}")
    print(f"  Level 3 (Geographic):       {OUTPUT_L3}")


if __name__ == "__main__":
    main()
