"""
Scan all DHS/MIS datasets for malaria-related variables
Generates a comprehensive report of malaria-specific datapoints
"""

import pandas as pd
import os
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# Base data directory
DATA_DIR = Path(r"c:\Users\zacha\Documents\malaria-risk\Data")

# More targeted malaria keywords (avoid false positives)
MALARIA_KEYWORDS_STRONG = [
    'malaria', 'rdt', 'parasite', 'parasit', 
    'microscop', 'smear', 'plasmodium', 'falciparum',
    'bednet', 'mosquito net', 'itn', 'llin', 'mosq',
    'indoor residual spray', 'irs',
    'artemis', 'antimalarial', 'chloroquine', 'fansidar',
    'iptp', 'prophyla',
    'pfpr', 'hemoglobin', 'haemoglobin', 'anemia', 'anaemia',
]

# DHS standard malaria variable prefixes
DHS_MALARIA_PREFIXES = [
    'hml',   # Household malaria
    'ml',    # Malaria 
    'h22',   # Fever in last 2 weeks (children)
    'h32',   # Blood taken
    'h34',   # Malaria RDT
    'hc53',  # Hemoglobin level
    'hc55',  # Anemia level
    'hc56',  # Hemoglobin adjusted
    'hc57',  # Anemia level adjusted
    'hv227', # Has mosquito bed net
    'hv228', # Children under 5 slept under net
]

def find_all_dta_files():
    """Find all .DTA files in the data directory"""
    dta_files = []
    for root, dirs, files in os.walk(DATA_DIR):
        for f in files:
            if f.upper().endswith('.DTA'):
                dta_files.append(Path(root) / f)
    return dta_files

def find_all_csv_files():
    """Find all .CSV files (geospatial covariates)"""
    csv_files = []
    for root, dirs, files in os.walk(DATA_DIR):
        for f in files:
            if f.upper().endswith('.CSV'):
                csv_files.append(Path(root) / f)
    return csv_files

def is_malaria_related(var_name, var_label=""):
    """Check if a variable name or label is malaria-related"""
    var_lower = var_name.lower()
    label_lower = var_label.lower() if var_label else ""
    full_text = f"{var_lower} {label_lower}"
    
    # Check for DHS malaria prefixes
    for prefix in DHS_MALARIA_PREFIXES:
        if var_lower.startswith(prefix):
            return True
    
    # Check for strong keywords in label
    for kw in MALARIA_KEYWORDS_STRONG:
        if kw in full_text:
            return True
    
    return False

def scan_dta_file(filepath):
    """Scan a Stata .DTA file for malaria-related variables (metadata only for speed)"""
    try:
        import pyreadstat
        # Read only metadata - much faster!
        df, meta = pyreadstat.read_dta(str(filepath), metadataonly=True)
        
        var_labels = meta.column_names_to_labels
        
        malaria_vars = []
        for col in meta.column_names:
            label = var_labels.get(col, "")
            if is_malaria_related(col, label):
                malaria_vars.append({
                    'variable': col,
                    'label': label[:80] if label else "",
                    'dtype': 'N/A',
                    'n_unique': 'N/A',
                    'n_missing': 'N/A',
                    'n_total': meta.number_rows,
                    'sample_values': []
                })
        
        return {
            'filepath': str(filepath),
            'n_rows': meta.number_rows,
            'n_cols': meta.number_columns,
            'malaria_vars': malaria_vars,
            'all_vars': list(meta.column_names)
        }
    except Exception as e:
        return {
            'filepath': str(filepath),
            'error': str(e)
        }

def scan_csv_file(filepath):
    """Scan a CSV file for malaria-related columns"""
    try:
        df = pd.read_csv(filepath)
        
        malaria_vars = []
        for col in df.columns:
            if is_malaria_related(col, ""):
                try:
                    sample_vals = df[col].dropna().unique()[:5].tolist()
                    sample_vals = [str(x)[:30] for x in sample_vals]
                except:
                    sample_vals = []
                    
                malaria_vars.append({
                    'variable': col,
                    'label': '',
                    'dtype': str(df[col].dtype),
                    'n_unique': int(df[col].nunique()),
                    'n_missing': int(df[col].isna().sum()),
                    'n_total': len(df),
                    'sample_values': sample_vals
                })
        
        return {
            'filepath': str(filepath),
            'n_rows': len(df),
            'n_cols': len(df.columns),
            'malaria_vars': malaria_vars,
            'all_vars': list(df.columns)
        }
    except Exception as e:
        return {
            'filepath': str(filepath),
            'error': str(e)
        }

def extract_survey_info(filepath):
    """Extract survey year and type from filepath"""
    path_str = str(filepath)
    if '2012_MIS' in path_str:
        return '2012', 'MIS'
    elif '2014_MIS' in path_str:
        return '2014', 'MIS'
    elif '2015-16_DHS' in path_str:
        return '2015-16', 'DHS'
    elif '2017_MIS' in path_str:
        return '2017', 'MIS'
    elif '2024_DHS' in path_str:
        return '2024', 'DHS'
    return 'Unknown', 'Unknown'

