"""
Rebuild analysis_dataset.csv with a correct malaria outcome.

Prior pipeline produced malaria_status all-zero because the merge never extracted
the RDT result from the Household Member (PR) file properly. This script:

  1. Pulls the U5 child sub-sample directly from each survey's PR file with a
     valid RDT result (hml32 preferred, hml20 fallback).
  2. Adds individual covariates from KR (fever, child anthro, mother chars
     via IR mother-line linkage where available).
  3. Adds household covariates from the consolidated HR ALL file.
  4. Adds geographic + geospatial covariates from the consolidated GE/GC ALL files.
  5. Writes Data Wrangling/analysis_dataset_v2.csv (one row per tested child).
"""

import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "Data")
WRANG = os.path.join(ROOT, "Data Wrangling")

SURVEYS = [
    ("2012_MIS",    "MW_2012_MIS_02112026_1638_241034",    "MWPR6AFL.DTA", "MWKR6AFL.DTA", "MWIR6AFL.DTA"),
    ("2014_MIS",    "MW_2014_MIS_02112026_1638_241034",    "MWPR72FL.DTA", "MWKR72FL.DTA", "MWIR72FL.DTA"),
    ("2015-16_DHS", "MW_2015-16_DHS_02112026_1643_241034", "MWPR7AFL.DTA", "MWKR7AFL.DTA", "MWIR7AFL.DTA"),
    ("2017_MIS",    "MW_2017_MIS_02112026_1635_241034",    "MWPR7IFL.DTA", "MWKR7IFL.DTA", "MWIR7IFL.DTA"),
    ("2024_DHS",    "MW_2024_DHS_02112026_1644_241034",    "MWPR81FL.dta", "MWKR81FL.dta", "MWIR81FL.dta"),
]

SURVEY_YEAR = {
    "2012_MIS": 2012,
    "2014_MIS": 2014,
    "2015-16_DHS": 2015,
    "2017_MIS": 2017,
    "2024_DHS": 2024,
}


def find_dta(folder, basename):
    """Stata files come with various capitalizations across surveys."""
    for f in os.listdir(folder):
        if f.lower() == basename.lower():
            return os.path.join(folder, f)
    raise FileNotFoundError(f"{basename} in {folder}")


def safe_read_stata(path, columns):
    chunk = next(pd.read_stata(path, convert_categoricals=False, chunksize=1))
    keep = [c for c in columns if c in chunk.columns]
    return pd.read_stata(path, convert_categoricals=False, columns=keep)


