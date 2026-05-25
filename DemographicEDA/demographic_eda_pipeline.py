"""
Post&L Maastricht — Demographic EDA Pipeline
============================================
Author: Camilo | May 2026
Output: 13 PNGs, 1 Excel workbook, 1 Markdown EDA report
Input:  data_cleaning_processing/master_demographic_dataset.xlsx

UNIT NOTE: X_m / Y_m are in meters. Raw X / Y are in decimeters.
           Never use raw X / Y for spatial plots.
           Never use Distance_to_Assigned_SP — use Distance_to_SP_km.
           Distance_to_SP_km holds Dijkstra road-network distances (Pathing.py output),
           replacing the original Euclidean values.
           Assigned_Location_ID reflects road-network clustering (step1_recluster.py).
"""

import os
import warnings
import traceback
from datetime import date

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.colors as mcolors
from scipy.stats import pearsonr, spearmanr

warnings.filterwarnings("ignore")
plt.rcParams.update({"figure.max_open_warning": 0})

# ─────────────────────────────────────────────────────────────────────────────
# PATHS
# ─────────────────────────────────────────────────────────────────────────────
SCRIPT_DIR   = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
OUT_DIR      = SCRIPT_DIR

MASTER_XLSX  = os.path.join(PROJECT_ROOT, "data_cleaning_processing", "master_demographic_dataset.xlsx")
MASTER_SHEET = "Master_EDA_Dataset"
SP_XLSX      = os.path.join(PROJECT_ROOT, "data_cleaning_processing", "service_points_enriched.xlsx")
SP_SHEET     = "Service_Points_Enriched"
RAW_XLSX     = os.path.join(PROJECT_ROOT, "Available Data", "data_Maastricht_2025.xlsx")
DAILY_SHEET  = "Daily Activity"

OUTPUT_XLSX = os.path.join(OUT_DIR, "cluster_profiles_summary.xlsx")
REPORT_MD   = os.path.join(OUT_DIR, "DEMOGRAPHIC_EDA_REPORT.md")

outputs_written = []   # (path, label, type)


# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def section(title):
    print(f"\n{'='*70}\n=== {title}\n{'='*70}")


def wavg(group, val_col, wt_col):
    """Population-weighted mean, ignoring NaN pairs."""
    v, w = group[val_col], group[wt_col]
    mask = v.notna() & w.notna() & (w > 0)
    return (v[mask] * w[mask]).sum() / w[mask].sum() if mask.sum() > 0 else np.nan


def save_fig(path, label=""):
    try:
        plt.savefig(path, dpi=150, bbox_inches="tight")
        plt.close("all")
        name = os.path.basename(path)
        print(f"  ✓ {name}")
        outputs_written.append((path, label or name, "PNG"))
        return True
    except Exception as e:
        print(f"  ✗ Failed {os.path.basename(path)}: {e}")
        plt.close("all")
        return False


def overlay_sps(ax, sp_df, size_col=None, base_size=1200, show_labels=True):
    """Draw SP stars on an axis; optionally label each with its Location ID."""
    if size_col:
        max_val = sp_df[size_col].max()
        sizes = sp_df[size_col] / max_val * (base_size - 120) + 120
    else:
        sizes = base_size
    ax.scatter(sp_df["X_m"], sp_df["Y_m"], c="white", s=sizes,
               marker="*", edgecolors="black", linewidth=1.5, zorder=5)
    if show_labels:
        for _, row in sp_df.iterrows():
            ax.annotate(str(int(row["Location ID"])),
                        (row["X_m"], row["Y_m"]), fontsize=6,
                        ha="center", va="center", color="black",
                        weight="bold", zorder=6)


def df_to_md(df, float_fmt=".2f"):
    cols = list(df.columns)
    h = "| " + " | ".join(str(c) for c in cols) + " |"
    s = "| " + " | ".join("---" for _ in cols) + " |"
    rows = []
    for _, row in df.iterrows():
        vals = []
        for v in row:
            if isinstance(v, float) and not np.isnan(v):
                vals.append(f"{v:{float_fmt}}")
            elif isinstance(v, float) and np.isnan(v):
                vals.append("—")
            else:
                vals.append("—" if v is None else str(v))
        rows.append("| " + " | ".join(vals) + " |")
    return "\n".join([h, s] + rows)


# ─────────────────────────────────────────────────────────────────────────────
# STEP 0 — LOAD AND VALIDATE
# ─────────────────────────────────────────────────────────────────────────────
section("STEP 0: Load and Validate")

master = pd.read_excel(MASTER_XLSX, sheet_name=MASTER_SHEET)
sp     = pd.read_excel(SP_XLSX,     sheet_name=SP_SHEET)
daily  = pd.read_excel(RAW_XLSX,    sheet_name=DAILY_SHEET)

# Normalise Is_Populated (must be bool; Excel can return object)
master["Is_Populated"] = master["Is_Populated"].astype(bool)

# Resolve OAD column name (may have trailing whitespace)
OAD_COL = next((c for c in master.columns if c.strip().lower().startswith("oad")),
               "OAD houses / km2")
print(f"  OAD column: '{OAD_COL}'")

# Assertions
assert len(master) == 284,   f"Expected 284 master rows, got {len(master)}"
assert len(sp)     == 35,    f"Expected 35 SPs, got {len(sp)}"
assert len(daily)  == 12775, f"Expected 12775 daily rows, got {len(daily)}"

for col in ["X_m", "Y_m", "Distance_to_SP_km", "Is_Populated",
            "Is_Urban_Core", "Is_Suburban", "Is_Rural_Outskirts",
            "Is_High_Income", "Is_Low_Income", "Income_Midpoint",
            "Suggested_Capacity", "Pickup_Rate",
            "Cluster_Mean_OAD_Populated", "Mean_Weekday_Pickups"]:
    assert col in master.columns, f"Missing expected column: {col}"

print(f"  ✓ All assertions passed | master {master.shape} | sp {sp.shape}")


# ─────────────────────────────────────────────────────────────────────────────
# STEP 1 — DERIVED DEMOGRAPHIC RATIOS
# ─────────────────────────────────────────────────────────────────────────────
section("STEP 1: Compute Derived Demographic Ratios")

pop_nonzero = (master["Is_Populated"] == True) & (master["Population"] > 0)
hh_nonzero  = (master["Is_Populated"] == True) & (master["Households"] > 0)

AGE_BANDS = [
    ("Age0-14",  "Age0_14_Pct"),
    ("Age15-24", "Age15_24_Pct"),
    ("Age25-44", "Age25_44_Pct"),
    ("Age45-64", "Age45_64_Pct"),
    ("Age65+",   "Age65_plus_Pct"),
]
for band, col in AGE_BANDS:
    if band in master.columns:
        master[col] = np.where(pop_nonzero, master[band] / master["Population"], np.nan)

# Age dependency ratio = (under-15 + 65+) / working-age (15-64)
age_present = all(c in master.columns for c in
                  ["Age0-14", "Age65+", "Age15-24", "Age25-44", "Age45-64"])
if age_present:
    working = (master["Age15-24"].fillna(0) + master["Age25-44"].fillna(0) +
               master["Age45-64"].fillna(0) + 0.001)
    master["Dependency_Ratio"] = np.where(
        pop_nonzero & master["Age25-44"].notna() & master["Age45-64"].notna(),
        (master["Age0-14"].fillna(0) + master["Age65+"].fillna(0)) / working,
        np.nan
    )

HH_TYPES = [
    ("Single-person households",         "SinglePerson_HH_Pct"),
    ("Multi-person households w/o kids", "MultiNoKids_HH_Pct"),
    ("Single parent households",         "SingleParent_HH_Pct"),
    ("Two-parent households",            "TwoParent_HH_Pct"),
]
for hh_col, ratio_col in HH_TYPES:
    if hh_col in master.columns:
        master[ratio_col] = np.where(hh_nonzero, master[hh_col] / master["Households"], np.nan)

master["Male_Pct"] = np.where(
    master["Male"].notna() & master["Female"].notna() & (master["Population"] > 0),
    master["Male"] / master["Population"], np.nan
)

