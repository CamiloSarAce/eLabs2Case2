"""
Post&L Maastricht — Daily Activity Integration & Pickup Probability Model
=========================================================================
Steps 3 & 4 of the EDA next-steps pipeline.

Run AFTER:
  1. step1_recluster.py          (updates master_demographic_dataset.xlsx)
  2. demographic_eda_pipeline.py  (generates cluster_profiles_summary.xlsx)

Outputs:
  DemographicEDA/typology_activity_crossref.xlsx
  DemographicEDA/da_weekly_by_typology.png
  DemographicEDA/da_pickup_vs_cv.png
  DemographicEDA/pickup_vs_distance_scatter.png
  DemographicEDA/partial_corr_income_distance.csv
  DemographicEDA/pickup_probability_params.json

Usage:
    python DemographicEDA/eda_daily_pickup.py
"""

import json
import os
import traceback
import warnings

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
from scipy.optimize import curve_fit
from scipy.stats import pearsonr

warnings.filterwarnings("ignore")
plt.rcParams.update({"figure.max_open_warning": 0})

# ── Path resolution ────────────────────────────────────────────────────────────
SCRIPT_DIR   = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)


def _resolve_main_root(root: str) -> str:
    norm = root.replace("\\", "/")
    if "/.claude/worktrees/" in norm:
        idx = norm.index("/.claude/worktrees/")
        return norm[:idx].replace("/", os.sep)
    return root


MAIN_ROOT = _resolve_main_root(PROJECT_ROOT)


def find_file(*rel_parts: str) -> str:
    for base in (PROJECT_ROOT, MAIN_ROOT):
        p = os.path.join(base, *rel_parts)
        if os.path.exists(p):
            return p
    tried = "\n".join(f"  {os.path.join(b, *rel_parts)}" for b in (PROJECT_ROOT, MAIN_ROOT))
    raise FileNotFoundError(
        f"Cannot find: {os.path.join(*rel_parts)}\nChecked:\n{tried}"
    )


CLUSTER_PROFILES_PATH = os.path.join(SCRIPT_DIR, "cluster_profiles_summary.xlsx")
DAILY_SUMMARY_PATH    = find_file("Daily activity analysis", "final_cluster_summary.xlsx")
RAW_XLSX              = find_file("Available Data", "data_Maastricht_2025.xlsx")
OUT_DIR               = SCRIPT_DIR


def section(title):
    print(f"\n{'='*70}\n=== {title}\n{'='*70}")


def save_fig(path, label=""):
    try:
        plt.savefig(path, dpi=150, bbox_inches="tight")
        plt.close("all")
        print(f"  ✓ {os.path.basename(path)}")
    except Exception as e:
        print(f"  ✗ Failed {os.path.basename(path)}: {e}")
        plt.close("all")


# ── Prerequisite check ─────────────────────────────────────────────────────────
if not os.path.exists(CLUSTER_PROFILES_PATH):
    print("ERROR: cluster_profiles_summary.xlsx not found.")
    print("  Run demographic_eda_pipeline.py first, then re-run this script.")
    raise SystemExit(1)

# ── Load data ──────────────────────────────────────────────────────────────────
section("LOAD DATA")

cluster_profiles = pd.read_excel(CLUSTER_PROFILES_PATH, sheet_name="Cluster_Profiles")
daily_summary    = pd.read_excel(DAILY_SUMMARY_PATH)
daily_raw        = pd.read_excel(RAW_XLSX, sheet_name="Daily Activity")
daily_raw["Date"] = pd.to_datetime(daily_raw["Date"], errors="coerce")

print(f"  cluster_profiles : {cluster_profiles.shape}")
print(f"  daily_summary    : {daily_summary.shape}  cols: {list(daily_summary.columns)}")
print(f"  daily_raw        : {daily_raw.shape}  cols: {list(daily_raw.columns)}")

# Normalise Location ID types to int for reliable merges
for df in (cluster_profiles, daily_summary, daily_raw):
    if "Location ID" in df.columns:
        df["Location ID"] = pd.to_numeric(df["Location ID"], errors="coerce").astype("Int64")

# Resolve cluster typology alias
TYPO_COL = next((c for c in cluster_profiles.columns if "typology" in c.lower()),
                "Cluster_Typology")
DIST_COL = next((c for c in cluster_profiles.columns if "mean_dist" in c.lower()),
                "Cluster_Mean_Distance_km")

