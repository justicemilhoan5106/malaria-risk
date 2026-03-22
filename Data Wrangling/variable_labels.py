"""
DHS/MIS Variable Labels Mapping Script

This script provides human-readable labels for DHS (Demographic and Health Surveys)
and MIS (Malaria Indicator Survey) variable codes used in the Malawi survey data.

The script can:
1. Display variable label dictionaries for reference
2. Rename columns in CSV files to use descriptive labels
3. Create labeled versions of existing datasets
"""

import pandas as pd
import os
from pathlib import Path

# =============================================================================
# VARIABLE LABEL DICTIONARIES
# =============================================================================

# -----------------------------------------------------------------------------
# INDIVIDUAL/WOMEN'S RECODE VARIABLES (v### prefix)
# Standard DHS individual recode variables from women's questionnaire
# -----------------------------------------------------------------------------
INDIVIDUAL_RECODE_LABELS = {
    # Identifiers and Sample Design
    'caseid': 'case_id',
    'v001': 'cluster_number',
    'v002': 'household_number',
    'v003': 'respondent_line_number',
    'v005': 'sample_weight',
    'v006': 'interview_month',
    'v007': 'interview_year',
    'v008': 'date_of_interview_cmc',  # Century Month Code
    
    # Sample Design Variables
    'v021': 'primary_sampling_unit',
    'v022': 'sample_strata',
    'v023': 'sample_domain',
    'v024': 'region',
    'v025': 'urban_rural',
    
    # Respondent Demographics
    'v012': 'respondent_age',
    'v013': 'age_5year_groups',
    
    # Region/Residence
    'v101': 'region_de_facto',
    'v102': 'type_of_residence',
    
    # Education
    'v106': 'highest_education_level',
    'v107': 'highest_year_of_education',
    'v133': 'education_years_total',
    'v149': 'educational_attainment',
    
    # Religion/Ethnicity
    'v130': 'religion',
    'v131': 'ethnicity',
    
    # Household Head
    'v150': 'relationship_to_hh_head',
    'v151': 'sex_of_hh_head',
    
    # Wealth Index
    'v190': 'wealth_index',
    'v191': 'wealth_index_factor_score',
    
    # Fertility
    'v201': 'total_children_ever_born',
    
    # Tobacco Use
    'v460': 'smokes_cigarettes_frequency',
    'v461': 'smokes_pipe_frequency',
    'v462': 'chews_tobacco_frequency',
    'v464': 'uses_snuff_frequency',
    'v465': 'smokes_other_frequency',
    
    # Marital Status
    'v501': 'marital_status',
    'v502': 'currently_formerly_married',
    
    # Survey Identifier
    'survey': 'survey_name',
}