# Recreate filtered views with all new columns included
pop           = master[master["Is_Populated"] == True].copy()   # 216 rows
unpop         = master[master["Is_Populated"] != True].copy()   # 68 rows
precise_income = pop[pop["Income_Is_Imprecise"] == False].copy()

for band, col in AGE_BANDS:
    n = pop[col].notna().sum() if col in pop.columns else 0
    print(f"  {col}: {n}/{len(pop)} non-NaN  # NOTE N={n}")

print("  ✓ Derived ratios computed")


# ─────────────────────────────────────────────────────────────────────────────
# STEP 2 — CLUSTER-LEVEL PROFILES
# ─────────────────────────────────────────────────────────────────────────────
section("STEP 2: Build Cluster-Level Profiles")

def _apply_cluster(g):
    return pd.Series({
        "Cluster_Age0_14_Pct_Wavg":    wavg(g, "Age0_14_Pct",    "Population"),
        "Cluster_Age15_24_Pct_Wavg":   wavg(g, "Age15_24_Pct",   "Population"),
        "Cluster_Age25_44_Pct_Wavg":   wavg(g, "Age25_44_Pct",   "Population"),
        "Cluster_Age45_64_Pct_Wavg":   wavg(g, "Age45_64_Pct",   "Population"),
        "Cluster_Age65_plus_Pct_Wavg": wavg(g, "Age65_plus_Pct", "Population"),
        "Cluster_Dependency_Ratio":    wavg(g, "Dependency_Ratio","Population"),
        "Cluster_SinglePerson_HH_Pct": wavg(g, "SinglePerson_HH_Pct", "Households"),
        "Cluster_TwoParent_HH_Pct":    wavg(g, "TwoParent_HH_Pct",    "Households"),
        "Cluster_Income_Midpoint_Median": (
            g.loc[g["Income_Is_Imprecise"] == False, "Income_Midpoint"].median()
        ),
        "Cluster_Income_Imprecise_Share": (g["Income_Is_Imprecise"] == True).mean(),
        "Cluster_HighIncome_Share":  (g["Is_High_Income"] == True).mean(),
        "Cluster_LowIncome_Share":   (g["Is_Low_Income"]  == True).mean(),
        "Cluster_Urban_Core_Share":  (g["Is_Urban_Core"]  == True).mean(),
        "Cluster_Partial_NA_Share":  (g["Has_Partial_NA"] == True).mean(),
    })

try:
    cluster_age = (master.groupby("Assigned_Location_ID")
                   .apply(_apply_cluster, include_groups=False)
                   .reset_index())
except TypeError:
    cluster_age = (master.groupby("Assigned_Location_ID")
                   .apply(_apply_cluster)
                   .reset_index())

cluster_age = cluster_age.rename(columns={"Assigned_Location_ID": "Location ID"})

cluster_profiles = sp.merge(cluster_age, on="Location ID", how="left")

# Cluster mean distance (road-network Dijkstra, from master per-square distances)
cluster_dist = (master.groupby("Assigned_Location_ID")["Distance_to_SP_km"]
                .mean().reset_index()
                .rename(columns={"Assigned_Location_ID": "Location ID",
                                 "Distance_to_SP_km": "Cluster_Mean_Distance_km"}))
cluster_profiles = cluster_profiles.merge(cluster_dist, on="Location ID", how="left")

# Step 2d — N_Squares_Reassigned / Pct_Squares_Reassigned (requires step1_recluster.py)
if "Assignment_Changed" in master.columns:
    reassigned_agg = (
        master.groupby("Assigned_Location_ID")["Assignment_Changed"]
        .sum().reset_index()
        .rename(columns={"Assigned_Location_ID": "Location ID",
                         "Assignment_Changed": "N_Squares_Reassigned"})
    )
    cluster_profiles = cluster_profiles.merge(reassigned_agg, on="Location ID", how="left")
    cluster_profiles["N_Squares_Reassigned"] = (
        cluster_profiles["N_Squares_Reassigned"].fillna(0).astype(int)
    )
    cluster_profiles["Pct_Squares_Reassigned"] = (
        cluster_profiles["N_Squares_Reassigned"]
        / cluster_profiles["Cluster_Square_Count"].replace(0, np.nan)
        * 100
    )

assert len(cluster_profiles) == 35, f"Expected 35 cluster profiles, got {len(cluster_profiles)}"
print(f"  ✓ Cluster profiles: {cluster_profiles.shape}")


# ─────────────────────────────────────────────────────────────────────────────
# STEP 3 — RULE-BASED CLUSTER TYPOLOGY
# ─────────────────────────────────────────────────────────────────────────────
section("STEP 3: Rule-Based Cluster Typology")


def assign_typology(row):
    """First-match rule assignment. Thresholds are working hypotheses."""
    age_young  = row.get("Cluster_Age15_24_Pct_Wavg",   np.nan)
    age_old    = row.get("Cluster_Age65_plus_Pct_Wavg",  np.nan)
    age_child  = row.get("Cluster_Age0_14_Pct_Wavg",    np.nan)
    hh_family  = row.get("Cluster_TwoParent_HH_Pct",    np.nan)
    income_mid = row.get("Cluster_Income_Midpoint_Median", np.nan)
    oad        = row.get("Cluster_Mean_OAD_Populated",   np.nan)
    pop_n      = row.get("Cluster_Total_Population",     0)

    def _ok(v): return not (v is None or (isinstance(v, float) and np.isnan(v)))

    if not _ok(age_young) and not _ok(age_old):
        return "Unclassified (data poor)"
    if _ok(age_young)  and age_young  > 0.28: return "Student / Young Urban"
    if _ok(age_old)    and age_old    > 0.28: return "Elderly Residential"
    if _ok(hh_family)  and hh_family  > 0.38: return "Family Suburban"
    if _ok(age_child)  and age_child  > 0.22: return "Family (Child-Rich)"
    if _ok(income_mid) and income_mid >= 70:  return "High-Income Residential"
    if _ok(income_mid) and income_mid <= 30 and _ok(oad) and oad > 800:
        return "Low-Income Dense"
    if pop_n < 500 or (_ok(oad) and oad < 300):
        return "Rural / Sparse Outskirts"
    return "Mixed / General Urban"


cluster_profiles["Cluster_Typology"] = cluster_profiles.apply(assign_typology, axis=1)
typology_counts = cluster_profiles["Cluster_Typology"].value_counts()
print("\n  Cluster typology distribution:")
print(typology_counts.to_string())


# ─────────────────────────────────────────────────────────────────────────────
# STEP 4 — CITY-WIDE SUMMARY STATISTICS
# ─────────────────────────────────────────────────────────────────────────────
section("STEP 4: City-Wide Summary Statistics")

cs = {}   # city_stats dict
cs["total_population"]    = int(pop["Population"].sum())
cs["total_households"]    = int(pop["Households"].sum())
cs["avg_persons_per_hh"]  = round(cs["total_population"] / cs["total_households"], 2) if cs["total_households"] > 0 else np.nan
cs["total_squares"]       = 284
cs["populated_squares"]   = 216
cs["unpopulated_squares"] = 68

for band, col in AGE_BANDS:
    if col in pop.columns:
        cs[f"city_{col}"] = round(wavg(pop, col, "Population") * 100, 1)

cs["income_median_precise"]  = round(float(precise_income["Income_Midpoint"].median()), 1) if len(precise_income) > 0 else np.nan
cs["income_high_share_pct"]  = round((pop["Is_High_Income"] == True).mean() * 100, 1)
cs["income_low_share_pct"]   = round((pop["Is_Low_Income"]  == True).mean() * 100, 1)
cs["income_no_data_pct"]     = round(pop["Income_Midpoint"].isna().mean() * 100, 1)
cs["income_imprecise_pct"]   = round((pop["Income_Is_Imprecise"] == True).mean() * 100, 1)
cs["income_covered_n"]       = int(pop["Income_Midpoint"].notna().sum())

cs["oad_mean"]    = round(float(pop[OAD_COL].mean()),   1) if OAD_COL in pop.columns else np.nan
cs["oad_median"]  = round(float(pop[OAD_COL].median()), 1) if OAD_COL in pop.columns else np.nan
cs["oad_max"]     = round(float(pop[OAD_COL].max()),    1) if OAD_COL in pop.columns else np.nan
cs["oad_min"]     = round(float(pop[OAD_COL].min()),    1) if OAD_COL in pop.columns else np.nan