# ═══════════════════════════════════════════════════════════════════════════════
# STEP 3 — INTEGRATE DOMINIK'S DAILY ACTIVITY ANALYSIS
# ═══════════════════════════════════════════════════════════════════════════════

# ── 3b  Crossref: typology × daily activity ────────────────────────────────────
section("STEP 3b: Typology × Daily Activity Cross-Reference")

# Ensure Pickup_Rate available in cluster_profiles
if "Pickup_Rate" not in cluster_profiles.columns:
    print("  ⚠  Pickup_Rate column not found in cluster_profiles — crossref will be partial.")

crossref = cluster_profiles[[
    "Location ID", TYPO_COL,
    *[c for c in ("Pickup_Rate", DIST_COL) if c in cluster_profiles.columns]
]].merge(daily_summary, on="Location ID", how="left")

if "Pickup_Rate" in crossref.columns and "CV" in crossref.columns:
    crossref["Demand_Risk_Score"] = crossref["CV"] * (1 - crossref["Pickup_Rate"])

print(f"  Merged crossref: {crossref.shape}")
print(crossref[[TYPO_COL, "Pickup_Rate", "Peak_Total_Volume", "Avg_Daily_Volume",
                "CV", "Bottleneck_Flag"]].to_string(index=False))

# Pivot table by typology
pivot_cols = {}
if "Peak_Total_Volume" in crossref.columns:  pivot_cols["Peak_Total_Volume"] = "mean"
if "CV" in crossref.columns:                 pivot_cols["CV"]                = "mean"
if "Pickup_Rate" in crossref.columns:        pivot_cols["Pickup_Rate"]       = "mean"
if "Bottleneck_Flag" in crossref.columns:    pivot_cols["Bottleneck_Flag"]   = "mean"

pivot = (
    crossref.groupby(TYPO_COL)
    .agg(Count=(TYPO_COL, "count"), **{k: (k, v) for k, v in pivot_cols.items()})
    .reset_index()
    .rename(columns={
        "Peak_Total_Volume": "Mean_Peak_Volume",
        "Bottleneck_Flag":   "Pct_Bottleneck",
        "Pickup_Rate":       "Mean_Pickup_Rate",
    })
    .sort_values("Count", ascending=False)
)
if "Pct_Bottleneck" in pivot.columns:
    pivot["Pct_Bottleneck"] = (pivot["Pct_Bottleneck"] * 100).round(1)
if "Mean_Pickup_Rate" in pivot.columns:
    pivot["Mean_Pickup_Rate"] = (pivot["Mean_Pickup_Rate"] * 100).round(1)

print(f"\n  Typology pivot:")
print(pivot.to_string(index=False))

# ── 3d  Seasonal cross-check ──────────────────────────────────────────────────
section("STEP 3d: Seasonal Cross-Check")

daily_raw["Total_Volume"] = daily_raw["Deliveries"] + daily_raw["Pickups"]
daily_raw["Month"] = daily_raw["Date"].dt.month
daily_raw["DayOfWeek"] = daily_raw["Day of Week"]

# Map cluster typologies onto daily raw via Location ID → cluster profiles
loc_to_typo = cluster_profiles[["Location ID", TYPO_COL]].dropna()
daily_typed = daily_raw.merge(loc_to_typo, on="Location ID", how="left")
daily_typed[TYPO_COL] = daily_typed[TYPO_COL].fillna("Unknown / Unmapped")

# City-wide monthly pattern
city_monthly = (
    daily_raw.groupby("Month")["Total_Volume"]
    .mean().reset_index(name="City_Mean_Volume")
)

# Per-typology monthly pattern
typo_monthly = (
    daily_typed.groupby(["Month", TYPO_COL])["Total_Volume"]
    .mean().reset_index(name="Mean_Volume")
)

# Seasonal notes: typologies with peak month ≠ city peak month
city_peak_month = city_monthly.loc[city_monthly["City_Mean_Volume"].idxmax(), "Month"]
seasonal_notes = []
for typo, grp in typo_monthly.groupby(TYPO_COL):
    if grp.empty:
        continue
    typo_peak = grp.loc[grp["Mean_Volume"].idxmax(), "Month"]
    diverges = typo_peak != city_peak_month
    seasonal_notes.append({
        "Typology": typo,
        "Typology_Peak_Month": int(typo_peak),
        "City_Peak_Month": int(city_peak_month),
        "Diverges_from_City": diverges,
        "Note": f"Peaks month {typo_peak} vs city month {city_peak_month}" if diverges
                else "In line with city-wide pattern",
    })

