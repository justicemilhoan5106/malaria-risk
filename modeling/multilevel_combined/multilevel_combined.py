"""
Combined 3-level multilevel logistic regression of childhood malaria status
across 5 Malawi DHS/MIS surveys (2012, 2014, 2015-16, 2017, 2024).

Levels:
  L1 individual child  -> child_age, sex, bed_net use
  L2 household         -> wealth quintile (cluster-robust SEs absorb HH dependence)
  L3 cluster (PSU)     -> region, urban/rural, geospatial covariates,
                          cluster-level random intercept (via empirical-Bayes shrinkage
                          on cluster residuals)

Estimators reported:
  (a) GEE logit with cluster-robust SEs (cluster grouping = cluster_id),
      population-averaged effects + 95% CIs.
  (b) Empirical-Bayes cluster random intercepts: fit fixed-effect logit, then
      shrink per-cluster log-odds residuals towards 0 by their precision.
      (Avoids the O(n_clusters * n) dense design matrix from BinomialBayesMixedGLM.)

Outputs:
  - coefficient table (CSV)
  - odds ratio plot (PNG)
  - cluster random-effect estimates (CSV) for downstream hotspot analysis
"""

import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm
import statsmodels.formula.api as smf

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from _modeling_utils import load_modeling_frame, build_modeling_table

OUT = os.path.dirname(os.path.abspath(__file__))


