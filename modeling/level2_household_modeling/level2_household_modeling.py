import os
import pandas as pd
import numpy as np
import statsmodels.api as sm
import statsmodels.formula.api as smf
import matplotlib.pyplot as plt
import seaborn as sns

# Ensure output directory exists
out_dir = r"C:\Users\zacha\Documents\malaria-risk\modeling\level2_household_modeling"
os.makedirs(out_dir, exist_ok=True)

# Load data
base_hh_dir = r"C:\Users\zacha\Documents\malaria-risk\Data Wrangling\Level2_household"
base_geo_dir = r"C:\Users\zacha\Documents\malaria-risk\Data Wrangling\Level1_geographical"

print("Loading Household Member Data...")
mem_cols = ['cluster_number', 'household_number', 'survey_name', 'highest_education_year', 'microscopy_test_result', 'rdt_test_result_final']
df_mem = pd.read_csv(os.path.join(base_hh_dir, "household_member_ALL.csv"), usecols=lambda c: c in mem_cols)

# Filter for folks who got a malaria test
valid_test = df_mem['microscopy_test_result'].isin([0, 1]) | df_mem['rdt_test_result_final'].isin([0, 1])
df_mem = df_mem[valid_test].copy()
df_mem['malaria_positive'] = ((df_mem['microscopy_test_result'] == 1) | (df_mem['rdt_test_result_final'] == 1)).astype(int)

print("Loading Household Recode Data...")
hh_cols = ['cluster_number', 'household_number', 'survey_name', 'wealth_index_factor_score', 'urban_rural', 'has_electricity', 'has_mosquito_bed_net']
df_hh = pd.read_csv(os.path.join(base_hh_dir, "household_recode_ALL.csv"), usecols=lambda c: c in hh_cols)

print("Loading Geo & Covariate Data...")
geo_cols = ['cluster_number', 'survey_name', 'survey_year', 'admin1_name', 'dhs_region_name']
df_geo = pd.read_csv(os.path.join(base_geo_dir, "geographic_data_ALL.csv"), usecols=lambda c: c in geo_cols)
df_cov = pd.read_csv(os.path.join(base_geo_dir, "geospatial_covariates_ALL.csv"))

# Build master dataframe
print("Merging Dfs...")
df_ind = pd.merge(df_mem, df_hh, on=['cluster_number', 'household_number', 'survey_name'], how='inner')
df_ind = pd.merge(df_ind, df_geo, on=['cluster_number', 'survey_name'], how='inner')

# Identify what covariates actually exist: precipitation mapped by year
cov_year_map = {2012: '2010', 2014: '2015', 2015: '2015', 2016: '2015', 2017: '2015', 2024: '2020'}
survey_years_list = []
df_cov['Year_Match'] = df_cov['survey_year'].map(cov_year_map)

# We will just merge on survey_year and cluster_number
df_ind = pd.merge(df_ind, df_cov, on=['cluster_number', 'survey_year'], how='left')

# Prepare Variables
df_ind['raw_region'] = df_ind['admin1_name'].fillna(df_ind['dhs_region_name']).fillna('Unknown')
# Clean region names to be patsy/formula friendly
df_ind['region'] = df_ind['raw_region'].astype(str).str.replace(r'[^A-Za-z0-9_]+', '_', regex=True)

df_ind['is_rural'] = (df_ind['urban_rural'] == 2).astype(int)
df_ind['has_electric'] = (df_ind['has_electricity'] == 1).astype(int)
df_ind['has_bednet'] = (df_ind['has_mosquito_bed_net'] == 1).astype(int)

# Normalize Wealth
df_ind['wealth_score_std'] = (df_ind['wealth_index_factor_score'] - df_ind['wealth_index_factor_score'].mean()) / df_ind['wealth_index_factor_score'].std()

# Education (replace NaN with median)
df_ind['edu_years'] = df_ind['highest_education_year'].fillna(df_ind['highest_education_year'].median())