def build_pr_children(pr_path, survey_name, psc_path=None):
    """Return one row per child 6-59 months with a valid malaria test result.

    Source by survey:
      2012/2014/2017 MIS: hml32 (DHS final-result RDT) from PR.
      2024 DHS         : hml35 (relabeled in 2024 as 'result of malaria rapid test').
      2015-16 DHS      : m227 from the Other_Biomarkers PSC file (1=pos,2=neg).
    Other hml-level fields in PR (hml20, hml21) are bednet-usage indicators,
    NOT test results — using them confounds bednet exposure with the outcome.
    """
    cols = ["hv001", "hv002", "hvidx", "hv005", "hv024", "hv025",
            "hc1", "hml16", "hml21", "hml32", "hml35", "hv104"]
    pr = safe_read_stata(pr_path, cols)
    age_m = pr.get("hc1") if "hc1" in pr.columns else pd.Series(np.nan, index=pr.index)
    is_child = age_m.between(6, 59)
    ch = pr.loc[is_child].copy()

    rdt = pd.Series(np.nan, index=ch.index)
    micro = pd.Series(np.nan, index=ch.index)

    if survey_name in ("2012_MIS", "2014_MIS", "2017_MIS"):
        if "hml32" in ch.columns:
            v = ch["hml32"]
            rdt = v.where(v.isin([0, 1]))
        if "hml35" in ch.columns:
            v = ch["hml35"]
            micro = v.where(v.isin([0, 1]))
    elif survey_name == "2024_DHS":
        if "hml35" in ch.columns:
            v = ch["hml35"]
            rdt = v.where(v.isin([0, 1]))
    elif survey_name == "2015-16_DHS":
        # No malaria test in PR for this survey — handled below via PSC join.
        pass

    out = pd.DataFrame({
        "cluster_number": ch["hv001"].astype("Int64"),
        "household_number": ch["hv002"].astype("Int64"),
        "child_line_number": ch["hvidx"].astype("Int64"),
        "sample_weight_pr": ch["hv005"] / 1_000_000.0,
        "region_pr": ch.get("hv024"),
        "urban_rural_pr": ch.get("hv025"),
        "child_age_months": pd.to_numeric(age_m, errors="coerce"),
        "child_age_years_pr": pd.to_numeric(ch.get("hml16"), errors="coerce"),
        "child_sex_pr": ch.get("hv104"),
        "bed_net_usage_pr": ch.get("hml21"),
        "malaria_rdt": rdt,
        "malaria_microscopy": micro,
        "survey_name": survey_name,
        "year": SURVEY_YEAR[survey_name],
    })

    # 2015-16 DHS: bring in m227 (malaria test result) from the PSC biomarker file.
    if survey_name == "2015-16_DHS" and psc_path:
        psc = pd.read_stata(psc_path, convert_categoricals=False,
                            columns=["mcluster", "mnumber", "m01", "m227", "age_month"])
        # m227: 1=Positive, 2=Negative, 6=Other, etc.
        psc = psc[psc["age_month"].between(6, 59)].copy()
        psc["psc_result"] = psc["m227"].map({1: 1, 2: 0})
        psc = psc.dropna(subset=["psc_result"])
        psc_keep = pd.DataFrame({
            "cluster_number": psc["mcluster"].astype("Int64"),
            "household_number": psc["mnumber"].astype("Int64"),
            "child_line_number": psc["m01"].astype("Int64"),
            "psc_result": psc["psc_result"].astype(int),
        })
        out = out.merge(psc_keep, on=["cluster_number", "household_number", "child_line_number"], how="left")
        out["malaria_rdt"] = out["malaria_rdt"].fillna(out["psc_result"])
        out = out.drop(columns=["psc_result"])

    out["malaria_status"] = out["malaria_rdt"].fillna(out["malaria_microscopy"])
    out = out.dropna(subset=["malaria_status"]).copy()
    out["malaria_status"] = out["malaria_status"].astype(int)
    return out


def build_kr_supplement(kr_path, survey_name):
    cols = ["v001", "v002", "v003", "b16", "b4", "b5", "b8", "h22",
            "ml0", "ml101", "v005"]
    kr = safe_read_stata(kr_path, cols)
    # ml0 = type of net child slept under last night
    #   0=did not sleep under net, 1=insecticide-treated net, 2-3=other net codes,
    #   missing/NaN = ineligible (not asked).
    # ml101 = malaria during last 2 weeks (rare). Use h22 for fever instead.
    ml0 = kr.get("ml0")
    if ml0 is not None:
        bed_net_kr = ml0.where(ml0.notna()).map(
            lambda x: 1 if x in (1, 2, 3) else (0 if x == 0 else np.nan)
        )
    else:
        bed_net_kr = pd.Series(np.nan, index=kr.index)
    out = pd.DataFrame({
        "cluster_number": kr["v001"].astype("Int64"),
        "household_number": kr["v002"].astype("Int64"),
        "mother_line_number": kr["v003"].astype("Int64"),
        "child_line_number": kr.get("b16").astype("Int64") if "b16" in kr.columns else pd.Series(pd.NA, index=kr.index, dtype="Int64"),
        "kr_child_sex": kr.get("b4"),
        "kr_child_alive": kr.get("b5"),
        "kr_child_age_years": kr.get("b8"),
        "fever_history": (kr.get("h22") == 1).astype("Int64") if "h22" in kr.columns else pd.Series(pd.NA, index=kr.index, dtype="Int64"),
        "bed_net_kr": bed_net_kr,
        "kr_sample_weight": kr.get("v005") / 1_000_000.0 if "v005" in kr.columns else np.nan,
        "survey_name": survey_name,
    })
    out = out.dropna(subset=["child_line_number"])
    return out