def main():
    df = load_modeling_frame()
    print(f"Total tested children: {len(df):,}; positives: {df['malaria_status'].sum():,}")

    tab = build_modeling_table(df)
    print(f"Complete-case rows: {len(tab):,}")
    print(f"Clusters: {tab['cluster_id'].nunique():,}; "
          f"Households: {tab['household_id_full'].nunique():,}")

    # Standardise continuous covariates so coefficients are comparable
    for c in ["precipitation", "evi", "temp_mean", "itn_coverage"]:
        tab[c + "_z"] = (tab[c] - tab[c].mean()) / tab[c].std()

    # ---- (a) GEE logit with cluster-robust SEs ----
    formula_gee = (
        "malaria_status ~ child_age_c + female + bed_net_used + hh_owns_itn + wealth_q "
        "+ urban + region_central + region_southern "
        "+ precipitation_z + evi_z + temp_mean_z + itn_coverage_z + year_c"
    )
    print("\n=== GEE logit (cluster-robust) ===")
    gee = smf.gee(
        formula_gee,
        groups="cluster_id",
        data=tab,
        family=sm.families.Binomial(),
        cov_struct=sm.cov_struct.Exchangeable(),
    ).fit(maxiter=200)
    print(gee.summary())

    or_table = pd.DataFrame({
        "coef": gee.params,
        "se": gee.bse,
        "z": gee.tvalues,
        "p": gee.pvalues,
        "OR": np.exp(gee.params),
        "OR_low": np.exp(gee.params - 1.96 * gee.bse),
        "OR_high": np.exp(gee.params + 1.96 * gee.bse),
    })
    or_table.to_csv(os.path.join(OUT, "gee_odds_ratios.csv"))
    print("Saved gee_odds_ratios.csv")

    # ---- (b) Empirical-Bayes cluster random intercepts ----
    # Predict on the linear scale from the GEE fixed-effect model, then per
    # cluster compute the residual log-odds offset (positives - expected_p)
    # and shrink by per-cluster precision. Gives one cluster_random_effect per cluster.
    print("\n=== Empirical-Bayes cluster random effects ===")
    eta = gee.predict(tab, which="linear")
    p_hat = 1.0 / (1.0 + np.exp(-eta))
    tab2 = tab.assign(p_hat=p_hat, resid=tab["malaria_status"] - p_hat)

    # Per-cluster: sum of residuals / sum of p_hat*(1-p_hat) gives a 1-step
    # Newton update for a cluster intercept; precision = sum p(1-p).
    grp = tab2.groupby("cluster_id").agg(
        n=("malaria_status", "size"),
        positives=("malaria_status", "sum"),
        sum_phat=("p_hat", "sum"),
        sum_var=("p_hat", lambda s: float((s * (1 - s)).sum())),
        sum_resid=("resid", "sum"),
    )
    grp["raw_re"] = grp["sum_resid"] / grp["sum_var"].clip(lower=1e-6)

    # Estimate between-cluster variance via method-of-moments on raw_re
    # weighted by precision
    w = grp["sum_var"]
    overall = (grp["raw_re"] * w).sum() / w.sum()
    centered = grp["raw_re"] - overall
    var_total = ((centered ** 2 * w).sum()) / w.sum()
    mean_within_var = (1.0 / grp["sum_var"].clip(lower=1e-6)).mean()
    tau2 = max(var_total - mean_within_var, 1e-4)
    grp["shrink"] = tau2 / (tau2 + 1.0 / grp["sum_var"].clip(lower=1e-6))
    grp["cluster_random_effect"] = grp["shrink"] * grp["raw_re"]

    print(f"Estimated between-cluster log-odds SD (tau, residual): {np.sqrt(tau2):.3f}")
    print(f"Implied residual ICC (logit) = "
          f"{tau2 / (tau2 + (np.pi ** 2) / 3):.3f}")

    # Null-model variance partition: how much cluster-level variation exists in
    # raw prevalence, before adjustment? Useful baseline for comparing the
    # share absorbed by the fixed effects.
    null = smf.gee("malaria_status ~ 1", groups="cluster_id", data=tab,
                   family=sm.families.Binomial(),
                   cov_struct=sm.cov_struct.Exchangeable()).fit(maxiter=200)
    eta0 = null.predict(tab, which="linear")
    p0 = 1.0 / (1.0 + np.exp(-eta0))
    grp0 = tab.assign(resid=tab["malaria_status"] - p0,
                      p0=p0).groupby("cluster_id").agg(
        sum_var=("p0", lambda s: float((s * (1 - s)).sum())),
        sum_resid=("resid", "sum"),
    )
    raw0 = grp0["sum_resid"] / grp0["sum_var"].clip(lower=1e-6)
    overall0 = (raw0 * grp0["sum_var"]).sum() / grp0["sum_var"].sum()
    var_total0 = ((raw0 - overall0) ** 2 * grp0["sum_var"]).sum() / grp0["sum_var"].sum()
    mean_within0 = (1.0 / grp0["sum_var"].clip(lower=1e-6)).mean()
    tau2_null = max(var_total0 - mean_within0, 1e-4)
    print(f"NULL model between-cluster SD: {np.sqrt(tau2_null):.3f}")
    print(f"NULL model ICC               : {tau2_null / (tau2_null + (np.pi ** 2)/3):.3f}")
    print(f"% cluster variance explained by fixed effects: "
          f"{100*(1 - tau2/tau2_null):.1f}%")

    cluster_xy = (tab.drop_duplicates("cluster_id")
                  .set_index("cluster_id")[["latitude", "longitude", "region_name",
                                            "urban_rural_name", "year",
                                            "cluster_number", "survey_name"]])
    cluster_re_df = cluster_xy.join(grp).reset_index()
    cluster_re_df.to_csv(os.path.join(OUT, "cluster_random_effects.csv"), index=False)
    with open(os.path.join(OUT, "variance_components.txt"), "w", encoding="utf-8") as f:
        f.write(f"Between-cluster log-odds variance (tau^2, residual): {tau2:.4f}\n")
        f.write(f"Between-cluster log-odds SD       (tau,  residual): {np.sqrt(tau2):.4f}\n")
        f.write(f"Residual ICC (logit-link)                 : "
                f"{tau2 / (tau2 + (np.pi ** 2) / 3):.4f}\n")
        f.write(f"NULL model tau^2                          : {tau2_null:.4f}\n")
        f.write(f"NULL model tau                            : {np.sqrt(tau2_null):.4f}\n")
        f.write(f"NULL model ICC                            : "
                f"{tau2_null / (tau2_null + (np.pi ** 2) / 3):.4f}\n")
        f.write(f"% cluster variance explained             : "
                f"{100*(1 - tau2/tau2_null):.1f}%\n")
        f.write(f"Number of clusters                        : {len(grp):,}\n")
    print(f"Saved {len(cluster_re_df)} cluster random effects.")

    # ---- Odds ratio plot from GEE ----
    plot_or = or_table.drop(index=["Intercept"]).copy()
    order = plot_or.sort_values("OR").index
    plot_or = plot_or.loc[order]
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.errorbar(plot_or["OR"], range(len(plot_or)),
                xerr=[plot_or["OR"] - plot_or["OR_low"], plot_or["OR_high"] - plot_or["OR"]],
                fmt="o", color="steelblue")
    ax.axvline(1.0, color="grey", linestyle="--")
    ax.set_yticks(range(len(plot_or)))
    ax.set_yticklabels(plot_or.index)
    ax.set_xscale("log")
    ax.set_xlabel("Odds ratio (95% CI), GEE cluster-robust logit")
    ax.set_title("Adjusted odds of childhood malaria (Malawi DHS/MIS pooled)")
    plt.tight_layout()
    out_png = os.path.join(OUT, "combined_odds_ratios.png")
    plt.savefig(out_png, dpi=150)
    print(f"Saved {out_png}")


if __name__ == "__main__":
    main()