seasonal_df = pd.DataFrame(seasonal_notes)
print(f"\n  City peak month: {city_peak_month}")
print(seasonal_df.to_string(index=False))

# ── Save typology_activity_crossref.xlsx ──────────────────────────────────────
crossref_path = os.path.join(OUT_DIR, "typology_activity_crossref.xlsx")
with pd.ExcelWriter(crossref_path, engine="openpyxl") as writer:
    crossref.to_excel(writer, sheet_name="Crossref", index=False)
    pivot.to_excel(writer, sheet_name="Typology_Pivot", index=False)
    seasonal_df.to_excel(writer, sheet_name="Seasonal_Notes", index=False)
print(f"\n  ✓ {os.path.basename(crossref_path)}")

# ── 3c  Plot DA-1: Weekly volume pattern by typology ──────────────────────────
section("STEP 3c: Plot DA-1 — Weekly Volume by Typology")

DOW_ORDER = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
DOW_MAP   = {"Monday": "Mon", "Tuesday": "Tue", "Wednesday": "Wed",
             "Thursday": "Thu", "Friday": "Fri", "Saturday": "Sat", "Sunday": "Sun"}
daily_typed["DOW_Short"] = daily_typed["DayOfWeek"].map(DOW_MAP).fillna(daily_typed["DayOfWeek"])

try:
    typologies = sorted(daily_typed[TYPO_COL].dropna().unique())
    typologies = [t for t in typologies if t != "Unknown / Unmapped"]
    n_typo = len(typologies)

    ncols = 3
    nrows = int(np.ceil(n_typo / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(18, 4 * nrows),
                             sharey=False, constrained_layout=True)
    axes = np.array(axes).flatten()

    for idx, typo in enumerate(typologies):
        ax = axes[idx]
        subset = daily_typed[daily_typed[TYPO_COL] == typo]
        dow_mean = (
            subset.groupby("DOW_Short")["Total_Volume"].mean()
            .reindex(DOW_ORDER)
        )
        if dow_mean.isna().all():
            ax.set_title(f"{typo}\n(no data)")
            continue

        peak_day = dow_mean.idxmax()
        colors = ["crimson" if d == peak_day else "steelblue" for d in DOW_ORDER]
        ax.bar(DOW_ORDER, dow_mean.values, color=colors, edgecolor="white", linewidth=0.5)
        ax.set_title(typo, fontsize=9, weight="bold")
        ax.set_xlabel("")
        ax.set_ylabel("Mean daily volume", fontsize=8)
        ax.tick_params(axis="x", labelsize=8)
        ax.tick_params(axis="y", labelsize=8)
        ax.grid(True, alpha=0.3, axis="y")
        ax.annotate(f"Peak: {peak_day}",
                    xy=(0.97, 0.95), xycoords="axes fraction",
                    ha="right", va="top", fontsize=8,
                    color="crimson", weight="bold")

    for idx in range(n_typo, len(axes)):
        axes[idx].set_visible(False)

    fig.suptitle("Weekly Volume Pattern by Cluster Typology\n"
                 "(crimson bar = peak day within each panel; N=35 clusters, working hypotheses)",
                 fontsize=13, weight="bold")
    save_fig(os.path.join(OUT_DIR, "da_weekly_by_typology.png"))
except Exception as e:
    print(f"  ✗ DA-1 failed: {e}"); traceback.print_exc(); plt.close("all")

# ── 3c  Plot DA-2: CV vs. Pickup Rate scatter ─────────────────────────────────
section("STEP 3c: Plot DA-2 — Demand Volatility vs. Pickup Rate")

try:
    da2_df = (
        cluster_profiles[["Location ID", "Pickup_Rate", TYPO_COL]]
        .merge(daily_summary[["Location ID", "CV", "Bottleneck_Flag"]], on="Location ID", how="inner")
        .dropna(subset=["CV", "Pickup_Rate"])
    )

    bottleneck = da2_df[da2_df["Bottleneck_Flag"] == True]
    normal     = da2_df[da2_df["Bottleneck_Flag"] != True]

    fig, ax = plt.subplots(figsize=(11, 8))
    ax.scatter(normal["CV"],     normal["Pickup_Rate"],
               c="steelblue", s=80, alpha=0.8, zorder=2, label="Normal")
    ax.scatter(bottleneck["CV"], bottleneck["Pickup_Rate"],
               c="crimson",    s=80, alpha=0.9, zorder=3, label="Bottleneck")

    for _, row in da2_df.iterrows():
        ax.annotate(str(int(row["Location ID"])),
                    (row["CV"], row["Pickup_Rate"]),
                    xytext=(3, 3), textcoords="offset points",
                    fontsize=7, color="black")

    # Linear regression
    if len(da2_df) >= 5:
        x_fit = da2_df["CV"].values
        y_fit = da2_df["Pickup_Rate"].values
        coeffs = np.polyfit(x_fit, y_fit, 1)
        x_line = np.linspace(x_fit.min(), x_fit.max(), 100)
        ax.plot(x_line, np.polyval(coeffs, x_line),
                color="grey", linestyle="--", linewidth=1.5, zorder=1)
        r_val, p_val = pearsonr(x_fit, y_fit)
        ax.annotate(f"Pearson r = {r_val:.3f}  (p = {p_val:.3f}, N={len(da2_df)})",
                    xy=(0.05, 0.95), xycoords="axes fraction",
                    ha="left", va="top", fontsize=10,
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8))

    ax.set_xlabel("CV (Coefficient of Variation of Daily Volume)", fontsize=12)
    ax.set_ylabel("Annual Pickup Rate", fontsize=12)
    ax.set_title("Demand Volatility vs. Pickup Rate by Service Point\n"
                 "(working hypothesis — N=35 clusters)",
                 fontsize=13, weight="bold")
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    save_fig(os.path.join(OUT_DIR, "da_pickup_vs_cv.png"))
except Exception as e:
    print(f"  ✗ DA-2 failed: {e}"); traceback.print_exc(); plt.close("all")