# -----------------------------------------------------------------------------
# HOUSEHOLD RECODE VARIABLES (hv### prefix)
# Standard DHS household recode variables
# -----------------------------------------------------------------------------
HOUSEHOLD_RECODE_LABELS = {
    # Identifiers
    'hhid': 'household_id',
    'hv001': 'cluster_number',
    'hv002': 'household_number',
    'hv003': 'respondent_line_number',
    'hv004': 'ultimate_area_unit',
    'hv005': 'sample_weight',
    
    # Interview Date
    'hv006': 'interview_month',
    'hv007': 'interview_year',
    'hv008': 'date_of_interview_cmc',
    
    # Household Composition
    'hv009': 'number_of_hh_members',
    'hv010': 'number_of_eligible_women',
    'hv011': 'number_of_eligible_men',
    'hv012': 'number_of_de_jure_members',
    'hv013': 'number_of_de_facto_members',
    'hv014': 'number_of_children_under_5',
    
    # Sample Design
    'hv021': 'primary_sampling_unit',
    'hv022': 'sample_strata',
    'hv023': 'sample_domain',
    'hv024': 'region',
    'hv025': 'urban_rural',
    
    # Water and Sanitation
    'hv201': 'source_of_drinking_water',
    'hv202': 'source_of_non_drinking_water',
    'hv204': 'time_to_water_source_minutes',
    'hv205': 'type_of_toilet_facility',
    
    # Household Possessions
    'hv206': 'has_electricity',
    'hv207': 'has_radio',
    'hv208': 'has_television',
    'hv209': 'has_refrigerator',
    'hv210': 'has_bicycle',
    'hv211': 'has_motorcycle',
    'hv212': 'has_car_truck',
    
    # Housing Characteristics
    'hv213': 'main_floor_material',
    'hv214': 'main_wall_material',
    'hv215': 'main_roof_material',
    'hv216': 'rooms_for_sleeping',
    'hv217': 'relationship_structure',
    
    # Household Head
    'hv219': 'sex_of_hh_head',
    'hv220': 'age_of_hh_head',
    
    # Other Possessions/Services
    'hv221': 'has_landline_phone',
    'hv226': 'type_of_cooking_fuel',
    'hv227': 'has_mosquito_bed_net',
    'hv228': 'children_under_5_slept_under_net',
    
    # Water Treatment
    'hv239': 'water_treatment_boil',
    'hv240': 'water_treatment_bleach',
    'hv241': 'food_cooked_in_house',
    'hv242': 'household_has_separate_kitchen',
    
    # Agriculture
    'hv244': 'owns_land_for_agriculture',
    'hv245': 'hectares_of_agricultural_land',
    'hv246': 'owns_livestock',
    'hv247': 'has_bank_account',
    
    # Mosquito Net Characteristics (by net)
    'hv253': 'location_of_mosquito_net_1',
    'hv253a': 'mosquito_net_1_who_slept',
    'hv253b': 'mosquito_net_2_who_slept',
    'hv253c': 'mosquito_net_3_who_slept',
    'hv253d': 'mosquito_net_4_who_slept',
    'hv253e': 'mosquito_net_5_who_slept',
    'hv253f': 'mosquito_net_6_who_slept',
    'hv253g': 'mosquito_net_7_who_slept',
    'hv253h': 'mosquito_net_8_who_slept',
    
    # Wealth Index
    'hv270': 'wealth_index',
    'hv271': 'wealth_index_factor_score',
    
    # Malaria Nets (Household Level)
    'hml1': 'number_of_mosquito_nets',
    'hml2': 'number_of_treated_nets_itn',
    
    # Survey Identifier
    'survey': 'survey_name',
}

# -----------------------------------------------------------------------------
# HOUSEHOLD MEMBER VARIABLES (hv### and ha/hc/hml prefixes)
# Variables from household member listing and biomarkers
# -----------------------------------------------------------------------------
HOUSEHOLD_MEMBER_LABELS = {
    # Identifiers
    'hhid': 'household_id',
    'hvidx': 'member_line_number',
    'hv001': 'cluster_number',
    'hv002': 'household_number',
    'hv003': 'respondent_line_number',
    'hv004': 'ultimate_area_unit',
    'hv005': 'sample_weight',
    'hv227': 'has_mosquito_bed_net',
    
    # Demographics
    'hv104': 'sex',
    'hv105': 'age',
    'hv106': 'highest_education_level',
    'hv107': 'highest_education_year',
    'hv108': 'education_years_completed',
    'hv109': 'educational_attainment',
    
    # Parental Survival and Residence
    'hv111': 'mother_alive',
    'hv112': 'mothers_line_number',
    'hv113': 'father_alive',
    'hv114': 'fathers_line_number',
    
    # Marital Status
    'hv115': 'marital_status',
    'hv116': 'currently_formerly_married',
    'hv117': 'eligibility_for_womens_interview',
    
    # Adult Anthropometry (Women 15-49)
    'ha1': 'womans_age_in_months',
    'ha2': 'womans_weight_kg',
    'ha3': 'womans_height_cm',
    'ha53': 'hemoglobin_level_adjusted',
    'ha55': 'hemoglobin_measurement_result',
    'ha56': 'anemia_level',
    'ha57': 'anemia_test_result',
    
    # Child Anthropometry (Under 5)
    'hc1': 'childs_age_in_months',
    'hc53': 'hemoglobin_level_adjusted_child',
    'hc55': 'hemoglobin_measurement_result_child',
    'hc56': 'anemia_level_child',
    'hc57': 'anemia_test_result_child',
    
    # Malaria Testing (Member Level)
    'hml21': 'consent_for_malaria_test',
    'hml16': 'barcode_for_blood_sample',
    'hml17': 'hemoglobin_numeric',
    'hml18': 'blood_smear_barcode',
    'hml19': 'rdt_malaria_test_barcode',
    'hml20': 'rdt_malaria_test_result',
    'hml32': 'rdt_test_result_final',
    'hml35': 'microscopy_test_result',
    
    # Survey Identifier
    'survey': 'survey_name',
}