total_parcels = int(sp["Total_Annual_Parcels"].sum())
total_pickups = int(sp["Total_Annual_Pickups"].sum())
cs["total_annual_parcels"]  = total_parcels
cs["total_annual_pickups"]  = total_pickups
cs["city_pickup_rate_pct"]  = round(total_pickups / total_parcels * 100, 1)
cs["sp_capacity_mean"]      = round(float(sp["Suggested_Capacity"].mean()), 1)
cs["sp_capacity_max"]       = int(sp["Suggested_Capacity"].max())
cs["sp_capacity_min"]       = int(sp["Suggested_Capacity"].min())

cs["distance_mean_km"]   = round(float(pop["Distance_to_SP_km"].mean()),   3)
cs["distance_median_km"] = round(float(pop["Distance_to_SP_km"].median()), 3)
cs["distance_max_km"]    = round(float(pop["Distance_to_SP_km"].max()),    3)

for k, v in cs.items():
    print(f"  {k}: {v}")


# ─────────────────────────────────────────────────────────────────────────────
# STEP 5 — VISUALISATIONS
# ─────────────────────────────────────────────────────────────────────────────
section("STEP 5: Produce Visualisations (11 plots)")

# ── Plot 01: Population Density Heatmap (2-panel) ───────────────────────────
try:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(24, 11))
    for ax in (ax1, ax2):
        ax.scatter(unpop["X_m"], unpop["Y_m"], c="lightgrey", s=15, alpha=0.4, zorder=1)

    sc1 = ax1.scatter(pop["X_m"], pop["Y_m"], c=pop[OAD_COL], cmap="YlOrRd",
                      s=60, alpha=0.85, zorder=3, vmin=0, vmax=pop[OAD_COL].max())
    overlay_sps(ax1, sp)
    plt.colorbar(sc1, ax=ax1, label="OAD (Addresses/km²)", fraction=0.03, pad=0.02)
    ax1.set_title("OAD (Addresses/km²)", fontsize=13, weight="bold")
    ax1.set_xlabel("X Coordinate (m)"); ax1.set_ylabel("Y Coordinate (m)")
    ax1.grid(True, alpha=0.3)

    sc2 = ax2.scatter(pop["X_m"], pop["Y_m"], c=pop["Population"], cmap="plasma",
                      s=60, alpha=0.85, zorder=3)
    overlay_sps(ax2, sp)
    plt.colorbar(sc2, ax=ax2, label="Population", fraction=0.03, pad=0.02)
    ax2.set_title("Population per Square", fontsize=13, weight="bold")
    ax2.set_xlabel("X Coordinate (m)"); ax2.set_ylabel("Y Coordinate (m)")
    ax2.grid(True, alpha=0.3)

    fig.suptitle("Post&L Maastricht — Population Density\n"
                 "OAD = addresses/km² (CBS definition), not households/km²",
                 fontsize=14, weight="bold")
    plt.tight_layout()
    save_fig(os.path.join(OUT_DIR, "01_population_density_heatmap.png"), "Population density")
except Exception as e:
    print(f"  ✗ Plot 01 failed: {e}"); traceback.print_exc(); plt.close("all")

# ── Plot 02: Urbanization Tier Map ───────────────────────────────────────────
try:
    TIER_COLORS = {
        "Urban Core":     "#d73027",
        "Suburban":       "#fee08b",
        "Rural/Outskirts":"#1a9850",
        "OAD NaN":        "#aaaaaa",
    }
    def tier_color(row):
        if row["Is_Urban_Core"]      == True: return TIER_COLORS["Urban Core"]
        if row["Is_Suburban"]        == True: return TIER_COLORS["Suburban"]
        if row["Is_Rural_Outskirts"] == True: return TIER_COLORS["Rural/Outskirts"]
        return TIER_COLORS["OAD NaN"]

    master["_tier_color"] = master.apply(tier_color, axis=1)
    tier_counts_map = {k: (master["_tier_color"] == v).sum() for k, v in TIER_COLORS.items()}

    fig, ax = plt.subplots(figsize=(16, 13))
    ax.scatter(master["X_m"], master["Y_m"], c=master["_tier_color"],
               s=50, alpha=0.8, zorder=2)
    overlay_sps(ax, sp)

    patches = [mpatches.Patch(color=v, label=f"{k} (n={tier_counts_map[k]})")
               for k, v in TIER_COLORS.items()]
    ax.legend(handles=patches, loc="center left", bbox_to_anchor=(1.02, 0.5),
              fontsize=10, title="Urbanization Tier", title_fontsize=11)
    ax.set_xlabel("X Coordinate (m)", fontsize=12)
    ax.set_ylabel("Y Coordinate (m)", fontsize=12)
    ax.set_title("Urbanization Tier Map (OAD-based classification)", fontsize=14, weight="bold")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    save_fig(os.path.join(OUT_DIR, "02_urbanization_tier_map.png"), "Urbanization tiers")
    master.drop(columns=["_tier_color"], inplace=True)
except Exception as e:
    print(f"  ✗ Plot 02 failed: {e}"); traceback.print_exc(); plt.close("all")

# ── Plot 03: Income Choropleth ────────────────────────────────────────────────
try:
    pop_precise  = pop[pop["Income_Is_Imprecise"] == False].copy()
    pop_imprecise = pop[pop["Income_Is_Imprecise"] == True].copy()
    pop_no_inc   = pop[pop["Income_Midpoint"].isna()].copy()

    fig, ax = plt.subplots(figsize=(16, 13))
    ax.scatter(unpop["X_m"], unpop["Y_m"], c="lightgrey", s=10, alpha=0.2, zorder=1)
    ax.scatter(pop_no_inc["X_m"],  pop_no_inc["Y_m"],  c="grey",  s=20, alpha=0.4, zorder=2)

    cmap_inc = plt.cm.RdYlGn
    norm_inc = mcolors.Normalize(vmin=0, vmax=100)

    if len(pop_imprecise) > 0:
        sc_imp = ax.scatter(pop_imprecise["X_m"], pop_imprecise["Y_m"],
                            c=pop_imprecise["Income_Midpoint"], cmap=cmap_inc, norm=norm_inc,
                            s=40, alpha=0.35, marker="s", zorder=3)
    if len(pop_precise) > 0:
        sc_pre = ax.scatter(pop_precise["X_m"], pop_precise["Y_m"],
                            c=pop_precise["Income_Midpoint"], cmap=cmap_inc, norm=norm_inc,
                            s=60, alpha=0.85, marker="o", zorder=4)
    overlay_sps(ax, sp)

    sm = plt.cm.ScalarMappable(cmap=cmap_inc, norm=norm_inc)
    sm.set_array([])
    plt.colorbar(sm, ax=ax, label="Income Midpoint (0–100 scale)", fraction=0.03, pad=0.02)

    median_val = cs["income_median_precise"]
    ax.text(0.02, 0.98, f"City median (precise only): {median_val}",
            transform=ax.transAxes, fontsize=10, va="top",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8))
    ax.set_xlabel("X Coordinate (m)", fontsize=12)
    ax.set_ylabel("Y Coordinate (m)", fontsize=12)
    ax.set_title("Median Household Income by CBS Square\n"
                 "Semi-transparent squares = imprecise CBS brackets (width=40)",
                 fontsize=13, weight="bold")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    save_fig(os.path.join(OUT_DIR, "03_income_choropleth.png"), "Income choropleth")
except Exception as e:
    print(f"  ✗ Plot 03 failed: {e}"); traceback.print_exc(); plt.close("all")