def build_ir_supplement(ir_path, survey_name):
    cols = ["v001", "v002", "v003", "v106", "v149", "v190", "v717", "v005",
            "v013", "v201"]
    ir = safe_read_stata(ir_path, cols)
    out = pd.DataFrame({
        "cluster_number": ir["v001"].astype("Int64"),
        "household_number": ir["v002"].astype("Int64"),
        "mother_line_number": ir["v003"].astype("Int64"),
        "mother_education_level": ir.get("v106"),
        "mother_education_attainment": ir.get("v149"),
        "mother_wealth_quintile": ir.get("v190"),
        "mother_occupation": ir.get("v717"),
        "mother_age_5yr": ir.get("v013"),
        "mother_total_children_ever_born": ir.get("v201"),
        "survey_name": survey_name,
    })
    return out


def main():
    pr_frames, kr_frames, ir_frames = [], [], []
    for name, folder, pr, kr, ir in SURVEYS:
        print(f"[{name}] reading PR {pr}")
        pr_path = find_dta(os.path.join(DATA, folder, "Household_Member_Recode"), pr)
        psc_path = None
        if name == "2015-16_DHS":
            psc_path = os.path.join(DATA, folder, "Other_Biomarkers", "MW_PSC.DTA")
        pr_frames.append(build_pr_children(pr_path, name, psc_path=psc_path))

        print(f"[{name}] reading KR {kr}")
        kr_path = find_dta(os.path.join(DATA, folder, "Childrens_Recode"), kr)
        kr_frames.append(build_kr_supplement(kr_path, name))

        print(f"[{name}] reading IR {ir}")
        ir_path = find_dta(os.path.join(DATA, folder, "Individual_Recode"), ir)
        ir_frames.append(build_ir_supplement(ir_path, name))

    pr_all = pd.concat(pr_frames, ignore_index=True)
    kr_all = pd.concat(kr_frames, ignore_index=True)
    ir_all = pd.concat(ir_frames, ignore_index=True)
    print("PR (tested children):", pr_all.shape, "positives:", int(pr_all["malaria_status"].sum()))

    # Attach KR (child-level)
    df = pr_all.merge(
        kr_all,
        on=["survey_name", "cluster_number", "household_number", "child_line_number"],
        how="left",
        suffixes=("", "_kr"),
    )
    print("After KR merge:", df.shape)

    # Attach IR (mother-level) where mother_line_number known via KR
    df = df.merge(
        ir_all,
        on=["survey_name", "cluster_number", "household_number", "mother_line_number"],
        how="left",
        suffixes=("", "_ir"),
    )
    print("After IR merge:", df.shape)

    # Household-level features (from consolidated HR ALL)
    hr = pd.read_csv(os.path.join(WRANG, "Level2_household", "household_recode_ALL.csv"), low_memory=False)
    hr_keep = [c for c in [
        "cluster_number", "household_number", "survey_name",
        "wealth_index", "wealth_index_factor_score",
        "source_of_drinking_water", "type_of_toilet_facility",
        "main_floor_material", "main_wall_material", "main_roof_material",
        "has_electricity", "has_radio", "has_television", "has_refrigerator",
        "has_bicycle", "has_motorcycle", "has_car_truck",
        "type_of_cooking_fuel", "rooms_for_sleeping",
        "number_of_hh_members", "number_of_children_under_5",
        "has_mosquito_bed_net", "number_of_mosquito_nets", "number_of_treated_nets_itn",
        "sex_of_hh_head", "age_of_hh_head", "sample_weight",
        "region", "urban_rural",
    ] if c]
    hr = hr[[c for c in hr_keep if c in hr.columns]]
    df = df.merge(hr, on=["cluster_number", "household_number", "survey_name"], how="left", suffixes=("", "_hr"))
    print("After HR merge:", df.shape)

    # Geographic + geospatial (cluster-level)
    ge = pd.read_csv(os.path.join(WRANG, "Level1_geographical", "geographic_data_ALL.csv"), low_memory=False)
    ge_keep = [c for c in ge.columns if c in (
        "cluster_number", "survey_name", "latitude", "longitude",
        "altitude_gps", "altitude_dem", "admin1_name", "dhs_region_name",
        "urban_rural_ge",
    )]
    ge = ge[ge_keep]
    df = df.merge(ge, on=["cluster_number", "survey_name"], how="left", suffixes=("", "_ge"))

    gc = pd.read_csv(os.path.join(WRANG, "Level1_geographical", "geospatial_covariates_ALL.csv"), low_memory=False)
    # Only keep covariates we want (avoid blowing up width)
    gc_keep = ["cluster_number", "survey_name"] + [c for c in gc.columns if any(
        k in c for k in (
            "Annual_Precipitation", "Rainfall", "Aridity",
            "Enhanced_Vegetation_Index", "Land_Surface_Temperature",
            "Mean_Temperature", "Maximum_Temperature", "Minimum_Temperature",
            "Elevation", "Slope", "ITN_Coverage",
            "Malaria_Incidence", "Malaria_Prevalence",
            "Travel_Times", "Proximity_to_Water",
        )
    )]
    gc = gc[[c for c in gc_keep if c in gc.columns]]
    df = df.merge(gc, on=["cluster_number", "survey_name"], how="left", suffixes=("", "_gc"))
    print("After GE/GC merge:", df.shape)

    # Final canonical columns (overwrite where PR-side was richer)
    df["region"] = df["region"].fillna(df["region_pr"]) if "region" in df.columns else df["region_pr"]
    df["urban_rural"] = df["urban_rural"].fillna(df["urban_rural_pr"]) if "urban_rural" in df.columns else df["urban_rural_pr"]
    df["child_age"] = df["child_age_months"]
    df["child_sex"] = df["child_sex_pr"].fillna(df.get("kr_child_sex"))
    df["bed_net_usage"] = (df["bed_net_usage_pr"] == 1).astype("Int64")
    df["sample_weight"] = df["sample_weight"].fillna(df["sample_weight_pr"]) if "sample_weight" in df.columns else df["sample_weight_pr"]

    # Pick the year-appropriate geospatial covariate column for each child.
    # Some stems differ in naming across surveys (e.g. Annual_Precipitation vs Precipitation,
    # Rainfall_* missing in some) — try multiple stem aliases and pick the closest available year.
    YEAR_BUCKETS = [2000, 2005, 2010, 2015, 2020]

    def closest_year(yr):
        return sorted(YEAR_BUCKETS, key=lambda y: abs(y - yr))

    STEM_ALIASES = {
        "precipitation": ["Annual_Precipitation", "Precipitation", "Rainfall"],
        "aridity": ["Aridity"],
        "evi": ["Enhanced_Vegetation_Index"],
        "lst": ["Land_Surface_Temperature"],
        "temp_mean": ["Mean_Temperature"],
        "temp_max": ["Maximum_Temperature"],
        "temp_min": ["Minimum_Temperature"],
        "itn_coverage": ["ITN_Coverage"],
        "malaria_incidence": ["Malaria_Incidence"],
        "malaria_prevalence": ["Malaria_Prevalence"],
    }

    new_cols = {}
    for out_name, stems in STEM_ALIASES.items():
        col_data = pd.Series(np.nan, index=df.index)
        for yr in df["year"].unique():
            mask = df["year"] == yr
            picked = None
            for y in closest_year(int(yr)):
                for stem in stems:
                    cand = f"{stem}_{y}"
                    if cand in df.columns and df.loc[mask, cand].notna().any():
                        picked = cand
                        break
                if picked:
                    break
            if picked:
                col_data.loc[mask] = df.loc[mask, picked]
        new_cols[out_name] = col_data
    df = pd.concat([df, pd.DataFrame(new_cols, index=df.index)], axis=1)

    # Better child age fill: months from anthropometry, else years*12 from hml16
    if "child_age_months" in df.columns:
        df["child_age"] = df["child_age_months"]
    if "kr_child_age_years" in df.columns:
        df["child_age"] = df["child_age"].fillna(df["kr_child_age_years"] * 12.0)
    if "child_age_years_pr" in df.columns:
        df["child_age"] = df["child_age"].fillna(df["child_age_years_pr"] * 12.0)

    out_path = os.path.join(WRANG, "analysis_dataset_v2.csv")
    df.to_csv(out_path, index=False)
    print(f"Wrote {out_path}: shape={df.shape}, malaria positives={int(df['malaria_status'].sum())}")
    print("Prevalence by survey:")
    print(df.groupby("year")["malaria_status"].mean().round(3))


if __name__ == "__main__":
    main()