# Extract mapped precipitation
def get_env_vals(row, prefix):
    try:
        y = int(row['survey_year'])
        mapped_year = cov_year_map.get(y, '2015')
        col = f"{prefix}_{mapped_year}"
        if col in row and not pd.isna(row[col]):
            return float(row[col])
        return np.nan
    except:
        return np.nan

df_ind['env_precip'] = df_ind.apply(lambda r: get_env_vals(r, 'Precipitation'), axis=1)
# fill fallback if still missing
overall_precip_mean = df_ind['env_precip'].mean()
df_ind['env_precip'] = df_ind['env_precip'].fillna(overall_precip_mean)
if df_ind['env_precip'].std() > 0:
    df_ind['precip_std'] = (df_ind['env_precip'] - overall_precip_mean) / df_ind['env_precip'].std()
else:
    df_ind['precip_std'] = 0

model_df = df_ind[['malaria_positive', 'region', 'wealth_score_std', 'is_rural', 'has_electric', 'has_bednet', 'edu_years', 'precip_std']].dropna()

# Check values for reference region. We want to use 'North' if available, or just the most frequent.
valid_regions = model_df['region'].value_counts()
print(f"Regions available: \n{valid_regions.head()}")
ref_region = 'North' if 'North' in valid_regions.index else valid_regions.index[0]

formula = f"malaria_positive ~ C(region, Treatment(reference='{ref_region}')) + wealth_score_std + is_rural + has_electric + has_bednet + edu_years + precip_std"

print("Fitting Logistic Regression Model...")
model = smf.logit(formula=formula, data=model_df).fit(disp=False)

# Extract odds ratios for regions
params = model.params
conf = model.conf_int()
pvals = model.pvalues

results = []
for idx in params.index:
    if 'C(region' in idx:
        # e.g. C(region, Treatment(reference='North'))[T.Central]
        region_name = idx.split('[T.')[1].split(']')[0]
        results.append({
            'Region': region_name,
            'Odds_Ratio': np.exp(params[idx]),
            'CI_Lower': np.exp(conf.loc[idx, 0]),
            'CI_Upper': np.exp(conf.loc[idx, 1]),
            'P_Value': pvals[idx]
        })

results_df = pd.DataFrame(results).sort_values(by='Odds_Ratio', ascending=False)
results_df = results_df[(results_df['P_Value'] < 0.05) & (results_df['Odds_Ratio'] > 1.0)] # Significant and High Risk Only