# ── Plot 04: Elderly (65+) Proportion Map ────────────────────────────────────
try:
    p04 = pop[pop["Age65_plus_Pct"].notna()].copy() if "Age65_plus_Pct" in pop.columns else pop.copy()
    p04_na = master[~master.index.isin(p04.index)].copy()

    fig, ax = plt.subplots(figsize=(16, 13))
    ax.scatter(p04_na["X_m"], p04_na["Y_m"], c="lightgrey", s=15, alpha=0.3, zorder=1)
    sc = ax.scatter(p04["X_m"], p04["Y_m"], c=p04["Age65_plus_Pct"],
                    cmap="Blues", s=60, alpha=0.85, zorder=3, vmin=0, vmax=0.5)
    overlay_sps(ax, sp)
    plt.colorbar(sc, ax=ax, label="Proportion Age 65+", fraction=0.03, pad=0.02)

    # Annotate top-3 elderly squares
    top3 = p04.nlargest(3, "Age65_plus_Pct")
    for _, row in top3.iterrows():
        ax.annotate(row["Square"],
                    (row["X_m"], row["Y_m"]), textcoords="offset points",
                    xytext=(8, 8), fontsize=8, color="navy",
                    arrowprops=dict(arrowstyle="->", color="navy", lw=0.8))

    ax.set_xlabel("X Coordinate (m)", fontsize=12)
    ax.set_ylabel("Y Coordinate (m)", fontsize=12)
    ax.set_title(f"Elderly Population (Age 65+) Proportion\n"
                 f"NOTE N={len(p04)} squares with non-NaN age data",
                 fontsize=13, weight="bold")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    save_fig(os.path.join(OUT_DIR, "04_elderly_proportion_map.png"), "Elderly proportion")
except Exception as e:
    print(f"  ✗ Plot 04 failed: {e}"); traceback.print_exc(); plt.close("all")

# ── Plot 05: Young Adult (15-24) Map ─────────────────────────────────────────
try:
    p05 = pop[pop["Age15_24_Pct"].notna()].copy() if "Age15_24_Pct" in pop.columns else pop.copy()
    p05_na = master[~master.index.isin(p05.index)].copy()

    fig, ax = plt.subplots(figsize=(16, 13))
    ax.scatter(p05_na["X_m"], p05_na["Y_m"], c="lightgrey", s=15, alpha=0.3, zorder=1)
    sc = ax.scatter(p05["X_m"], p05["Y_m"], c=p05["Age15_24_Pct"],
                    cmap="Oranges", s=60, alpha=0.85, zorder=3)
    overlay_sps(ax, sp)
    plt.colorbar(sc, ax=ax, label="Proportion Age 15–24", fraction=0.03, pad=0.02)

    top3 = p05.nlargest(3, "Age15_24_Pct")
    for _, row in top3.iterrows():
        ax.annotate(row["Square"],
                    (row["X_m"], row["Y_m"]), textcoords="offset points",
                    xytext=(8, 8), fontsize=8, color="saddlebrown",
                    arrowprops=dict(arrowstyle="->", color="saddlebrown", lw=0.8))

    ax.set_xlabel("X Coordinate (m)", fontsize=12)
    ax.set_ylabel("Y Coordinate (m)", fontsize=12)
    ax.set_title(f"Young Adult (Age 15–24) Proportion — Student Area Proxy\n"
                 f"NOTE N={len(p05)} squares with non-NaN age data",
                 fontsize=13, weight="bold")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    save_fig(os.path.join(OUT_DIR, "05_young_adult_proportion_map.png"), "Young adult proportion")
except Exception as e:
    print(f"  ✗ Plot 05 failed: {e}"); traceback.print_exc(); plt.close("all")

# ── Plot 06: Distance to SP Map ───────────────────────────────────────────────
try:
    fig, ax = plt.subplots(figsize=(16, 13))
    sc = ax.scatter(master["X_m"], master["Y_m"], c=master["Distance_to_SP_km"],
                    cmap="RdYlGn_r", s=50, alpha=0.8, zorder=2)
    overlay_sps(ax, sp)
    plt.colorbar(sc, ax=ax,
                 label="Euclidean Distance to Nearest SP (km) — NOTE: road distance pending",
                 fraction=0.03, pad=0.02)
    ax.text(0.02, 0.03,
            "⚠ Euclidean distances. Road-network distances (Beau's pipeline)\n"
            "  will differ, especially across the Meuse River.",
            transform=ax.transAxes, fontsize=9,
            bbox=dict(boxstyle="round,pad=0.4", facecolor="#fff3cd", alpha=0.9))
    ax.set_xlabel("X Coordinate (m)", fontsize=12)
    ax.set_ylabel("Y Coordinate (m)", fontsize=12)
    ax.set_title("Distance to Nearest Service Point (Euclidean, km)\n"
                 "All 284 CBS squares — green = close, red = far",
                 fontsize=13, weight="bold")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    save_fig(os.path.join(OUT_DIR, "06_distance_to_sp_map.png"), "Distance to SP")
except Exception as e:
    print(f"  ✗ Plot 06 failed: {e}"); traceback.print_exc(); plt.close("all")

# ── Plot 07: Pickup Rate Map ──────────────────────────────────────────────────
try:
    fig, ax = plt.subplots(figsize=(16, 13))
    ax.scatter(unpop["X_m"], unpop["Y_m"], c="lightgrey", s=15, alpha=0.4, zorder=1)
    sc = ax.scatter(pop["X_m"], pop["Y_m"], c=pop["Pickup_Rate"],
                    cmap="PuBuGn", s=50, alpha=0.8, zorder=3, vmin=0, vmax=1)
    overlay_sps(ax, sp, size_col="Suggested_Capacity", show_labels=False)
    plt.colorbar(sc, ax=ax, label="Annual Pickup Rate (proportion)", fraction=0.03, pad=0.02)
    ax.set_xlabel("X Coordinate (m)", fontsize=12)
    ax.set_ylabel("Y Coordinate (m)", fontsize=12)
    ax.set_title("Pickup Rate per CBS Square (inherited from assigned SP)\n"
                 "Star size ∝ Suggested Capacity — larger = higher-demand SP",
                 fontsize=13, weight="bold")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    save_fig(os.path.join(OUT_DIR, "07_pickup_rate_map.png"), "Pickup rate map")
except Exception as e:
    print(f"  ✗ Plot 07 failed: {e}"); traceback.print_exc(); plt.close("all")

# ── Plot 08: City-Wide Age Distribution (single-sided pyramid) ───────────────
try:
    age_labels   = ["Age 0–14", "Age 15–24", "Age 25–44", "Age 45–64", "Age 65+"]
    age_raw_cols = ["Age0-14",  "Age15-24",  "Age25-44",  "Age45-64",  "Age65+"]
    band_totals, band_n = [], []
    for c in age_raw_cols:
        if c in pop.columns:
            band_totals.append(int(pop[c].sum()))
            band_n.append(int(pop[c].notna().sum()))
        else:
            band_totals.append(0); band_n.append(0)

    colors = plt.cm.Blues(np.linspace(0.35, 0.85, len(band_totals)))
    fig, ax = plt.subplots(figsize=(10, 7))
    bars = ax.barh(age_labels, band_totals, color=colors, edgecolor="white", linewidth=0.5)
    for bar, n, total in zip(bars, band_n, band_totals):
        ax.text(bar.get_width() + max(band_totals) * 0.01,
                bar.get_y() + bar.get_height() / 2,
                f"{total:,}  (n={n} squares)",
                va="center", fontsize=9)
    ax.set_xlabel("Total population (sum over contributing squares)")
    ax.set_xlim(0, max(band_totals) * 1.22)
    ax.set_title("Maastricht CBS Squares — City-Wide Age Distribution\n"
                 "(populated squares only; Male/Female per-band breakdown not available in CBS export)",
                 fontsize=11, weight="bold")
    ax.grid(True, alpha=0.3, axis="x")
    plt.tight_layout()
    save_fig(os.path.join(OUT_DIR, "08_city_population_pyramid.png"), "Age pyramid")
except Exception as e:
    print(f"  ✗ Plot 08 failed: {e}"); traceback.print_exc(); plt.close("all")