# ═══════════════════════════════════════════════════════════════════════════════
# STEP 4 — FIT P(pickup | distance)
# ═══════════════════════════════════════════════════════════════════════════════

# ── 4a  Prepare regression dataset ────────────────────────────────────────────
section("STEP 4a–b: Prepare Regression Dataset + Scatter")

# Use Cluster_Mean_Distance_km (or Distance_to_SP_km alias) from cluster_profiles
dist_alias = next((c for c in (DIST_COL, "Distance_to_SP_km", "Cluster_Mean_Distance_km")
                   if c in cluster_profiles.columns), None)
if dist_alias is None:
    raise KeyError("No distance column found in cluster_profiles_summary.xlsx. "
                   "Run demographic_eda_pipeline.py again.")

cluster_df = (
    cluster_profiles[["Location ID", dist_alias, "Pickup_Rate",
                       *[c for c in ("Cluster_Income_Midpoint_Median",
                                     "Bottleneck_Flag", TYPO_COL)
                         if c in cluster_profiles.columns]]]
    .dropna(subset=[dist_alias, "Pickup_Rate"])
    .copy()
    .rename(columns={dist_alias: "Cluster_Mean_Distance_km"})
)

if "Bottleneck_Flag" not in cluster_df.columns and "Bottleneck_Flag" in daily_summary.columns:
    cluster_df = cluster_df.merge(
        daily_summary[["Location ID", "Bottleneck_Flag"]], on="Location ID", how="left"
    )

print(f"  Regression dataset: {cluster_df.shape}  (target: 35 rows)")
print(f"  Distance range: {cluster_df['Cluster_Mean_Distance_km'].min():.3f} – "
      f"{cluster_df['Cluster_Mean_Distance_km'].max():.3f} km")
print(f"  Pickup rate range: {cluster_df['Pickup_Rate'].min():.3f} – "
      f"{cluster_df['Pickup_Rate'].max():.3f}")

