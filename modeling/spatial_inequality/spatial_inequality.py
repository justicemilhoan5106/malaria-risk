"""
Geographic inequality analysis (Step 7).

Inputs:
  modeling/multilevel_combined/cluster_random_effects.csv

Outputs:
  - cluster_re_map_all_years.png       overall hotspots (avg cluster RE across surveys)
  - cluster_re_map_by_year.png         small multiples per survey year
  - persistent_hotspots.csv            clusters in top 20% RE in 2+ surveys
  - morans_i.txt                       global Moran's I per year + overall
  - region_prevalence_table.csv        crude + adjusted regional prevalence per year
"""
import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from libpysal.weights import KNN
from esda.moran import Moran

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from _modeling_utils import load_modeling_frame, build_modeling_table

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RE_PATH = os.path.join(ROOT, "modeling", "multilevel_combined", "cluster_random_effects.csv")
OUT = os.path.dirname(os.path.abspath(__file__))


def main():
    re = pd.read_csv(RE_PATH)
    # Coordinates may be 0/0 sentinel for unknown — drop those for spatial analysis
    re = re.dropna(subset=["latitude", "longitude"]).copy()
    re = re[(re["latitude"] != 0) | (re["longitude"] != 0)].copy()
    print(f"Cluster REs with coordinates: {len(re):,} across {re['year'].nunique()} years")

    # ---- Crude + adjusted regional prevalence ----
    df = load_modeling_frame()
    crude = (df.groupby(["year", "region_name"])["malaria_status"].mean().round(3)
             .unstack("region_name"))
    crude.to_csv(os.path.join(OUT, "region_prevalence_table.csv"))
    print("Crude prevalence by region x year:\n", crude)

    # ---- Overall hotspots: average cluster RE across surveys ----
    overall = (re.groupby(["cluster_number"])
               .agg(re=("cluster_random_effect", "mean"),
                    lat=("latitude", "mean"), lon=("longitude", "mean"),
                    n_obs=("n", "sum"), positives=("positives", "sum"),
                    n_surveys=("year", "nunique"))
               .reset_index())
    overall["raw_prev"] = overall["positives"] / overall["n_obs"].clip(lower=1)

    fig, ax = plt.subplots(figsize=(7, 9))
    vmax = np.nanpercentile(np.abs(overall["re"]), 95)
    sc = ax.scatter(overall["lon"], overall["lat"],
                    c=overall["re"], cmap="RdBu_r",
                    vmin=-vmax, vmax=vmax,
                    s=10 + overall["n_obs"].clip(upper=30),
                    alpha=0.8, edgecolor="none")
    plt.colorbar(sc, ax=ax, label="Cluster random effect (log-odds)")
    ax.set_title("Cluster-level malaria risk residual\n"
                 "(positive = above expected after adjusting for fixed effects)")
    ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
    ax.set_aspect("equal", adjustable="datalim")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "cluster_re_map_all_years.png"), dpi=150)
    plt.close(fig)

    # ---- Small multiples by survey year ----
    years = sorted(re["year"].unique())
    fig, axes = plt.subplots(1, len(years), figsize=(4 * len(years), 6), sharey=True)
    if len(years) == 1:
        axes = [axes]
    for ax, yr in zip(axes, years):
        sub = re[re["year"] == yr]
        sc = ax.scatter(sub["longitude"], sub["latitude"],
                        c=sub["cluster_random_effect"], cmap="RdBu_r",
                        vmin=-vmax, vmax=vmax,
                        s=12, alpha=0.85, edgecolor="none")
        ax.set_title(f"{int(yr)} (n={len(sub)})")
        ax.set_aspect("equal", adjustable="datalim")
        ax.set_xlabel("Lon")
    axes[0].set_ylabel("Lat")
    fig.colorbar(sc, ax=axes, fraction=0.02, label="Cluster RE")
    fig.suptitle("Cluster random effects by survey year (Malawi U5 malaria)")
    plt.savefig(os.path.join(OUT, "cluster_re_map_by_year.png"), dpi=150,
                bbox_inches="tight")
    plt.close(fig)

    # ---- Persistent hotspots: top 20% RE in 2+ surveys ----
    re["top_quintile"] = re.groupby("year")["cluster_random_effect"].transform(
        lambda s: s >= s.quantile(0.8))
    persist = (re[re["top_quintile"]]
               .groupby("cluster_number")
               .agg(times_in_top=("top_quintile", "sum"),
                    avg_re=("cluster_random_effect", "mean"),
                    lat=("latitude", "mean"), lon=("longitude", "mean"),
                    region=("region_name", lambda s: s.mode().iloc[0]))
               .query("times_in_top >= 2")
               .sort_values("avg_re", ascending=False))
    persist.to_csv(os.path.join(OUT, "persistent_hotspots.csv"))
    print(f"Persistent hotspots (top 20% in >=2 surveys): {len(persist)}")

    # ---- Global Moran's I per year ----
    moran_results = []
    for yr in years:
        sub = re[re["year"] == yr].dropna(subset=["latitude", "longitude"]).copy()
        if len(sub) < 30:
            continue
        coords = sub[["longitude", "latitude"]].values
        try:
            w = KNN.from_array(coords, k=8)
            w.transform = "R"
            mi = Moran(sub["cluster_random_effect"].values, w, permutations=199)
            moran_results.append({
                "year": int(yr), "n_clusters": len(sub),
                "moran_I": mi.I, "expected_I": mi.EI,
                "p_value": mi.p_sim, "z": mi.z_sim,
            })
        except Exception as e:
            moran_results.append({"year": int(yr), "n_clusters": len(sub),
                                  "moran_I": np.nan, "p_value": np.nan,
                                  "error": str(e)})

    # All-years pooled (using the per-cluster average RE)
    coords = overall[["lon", "lat"]].values
    w = KNN.from_array(coords, k=8); w.transform = "R"
    mi_all = Moran(overall["re"].values, w, permutations=499)
    moran_results.append({
        "year": "ALL_YEARS_AVG", "n_clusters": len(overall),
        "moran_I": mi_all.I, "expected_I": mi_all.EI,
        "p_value": mi_all.p_sim, "z": mi_all.z_sim,
    })

    mi_df = pd.DataFrame(moran_results)
    mi_df.to_csv(os.path.join(OUT, "morans_i.csv"), index=False)
    with open(os.path.join(OUT, "morans_i.txt"), "w", encoding="utf-8") as f:
        f.write("Global Moran's I on cluster random effects (KNN-8 weights)\n")
        f.write("=" * 60 + "\n")
        for r in moran_results:
            f.write(
                f"  {r['year']:>10}  n={r.get('n_clusters'):>4}  "
                f"I={r.get('moran_I', float('nan')):+.3f}  "
                f"p={r.get('p_value', float('nan')):.3f}\n"
            )
    print("\nMoran's I results:")
    print(mi_df.to_string(index=False))


if __name__ == "__main__":
    main()