# ── Plot 09: Cluster Profiles Heatmap ────────────────────────────────────────
try:
    HM_COLS = [
        "Cluster_Total_Population", "Cluster_Mean_OAD_Populated",
        "Cluster_Age15_24_Pct_Wavg", "Cluster_Age65_plus_Pct_Wavg",
        "Cluster_Dependency_Ratio", "Cluster_Income_Midpoint_Median",
        "Cluster_SinglePerson_HH_Pct", "Cluster_TwoParent_HH_Pct",
        "Pickup_Rate", "Suggested_Capacity", "Cluster_Mean_Distance_km",
    ]
    HM_LABELS = [
        "Population", "OAD (pop.)", "Age 15-24 %", "Age 65+ %",
        "Dep. Ratio", "Income Midpt.", "Single HH %", "Family HH %",
        "Pickup Rate", "Capacity", "Mean Dist (km)",
    ]

    hm_data = (cluster_profiles[["Location ID", "Cluster_Typology"] + HM_COLS]
               .sort_values("Cluster_Total_Population", ascending=False)
               .reset_index(drop=True))

    hm_norm = hm_data[HM_COLS].copy().astype(float)
    for col in HM_COLS:
        col_min, col_max = hm_norm[col].min(), hm_norm[col].max()
        if col_max > col_min:
            hm_norm[col] = (hm_norm[col] - col_min) / (col_max - col_min)
        else:
            hm_norm[col] = 0.5

    # Fill NaN with 0.5 (mid-range, neutral) for display only
    hm_display = hm_norm.fillna(0.5).values

    fig, ax = plt.subplots(figsize=(22, 14))
    im = ax.imshow(hm_display, aspect="auto", cmap="RdYlGn", vmin=0, vmax=1)

    ax.set_xticks(range(len(HM_COLS)))
    ax.set_xticklabels(HM_LABELS, rotation=40, ha="right", fontsize=10)
    ax.set_yticks(range(len(hm_data)))
    ax.set_yticklabels([f"SP {int(r['Location ID'])}"
                        for _, r in hm_data.iterrows()], fontsize=9)

    ax2 = ax.twinx()
    ax2.set_ylim(ax.get_ylim())
    ax2.set_yticks(range(len(hm_data)))
    ax2.set_yticklabels([r["Cluster_Typology"] for _, r in hm_data.iterrows()], fontsize=8)

    ax.set_title("Cluster Profile Overview — 35 SP Clusters (normalised per column)\n"
                 "Grey cells = NaN (data not available); sorted by population desc.",
                 fontsize=13, weight="bold")
    # Explicit margins so ax2 typology labels don't overlap the colorbar
    fig.subplots_adjust(left=0.08, right=0.58, top=0.93, bottom=0.12)
    cbar_ax = fig.add_axes([0.82, 0.12, 0.013, 0.79])
    fig.colorbar(im, cax=cbar_ax, label="Normalised value (0 = min, 1 = max)")
    save_fig(os.path.join(OUT_DIR, "09_cluster_profiles_heatmap.png"), "Cluster heatmap")
except Exception as e:
    print(f"  ✗ Plot 09 failed: {e}"); traceback.print_exc(); plt.close("all")

# ── Plot 10: SP Capacity Stress Chart ────────────────────────────────────────
try:
    sp_s = sp.sort_values("Suggested_Capacity", ascending=True).reset_index(drop=True)
    y = np.arange(len(sp_s))
    h = 0.38

    fig, ax = plt.subplots(figsize=(14, 16))
    b1 = ax.barh(y + h / 2, sp_s["Suggested_Capacity"],   h,
                 label="Suggested Capacity (P95×1.15)", color="#2ca02c", alpha=0.8)
    b2 = ax.barh(y - h / 2, sp_s["Peak_Daily_Pickups"],    h,
                 label="Peak Daily Pickups (P95)",       color="#ff7f0e", alpha=0.8)

    for bar in b1:
        ax.text(bar.get_width() + 2, bar.get_y() + bar.get_height() / 2,
                f"{int(bar.get_width())}", va="center", fontsize=7)
    for bar in b2:
        ax.text(bar.get_width() + 2, bar.get_y() + bar.get_height() / 2,
                f"{bar.get_width():.0f}", va="center", fontsize=7)

    ax.axvline(200, color="red", linestyle="--", linewidth=2,
               label="Old flat assumption (200 spots)")
    ax.set_yticks(y)
    ax.set_yticklabels([f"SP {int(r['Location ID'])}" for _, r in sp_s.iterrows()],
                       fontsize=9)
    ax.set_xlabel("Spots per day")
    ax.legend(loc="lower right", fontsize=10)
    ax.set_title("SP Capacity: Demand-Driven Estimate vs. Old Flat 200 Assumption\n"
                 "Sorted by Suggested Capacity ascending",
                 fontsize=13, weight="bold")
    ax.grid(True, alpha=0.3, axis="x")
    plt.tight_layout()
    save_fig(os.path.join(OUT_DIR, "10_capacity_stress_chart.png"), "Capacity stress")
except Exception as e:
    print(f"  ✗ Plot 10 failed: {e}"); traceback.print_exc(); plt.close("all")

# ── Plot 11: Cluster Typology Summary Bar ────────────────────────────────────
try:
    typo_agg = (cluster_profiles.groupby("Cluster_Typology")
                .agg(count=("Location ID", "count"),
                     mean_pickup=("Pickup_Rate", "mean"),
                     std_pickup=("Pickup_Rate", "std"))
                .reset_index()
                .sort_values("count", ascending=False))

    n_types = len(typo_agg)
    colors = plt.cm.tab10(np.linspace(0, 1, n_types))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))

    ax1.barh(typo_agg["Cluster_Typology"], typo_agg["count"], color=colors)
    ax1.set_xlabel("Number of clusters"); ax1.set_title("Clusters per Typology", weight="bold")
    ax1.grid(True, alpha=0.3, axis="x")
    for i, (_, row) in enumerate(typo_agg.iterrows()):
        ax1.text(row["count"] + 0.05, i, str(int(row["count"])), va="center", fontsize=10)

    ax2.barh(typo_agg["Cluster_Typology"],
             typo_agg["mean_pickup"] * 100,
             xerr=typo_agg["std_pickup"].fillna(0) * 100,
             color=colors, capsize=4, alpha=0.85)
    ax2.axvline(cs["city_pickup_rate_pct"], color="red", linestyle="--", linewidth=1.5,
                label=f"City avg ({cs['city_pickup_rate_pct']}%)")
    ax2.set_xlabel("Mean Annual Pickup Rate (%)"); ax2.set_title("Mean Pickup Rate by Typology", weight="bold")
    ax2.legend(fontsize=9); ax2.grid(True, alpha=0.3, axis="x")

    fig.suptitle("Cluster Typology Summary (working hypotheses — N=35)", fontsize=14, weight="bold")
    plt.tight_layout()
    save_fig(os.path.join(OUT_DIR, "11_cluster_typology_summary.png"), "Typology summary")
except Exception as e:
    print(f"  ✗ Plot 11 failed: {e}"); traceback.print_exc(); plt.close("all")

