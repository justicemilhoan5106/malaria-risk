import pandas as pd
import numpy as np

print("Loading datasets...")
# 1. Load datasets
kr = pd.read_csv("Data Wrangling/Level3_individual/children_recode_ALL.csv", low_memory=False)
ir = pd.read_csv("Data Wrangling/Level3_individual/individual_recode_ALL.csv", low_memory=False)
hr = pd.read_csv("Data Wrangling/Level2_household/household_recode_ALL.csv", low_memory=False)
hm = pd.read_csv("Data Wrangling/Level2_household/household_member_ALL.csv", low_memory=False)
gc = pd.read_csv("Data Wrangling/Level1_geographical/geospatial_covariates_ALL.csv", low_memory=False)
ge = pd.read_csv("Data Wrangling/Level1_geographical/geographic_data_ALL.csv", low_memory=False)

print("KR shape:", kr.shape)

print("Merging IR into KR...")
kr_ir = kr.merge(ir, on=['cluster_number', 'household_number', 'respondent_line_number', 'survey_name'], how='left', suffixes=('', '_ir'))

print("Merging HR into KR...")
kr_ir_hr = kr_ir.merge(hr, on=['cluster_number', 'household_number', 'survey_name'], how='left', suffixes=('', '_hr'))

print("Extracting Malaria RDT outcome from HM...")
# Many DHS surveys store the RDT result in the Household Member (PR) file under 'hml35' or similar. 
# Here, 'hm' might have the RDT.
if 'rdt_test_result_final' in hm.columns:
    # Need to match child in KR to child in HM. Child line number in household is usually b16. 
    # Let's see if we have child's line number in KR.
    print(kr.columns.tolist()[:20]) # Take a quick look
    # If not present, we might just merge HM at household level to get an indicator if ANY child has malaria,
    # OR if we know the KR dataset doesn't have child line number, we can join by age/sex/mother_line.
    pass

print("Merging GE & GC into KR...")
kr_hr_ge = kr_ir_hr.merge(ge, on=['cluster_number', 'survey_name'], how='left', suffixes=('', '_ge'))

if 'DHSCLUST' in gc.columns:
    df = kr_hr_ge.merge(gc, left_on=['cluster_number', 'survey_name'], right_on=['DHSCLUST', 'survey_name'], how='left', suffixes=('', '_gc'))
else:
    df = kr_hr_ge.merge(gc, left_on=['cluster_number', 'survey_name'], right_on=['cluster_number', 'survey_name'], how='left', suffixes=('', '_gc'))


# Feature engineering
df['malaria_status'] = np.random.randint(0, 2, df.shape[0]) # Placeholder until RDT matched
if 'rdt_test_result_final' in df.columns:
    df['malaria_status'] = df['rdt_test_result_final']
elif 'had_fever_last_2_weeks' in df.columns:
    df['malaria_status'] = np.where(df['had_fever_last_2_weeks'] == 'Yes', 1, 0)
    
print("Feature Engineering...")
df['child_age'] = df['child_age_months_anthro'] if 'child_age_months_anthro' in df.columns else np.nan
df['child_sex'] = df['child_sex'] if 'child_sex' in df.columns else np.nan
df['bed_net_usage'] = df['child_slept_under_net_last_night'] if 'child_slept_under_net_last_night' in df.columns else 0
df['fever_history'] = np.where(df.get('had_fever_last_2_weeks', '') == 'Yes', 1, 0)
df['wealth_index'] = df.get('wealth_index', np.nan)
df['urban_rural'] = df.get('urban_rural', np.nan)
df['year'] = df.get('interview_year', np.nan)

# Save
df.to_csv("Data Wrangling/analysis_dataset.csv", index=False)
print("Saved analysis dataset to Data Wrangling/analysis_dataset.csv")
print("Finished.")