# -----------------------------------------------------------------------------
# CHILDREN'S RECODE VARIABLES (v###, b#, h##, ml###, m##, hw## prefixes)
# Variables from the children's (births) recode file
# -----------------------------------------------------------------------------
CHILDREN_RECODE_LABELS = {
    # Identifiers (from mother's record)
    'caseid': 'case_id',
    'v001': 'cluster_number',
    'v002': 'household_number',
    'v003': 'respondent_line_number',
    'v005': 'sample_weight',
    'v006': 'interview_month',
    'v007': 'interview_year',
    'v008': 'date_of_interview_cmc',
    
    # Sample Design
    'v021': 'primary_sampling_unit',
    'v022': 'sample_strata',
    'v024': 'region',
    'v025': 'urban_rural',
    
    # Malaria in Pregnancy (Mother's Report)
    'ml101': 'took_antimalarial_during_pregnancy',
    
    # Birth Order and Index
    'bidx': 'birth_index_child',
    'bord': 'birth_order',
    
    # Child Demographics
    'b4': 'child_sex',
    'b5': 'child_is_alive',
    'b8': 'child_age_years',
    
    # Prenatal Malaria Prevention (IPTp)
    'm49a': 'took_fansidar_sp_1st_dose',
    'm49b': 'took_fansidar_sp_2nd_dose',
    'm49c': 'took_fansidar_sp_3rd_dose',
    'm49d': 'took_fansidar_sp_4th_dose',
    'm49e': 'took_fansidar_sp_5th_dose',
    'm49f': 'took_fansidar_sp_6th_dose',
    'm49g': 'took_fansidar_sp_7th_dose',
    'm49x': 'took_fansidar_sp_unknown_doses',
    'm49z': 'took_fansidar_sp_at_anc',
    'm49y': 'number_fansidar_doses_unknown',
    
    # Recent Illness - Fever
    'h22': 'had_fever_last_2_weeks',
    
    # Fever Treatment - Antimalarials Given
    'h32a': 'took_sp_fansidar_for_fever',
    'h32b': 'took_chloroquine_for_fever',
    'h32c': 'took_amodiaquine_for_fever',
    'h32d': 'took_quinine_for_fever',
    'h32e': 'took_combination_with_artemisinin',
    'h32f': 'took_artesunate_rectal',
    'h32g': 'took_artesunate_injection',
    'h32h': 'took_artemether_lumefantrine_al',
    'h32i': 'took_artesunate_amodiaquine',
    'h32j': 'took_artemether_injection',
    'h32k': 'took_quinine_injection',
    'h32l': 'took_act_combination_therapy',
    'h32m': 'took_other_antimalarial',
    'h32n': 'took_antimalarial_dont_know',
    'h32o': 'took_artemether_amodiaquine',
    
    # Fever Treatment - Where Sought Care
    'h37a': 'sought_care_public_hospital',
    'h37b': 'sought_care_public_health_center',
    'h37c': 'sought_care_public_clinic',
    'h37d': 'sought_care_mobile_clinic',
    'h37e': 'sought_care_community_health_worker',
    'h37f': 'sought_care_private_hospital',
    'h37g': 'sought_care_private_pharmacy',
    'h37h': 'sought_care_private_doctor',
    'h37i': 'sought_care_other',
    
    # Anthropometry (Height, Weight, Age)
    'hw1': 'child_age_months_anthro',
    'hw2': 'child_weight_kg_anthro',
    'hw3': 'child_height_cm_anthro',
    'hw70': 'height_for_age_zscore',
    'hw71': 'weight_for_height_zscore',
    'hw72': 'weight_for_age_zscore',
    
    # Malaria Prevention Behavior (Bed Nets)
    'ml0': 'child_slept_under_net_last_night',
    'ml1': 'type_of_net_child_slept_under',
    
    # Survey Identifier
    'survey': 'survey_name',
}