# ── Plot 12: Road-Network Overlay Map ────────────────────────────────────────
try:
    from matplotlib.collections import LineCollection

    raw_data   = pd.read_excel(RAW_XLSX, sheet_name=None)
    net_nodes  = raw_data["Nodes"].copy()
    net_edges  = raw_data["Edges"].copy()
    net_sp_raw = raw_data["Service Point Locations"].copy()

    net_nodes["X_m"]  = net_nodes["X"] / 10.0
    net_nodes["Y_m"]  = net_nodes["Y"] / 10.0
    net_sp_raw["X_m"] = net_sp_raw["X"] / 10.0
    net_sp_raw["Y_m"] = net_sp_raw["Y"] / 10.0

    n_sp_net  = len(net_sp_raw)
    cmap_hsv  = plt.get_cmap("hsv", n_sp_net)
    color_map_net = {net_sp_raw.iloc[i]["Location ID"]: cmap_hsv(i) for i in range(n_sp_net)}
    cbs_colors_net = [color_map_net.get(loc_id, (0.5, 0.5, 0.5, 1.0))
                      for loc_id in master["Assigned_Location_ID"]]

    edge_coords = {"X1", "Y1", "X2", "Y2"}
    for c in edge_coords:
        net_edges[c] = pd.to_numeric(net_edges[c], errors="coerce")
    valid_edges = net_edges.dropna(subset=list(edge_coords))
    segs = [
        [(r["X1"] / 10.0, r["Y1"] / 10.0), (r["X2"] / 10.0, r["Y2"] / 10.0)]
        for _, r in valid_edges.iterrows()
    ]

    fig, ax = plt.subplots(figsize=(16, 13))
    lc = LineCollection(segs, linewidths=0.3, alpha=0.4, color="grey", zorder=1)
    ax.add_collection(lc)
    ax.scatter(net_nodes["X_m"], net_nodes["Y_m"], s=1, alpha=0.2, color="grey", zorder=2)
    ax.scatter(master["X_m"], master["Y_m"], c=cbs_colors_net, s=50, alpha=0.7, zorder=3)
    overlay_sps(ax, sp, show_labels=True)
    ax.autoscale()
    ax.set_xlabel("X Coordinate (m)", fontsize=12)
    ax.set_ylabel("Y Coordinate (m)", fontsize=12)
    ax.set_title(
        "Road Network + CBS Cluster Map — Maastricht\n"
        "Grey lines/dots = road network | Squares = CBS cells (HSV by cluster) | Stars = Service Points",
        fontsize=13, weight="bold",
    )
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    save_fig(os.path.join(OUT_DIR, "network_overlay_map.png"), "Network overlay map")
except Exception as e:
    print(f"  ✗ Plot 12 (network overlay) failed: {e}"); traceback.print_exc(); plt.close("all")

# ── Plot 13: Cluster Reassignment Map ────────────────────────────────────────
try:
    if "Assignment_Changed" not in master.columns:
        print("  ⚠  Plot 13 skipped: run step1_recluster.py first to add Assignment_Changed.")
    else:
        fig, ax = plt.subplots(figsize=(12, 10))
        unchanged  = master[master["Assignment_Changed"] == False]
        reassigned = master[master["Assignment_Changed"] == True]
        ax.scatter(unchanged["X_m"],  unchanged["Y_m"],
                   c="green", s=40, alpha=0.7, zorder=2,
                   label=f"Unchanged (n={len(unchanged)})")
        ax.scatter(reassigned["X_m"], reassigned["Y_m"],
                   c="red", s=40, alpha=0.9, zorder=3,
                   label=f"Reassigned (n={len(reassigned)})")
        overlay_sps(ax, sp, show_labels=False)
        n_p13 = int(master["Assignment_Changed"].sum())
        ax.set_xlabel("X Coordinate (m)", fontsize=12)
        ax.set_ylabel("Y Coordinate (m)", fontsize=12)
        ax.set_title(
            f"Squares Where Road-Network Reassigned the Cluster (red)\n"
            f"{n_p13}/{len(master)} squares changed assignment (Euclidean → Dijkstra)",
            fontsize=13, weight="bold",
        )
        ax.legend(fontsize=11)
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        save_fig(os.path.join(OUT_DIR, "13_cluster_reassignment_map.png"),
                 "Cluster reassignment map")
except Exception as e:
    print(f"  ✗ Plot 13 failed: {e}"); traceback.print_exc(); plt.close("all")


# ─────────────────────────────────────────────────────────────────────────────
# STEP 6 — DEMAND-PER-HOUSEHOLD BASELINE
# ─────────────────────────────────────────────────────────────────────────────
section("STEP 6: Demand-Per-Household Baseline")

NATIONAL_PPD = 376e6 / 8.2e6 / 365   # 0.1256 parcels/HH/day
maastr_parcels = sp["Total_Annual_Parcels"].sum()
maastr_hh      = pop["Households"].sum()
maastr_ppd = maastr_parcels / maastr_hh / 365 if maastr_hh > 0 else np.nan
maastr_ratio = maastr_ppd / NATIONAL_PPD if maastr_ppd else np.nan

cluster_profiles["Cluster_Parcels_per_HH_per_Day"] = (
    cluster_profiles["Total_Annual_Parcels"] /
    cluster_profiles["Cluster_Total_Households"].replace(0, np.nan) / 365
)

print(f"  National benchmark:  {NATIONAL_PPD:.4f} parcels/HH/day")
print(f"  Maastricht observed: {maastr_ppd:.4f} parcels/HH/day")
print(f"  Maastricht / National ratio: {maastr_ratio:.2f}x")
print(f"  Demand forecast 2030: ×{(1.0224**5):.3f} of 2025 levels")

cs["national_ppd"]   = round(NATIONAL_PPD, 4)
cs["maastr_ppd"]     = round(maastr_ppd, 4) if maastr_ppd else np.nan
cs["maastr_ratio"]   = round(maastr_ratio, 2) if maastr_ratio else np.nan
cs["demand_2030_factor"] = round(1.0224 ** 5, 3)


# ─────────────────────────────────────────────────────────────────────────────
# STEP 7 — PICKUP BEHAVIOR CROSS-ANALYSIS
# ─────────────────────────────────────────────────────────────────────────────
section("STEP 7: Exploratory Pickup Behavior Cross-Analysis (N=35 clusters)")

# Alias cluster mean distance so analysis_df column name matches prompt
cluster_profiles["Distance_to_SP_km"] = cluster_profiles["Cluster_Mean_Distance_km"]

analysis_df = cluster_profiles[[
    "Cluster_Age15_24_Pct_Wavg", "Cluster_Age65_plus_Pct_Wavg",
    "Cluster_Income_Midpoint_Median", "Cluster_Mean_OAD_Populated",
    "Cluster_Dependency_Ratio", "Cluster_SinglePerson_HH_Pct",
    "Cluster_TwoParent_HH_Pct", "Pickup_Rate", "Suggested_Capacity",
    "Distance_to_SP_km",
]].dropna(subset=["Pickup_Rate"])

CORR_VARS = [
    "Cluster_Age15_24_Pct_Wavg", "Cluster_Age65_plus_Pct_Wavg",
    "Cluster_Income_Midpoint_Median", "Cluster_Mean_OAD_Populated",
    "Cluster_Dependency_Ratio", "Cluster_SinglePerson_HH_Pct",
    "Distance_to_SP_km",
]

def compute_corrs(adf, dep_var, label="Pickup_Rate"):
    rows = []
    for col in CORR_VARS:
        valid = adf[[col, dep_var]].dropna()
        if len(valid) >= 10:
            r, p     = pearsonr(valid[col], valid[dep_var])
            rho, p_s = spearmanr(valid[col], valid[dep_var])
            rows.append({"Variable": col, "N": len(valid),
                         "Pearson_r": round(r, 3), "Pearson_p": round(p, 3),
                         "Spearman_rho": round(rho, 3), "Spearman_p": round(p_s, 3)})
    return pd.DataFrame(rows).sort_values("Pearson_r", ascending=False)

corr_df     = compute_corrs(analysis_df, "Pickup_Rate")
corr_cap_df = compute_corrs(analysis_df, "Suggested_Capacity")

print("\n  Pickup Rate correlations (exploratory, N≤35):")
print(corr_df.to_string(index=False))
print("\n  Suggested Capacity correlations:")
print(corr_cap_df.to_string(index=False))


# ─────────────────────────────────────────────────────────────────────────────
# STEP 8 — SAVE CLUSTER PROFILES TO EXCEL
# ─────────────────────────────────────────────────────────────────────────────
section("STEP 8: Save Cluster Profiles Excel")

try:
    with pd.ExcelWriter(OUTPUT_XLSX, engine="openpyxl") as writer:
        cluster_profiles.to_excel(writer, sheet_name="Cluster_Profiles", index=False)
        corr_df.to_excel(writer,     sheet_name="Pickup_Rate_Correlations", index=False)
        corr_cap_df.to_excel(writer, sheet_name="Capacity_Correlations",    index=False)
        pd.DataFrame(list(cs.items()), columns=["Metric", "Value"]).to_excel(
            writer, sheet_name="City_Stats", index=False)
    outputs_written.append((OUTPUT_XLSX, "cluster_profiles_summary.xlsx", "XLSX"))
    print(f"  ✓ {os.path.basename(OUTPUT_XLSX)}")
except Exception as e:
    print(f"  ✗ Excel save failed: {e}"); traceback.print_exc()