# ── 4b  Plot raw scatter ────────────────────────────────────────────────────────
try:
    bottleneck_mask = cluster_df.get("Bottleneck_Flag", pd.Series(False, index=cluster_df.index)) == True

    fig, ax = plt.subplots(figsize=(11, 8))
    ax.scatter(cluster_df.loc[~bottleneck_mask, "Cluster_Mean_Distance_km"],
               cluster_df.loc[~bottleneck_mask, "Pickup_Rate"],
               c="steelblue", s=80, alpha=0.8, zorder=2, label="Normal")
    ax.scatter(cluster_df.loc[bottleneck_mask, "Cluster_Mean_Distance_km"],
               cluster_df.loc[bottleneck_mask, "Pickup_Rate"],
               c="crimson", s=80, alpha=0.9, zorder=3, label="Bottleneck")

    for _, row in cluster_df.iterrows():
        ax.annotate(str(int(row["Location ID"])),
                    (row["Cluster_Mean_Distance_km"], row["Pickup_Rate"]),
                    xytext=(3, 3), textcoords="offset points", fontsize=7)

    r_raw, p_raw = pearsonr(cluster_df["Cluster_Mean_Distance_km"],
                            cluster_df["Pickup_Rate"])
    ax.annotate(f"Pearson r = {r_raw:.3f}  (p = {p_raw:.3f}, N={len(cluster_df)})",
                xy=(0.05, 0.95), xycoords="axes fraction",
                ha="left", va="top", fontsize=10,
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8))

    ax.set_xlabel("Cluster Mean Distance to SP (road-network km)", fontsize=12)
    ax.set_ylabel("Annual Pickup Rate", fontsize=12)
    ax.set_title("Pickup Rate vs. Road-Network Distance to Service Point\n"
                 "(N=35 clusters — working hypothesis)",
                 fontsize=13, weight="bold")
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    # logistic curve will be overlaid in 4c — save after that
except Exception as e:
    print(f"  ✗ Scatter setup failed: {e}"); traceback.print_exc(); plt.close("all")

# ── 4c  Fit logistic curve ─────────────────────────────────────────────────────
section("STEP 4c: Logistic Curve Fit")

X_fit = cluster_df["Cluster_Mean_Distance_km"].values.astype(float)
y_fit = cluster_df["Pickup_Rate"].values.astype(float)

STEP_FUNCTION_USED = False
alpha_fit = beta_fit = r2_fit = np.nan
popt = None

def logistic(d, alpha, beta):
    return 1.0 / (1.0 + np.exp(alpha + beta * d))

try:
    popt, pcov = curve_fit(logistic, X_fit, y_fit, p0=[0.0, 1.0], maxfev=20000)
    alpha_fit, beta_fit = popt

    y_pred  = logistic(X_fit, alpha_fit, beta_fit)
    ss_res  = np.sum((y_fit - y_pred) ** 2)
    ss_tot  = np.sum((y_fit - y_fit.mean()) ** 2)
    r2_fit  = 1 - ss_res / ss_tot

    print(f"  Logistic fit:  alpha = {alpha_fit:.4f},  beta = {beta_fit:.4f}")
    print(f"  R²             = {r2_fit:.4f}")

    for d_km in [0.5, 1.0, 1.5, 2.0, 3.0]:
        p_d = logistic(d_km, alpha_fit, beta_fit)
        print(f"    P(d={d_km:.1f} km) = {p_d:.4f}")

    # Assertions
    if beta_fit <= 0:
        print(f"  ⚠  ASSERTION: beta_fit={beta_fit:.4f} should be positive. "
              "Check data or try alternative model.")
    p0 = logistic(0.0, alpha_fit, beta_fit)
    p3 = logistic(3.0, alpha_fit, beta_fit)
    print(f"  P(d=0) = {p0:.4f}  (expect 0.7–1.0)")
    print(f"  P(d=3) = {p3:.4f}  (expect 0.2–0.6)")

    # Overlay logistic curve on scatter
    if plt.get_fignums():
        ax = plt.gca()
        d_range = np.linspace(X_fit.min() - 0.1, X_fit.max() + 0.2, 200)
        ax.plot(d_range, logistic(d_range, alpha_fit, beta_fit),
                color="darkorange", linestyle="--", linewidth=2,
                label=f"Logistic fit (α={alpha_fit:.2f}, β={beta_fit:.2f}, R²={r2_fit:.2f})")
        ax.legend(fontsize=10)

except Exception as e:
    print(f"  Logistic fit failed: {e} — falling back to step function.")
    r2_fit = np.nan

# Fallback or supplementary step function
near_mask  = X_fit < 0.75
mid_mask   = (X_fit >= 0.75) & (X_fit < 1.5)
far_mask   = X_fit >= 1.5

p_near = float(y_fit[near_mask].mean()) if near_mask.sum() > 0 else np.nan
p_mid  = float(y_fit[mid_mask].mean())  if mid_mask.sum()  > 0 else np.nan
p_far  = float(y_fit[far_mask].mean())  if far_mask.sum()  > 0 else np.nan