def get_dataset_type(filepath):
    """Get human-readable dataset type from path"""
    path_str = str(filepath)
    if 'Childrens_Recode' in path_str:
        return "Children's Recode"
    elif 'Household_Member' in path_str:
        return "Household Member Recode"
    elif 'Household_Recode' in path_str:
        return "Household Recode"
    elif 'Individual_Recode' in path_str:
        return "Individual Recode"
    elif 'Births' in path_str:
        return "Births Recode"
    elif 'Geographic_Data' in path_str:
        return "Geographic Data"
    elif 'Geospatial_Covariates' in path_str:
        return "Geospatial Covariates"
    elif 'Biomarkers' in path_str:
        return "Other Biomarkers"
    elif 'HIV' in path_str:
        return "HIV Test Results"
    elif 'Mens' in path_str:
        return "Mens Recode"
    elif 'Couples' in path_str:
        return "Couples Recode"
    elif 'Fieldworker' in path_str:
        return "Fieldworker Questionnaire"
    else:
        return Path(filepath).parent.name

def generate_report(dta_results, csv_results):
    """Generate a markdown report of findings"""
    report = []
    report.append("# Malaria-Related Variables Scan Report")
    report.append("## Malawi DHS/MIS Data (2012-2024)\n")
    report.append("*Generated by scan_malaria_variables.py*\n")
    report.append("---\n")
    
    all_results = dta_results + csv_results
    
    by_survey = {}
    for r in all_results:
        if 'error' in r:
            continue
        year, survey_type = extract_survey_info(r['filepath'])
        key = f"{year} {survey_type}"
        if key not in by_survey:
            by_survey[key] = []
        by_survey[key].append(r)
    
    # Summary
    report.append("## Executive Summary\n")
    total_malaria_vars = sum(len(r.get('malaria_vars', [])) for r in all_results if 'error' not in r)
    report.append(f"**Total malaria-related variables found:** {total_malaria_vars}\n")
    report.append(f"**Files successfully scanned:** {len([r for r in all_results if 'error' not in r])}\n")
    
    report.append("### By Survey Year:\n")
    for survey_key in sorted(by_survey.keys()):
        survey_results = by_survey[survey_key]
        n_vars = sum(len(r.get('malaria_vars', [])) for r in survey_results)
        report.append(f"- **{survey_key}:** {n_vars} malaria variables across {len(survey_results)} datasets\n")
    
    report.append("\n---\n")
    
    # GEOSPATIAL COVARIATES SECTION
    report.append("## Geospatial Covariates (Environmental Data)\n")
    report.append("These CSV files contain critical environmental/geographic predictors:\n")
    
    var_descriptions = {
        'DHSCLUST': 'DHS Cluster ID',
        'DHSID': 'DHS Location ID', 
        'DHSCC': 'Country Code',
        'DHSYEAR': 'Survey Year',
        'LATNUM': 'Latitude',
        'LONGNUM': 'Longitude',
        'ALT_DEM': 'Altitude (DEM)',
        'ALT_GPS': 'Altitude (GPS)',
    }
    
    for r in csv_results:
        if 'error' in r:
            continue
        year, survey_type = extract_survey_info(r['filepath'])
        filepath = Path(r['filepath'])
        
        report.append(f"### {year} {survey_type} - {filepath.name}\n")
        report.append(f"- **Rows:** {r['n_rows']:,} | **Columns:** {r['n_cols']}\n")
        
        report.append("**All available variables:**\n")
        report.append("| Variable | Notes |")
        report.append("|----------|-------|")
        
        for v in r['all_vars']:
            desc = var_descriptions.get(v, '')
            flag = ""
            if 'malaria' in v.lower() or 'pfpr' in v.lower():
                flag = "**MALARIA** "
            elif 'itn' in v.lower():
                flag = "**ITN** "
            elif 'precip' in v.lower() or 'rain' in v.lower():
                flag = "Precipitation "
            elif 'temp' in v.lower():
                flag = "Temperature "
            elif 'veget' in v.lower() or 'evi' in v.lower():
                flag = "Vegetation "
            elif 'pop' in v.lower():
                flag = "Population "
            report.append(f"| `{v}` | {flag}{desc} |")
        
        report.append("")
    
    report.append("\n---\n")
    
    # DTA FILES BY SURVEY
    for survey_key in sorted(by_survey.keys()):
        report.append(f"## {survey_key}\n")
        
        survey_results = [r for r in by_survey[survey_key] if r['filepath'].endswith('.DTA')]
        
        by_type = {}
        for r in survey_results:
            dtype = get_dataset_type(r['filepath'])
            if dtype not in by_type:
                by_type[dtype] = []
            by_type[dtype].append(r)
        
        for dtype in sorted(by_type.keys()):
            for r in by_type[dtype]:
                if not r.get('malaria_vars'):
                    continue
                    
                filepath = Path(r['filepath'])
                
                report.append(f"### {dtype} ({filepath.name})")
                report.append(f"- **Rows:** {r['n_rows']:,} | **Columns:** {r['n_cols']}")
                report.append(f"- **Malaria-related variables:** {len(r['malaria_vars'])}\n")
                
                vars_by_prefix = {}
                for v in r['malaria_vars']:
                    prefix = v['variable'][:3].upper()
                    if prefix not in vars_by_prefix:
                        vars_by_prefix[prefix] = []
                    vars_by_prefix[prefix].append(v)
                
                for prefix in sorted(vars_by_prefix.keys()):
                    vars = vars_by_prefix[prefix]
                    report.append(f"**{prefix}* variables ({len(vars)}):**\n")
                    report.append("| Variable | Label | Type | Unique |")
                    report.append("|----------|-------|------|--------|")
                    
                    for v in vars[:25]:
                        label = v['label'][:50] + "..." if len(v['label']) > 50 else v['label']
                        report.append(f"| `{v['variable']}` | {label} | {v['dtype'][:8]} | {v['n_unique']} |")
                    
                    if len(vars) > 25:
                        report.append(f"| ... | *{len(vars) - 25} more variables* | | |")
                    report.append("")
        
        report.append("---\n")
    
    # Key variables summary
    report.append("## Key Variables for Malaria Analysis\n")
    report.append("### Primary Outcome Variables:\n")
    report.append("| Variable Pattern | Description | Found In |")
    report.append("|-----------------|-------------|----------|")
    report.append("| `hml32`, `hml35` | Malaria RDT result | Children's, HH Member |")
    report.append("| `hc53`, `hc56` | Hemoglobin level | Children's Recode |")
    report.append("| `hc55`, `hc57` | Anemia level | Children's Recode |")
    report.append("| `Malaria_Prevalence*` | Area prevalence (PfPR) | Geospatial |")
    report.append("")
    
    report.append("### Intervention Variables:\n")
    report.append("| Variable Pattern | Description | Found In |")
    report.append("|-----------------|-------------|----------|")
    report.append("| `hml1`-`hml21` | Mosquito net ownership/use | Household |")
    report.append("| `hv227` | Has mosquito bed net | Household |")
    report.append("| `ml0`-`ml13` | Bednet use by children | Children's |")
    report.append("")
    
    # Errors
    errors = [r for r in all_results if 'error' in r]
    if errors:
        report.append("## Files with Errors\n")
        for e in errors:
            report.append(f"- `{Path(e['filepath']).name}`: {e['error'][:80]}")
        report.append("")
    
    return "\n".join(report)