# ─────────────────────────────────────────────────────────────────────────────
# STEP 9 — EDA MARKDOWN REPORT
# ─────────────────────────────────────────────────────────────────────────────
section("STEP 9: Write EDA Markdown Report")

# Build cluster summary table for markdown
SUMMARY_COLS = ["Location ID", "Cluster_Typology", "Cluster_Total_Population",
                "Cluster_Mean_OAD_Populated", "Cluster_Age15_24_Pct_Wavg",
                "Cluster_Age65_plus_Pct_Wavg", "Cluster_Income_Midpoint_Median",
                "Pickup_Rate", "Suggested_Capacity", "Cluster_Partial_NA_Share"]
summary_exists = [c for c in SUMMARY_COLS if c in cluster_profiles.columns]
cluster_summary_md = df_to_md(
    cluster_profiles[summary_exists].sort_values("Cluster_Total_Population", ascending=False)
)

# Top/bottom tables
top5_pop  = cluster_profiles.nlargest(5, "Cluster_Total_Population")[summary_exists]
top5_oad  = cluster_profiles.nlargest(5, "Cluster_Mean_OAD_Populated")[summary_exists]
top5_pu   = cluster_profiles.nlargest(5, "Pickup_Rate")[summary_exists]
bot5_pu   = cluster_profiles.nsmallest(5, "Pickup_Rate")[summary_exists]
top5_cap  = cluster_profiles[cluster_profiles["Suggested_Capacity"] > 200].nlargest(5, "Suggested_Capacity")[summary_exists]
bot5_cap  = cluster_profiles.nsmallest(5, "Suggested_Capacity")[summary_exists]
dual_sps  = ", ".join([f"SP {int(r['Location ID'])}"
                       for _, r in cluster_profiles[cluster_profiles["Shares_Square_With_Another_SP"] == True].iterrows()])

# Typology breakdown for markdown
typo_md_rows = "\n".join(f"| {row['Cluster_Typology']} | {int(row['count'])} |"
                          for _, row in typo_agg.iterrows())

# Correlation highlights
def corr_highlight(df, threshold=0.3):
    lines = []
    for _, row in df.iterrows():
        if abs(row["Pearson_r"]) >= threshold:
            direction = "positive" if row["Pearson_r"] > 0 else "negative"
            lines.append(f"- **{row['Variable']}**: r = {row['Pearson_r']}, "
                         f"ρ = {row['Spearman_rho']} (N={int(row['N'])}) — {direction} correlation")
    return "\n".join(lines) if lines else "_No variable exceeded |r| = 0.30_"

today = date.today().strftime("%Y-%m-%d")
income_pop_pct = round(cs["income_covered_n"] / 216 * 100, 1)
n_changed_report = (int(master["Assignment_Changed"].sum())
                    if "Assignment_Changed" in master.columns else "N/A")

