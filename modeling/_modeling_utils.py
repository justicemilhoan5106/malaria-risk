"""Shared loaders and feature prep for malaria multilevel modeling."""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(ROOT, "Data Wrangling", "analysis_dataset_v2.csv")

REGION_LABELS = {1: "Northern", 2: "Central", 3: "Southern"}
URBAN_LABELS = {1: "Urban", 2: "Rural"}
SEX_LABELS = {1: "Male", 2: "Female"}
WEALTH_LABELS = {1: "Poorest", 2: "Poorer", 3: "Middle", 4: "Richer", 5: "Richest"}
EDUC_LABELS = {0: "None", 1: "Incomplete primary", 2: "Complete primary",
               3: "Incomplete secondary", 4: "Complete secondary", 5: "Higher"}


def _clip_negatives_to_nan(s):
    s = pd.to_numeric(s, errors="coerce")
    return s.where(s >= 0)


def load_modeling_frame():
    df = pd.read_csv(DATA_PATH, low_memory=False)

    # Clean sentinel negatives in geospatial covariates
    for c in ["precipitation", "evi", "temp_mean", "itn_coverage",
              "malaria_prevalence", "malaria_incidence", "aridity",
              "lst", "temp_max", "temp_min"]:
        if c in df.columns:
            df[c] = _clip_negatives_to_nan(df[c])

    # Standardise integer codes to readable categoricals
    df["region_name"] = df["region"].map(REGION_LABELS).fillna(df["region"].astype(str))
    df["urban_rural_name"] = df["urban_rural"].map(URBAN_LABELS).fillna(df["urban_rural"].astype(str))
    df["child_sex_name"] = df["child_sex"].map(SEX_LABELS)
    df["wealth_name"] = df["wealth_index"].map(WEALTH_LABELS)
    df["urban"] = (df["urban_rural"] == 1).astype(int)
    df["female"] = (df["child_sex"] == 2).astype(int)
    # Prefer KR-derived bed net flag (clean across surveys); fall back to PR flag
    # (which is unusable in 2015-16 / 2024 — coded as "1 if asked", missing otherwise).
    if "bed_net_kr" in df.columns:
        df["bed_net_used"] = df["bed_net_kr"].astype("Int64")
    else:
        df["bed_net_used"] = pd.Series(pd.NA, index=df.index, dtype="Int64")
    # Household-level ITN ownership as a complementary, more robust proxy
    df["hh_owns_itn"] = (pd.to_numeric(df.get("number_of_treated_nets_itn"), errors="coerce") > 0).astype("Int64")
    df["hh_owns_any_net"] = (pd.to_numeric(df.get("has_mosquito_bed_net"), errors="coerce") == 1).astype("Int64")

    # Wealth index dummies (poorest as reference)
    df["wealth_index"] = pd.to_numeric(df["wealth_index"], errors="coerce")
    df["wealth_q"] = df["wealth_index"].astype("Int64")

    # Age in months — center on 30 mo for nicer intercepts
    df["child_age"] = pd.to_numeric(df["child_age"], errors="coerce")
    df["child_age_c"] = df["child_age"] - 30.0

    # Year as numeric & categorical
    df["year_num"] = pd.to_numeric(df["year"], errors="coerce")
    df["year_c"] = df["year_num"] - 2017
    df["year_cat"] = df["year_num"].astype("Int64").astype(str)

    # Cluster id unique across surveys
    df["cluster_id"] = df["survey_name"].astype(str) + "_" + df["cluster_number"].astype(str)
    df["household_id_full"] = df["cluster_id"] + "_" + df["household_number"].astype(str)

    # ITN coverage on 0-1 scale (it's a fraction in DHS covariates)
    if "itn_coverage" in df.columns:
        df["itn_coverage"] = df["itn_coverage"].clip(lower=0, upper=1)

    return df


def core_predictors(df):
    """Return X frame with the canonical predictors used in the multilevel model."""
    cols = {
        "child_age_c":         df["child_age_c"],
        "female":              df["female"],
        "bed_net_used":        df["bed_net_used"].astype(float),
        "hh_owns_itn":         df["hh_owns_itn"].astype(float),
        "wealth_q":            df["wealth_q"].astype(float),
        "urban":               df["urban"],
        "region_central":      (df["region"] == 2).astype(int),
        "region_southern":     (df["region"] == 3).astype(int),
        "precipitation":       df.get("precipitation"),
        "evi":                 df.get("evi"),
        "temp_mean":           df.get("temp_mean"),
        "itn_coverage":        df.get("itn_coverage"),
        "year_c":              df["year_c"],
    }
    return pd.DataFrame(cols)


def build_modeling_table(df, drop_cols=None):
    """Drop rows with any missing in core_predictors + outcome."""
    X = core_predictors(df)
    y = df["malaria_status"].astype(int)
    use = pd.concat([y.rename("malaria_status"), X,
                     df[["cluster_id", "household_id_full", "year_num", "year",
                         "region_name", "urban_rural_name", "wealth_name",
                         "sample_weight", "cluster_number", "survey_name",
                         "latitude", "longitude"]]], axis=1)
    if drop_cols:
        use = use.dropna(subset=drop_cols)
    else:
        use = use.dropna(subset=list(X.columns) + ["malaria_status"])
    return use