print(f"\n  Step function (backup):")
print(f"    d < 0.75 km : P_near = {p_near:.4f}  (n={near_mask.sum()})")
print(f"    0.75–1.5 km : P_mid  = {p_mid:.4f}  (n={mid_mask.sum()})")
print(f"    > 1.5 km    : P_far  = {p_far:.4f}  (n={far_mask.sum()})")

if not np.isnan(r2_fit) and r2_fit < 0.30:
    print(f"\n  ⚠  Logistic R² = {r2_fit:.3f} < 0.30 — step function may be preferable.")
    STEP_FUNCTION_USED = True
    model_type = "step_function"
else:
    model_type = "logistic"

# Save scatter + logistic overlay
if plt.get_fignums():
    save_fig(os.path.join(OUT_DIR, "pickup_vs_distance_scatter.png"))
else:
    print("  ⚠  Scatter figure was lost before save — check earlier errors.")

# ── 4d  Partial correlation: income | distance ─────────────────────────────────
section("STEP 4d: Partial Correlation — Income | Distance")

partial_result = None
INCOME_COL = next((c for c in cluster_df.columns if "income" in c.lower()), None)

if INCOME_COL is None:
    print("  ⚠  No income column found in cluster_df — skipping partial correlation.")
elif cluster_df[INCOME_COL].notna().sum() < 10:
    print(f"  ⚠  Too few non-NaN income values ({cluster_df[INCOME_COL].notna().sum()}) — skipping.")
else:
    try:
        import pingouin as pg

        pcorr_df = cluster_df[[INCOME_COL, "Pickup_Rate", "Cluster_Mean_Distance_km"]].dropna()
        partial_result = pg.partial_corr(
            data=pcorr_df,
            x=INCOME_COL,
            y="Pickup_Rate",
            covar="Cluster_Mean_Distance_km",
        )
        print(f"\n  Partial correlation — {INCOME_COL} ~ Pickup_Rate (controlling Distance):")
        print(partial_result.to_string())

        partial_r   = float(partial_result["r"].iloc[0])
        partial_p   = float(partial_result["p-val"].iloc[0])
        income_drop = abs(partial_r) < 0.20 or partial_p > 0.10
        print(f"\n  Partial r = {partial_r:.3f},  p = {partial_p:.3f}")
        print(f"  → {'DROP income from pickup model (|r|<0.20 or p>0.10)' if income_drop else 'KEEP income — significant after controlling for distance'}")

        partial_result.to_csv(
            os.path.join(OUT_DIR, "partial_corr_income_distance.csv"), index=True
        )
        print(f"  ✓ partial_corr_income_distance.csv")

    except ImportError:
        print("  pingouin not installed — running manual partial correlation.")
        pcorr_df = cluster_df[[INCOME_COL, "Pickup_Rate", "Cluster_Mean_Distance_km"]].dropna()

        def partial_corr_manual(df, x, y, covar):
            from scipy.stats import pearsonr as pr
            resid_x = df[x]   - np.polyval(np.polyfit(df[covar], df[x],   1), df[covar])
            resid_y = df[y]   - np.polyval(np.polyfit(df[covar], df[y],   1), df[covar])
            r, p = pr(resid_x, resid_y)
            return r, p

        r_partial, p_partial = partial_corr_manual(
            pcorr_df, INCOME_COL, "Pickup_Rate", "Cluster_Mean_Distance_km"
        )
        partial_result = pd.DataFrame({
            "r": [r_partial], "p-val": [p_partial],
            "n": [len(pcorr_df)], "method": ["manual_pearson_on_residuals"]
        })
        partial_result.to_csv(
            os.path.join(OUT_DIR, "partial_corr_income_distance.csv"), index=False
        )
        print(f"  Partial r (manual) = {r_partial:.3f},  p = {p_partial:.3f}")
        print(f"  ✓ partial_corr_income_distance.csv")

    except Exception as e:
        print(f"  ✗ Partial correlation failed: {e}"); traceback.print_exc()

# ── 4e  SP 5820 sensitivity ────────────────────────────────────────────────────
section("STEP 4e: SP 5820 Sensitivity Check")

delta_beta = np.nan
sp5820_note = ""

sp5820_rows = cluster_df[cluster_df["Location ID"] == 5820]
if len(sp5820_rows) == 0:
    print("  SP 5820 not found in cluster_df — skipping sensitivity.")