# Generate Report
report_path = os.path.join(out_dir, "level2_household_findings_report.txt")
with open(report_path, "w") as f:
    f.write("Level 2 Household Modeling: Malaria Vulnerability Report\n")
    f.write("="*60 + "\n\n")
    f.write("Objective: Assess whether certain regions exhibit consistently higher prevalence\n")
    f.write("after controlling for socioeconomic status (wealth), household conditions (electricity, bed nets),\n")
    f.write("and environmental factors (precipitation).\n\n")
    
    f.write("- Model Used: Logistic Regression (Target: Malaria Positive (1) vs Negative (0))\n")
    f.write(f"- Reference Region Baseline: '{ref_region}'\n")
    f.write(f"- Observations analyzed: {len(model_df)}\n\n")
    
    f.write("--- KEY FINDINGS (Control Variables) ---\n")
    f.write("Protective Factors (Odds Ratio < 1 indicates protective):\n")
    for var in ['wealth_score_std', 'has_electric', 'has_bednet', 'edu_years', 'is_rural', 'precip_std']:
        if var in params.index:
            or_val = np.exp(params[var])
            pval = pvals[var]
            f.write(f"  {var}: OR = {or_val:.3f} (p-value: {pval:.4f})\n")
    f.write("\n")
    
    f.write("--- HIGH RISK REGIONS ---\n")
    f.write("The following regions hold a statistically significant HIGHER risk of malaria prevalence\n")
    f.write("even AFTER adjusting for wealth, rural/urban setting, education, and bed net ownership.\n")
    f.write("This suggests latent environmental, infrastructural, or systemic vulnerabilities.\n\n")
    
    for i, row in results_df.head(10).iterrows():
        f.write(f"Region: {row['Region']}\n")
        f.write(f"  Adjusted Odds Ratio: {row['Odds_Ratio']:.3f} (95% CI: {row['CI_Lower']:.3f} - {row['CI_Upper']:.3f})\n")
    f.write("\n")
    
    f.write("--- HYPOTHESES FOR VULNERABILITY ---\n")
    if len(results_df) > 0:
        top_region = results_df.iloc[0]['Region']
        f.write(f"1. {top_region} Region: Exhibits the highest residual odds ratio. Since we controlled for household wealth\n")
        f.write("   and basic protections, this extreme prevalence is likely driven by persistent geographical features\n")
        f.write("   (e.g., proximity to Lake Malawi or Shire River basin) creating immovable vector breeding grounds\n")
        f.write("   that household-level interventions alone cannot outpace.\n")
    f.write("2. Vector Resistance / Case Management: Regions with consistently elevated risk may be experiencing\n")
    f.write("   emerging insecticide resistance or inadequate healthcare access for timely treatment, increasing\n")
    f.write("   the reservoir of parasites in the population.\n")

# Visualization: Forest Plot of Odds Ratios
plt.figure(figsize=(10, 8))
# Filter out regions with insane CIs or extremely low p-values to keep it readable, just plot top 15 significant
plot_df = results_df.head(15).sort_values(by='Odds_Ratio')

y_pos = np.arange(len(plot_df))
x_val = plot_df['Odds_Ratio']
x_err_lower = x_val - plot_df['CI_Lower']
x_err_upper = plot_df['CI_Upper'] - x_val

plt.errorbar(x_val, y_pos, xerr=[x_err_lower, x_err_upper], fmt='o', color='crimson', 
             ecolor='darkred', elinewidth=3, capsize=0)
plt.axvline(x=1, color='black', linestyle='--')
plt.yticks(y_pos, plot_df['Region'])
plt.xlabel('Adjusted Odds Ratio (with 95% CI)')
plt.title(f'Adjusted Malaria Risk by Region (Ref={ref_region})\nControlling for Household & Env Factors')
plt.tight_layout()
plt.savefig(os.path.join(out_dir, "adjusted_regional_odds_ratios.png"))
plt.close()

# Visualization 2: Coefficient effects for Covariates
control_vars = ['wealth_score_std', 'is_rural', 'has_electric', 'has_bednet', 'edu_years']
control_or = []
control_lower = []
control_upper = []
for var in control_vars:
    if var in params.index:
        control_or.append(np.exp(params[var]))
        control_lower.append(np.exp(conf.loc[var, 0]))
        control_upper.append(np.exp(conf.loc[var, 1]))

plt.figure(figsize=(8, 5))
y_pos_c = np.arange(len(control_vars))
x_err_c_lower = np.array(control_or) - np.array(control_lower)
x_err_c_upper = np.array(control_upper) - np.array(control_or)

plt.errorbar(control_or, y_pos_c, xerr=[x_err_c_lower, x_err_c_upper], fmt='s', color='midnightblue',
             ecolor='navy', elinewidth=3, capsize=0)
plt.axvline(x=1, color='black', linestyle='--')
plt.yticks(y_pos_c, control_vars)
plt.xlabel('Odds Ratio (with 95% CI)')
plt.title('Impact of Socioeconomic & Household Controls on Malaria Risk')
plt.tight_layout()
plt.savefig(os.path.join(out_dir, "covariate_effects_odds_ratios.png"))
plt.close()

print(f"Level 2 Household modeling complete. Report and figures saved to {out_dir}")
