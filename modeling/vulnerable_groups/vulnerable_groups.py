"""
Step 8: Vulnerable group analysis.

Fits a gradient-boosted classifier to predict childhood malaria positivity
from individual + household + geographic features, then uses SHAP to attribute
risk and identify the most vulnerable demographic profiles.

Outputs:
  - feature_importance.csv             permutation + gain importance
  - shap_summary.png                   global SHAP summary plot
  - shap_top_features_bar.png          mean |SHAP| by feature
  - high_risk_profiles.csv             characteristics of top-decile predicted-risk children
  - model_metrics.txt                  AUC / accuracy on held-out fold
"""
import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import shap
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import GroupKFold, cross_val_score
from sklearn.metrics import roc_auc_score, average_precision_score

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from _modeling_utils import load_modeling_frame

OUT = os.path.dirname(os.path.abspath(__file__))


FEATURES = [
    # individual
    "child_age", "female", "bed_net_used", "fever_history",
    # household
    "wealth_q", "hh_owns_itn", "hh_owns_any_net",
    "has_electricity", "rooms_for_sleeping",
    "number_of_hh_members", "number_of_children_under_5",
    # caretaker
    "mother_education_attainment", "mother_age_5yr",
    # geo / cluster
    "urban", "region_central", "region_southern",
    "precipitation", "evi", "temp_mean", "itn_coverage",
    "malaria_prevalence",
    # time
    "year_num",
]


def main():
    df = load_modeling_frame()
    # Coerce & build feature matrix
    df["fever_history"] = pd.to_numeric(df.get("fever_history"), errors="coerce")
    for c in ["has_electricity", "rooms_for_sleeping",
              "number_of_hh_members", "number_of_children_under_5",
              "mother_education_attainment", "mother_age_5yr"]:
        df[c] = pd.to_numeric(df.get(c), errors="coerce")
    df["hh_owns_any_net"] = pd.to_numeric(df["hh_owns_any_net"], errors="coerce")
    df["region_central"] = (df["region"] == 2).astype(int)
    df["region_southern"] = (df["region"] == 3).astype(int)
    X = df[FEATURES].copy()
    y = df["malaria_status"].astype(int)
    groups = df["cluster_number"].astype(int)

    # Drop rows where outcome / required core features are missing.
    keep = y.notna() & X[["child_age", "wealth_q", "year_num"]].notna().all(axis=1)
    X, y, groups = X[keep], y[keep], groups[keep]
    # Median-impute remaining missingness so the GBM can use these rows
    X = X.fillna(X.median(numeric_only=True))
    print(f"Modeling rows: {len(X):,}; positives: {y.sum():,}")

    # Cross-validated AUC by cluster-grouped folds (leakage-aware)
    clf = GradientBoostingClassifier(
        n_estimators=300, max_depth=3, learning_rate=0.05,
        random_state=42, subsample=0.8,
    )
    cv = GroupKFold(n_splits=5)
    auc = cross_val_score(clf, X, y, groups=groups, cv=cv, scoring="roc_auc")
    ap = cross_val_score(clf, X, y, groups=groups, cv=cv, scoring="average_precision")
    print(f"5-fold cluster-grouped CV ROC-AUC: {auc.mean():.3f} (+/- {auc.std():.3f})")
    print(f"5-fold cluster-grouped CV PR-AUC : {ap.mean():.3f} (+/- {ap.std():.3f})")

    # Fit on all data for SHAP
    clf.fit(X, y)
    p = clf.predict_proba(X)[:, 1]
    train_auc = roc_auc_score(y, p)
    train_ap = average_precision_score(y, p)
    print(f"Train AUC: {train_auc:.3f}; AP: {train_ap:.3f}")
    with open(os.path.join(OUT, "model_metrics.txt"), "w", encoding="utf-8") as f:
        f.write(f"Cross-validated ROC-AUC (cluster-grouped 5-fold): {auc.mean():.3f}\n")
        f.write(f"Cross-validated PR-AUC                          : {ap.mean():.3f}\n")
        f.write(f"In-sample ROC-AUC                               : {train_auc:.3f}\n")
        f.write(f"In-sample PR-AUC                                : {train_ap:.3f}\n")
        f.write(f"Modeling rows                                   : {len(X):,}\n")
        f.write(f"Positives                                       : {int(y.sum()):,}\n")

    # Built-in feature importance
    imp = pd.DataFrame({"feature": FEATURES,
                        "gain_importance": clf.feature_importances_}) \
        .sort_values("gain_importance", ascending=False)
    imp.to_csv(os.path.join(OUT, "feature_importance.csv"), index=False)

    # SHAP values (TreeExplainer is fast for GBM)
    explainer = shap.TreeExplainer(clf)
    sv = explainer.shap_values(X)

    # Global summary plot (beeswarm)
    plt.figure(figsize=(8, 6))
    shap.summary_plot(sv, X, show=False, max_display=18)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "shap_summary.png"), dpi=150)
    plt.close()

    # Mean |SHAP|
    mean_abs = pd.Series(np.abs(sv).mean(axis=0), index=FEATURES) \
        .sort_values(ascending=True)
    plt.figure(figsize=(7, 6))
    mean_abs.plot.barh(color="steelblue")
    plt.xlabel("Mean |SHAP value| (log-odds)")
    plt.title("Drivers of childhood malaria risk in Malawi (GBM + SHAP)")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "shap_top_features_bar.png"), dpi=150)
    plt.close()

    imp["mean_abs_shap"] = imp["feature"].map(mean_abs)
    imp.to_csv(os.path.join(OUT, "feature_importance.csv"), index=False)

    # Profile of top-decile predicted-risk children
    df2 = df.loc[X.index].copy()
    df2["pred_risk"] = p
    cutoff = df2["pred_risk"].quantile(0.9)
    high = df2[df2["pred_risk"] >= cutoff]
    profile = pd.DataFrame({
        "all_children": df2[["malaria_status", "child_age", "female",
                             "bed_net_used", "wealth_index",
                             "urban", "fever_history",
                             "number_of_children_under_5",
                             "mother_education_attainment"]].mean(),
        "top_decile_risk": high[["malaria_status", "child_age", "female",
                                 "bed_net_used", "wealth_index",
                                 "urban", "fever_history",
                                 "number_of_children_under_5",
                                 "mother_education_attainment"]].mean(),
    })
    profile["delta"] = profile["top_decile_risk"] - profile["all_children"]
    profile.to_csv(os.path.join(OUT, "high_risk_profiles.csv"))
    print("\nTop-decile risk profile vs overall:\n", profile.round(2))


if __name__ == "__main__":
    main()