else:
    cluster_ex5820 = cluster_df[cluster_df["Location ID"] != 5820]
    X_ex = cluster_ex5820["Cluster_Mean_Distance_km"].values.astype(float)
    y_ex = cluster_ex5820["Pickup_Rate"].values.astype(float)

    if popt is not None and len(X_ex) >= 10:
        try:
            popt_ex, _ = curve_fit(logistic, X_ex, y_ex, p0=[0.0, 1.0], maxfev=20000)
            beta_ex    = popt_ex[1]
            delta_beta = abs(beta_fit - beta_ex) / max(abs(beta_fit), 1e-8)

            print(f"  Full model   : beta = {beta_fit:.4f}")
            print(f"  Ex-SP5820    : beta = {beta_ex:.4f}")
            print(f"  Delta beta   : {delta_beta:.1%}")

            if delta_beta > 0.20:
                sp5820_note = (
                    f"SP 5820 sensitivity: beta changes by {delta_beta:.1%} when excluded. "
                    f"Material sensitivity — treat beta as upper bound."
                )
                print(f"  ⚠  MATERIAL SENSITIVITY: >20% change in beta.")
            else:
                sp5820_note = (
                    f"SP 5820 sensitivity: beta changes by {delta_beta:.1%} when excluded. "
                    f"Not material (<20%)."
                )
                print(f"  ✓ Not material — delta beta = {delta_beta:.1%}")
        except Exception as e:
            print(f"  ✗ Sensitivity fit failed: {e}")
    else:
        print("  Logistic fit was not available or insufficient data — skipping sensitivity.")

# ── 4f  Save P(pickup|d) parameters ────────────────────────────────────────────
section("STEP 4f: Save pickup_probability_params.json")

params = {
    "model_type":             model_type,
    "alpha":                  float(alpha_fit) if not np.isnan(alpha_fit) else None,
    "beta":                   float(beta_fit)  if not np.isnan(beta_fit)  else None,
    "r_squared":              float(r2_fit)    if not np.isnan(r2_fit)    else None,
    "n_clusters":             int(len(cluster_df)),
    "distance_unit":          "km",
    "distance_metric":        "road_network_dijkstra",
    "sp5820_sensitivity_delta_beta": (
        float(delta_beta) if not np.isnan(delta_beta) else None
    ),
    "step_function_fallback": {
        "p_near_lt_075km": float(p_near) if not np.isnan(p_near) else None,
        "p_mid_075_15km":  float(p_mid)  if not np.isnan(p_mid)  else None,
        "p_far_gt_15km":   float(p_far)  if not np.isnan(p_far)  else None,
    },
    "implied_pickup_rates": {},
    "notes": (
        "Fitted on cluster-level means (N=35). "
        "SP 5820 sensitivity checked. "
        f"{sp5820_note} "
        "Working hypothesis — not calibrated against external data."
    ),
}

if not np.isnan(alpha_fit) and not np.isnan(beta_fit):
    for d_km in [0.5, 1.0, 1.5, 2.0, 3.0]:
        params["implied_pickup_rates"][f"d_{str(d_km).replace('.', '_')}km"] = round(
            float(logistic(d_km, alpha_fit, beta_fit)), 4
        )

params_path = os.path.join(OUT_DIR, "pickup_probability_params.json")
with open(params_path, "w", encoding="utf-8") as f:
    json.dump(params, f, indent=2)
print(f"  ✓ {os.path.basename(params_path)}")
print(json.dumps(params, indent=2))


# ═══════════════════════════════════════════════════════════════════════════════
# FINAL SUMMARY
# ═══════════════════════════════════════════════════════════════════════════════
section("COMPLETE — Output Checklist")

expected = [
    os.path.join(OUT_DIR, "typology_activity_crossref.xlsx"),
    os.path.join(OUT_DIR, "da_weekly_by_typology.png"),
    os.path.join(OUT_DIR, "da_pickup_vs_cv.png"),
    os.path.join(OUT_DIR, "pickup_vs_distance_scatter.png"),
    os.path.join(OUT_DIR, "partial_corr_income_distance.csv"),
    os.path.join(OUT_DIR, "pickup_probability_params.json"),
]
for p in expected:
    status = "✓" if os.path.exists(p) else "✗ MISSING"
    print(f"  {status}  {os.path.basename(p)}")