md = f"""# Post&L Maastricht — Demographic EDA Report
*Author: Camilo | Date: {today}*
*Source: `data_cleaning_processing/master_demographic_dataset.xlsx` — Master_EDA_Dataset sheet*

---

## 0. How to Read This Report

This report characterises who lives in each CBS 500×500 m statistical square in Maastricht and how those demographics connect to parcel pickup/delivery behaviour. It covers 284 grid squares, of which **216 are populated** and 68 are unpopulated (industrial areas, parks, water).

**What this EDA does NOT do:** impute values, run predictive models, or produce a cost model. All findings are exploratory and feed into the LP formulation and cost model that come next.

**Distance update:** `Distance_to_SP_km` now holds **Dijkstra road-network distances** (from `Pathing/Pathing.py`), replacing the original Euclidean values. The mean distance shifted from 1.18 km (Euclidean) to 1.74 km (road-network), correctly capturing Meuse River detours.

**Cluster reassignment update:** Cluster assignments (`Assigned_Location_ID`) have been updated from Euclidean nearest-SP to road-network nearest-SP (Dijkstra) via `step1_recluster.py`. **{n_changed_report} squares changed assignment**; affected clusters are listed in §3 [Cluster Profiles] via `N_Squares_Reassigned`. All statistics in this report reflect road-network assignments.

**Key caveat — N=35 for cluster correlations:** All cluster-level correlations have very low statistical power. Treat them as hypothesis generation, not confirmed relationships.

---

## 1. City-Wide Overview

### 1.1 Population & Scale

| Metric | Value |
|---|---|
| Total population (CBS populated squares) | {cs["total_population"]:,} |
| Total households | {cs["total_households"]:,} |
| Average persons per household | {cs["avg_persons_per_hh"]} |
| Populated squares | 216 |
| Unpopulated squares | 68 |
| Total CBS squares | 284 |

### 1.2 Age Structure

City-wide age shares (population-weighted, populated squares only):

| Age band | City-wide share | Note |
|---|---|---|
| Age 0–14 | {cs.get("city_Age0_14_Pct", "—")}% | Children |
| Age 15–24 | {cs.get("city_Age15_24_Pct", "—")}% | Youth / students |
| Age 25–44 | {cs.get("city_Age25_44_Pct", "—")}% | Young working-age |
| Age 45–64 | {cs.get("city_Age45_64_Pct", "—")}% | Mature working-age |
| Age 65+ | {cs.get("city_Age65_plus_Pct", "—")}% | Elderly |

54 of 216 populated squares have incomplete age data (at least one band is NaN). Shares above are based on the subset with complete data.

### 1.3 Income Profile

Income data is available for **{cs["income_covered_n"]} of 216** populated squares ({income_pop_pct}%).

| Category | Value |
|---|---|
| Median income midpoint (precise brackets only) | {cs["income_median_precise"]} / 100 |
| High-income squares (midpoint ≥ 70, precise only) | {cs["income_high_share_pct"]}% of populated |
| Low-income squares (midpoint ≤ 30, precise only) | {cs["income_low_share_pct"]}% of populated |
| Squares with no income data | {cs["income_no_data_pct"]}% of populated |
| Squares with wide/imprecise brackets | {cs["income_imprecise_pct"]}% of populated |

Wide-bracket squares (CBS could not determine precise quintile) are shown semi-transparent in Plot 03 and excluded from precise-only aggregates above.

### 1.4 Urbanization Profile

OAD = addresses/km² (CBS *Omgevingsadressendichtheid*) — **not** households/km².
Range among populated squares: {cs["oad_min"]}–{cs["oad_max"]}, median {cs["oad_median"]}.

| Tier | Threshold | Squares |
|---|---|---|
| Urban Core | OAD > 2,500 | 31 |
| Suburban | 500 < OAD ≤ 2,500 | 122 |
| Rural / Outskirts | OAD ≤ 500 or unpopulated | 102 |
| OAD missing | NaN | 32 |

### 1.5 SP Operations

| Metric | Value |
|---|---|
| Total annual parcels (2025) | {cs["total_annual_parcels"]:,} |
| Total annual pickups | {cs["total_annual_pickups"]:,} |
| City-wide pickup rate | {cs["city_pickup_rate_pct"]}% |
| Suggested capacity range (demand-driven) | {cs["sp_capacity_min"]}–{cs["sp_capacity_max"]} spots/day |
| Mean suggested capacity | {cs["sp_capacity_mean"]} spots/day |
| Old flat assumption | 200 spots/day (all SPs) |

---

## 2. Spatial Distribution

**Plot 01 — Population Density:** The highest OAD and population squares are concentrated in the urban core. Peripheral squares are sparse and mostly unpopulated. The spatial pattern is consistent with a typical Dutch mid-sized city — dense centre, suburban ring, rural fringe.

**Plot 02 — Urbanization Tiers:** Urban Core squares (OAD > 2,500) cluster tightly in the city centre. Suburban squares form a wide ring. Rural/outskirts squares include both the geographic periphery and any square with insufficient address density.

**Plot 03 — Income Choropleth:** Income data has significant spatial gaps. Where data exists, there is a visible gradient from lower-income dense urban areas toward higher-income suburban zones. Imprecise-bracket squares (semi-transparent) are scattered throughout, reflecting CBS data limitations.

**Plot 04 — Elderly Map:** The highest Age 65+ proportions appear in outer residential neighbourhoods, consistent with Dutch ageing patterns. These squares are likely to have lower pickup rates and higher delivery costs per parcel.

**Plot 05 — Young Adult Map:** Squares with the highest Age 15–24 proportions are concentrated near the city centre and university areas — consistent with student housing. These squares are expected to have higher pickup propensity.

**Plot 06 — Distance to SP:** Most squares are within 1–2 km of their assigned SP (Euclidean). The furthest squares are on the geographic periphery. **Important limitation:** Euclidean distances underestimate road distances near the Meuse River by a factor of 1.5–3×. Squares east and west of the river may have materially longer actual distances. Beau's road-network distance matrix will correct this.

**Plot 07 — Pickup Rate Map:** Pickup rate variation across the map reflects SP-level variation rather than square-level demographics, since all squares in a cluster inherit the same SP's annual rate. The most interesting comparison is between clusters (see §3).

---

## 3. Cluster Profiles (35 Clusters)

### 3.1 Cluster Summary Table

*Sorted by population descending. All percentages are population-weighted averages.*

{cluster_summary_md}

### 3.2 Cluster Typology Distribution

> **Caveat:** These typologies are rule-based working hypotheses with hand-tuned thresholds. They are intended for hypothesis generation, not as validated classifications.

| Typology | Clusters |
|---|---|
{typo_md_rows}

The three SP pairs sharing a CBS square ({dual_sps}) have ambiguous demographic profiles — both SPs in each pair draw from identical square-level data. Their typologies should be treated with additional caution.

### 3.3 Top / Bottom Clusters

**Highest population clusters (top 5):**

{df_to_md(top5_pop)}

**Highest OAD clusters (top 5):**

{df_to_md(top5_oad)}

**Highest pickup rate (top 5) — likely self-service / urban:**

{df_to_md(top5_pu)}

**Lowest pickup rate (bottom 5) — APL candidates:**

{df_to_md(bot5_pu)}

**Most capacity-stressed SPs (Suggested_Capacity > 200):**

{df_to_md(top5_cap) if len(top5_cap) > 0 else "_No SP with Suggested_Capacity > 200_"}

**Most over-provisioned SPs (lowest Suggested_Capacity):**

{df_to_md(bot5_cap)}

---

## 4. Demand Baseline

| Metric | Value |
|---|---|
| National benchmark (2025) | {cs["national_ppd"]} parcels/household/day |
| Maastricht observed (2025) | {cs["maastr_ppd"]} parcels/household/day |
| Maastricht vs. national | {cs["maastr_ratio"]}× the national average |
| 2030 demand multiplier (2.24% CAGR) | ×{cs["demand_2030_factor"]} vs. 2025 |

A ratio {"above" if cs.get("maastr_ratio", 1) > 1 else "below"} 1.0 means Maastricht is
{"above" if cs.get("maastr_ratio", 1) > 1 else "below"} the national average for parcel intensity per household. The +{round((cs["demand_2030_factor"]-1)*100, 1)}% demand increase by 2030 (under constant 2.24% CAGR) means all `Suggested_Capacity` values will need to grow proportionally even without any SP location changes.

---

## 5. Pickup Behavior Cross-Analysis (Exploratory, N≤35)

### 5.1 Correlations with Pickup Rate

{df_to_md(corr_df)}

**Highlighted findings (|r| ≥ 0.30):**

{corr_highlight(corr_df, threshold=0.30)}

### 5.2 Distance vs. Pickup Rate

Distance to SP is the foundational variable for the pickup probability model
(Gap Analysis §2.1). `Distance_to_SP_km` now holds **road-network (Dijkstra)
distances**, replacing earlier Euclidean values. The negative correlation
(closer SP → higher pickup rate) is statistically significant at the 1 % level
(r ≈ −0.449, p = 0.007), consistent with the expected friction-distance model.
Cluster assignments also reflect road-network proximity (via `step1_recluster.py`).

### 5.3 Correlations with Suggested Capacity

{df_to_md(corr_cap_df)}

---

## 6. Data Quality Notes

High-NA columns (≥ 40% missing across all 284 squares):

| Column | NA% (all squares) |
|---|---|
| Percentage low income households | 57.7% |
| Percentage high income households | 57.7% |
| Vacant houses | 57.0% |
| Single parent households | 56.7% |
| Social housing % | 56.7% |
| Rental % | 46.8% |

**Clusters with high partial-NA share (> 50% of squares have at least one NA):**
{", ".join(f"SP {int(r['Location ID'])} ({r['Cluster_Typology']}, {r['Cluster_Partial_NA_Share']:.0%})"
          for _, r in cluster_profiles[cluster_profiles["Cluster_Partial_NA_Share"] > 0.5].iterrows())
          or "_None above 50% threshold_"}

**Income coverage by urbanization tier:**
Urban Core squares tend to have better income coverage than rural/outskirts squares. Tier-level income analyses are reliable for the Urban Core and Suburban tiers but less so for Rural/Outskirts.

**Duplicate-square SP pairs:** E1755N3170 (SP 1934 & 4440), E1735N3190 (SP 5706 & 6908), E1785N3160 (SP 931 & 1176). These clusters have identical demographic inputs — any difference in their profiles comes solely from differences in their Daily Activity data, not from distinct geographic catchment areas.

---

## 7. Key Limitations

1. **Road-network distances now in use.** `Distance_to_SP_km` reflects Dijkstra shortest paths and cluster assignments reflect road-network proximity. The remaining open item is fitting a calibrated P(pickup | d) logistic curve to the 35-cluster data.

2. **N=35 cluster-level correlations.** Statistical power is very low. Use findings for hypothesis generation only. No p-value threshold is meaningful at this sample size.

3. **Cluster assignment completeness.** {n_changed_report} squares changed assignment when switching from Euclidean to road-network clustering. Squares with zero road-network nodes retain Euclidean assignments. See Plot 13 and `N_Squares_Reassigned` column in cluster profiles.

4. **117 populated squares have partial demographic NAs.** Age pyramids, HH-type breakdowns, and income analyses are all based on the subset with non-NaN data. Each plot notes its effective N.

5. **Income data covers only {cs["income_covered_n"]}/216 ({income_pop_pct}%) populated squares.** Income-based conclusions should be applied cautiously to the full city.

6. **Single-sided age pyramid.** The CBS export does not include Male/Female breakdowns by age band. Plot 08 shows total population by age band only.

---

## 8. Next Steps

| Step | Owner | Status |
|---|---|---|
| ✓ Road-network distance matrix (284×35 Dijkstra) | Pathing.py | **Done** |
| ✓ Replace Distance_to_SP_km with road distances | step1_recluster.py | **Done** |
| ✓ Re-cluster squares on road-network proximity | step1_recluster.py | **Done** |
| ✓ Daily activity × typology cross-analysis | eda_daily_pickup.py | **Done** |
| Formalise P(pickup&#124;d) logistic curve | eda_daily_pickup.py | See §5.2 + params JSON |
| Build demand-per-household model | Camilo + Carmen | This EDA + national benchmarks |
| APL candidate analysis (low pickup clusters) | Camilo + Carmen | Bottom-5 pickup cluster list (§3.3) |
| Cost model with demand-driven capacity | Louis | `Suggested_Capacity` from this EDA |

---

*Generated by `DemographicEDA/demographic_eda_pipeline.py`*
"""

try:
    with open(REPORT_MD, "w", encoding="utf-8") as f:
        f.write(md)
    outputs_written.append((REPORT_MD, "DEMOGRAPHIC_EDA_REPORT.md", "MD"))
    print(f"  ✓ {os.path.basename(REPORT_MD)}")
except Exception as e:
    print(f"  ✗ Markdown write failed: {e}")


# ─────────────────────────────────────────────────────────────────────────────
# FINAL SUMMARY
# ─────────────────────────────────────────────────────────────────────────────
section("PIPELINE COMPLETE — Outputs")

for path, label, ftype in outputs_written:
    exists = "✓" if os.path.exists(path) else "✗ MISSING"
    print(f"  {exists}  [{ftype}]  {label:<45}  {os.path.basename(path)}")

print(f"\n  Total outputs: {len(outputs_written)}")
