"""
Step 9: Time trend analysis.

Three complementary analyses:
  (1) Pooled GEE logit with year as a continuous predictor (overall trend).
  (2) Pooled GEE logit with year x region and year x wealth interactions
      (does the gap between regions / wealth quintiles narrow over time?).
  (3) Per-survey GEE logits to compare adjusted ORs across years.

Outputs:
  - trend_overall_gee.txt
  - trend_interactions_gee.csv
  - prevalence_trends.png  (region x year + wealth x year side by side)
  - per_survey_models.csv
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


def fit_gee(formula, data):
    return smf.gee(
        formula, groups="cluster_id", data=data,
        family=sm.families.Binomial(),
        cov_struct=sm.cov_struct.Exchangeable(),
    ).fit(maxiter=200)


def main():
    df = load_modeling_frame()
    tab = build_modeling_table(df)
    for c in ["precipitation", "evi", "temp_mean", "itn_coverage"]:
        tab[c + "_z"] = (tab[c] - tab[c].mean()) / tab[c].std()

    # (1) Overall trend
    print("=== (1) Overall pooled trend ===")
    m1 = fit_gee(
        "malaria_status ~ year_c + child_age_c + female + bed_net_used + hh_owns_itn "
        "+ wealth_q + urban + region_central + region_southern "
        "+ precipitation_z + evi_z + temp_mean_z + itn_coverage_z",
        tab,
    )
    with open(os.path.join(OUT, "trend_overall_gee.txt"), "w", encoding="utf-8") as f:
        f.write(str(m1.summary()))
    print(m1.summary())

    # (2) Interactions
    print("=== (2) Year x Region & Year x Wealth interactions ===")
    m2 = fit_gee(
        "malaria_status ~ year_c * region_central + year_c * region_southern "
        "+ year_c * wealth_q + child_age_c + female + bed_net_used + hh_owns_itn "
        "+ urban + precipitation_z + evi_z + temp_mean_z + itn_coverage_z",
        tab,
    )
    print(m2.summary())
    out_int = pd.DataFrame({
        "coef": m2.params, "se": m2.bse, "p": m2.pvalues,
        "OR": np.exp(m2.params),
        "OR_low": np.exp(m2.params - 1.96 * m2.bse),
        "OR_high": np.exp(m2.params + 1.96 * m2.bse),
    })
    out_int.to_csv(os.path.join(OUT, "trend_interactions_gee.csv"))

    # (3) Per-survey models
    print("=== (3) Per-survey GEE models ===")
    rows = []
    for yr, sub in tab.groupby("year_num"):
        if len(sub) < 200:
            continue
        try:
            mfit = fit_gee(
                "malaria_status ~ child_age_c + female + bed_net_used + hh_owns_itn "
                "+ wealth_q + urban + region_central + region_southern "
                "+ precipitation_z + evi_z + temp_mean_z + itn_coverage_z",
                sub,
            )
            for term in mfit.params.index:
                rows.append({
                    "year": int(yr),
                    "term": term,
                    "coef": mfit.params[term],
                    "se": mfit.bse[term],
                    "p": mfit.pvalues[term],
                    "OR": float(np.exp(mfit.params[term])),
                })
        except Exception as e:
            print(f"  year {yr} failed: {e}")
    per_yr = pd.DataFrame(rows)
    per_yr.to_csv(os.path.join(OUT, "per_survey_models.csv"), index=False)

    # Trend plots
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    reg = (df.groupby(["year", "region_name"])["malaria_status"]
           .mean().reset_index())
    for r, sub in reg.groupby("region_name"):
        axes[0].plot(sub["year"], sub["malaria_status"], marker="o", label=r)
    axes[0].set_title("Crude malaria prevalence by region")
    axes[0].set_xlabel("Survey year"); axes[0].set_ylabel("Prevalence")
    axes[0].legend(); axes[0].grid(alpha=0.3)

    # Wealth trend
    we = df.dropna(subset=["wealth_name"]).copy()
    we["wealth_name"] = pd.Categorical(
        we["wealth_name"],
        ["Poorest", "Poorer", "Middle", "Richer", "Richest"],
        ordered=True,
    )
    wt = we.groupby(["year", "wealth_name"], observed=True)["malaria_status"] \
        .mean().reset_index()
    for w, sub in wt.groupby("wealth_name", observed=True):
        axes[1].plot(sub["year"], sub["malaria_status"], marker="o", label=str(w))
    axes[1].set_title("Crude prevalence by wealth quintile")
    axes[1].set_xlabel("Survey year"); axes[1].set_ylabel("Prevalence")
    axes[1].legend(); axes[1].grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "prevalence_trends.png"), dpi=150)
    plt.close(fig)

    # Per-survey OR forest plot for key adjusted ORs
    key_terms = ["urban", "hh_owns_itn", "wealth_q",
                 "region_central", "region_southern"]
    fig, ax = plt.subplots(figsize=(9, 5))
    years = sorted(per_yr["year"].unique())
    palette = plt.cm.viridis(np.linspace(0, 0.9, len(years)))
    for i, term in enumerate(key_terms):
        sub = per_yr[per_yr["term"] == term].sort_values("year")
        ax.errorbar(
            x=sub["OR"],
            y=[i + 0.15 * (yr_idx - len(years)/2)
               for yr_idx, _ in enumerate(sub["year"])],
            xerr=[sub["OR"] - np.exp(sub["coef"] - 1.96 * sub["se"]),
                  np.exp(sub["coef"] + 1.96 * sub["se"]) - sub["OR"]],
            fmt="o", color="grey", alpha=0.5,
        )
        for j, (_, row) in enumerate(sub.iterrows()):
            ax.scatter(row["OR"], i + 0.15 * (j - len(sub)/2),
                       color=palette[years.index(int(row["year"]))],
                       label=str(int(row["year"])) if i == 0 else None,
                       s=40)
    ax.axvline(1, color="red", lw=0.8, linestyle="--")
    ax.set_yticks(range(len(key_terms))); ax.set_yticklabels(key_terms)
    ax.set_xscale("log"); ax.set_xlabel("Adjusted OR (per-survey GEE)")
    ax.set_title("How key adjusted ORs change across survey years")
    handles, labels = ax.get_legend_handles_labels()
    by_label = dict(zip(labels, handles))
    ax.legend(by_label.values(), by_label.keys(), title="Year", ncol=4)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "per_survey_or_forest.png"), dpi=150)
    plt.close(fig)

    print("\nKey interaction terms (year_c x ...):")
    int_terms = out_int.loc[out_int.index.str.contains("year_c:")]
    print(int_terms.round(3))
    int_terms.to_csv(os.path.join(OUT, "trend_interaction_keys.csv"))


if __name__ == "__main__":
    main()