# -----------------------------------------------------------------------------
# GEOGRAPHIC DATA VARIABLES
# GPS and administrative boundary information
# -----------------------------------------------------------------------------
GEOGRAPHIC_DATA_LABELS = {
    'DHSID': 'dhs_cluster_id',
    'DHSCC': 'dhs_country_code',
    'DHSYEAR': 'survey_year',
    'DHSCLUST': 'cluster_number',
    'CCFIPS': 'country_fips_code',
    'ADM1FIPS': 'admin1_fips_code',
    'ADM1FIPSNA': 'admin1_fips_name',
    'ADM1SALBNA': 'admin1_salb_name',
    'ADM1SALBCO': 'admin1_salb_code',
    'ADM1DHS': 'admin1_dhs_code',
    'ADM1NAME': 'admin1_name',
    'DHSREGCO': 'dhs_region_code',
    'DHSREGNA': 'dhs_region_name',
    'SOURCE': 'gps_data_source',
    'URBAN_RURA': 'urban_rural',
    'LATNUM': 'latitude',
    'LONGNUM': 'longitude',
    'ALT_GPS': 'altitude_gps',
    'ALT_DEM': 'altitude_dem',
    'DATUM': 'gps_datum',
    'latitude': 'latitude_decimal',
    'longitude': 'longitude_decimal',
    'survey': 'survey_name',
}

# -----------------------------------------------------------------------------
# GEOSPATIAL COVARIATES
# Environmental and contextual variables linked to GPS locations
# These are already descriptive, but we'll standardize formatting
# -----------------------------------------------------------------------------
GEOSPATIAL_COVARIATE_LABELS = {
    'DHSID': 'dhs_cluster_id',
    'GPS_Dataset': 'gps_dataset_name',
    'DHSCC': 'dhs_country_code',
    'DHSYEAR': 'survey_year',
    'DHSCLUST': 'cluster_number',
    'SurveyID': 'survey_id',
    'survey': 'survey_name',
    # Note: Most geospatial covariates already have descriptive names
    # (e.g., Malaria_Prevalence_2015, ITN_Coverage_2010)
}


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def get_label_dict_for_file(file_type):
    """
    Return the appropriate label dictionary based on file type.
    
    Parameters:
    -----------
    file_type : str
        One of: 'children', 'individual', 'household_recode', 
                'household_member', 'geographic', 'geospatial'
    
    Returns:
    --------
    dict : Variable code to label mapping
    """
    mapping = {
        'children': CHILDREN_RECODE_LABELS,
        'individual': INDIVIDUAL_RECODE_LABELS,
        'household_recode': HOUSEHOLD_RECODE_LABELS,
        'household_member': HOUSEHOLD_MEMBER_LABELS,
        'geographic': GEOGRAPHIC_DATA_LABELS,
        'geospatial': GEOSPATIAL_COVARIATE_LABELS,
    }
    return mapping.get(file_type, {})


def rename_columns(df, file_type, inplace=False):
    """
    Rename DataFrame columns using human-readable labels.
    
    Parameters:
    -----------
    df : pandas.DataFrame
        The dataframe to rename columns in
    file_type : str
        Type of file (children, individual, household_recode, etc.)
    inplace : bool
        If True, modify df in place; otherwise return new DataFrame
    
    Returns:
    --------
    pandas.DataFrame : DataFrame with renamed columns (if inplace=False)
    """
    labels = get_label_dict_for_file(file_type)
    
    # Only rename columns that exist in the dataframe
    rename_dict = {col: labels[col] for col in df.columns if col in labels}
    
    if inplace:
        df.rename(columns=rename_dict, inplace=True)
        return None
    else:
        return df.rename(columns=rename_dict)


def get_column_labels(df, file_type):
    """
    Get a dictionary mapping current column names to their labels.
    Useful for reference without actually renaming.
    
    Parameters:
    -----------
    df : pandas.DataFrame
        The dataframe to get column mappings for
    file_type : str
        Type of file
    
    Returns:
    --------
    dict : Mapping of column names to labels (only for columns in df)
    """
    labels = get_label_dict_for_file(file_type)
    return {col: labels.get(col, col) for col in df.columns}


def create_labeled_csv(input_path, output_path, file_type):
    """
    Read a CSV file and save a new version with labeled columns.
    
    Parameters:
    -----------
    input_path : str
        Path to input CSV file
    output_path : str
        Path for output CSV file with labeled columns
    file_type : str
        Type of file for label mapping
    """
    df = pd.read_csv(input_path)
    df_labeled = rename_columns(df, file_type)
    df_labeled.to_csv(output_path, index=False)
    print(f"Created labeled version: {output_path}")