def main():
    print("=" * 70)
    print("  MALARIA VARIABLES SCANNER - Malawi DHS/MIS Data")
    print("=" * 70)
    
    dta_results = []
    csv_results = []
    
    print("\n Scanning Stata (.DTA) files...")
    dta_files = find_all_dta_files()
    print(f"   Found {len(dta_files)} .DTA files\n")
    
    for i, f in enumerate(dta_files):
        print(f"   [{i+1:2}/{len(dta_files)}] {f.name:<20}", end=" ")
        result = scan_dta_file(f)
        if 'error' in result:
            print(f"ERROR: {result['error'][:40]}")
        else:
            n_mal = len(result.get('malaria_vars', []))
            print(f"OK {n_mal:3} malaria vars | {result['n_rows']:,} rows")
        dta_results.append(result)
    
    print("\n Scanning Geospatial CSV files...")
    csv_files = find_all_csv_files()
    print(f"   Found {len(csv_files)} .CSV files\n")
    
    for i, f in enumerate(csv_files):
        print(f"   [{i+1:2}/{len(csv_files)}] {f.name:<20}", end=" ")
        result = scan_csv_file(f)
        if 'error' in result:
            print(f"ERROR: {result['error'][:40]}")
        else:
            n_mal = len(result.get('malaria_vars', []))
            print(f"OK {n_mal:3} malaria vars | {result['n_rows']:,} rows | {result['n_cols']} cols")
        csv_results.append(result)
    
    print("\n Generating report...")
    report = generate_report(dta_results, csv_results)
    
    report_path = Path(r"c:\Users\zacha\Documents\malaria-risk\Preliminary_exploration\malaria_variables_report.md")
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"\n Report saved to: {report_path}")
    
    print("\n" + "=" * 70)
    total_dta_vars = sum(len(r.get('malaria_vars', [])) for r in dta_results if 'error' not in r)
    total_csv_vars = sum(len(r.get('malaria_vars', [])) for r in csv_results if 'error' not in r)
    print(f" SUMMARY:")
    print(f"   - DTA files scanned: {len([r for r in dta_results if 'error' not in r])}/{len(dta_results)}")
    print(f"   - CSV files scanned: {len([r for r in csv_results if 'error' not in r])}/{len(csv_results)}")
    print(f"   - Total malaria variables in DTAs: {total_dta_vars}")
    print(f"   - Total malaria variables in CSVs: {total_csv_vars}")
    print("=" * 70)

if __name__ == "__main__":
    main()