def label_all_files(base_dir, output_dir=None):
    """
    Label all CSV files in the Level directories.
    
    Parameters:
    -----------
    base_dir : str
        Base directory containing Level1_geographical, Level2_household, Level3_individual
    output_dir : str, optional
        Output directory for labeled files. If None, creates 'Labeled' subdirectories.
    """
    # Define file patterns and their types
    file_mappings = {
        'Level1_geographical': {
            'geographic_data': 'geographic',
            'geospatial_covariates': 'geospatial',
        },
        'Level2_household': {
            'household_member': 'household_member',
            'household_recode': 'household_recode',
        },
        'Level3_individual': {
            'children_recode': 'children',
            'individual_recode': 'individual',
        },
    }
    
    for level_dir, file_types in file_mappings.items():
        level_path = Path(base_dir) / level_dir
        
        if not level_path.exists():
            print(f"Directory not found: {level_path}")
            continue
        
        # Create output directory
        if output_dir:
            out_path = Path(output_dir) / level_dir
        else:
            out_path = level_path / 'Labeled'
        out_path.mkdir(parents=True, exist_ok=True)
        
        # Process each file type
        for file_prefix, file_type in file_types.items():
            for csv_file in level_path.glob(f'{file_prefix}*.csv'):
                output_file = out_path / f"labeled_{csv_file.name}"
                try:
                    create_labeled_csv(csv_file, output_file, file_type)
                except Exception as e:
                    print(f"Error processing {csv_file}: {e}")


def print_variable_descriptions(file_type):
    """
    Print all variable codes and their descriptions for a file type.
    
    Parameters:
    -----------
    file_type : str
        Type of file to show variables for
    """
    labels = get_label_dict_for_file(file_type)
    
    if not labels:
        print(f"No labels found for file type: {file_type}")
        return
    
    print(f"\n{'='*60}")
    print(f"Variable Labels for: {file_type.upper()}")
    print(f"{'='*60}")
    
    for code, label in sorted(labels.items()):
        print(f"  {code:15} -> {label}")


def rename_all_csv_columns(base_dir='.'):
    """
    Rename columns in ALL CSV files in place with human-readable labels.
    This modifies the original files directly.
    
    Parameters:
    -----------
    base_dir : str
        Base directory containing Level1_geographical, Level2_household, Level3_individual
    """
    # Define file patterns and their label types
    file_mappings = {
        'Level1_geographical': {
            'geographic_data': 'geographic',
            'geospatial_covariates': 'geospatial',
        },
        'Level2_household': {
            'household_member': 'household_member',
            'household_recode': 'household_recode',
        },
        'Level3_individual': {
            'children_recode': 'children',
            'individual_recode': 'individual',
        },
    }
    
    total_files = 0
    total_columns_renamed = 0
    
    for level_dir, file_types in file_mappings.items():
        level_path = Path(base_dir) / level_dir
        
        if not level_path.exists():
            print(f"  [SKIP] Directory not found: {level_path}")
            continue
        
        print(f"\n  Processing {level_dir}/")
        
        for file_prefix, file_type in file_types.items():
            for csv_file in level_path.glob(f'{file_prefix}*.csv'):
                try:
                    # Read the CSV
                    df = pd.read_csv(csv_file)
                    original_cols = list(df.columns)
                    
                    # Get labels and rename
                    labels = get_label_dict_for_file(file_type)
                    rename_dict = {col: labels[col] for col in df.columns if col in labels}
                    
                    if rename_dict:
                        df.rename(columns=rename_dict, inplace=True)
                        
                        # Save back to the same file
                        df.to_csv(csv_file, index=False)
                        
                        total_files += 1
                        total_columns_renamed += len(rename_dict)
                        print(f"    [OK] {csv_file.name}: renamed {len(rename_dict)} columns")
                    else:
                        print(f"    [--] {csv_file.name}: no columns to rename")
                        
                except Exception as e:
                    print(f"    [ERROR] {csv_file.name}: {e}")
    
    return total_files, total_columns_renamed


# =============================================================================
# MAIN EXECUTION
# =============================================================================

if __name__ == "__main__":
    print("="*60)
    print("DHS/MIS Variable Column Renaming Script")
    print("="*60)
    print("\nThis script will rename all coded variable columns")
    print("(e.g., hml35 -> microscopy_test_result) in your CSV files.\n")
    
    # Rename all columns in all CSV files
    print("Renaming columns in all CSV files...")
    
    total_files, total_cols = rename_all_csv_columns('.')
    
    print("\n" + "="*60)
    print(f"COMPLETE: Renamed {total_cols} columns across {total_files} files")
    print("="*60)
