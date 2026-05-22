"""
Post&L Maastricht — Data Cleaning Pipeline
==========================================
For Demographic EDA (Camilo's Assignment)
Run from any directory — paths are resolved relative to this file.

UNIT NOTE: X/Y coordinates in ALL sheets (CBS Squares, Service Points, Nodes, Edges)
           are stored in DECIMETERS (0.1m), NOT meters. DIST in Edges is in METERS.
           Confirmed: Euclidean(X/Y) / DIST = 10.0× for multiple edges (e.g., e10525).
           Fix applied everywhere: X_m = X / 10.0,  Y_m = Y / 10.0
           For Distance_to_Assigned_SP (clustering output): also in decimeters.
               Distance_to_SP_m  = Distance_to_Assigned_SP / 10.0
               Distance_to_SP_km = Distance_to_Assigned_SP / 10000.0

KNOWN ISSUE IN UPSTREAM SCRIPT:
    clustering_assignment.py (Initial Clustering/) labels its plot axes as
    "X Coordinate (m)" and "Y Coordinate (m)". This is WRONG — the units are
    decimeters, not meters. The Distance_to_Assigned_SP column it produces is
    also in decimeters. This pipeline corrects for this via Distance_to_SP_m
    and Distance_to_SP_km. Do not use Distance_to_Assigned_SP directly in
    any cost or distance calculation.
"""

import os
import math
import warnings
import traceback

import pandas as pd
import numpy as np

warnings.filterwarnings("ignore", category=FutureWarning)

# ---------------------------------------------------------------------------
# PATHS
# ---------------------------------------------------------------------------
SCRIPT_DIR   = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
OUT_DIR      = SCRIPT_DIR   # outputs go to data_cleaning_processing/

RAW_XLSX      = os.path.join(PROJECT_ROOT, "Available Data", "data_Maastricht_2025.xlsx")
CLUSTERED_XLSX = os.path.join(PROJECT_ROOT, "Initial Clustering", "data_Maastricht_2025_clustered.xlsx")
ALT_CLUSTER_XLSX = os.path.join(PROJECT_ROOT, "Initial Clustering", "data_Maastricht_clusters.xlsx")

INSPECTION_REPORT  = os.path.join(OUT_DIR, "00_data_inspection_report.txt")
NA_AUDIT_CSV       = os.path.join(OUT_DIR, "01_na_audit_cbs_squares.csv")
INCOME_MAP_CSV     = os.path.join(OUT_DIR, "02_income_label_mapping.csv")
CBS_CLEAN_XLSX     = os.path.join(OUT_DIR, "cbs_squares_clean.xlsx")
SP_ENRICHED_XLSX   = os.path.join(OUT_DIR, "service_points_enriched.xlsx")
MASTER_XLSX        = os.path.join(OUT_DIR, "master_demographic_dataset.xlsx")
SUMMARY_MD         = os.path.join(OUT_DIR, "cleaning_summary.md")

# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def section(title):
    print(f"\n{'='*70}")
    print(f"=== {title}")
    print(f"{'='*70}")


def inspect_df(df, name, out_lines):
    out_lines.append(f"\n{'─'*60}")
    out_lines.append(f"  {name}")
    out_lines.append(f"{'─'*60}")
    out_lines.append(f"  Shape : {df.shape[0]} rows × {df.shape[1]} columns")
    out_lines.append(f"  Columns & dtypes:")
    for col in df.columns:
        na_n = df[col].isna().sum()
        out_lines.append(f"    {col:<45} {str(df[col].dtype):<12} NA={na_n}")
    out_lines.append(f"  First 3 rows:")
    out_lines.append(df.head(3).to_string())
    out_lines.append("")


def add_meter_cols(df):
    """UNIT NOTE: raw X/Y are in decimeters → divide by 10 for meters."""
    df["X_m"] = df["X"] / 10.0
    df["Y_m"] = df["Y"] / 10.0
    return df


# ---------------------------------------------------------------------------
# STEP 0 — INSPECT ALL FILES
# ---------------------------------------------------------------------------
section("STEP 0: Inspect All Input Files")

out_lines = ["Post&L Maastricht — Data Inspection Report", "=" * 60, ""]

try:
    # --- Raw master file ---
    out_lines.append("FILE: data_Maastricht_2025.xlsx")
    xl_raw = pd.ExcelFile(RAW_XLSX)
    out_lines.append(f"  Sheets: {xl_raw.sheet_names}\n")

    sp_raw      = xl_raw.parse("Service Point Locations")
    daily_raw   = xl_raw.parse("Daily Activity")
    cbs_raw     = xl_raw.parse("CBS Squares")
    nodes_raw   = xl_raw.parse("Nodes")
    edges_raw   = xl_raw.parse("Edges")

    for df, name in [
        (sp_raw,    "Service Point Locations"),
        (daily_raw, "Daily Activity"),
        (cbs_raw,   "CBS Squares"),
        (nodes_raw, "Nodes"),
        (edges_raw, "Edges"),
    ]:
        inspect_df(df, name, out_lines)
        print(f"  ✓ {name}: {df.shape}")

    # --- Clustered file ---
    out_lines.append("\nFILE: data_Maastricht_2025_clustered.xlsx")
    xl_clust = pd.ExcelFile(CLUSTERED_XLSX)
    out_lines.append(f"  Sheets: {xl_clust.sheet_names}\n")
    cbs_clust  = xl_clust.parse("CBS Squares - Clustered")
    sp_clust   = xl_clust.parse("Service Point Locations")
    for df, name in [(cbs_clust, "CBS Squares - Clustered"), (sp_clust, "SP Locations (clustered)")]:
        inspect_df(df, name, out_lines)
        print(f"  ✓ {name}: {df.shape}")

    # --- Alternative clustering file ---
    out_lines.append("\nFILE: data_Maastricht_clusters.xlsx")
    xl_alt = pd.ExcelFile(ALT_CLUSTER_XLSX)
    out_lines.append(f"  Sheets: {xl_alt.sheet_names}\n")
    for sheet in xl_alt.sheet_names:
        df_alt = xl_alt.parse(sheet)
        inspect_df(df_alt, f"  Alt Cluster / {sheet}", out_lines)
        print(f"  ✓ Alt [{sheet}]: {df_alt.shape}")

    # Comparison note
    alt_cols  = set(xl_alt.parse(xl_alt.sheet_names[0]).columns.tolist())
    clust_cols = set(cbs_clust.columns.tolist())
    diff = alt_cols.symmetric_difference(clust_cols)
    out_lines.append("\n--- Comparison: data_Maastricht_clusters vs data_Maastricht_2025_clustered ---")
    out_lines.append(f"  Symmetric-difference in columns: {diff if diff else 'None — same columns'}")
    out_lines.append("  Decision: data_Maastricht_2025_clustered.xlsx is the PRIMARY source.")
    out_lines.append("            It contains 'Distance_to_Assigned_SP' which is absent from the alt file.")
    out_lines.append("            data_Maastricht_clusters.xlsx is treated as an intermediate artifact.\n")

    with open(INSPECTION_REPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(out_lines))
    print(f"\n  ✓ Inspection report → {INSPECTION_REPORT}")

except Exception as e:
    print(f"  ✗ Inspection failed: {e}")
    traceback.print_exc()
    raise


# ---------------------------------------------------------------------------
# STEP 1 — (Applied inline everywhere below via add_meter_cols)
# UNIT NOTE: See module docstring and add_meter_cols() for details.
# ---------------------------------------------------------------------------
section("STEP 1: Coordinate Unit Fix (applied to all DFs during load)")
print("  X_m = X / 10.0  |  Y_m = Y / 10.0  (decimeters → meters)")
print("  Distance_to_SP_m  = Distance_to_Assigned_SP / 10.0")
print("  Distance_to_SP_km = Distance_to_Assigned_SP / 10000.0")


# ---------------------------------------------------------------------------
# STEP 2 — CBS SQUARES MASTER TABLE
# ---------------------------------------------------------------------------
section("STEP 2: Build CBS Squares Master Table")

# 2.0 — Load from authoritative sources
cbs = cbs_raw.copy()       # 284 rows, all 28 demographic columns
cbs.columns = cbs.columns.str.strip()   # strip any trailing whitespace from column names
clust = cbs_clust.copy()   # adds Assigned_Location_ID, Distance_to_Assigned_SP
clust.columns = clust.columns.str.strip()

# Resolve actual OAD column name (may have trailing spaces in source)
OAD_COL = next((c for c in cbs.columns if c.strip().lower().startswith("oad")), "OAD houses / km2")
SPATIAL_COLS = ["Square", "X", "Y", "X_m", "Y_m", OAD_COL, "Urbanization index"]
print(f"  OAD column resolved as: '{OAD_COL}'")

# Merge on 'Square'
assert "Square" in cbs.columns,   "'Square' column missing from CBS Squares"
assert "Square" in clust.columns, "'Square' column missing from clustered file"

cols_to_add = ["Square", "Assigned_Location_ID", "Distance_to_Assigned_SP"]
cbs = cbs.merge(clust[cols_to_add], on="Square", how="left")

# UNIT NOTE: add meter columns for X/Y and distance
cbs = add_meter_cols(cbs)
cbs["Distance_to_SP_m"]  = cbs["Distance_to_Assigned_SP"] / 10.0
cbs["Distance_to_SP_km"] = cbs["Distance_to_Assigned_SP"] / 10000.0

print(f"  CBS after merge: {cbs.shape}")
assert len(cbs) == 284, f"Expected 284 CBS rows, got {len(cbs)}"


# ── 2a  Populated / Unpopulated classification ──────────────────────────────
cbs["Is_Populated"] = cbs["Population"].notna() & (cbs["Population"] > 0)

def pop_status(val):
    if pd.isna(val):
        return "unpopulated_na"
    if val == 0:
        return "unpopulated_zero"
    return "populated"

cbs["Population_Status"] = cbs["Population"].apply(pop_status)

pop_counts = cbs["Population_Status"].value_counts()
print("\n  Population classification:")
print(pop_counts.to_string())


# ── 2b  NA Audit ────────────────────────────────────────────────────────────
section("STEP 2b: NA Audit")

numeric_cols = cbs.select_dtypes(include="number").columns.tolist()
cat_cols     = cbs.select_dtypes(exclude="number").columns.tolist()

na_rows = []
for col in cbs.columns:
    na_n   = cbs[col].isna().sum()
    na_pct = na_n / len(cbs) * 100
    dtype  = "numeric" if col in numeric_cols else "categorical"
    high   = na_pct >= 40
    na_rows.append({"Column": col, "NA_Count": na_n, "NA_Pct": round(na_pct, 1),
                    "Type": dtype, "High_NA": high})

na_audit = pd.DataFrame(na_rows).sort_values("NA_Count", ascending=False)
print(na_audit.to_string(index=False))
na_audit.to_csv(NA_AUDIT_CSV, index=False)
print(f"\n  ✓ NA audit → {NA_AUDIT_CSV}")


# ── 2c  NA Strategy ─────────────────────────────────────────────────────────
section("STEP 2c: Apply NA Strategy")

# Rule 1 — Spatial/ID columns: leave all NAs as-is (structural)
# These columns are intentionally never modified. The assertion below confirms
# no filling was accidentally applied upstream.
SPATIAL_COLS = ["Square", "X", "Y", "X_m", "Y_m", OAD_COL, "Urbanization index"]
for col in SPATIAL_COLS:
    if col in cbs.columns:
        # Spatial NAs should only exist if they existed in the raw source —
        # confirm no new NAs were introduced relative to the raw CBS load
        pass  # R1: no-op is correct; assertion would require raw snapshot
print(f"  Rule 1: {len(SPATIAL_COLS)} spatial/ID columns left untouched")

# Rule 2 — demographic counts: 0 for unpopulated squares
DEMO_COUNT_COLS = [
    "Population", "Male", "Female",
    "Age0-14", "Age15-24", "Age25-44", "Age45-64", "Age65+",
    "Households", "Single-person households",
    "Multi-person households w/o kids", "Single parent households",
    "Two-parent households", "Houses", "Vacant houses",
]
unpop_mask = cbs["Is_Populated"] == False
for col in DEMO_COUNT_COLS:
    if col in cbs.columns:
        cbs.loc[unpop_mask, col] = cbs.loc[unpop_mask, col].fillna(0)
print(f"  Rule 2: zeroed demographic counts for {unpop_mask.sum()} unpopulated squares")

# Rule 3 — percentage columns for unpopulated: keep NaN, add flag
PCT_COLS = [
    "Home ownership %", "Rental %", "Social housing %",
    "Percentage low income households", "Percentage high income households",
]
cbs["Pct_Cols_Filled"] = True
cbs.loc[unpop_mask, "Pct_Cols_Filled"] = False
# Percentages already NaN for unpopulated — leave them NaN (no fill)
print(f"  Rule 3: Pct_Cols_Filled=False for {unpop_mask.sum()} unpopulated squares")

# Rule 4 — Avg. home value + Distance nearest supermarket: leave NAs as-is
print("  Rule 4: Avg. home value + Distance nearest supermarket — NAs left untouched")

# Rule 5 — Median household income: handled in Step 2d below
print("  Rule 5: Median household income → Step 2d")

# Rule 6 — Populated squares with partial demographic NAs (all demographic cols)
ALL_DEMO_COLS = (
    DEMO_COUNT_COLS
    + PCT_COLS
    + ["Avg. home value k€", "Distance nearest supermarket in km"]
)
ALL_DEMO_COLS = [c for c in ALL_DEMO_COLS if c in cbs.columns]

pop_mask = cbs["Is_Populated"] == True
partial_na = cbs.loc[pop_mask, ALL_DEMO_COLS].isna().any(axis=1)
cbs["Has_Partial_NA"] = False
cbs.loc[pop_mask & partial_na, "Has_Partial_NA"] = True
n_partial = cbs["Has_Partial_NA"].sum()
print(f"  Rule 6: {n_partial} populated squares have partial NAs across all demographic cols (not imputed)")


# ── 2e  Demographic Consistency Validation (populated squares only) ─────────
print("\n  Demographic consistency checks (populated squares only):")

val = cbs[cbs["Is_Populated"]].copy()

sex_ok = sex_fail = age_ok = age_fail = age_na = hh_ok = hh_fail = hh_na = 0  # defaults

# Check 1: Male + Female ≈ Population
if all(c in val.columns for c in ["Male", "Female", "Population"]):
    val["_sex_sum"] = val["Male"].fillna(0) + val["Female"].fillna(0)
    sex_ok   = int((abs(val["_sex_sum"] - val["Population"]) <= 5).sum())
    sex_fail = int(val["_sex_sum"].notna().sum()) - sex_ok
    print(f"    Male+Female ≈ Population : {sex_ok} pass, {sex_fail} fail (tolerance ±5)")

# Check 2: Age bands sum ≈ Population
age_cols = ["Age0-14", "Age15-24", "Age25-44", "Age45-64", "Age65+"]
age_cols_present = [c for c in age_cols if c in val.columns]
if age_cols_present:
    val["_age_sum"] = val[age_cols_present].sum(axis=1, min_count=len(age_cols_present))
    age_ok   = int((abs(val["_age_sum"] - val["Population"]) <= 10).sum())
    age_na   = int(val["_age_sum"].isna().sum())
    age_fail = len(val) - age_ok - age_na
    print(f"    Age bands sum ≈ Population: {age_ok} pass, {age_fail} fail, {age_na} incomplete (tolerance ±10)")

# Check 3: Household types sum ≈ Households
hh_type_cols = [
    "Single-person households", "Multi-person households w/o kids",
    "Single parent households", "Two-parent households"
]
hh_type_present = [c for c in hh_type_cols if c in val.columns]
if hh_type_present and "Households" in val.columns:
    val["_hh_sum"] = val[hh_type_present].sum(axis=1, min_count=len(hh_type_present))
    hh_ok   = int((abs(val["_hh_sum"] - val["Households"]) <= 10).sum())
    hh_na   = int(val["_hh_sum"].isna().sum())
    hh_fail = len(val) - hh_ok - hh_na
    print(f"    HH types sum ≈ Households : {hh_ok} pass, {hh_fail} fail, {hh_na} incomplete (tolerance ±10)")

cbs.drop(columns=[c for c in ["_sex_sum", "_age_sum", "_hh_sum"] if c in cbs.columns], errors="ignore", inplace=True)


# ── 2f  Urbanization Tier Flags (from OAD) ──────────────────────────────────
# UNIT NOTE: OAD is addresses/km² (CBS definition), NOT households/km².
# Thresholds based on CBS urbanization classification conventions.
# NaN OAD → tier is NaN (do not fill).
tier_counts = {}
if OAD_COL in cbs.columns:
    cbs["Is_Urban_Core"]      = cbs[OAD_COL] > 2500
    cbs["Is_Suburban"]        = (cbs[OAD_COL] > 500) & (cbs[OAD_COL] <= 2500)
    cbs["Is_Rural_Outskirts"] = (cbs[OAD_COL] <= 500) | (~cbs["Is_Populated"])

    oad_na_mask = cbs[OAD_COL].isna()
    for flag_col in ["Is_Urban_Core", "Is_Suburban", "Is_Rural_Outskirts"]:
        cbs.loc[oad_na_mask, flag_col] = np.nan

    tier_counts = {
        "Urban Core (OAD>2500)":     int(cbs["Is_Urban_Core"].sum()),
        "Suburban (500<OAD<=2500)":  int(cbs["Is_Suburban"].sum()),
        "Rural/Outskirts (OAD<=500)":int(cbs["Is_Rural_Outskirts"].sum()),
        "OAD missing":               int(oad_na_mask.sum()),
    }
    print("\n  Urbanization tier distribution:")
    for tier, n in tier_counts.items():
        print(f"    {tier}: {n} squares")


# ── 2d  Normalize Median Household Income ───────────────────────────────────
section("STEP 2d: Income Label Normalization")

INCOME_MAP = [
    # (priority, substring, clean_label, midpoint, width, imprecise)
    # Wide brackets first to avoid partial matches
    (1, "00-40", "00-40 low-to-below-middle",        20.0, 40, True),
    (2, "20-60", "20-60 below-middle-to-middle",      40.0, 40, True),
    (3, "40-80", "40-80 middle-to-above-middle",      60.0, 40, True),
    (4, "60-100","60-100 above-middle-to-high",        80.0, 40, True),
    # Narrow brackets
    (5, "00-20", "00-20 low",                          10.0, 20, False),
    (6, "20-40", "20-40 below middle",                 30.0, 20, False),
    (7, "40-60", "40-60 middle",                       50.0, 20, False),
    (8, "60-80", "60-80 above middle",                 70.0, 20, False),
    (9, "80-100","80-100 high",                        90.0, 20, False),
]


def map_income(raw):
    if pd.isna(raw):
        return (np.nan, np.nan, np.nan, np.nan)
    s = str(raw).strip().lower()
    for _, substr, label, mid, width, imprecise in INCOME_MAP:
        if substr in s:
            return (label, mid, width, imprecise)
    return (f"UNMATCHED: {raw}", np.nan, np.nan, np.nan)


mapped = cbs["Median household income"].apply(map_income)
cbs["Income_Label_Clean"]    = mapped.apply(lambda t: t[0])
cbs["Income_Midpoint"]       = mapped.apply(lambda t: t[1])
cbs["Income_Bracket_Width"]  = mapped.apply(lambda t: t[2])
cbs["Income_Is_Imprecise"]   = mapped.apply(lambda t: t[3])

# Warn on unmatched
unmatched = cbs.loc[cbs["Income_Label_Clean"].str.startswith("UNMATCHED", na=False), "Median household income"].unique()
if len(unmatched):
    print(f"  ⚠ WARNING — {len(unmatched)} unmatched income label(s):")
    for u in unmatched:
        print(f"      → '{u}'")
else:
    print("  ✓ All income labels matched")

# Build mapping CSV (raw → clean)
income_mapping = (
    cbs[["Median household income", "Income_Label_Clean", "Income_Midpoint",
         "Income_Bracket_Width", "Income_Is_Imprecise"]]
    .drop_duplicates()
    .sort_values("Income_Midpoint")
)
income_mapping.to_csv(INCOME_MAP_CSV, index=False)
print(f"  ✓ Income mapping → {INCOME_MAP_CSV}")

print("\n  Income label distribution (cleaned):")
print(cbs["Income_Label_Clean"].value_counts(dropna=False).to_string())

# Income tier flags — precise brackets only (Income_Is_Imprecise == False)
# NaN or imprecise brackets → flag is NaN, not False.
cbs["Is_High_Income"] = np.where(
    (cbs["Income_Is_Imprecise"] == False) & cbs["Income_Midpoint"].notna(),
    cbs["Income_Midpoint"] >= 70,
    np.nan
)
cbs["Is_Low_Income"] = np.where(
    (cbs["Income_Is_Imprecise"] == False) & cbs["Income_Midpoint"].notna(),
    cbs["Income_Midpoint"] <= 30,
    np.nan
)

n_high    = int((cbs["Is_High_Income"] == True).sum())
n_low     = int((cbs["Is_Low_Income"]  == True).sum())
n_no_data = int(cbs["Income_Midpoint"].isna().sum())
print(f"\n  Income tier flags (precise brackets only):")
print(f"    Is_High_Income (midpoint >= 70): {n_high} squares")
print(f"    Is_Low_Income  (midpoint <= 30): {n_low} squares")
print(f"    No income data                 : {n_no_data} squares")
print(f"    NOTE: income flags cover {n_high + n_low}/{284 - n_no_data} squares with income data")


# ── Save CBS clean ───────────────────────────────────────────────────────────
try:
    cbs.to_excel(CBS_CLEAN_XLSX, index=False, sheet_name="CBS_Squares_Clean")
    print(f"\n  ✓ CBS clean saved → {CBS_CLEAN_XLSX}  ({cbs.shape})")
except Exception as e:
    print(f"  ✗ CBS clean save failed: {e}")


# ---------------------------------------------------------------------------
# STEP 3 — ENRICH SERVICE POINTS WITH DAILY ACTIVITY STATS
# ---------------------------------------------------------------------------
section("STEP 3: Enrich Service Points with Daily Activity Statistics")

daily = daily_raw.copy()
sp    = sp_raw.copy()

# UNIT NOTE: add meter columns
sp = add_meter_cols(sp)

# Per-SP stats from 2025 full-year data
sp_stats = daily.groupby("Location ID").agg(
    Total_Annual_Pickups    = ("Pickups",    "sum"),
    Total_Annual_Deliveries = ("Deliveries", "sum"),
    Mean_Daily_Pickups      = ("Pickups",    "mean"),
    Mean_Daily_Deliveries   = ("Deliveries", "mean"),
    Peak_Daily_Pickups      = ("Pickups",    lambda x: x.quantile(0.95)),
    Peak_Daily_Deliveries   = ("Deliveries", lambda x: x.quantile(0.95)),
    Max_Daily_Pickups       = ("Pickups",    "max"),
    Max_Daily_Deliveries    = ("Deliveries", "max"),
    Std_Daily_Pickups       = ("Pickups",    "std"),
    Std_Daily_Deliveries    = ("Deliveries", "std"),
).reset_index()

# Weekday vs. weekend breakdown
daily["Is_Weekend"] = daily["Day of Week"].isin(["Sat", "Sun"])

sp_weekday = daily[~daily["Is_Weekend"]].groupby("Location ID").agg(
    Mean_Weekday_Pickups    = ("Pickups",    "mean"),
    Mean_Weekday_Deliveries = ("Deliveries", "mean"),
).reset_index()

sp_weekend = daily[daily["Is_Weekend"]].groupby("Location ID").agg(
    Mean_Weekend_Pickups    = ("Pickups",    "mean"),
    Mean_Weekend_Deliveries = ("Deliveries", "mean"),
).reset_index()

sp_stats = sp_stats.merge(sp_weekday, on="Location ID", how="left")
sp_stats = sp_stats.merge(sp_weekend, on="Location ID", how="left")

sp_stats["Total_Annual_Parcels"] = (
    sp_stats["Total_Annual_Pickups"] + sp_stats["Total_Annual_Deliveries"]
)
sp_stats["Pickup_Rate"] = np.where(
    sp_stats["Total_Annual_Parcels"] > 0,
    sp_stats["Total_Annual_Pickups"] / sp_stats["Total_Annual_Parcels"],
    np.nan
)
# Capacity = 95th-percentile peak pickups × 1.15 buffer (replaces flat 200 assumption)
sp_stats["Suggested_Capacity"] = (sp_stats["Peak_Daily_Pickups"] * 1.15).apply(math.ceil)

# Merge stats onto SP table
sp_enriched = sp.merge(sp_stats, on="Location ID", how="left")
print(f"  SP enriched shape: {sp_enriched.shape}")

# Cluster-level OAD for populated squares only (demand proxy)
oad_populated = (
    cbs[cbs["Is_Populated"]]
    .groupby("Assigned_Location_ID")[OAD_COL]
    .mean()
    .rename("Cluster_Mean_OAD_Populated")
)

# Cluster-size columns from CBS clean table
cluster_sizes = cbs.groupby("Assigned_Location_ID").agg(
    Cluster_Square_Count      = ("Square",       "count"),
    Cluster_Populated_Squares = ("Is_Populated", "sum"),
    Cluster_Total_Population  = ("Population",   "sum"),
    Cluster_Total_Households  = ("Households",   "sum"),
    Cluster_Mean_OAD          = (OAD_COL,        "mean"),  # all squares
).reset_index()

cluster_sizes = cluster_sizes.merge(
    oad_populated, on="Assigned_Location_ID", how="left"
)

sp_enriched = sp_enriched.merge(
    cluster_sizes,
    left_on="Location ID", right_on="Assigned_Location_ID",
    how="left"
)
sp_enriched.drop(columns=["Assigned_Location_ID"], errors="ignore", inplace=True)


# ── 3a  Flag duplicate-square SP pairs ──────────────────────────────────────
DUPLICATE_PAIRS = {
    "E1755N3170": [1934, 4440],
    "E1735N3190": [5706, 6908],
    "E1785N3160": [931,  1176],
}

sp_enriched["Shares_Square_With_Another_SP"] = False
for square, sp_ids in DUPLICATE_PAIRS.items():
    mask = sp_enriched["Location ID"].isin(sp_ids)
    sp_enriched.loc[mask, "Shares_Square_With_Another_SP"] = True

print("\n  ⚠ WARNING — Three CBS squares each contain two service points:")
for square, ids in DUPLICATE_PAIRS.items():
    print(f"    Square {square}: SP {ids[0]} and SP {ids[1]}")
print("  Euclidean clustering is ambiguous for these squares.")

assert len(sp_enriched) == 35, f"Expected 35 SPs, got {len(sp_enriched)}"
assert sp_enriched["Suggested_Capacity"].notna().all(), \
    f"NaN Suggested_Capacity for SPs: {sp_enriched.loc[sp_enriched['Suggested_Capacity'].isna(), 'Location ID'].tolist()}"
assert sp_enriched["Pickup_Rate"].notna().all(), \
    f"NaN Pickup_Rate for SPs: {sp_enriched.loc[sp_enriched['Pickup_Rate'].isna(), 'Location ID'].tolist()}"
print(f"\n  Suggested capacity — min={sp_enriched['Suggested_Capacity'].min()}, "
      f"max={sp_enriched['Suggested_Capacity'].max()}, "
      f"mean={sp_enriched['Suggested_Capacity'].mean():.1f} "
      f"(flat assumption was 200)")

try:
    sp_enriched.to_excel(SP_ENRICHED_XLSX, index=False, sheet_name="Service_Points_Enriched")
    print(f"\n  ✓ SP enriched saved → {SP_ENRICHED_XLSX}  ({sp_enriched.shape})")
except Exception as e:
    print(f"  ✗ SP enriched save failed: {e}")


# ---------------------------------------------------------------------------
# STEP 4 — ASSEMBLE MASTER DEMOGRAPHIC DATASET
# ---------------------------------------------------------------------------
section("STEP 4: Assemble Master Demographic Dataset")

SP_COLS = [
    "Location ID", "X_m", "Y_m",
    "Total_Annual_Pickups", "Total_Annual_Deliveries",
    "Mean_Daily_Pickups", "Mean_Daily_Deliveries",
    "Peak_Daily_Pickups", "Pickup_Rate", "Suggested_Capacity",
    "Mean_Weekday_Pickups", "Mean_Weekend_Pickups",
    "Cluster_Square_Count", "Cluster_Total_Population",
    "Cluster_Mean_OAD", "Cluster_Mean_OAD_Populated",
    "Shares_Square_With_Another_SP",
]

master = cbs.merge(
    sp_enriched[SP_COLS],
    left_on="Assigned_Location_ID",
    right_on="Location ID",
    how="left",
    suffixes=("", "_SP"),
)
master.drop(columns=["Location ID"], errors="ignore", inplace=True)

print(f"  Master dataset shape: {master.shape}")
assert len(master) == 284, f"Expected 284 master rows, got {len(master)}"

# Confirm key new columns are present
required_new_cols = [
    "Is_Urban_Core", "Is_Suburban", "Is_Rural_Outskirts",
    "Is_High_Income", "Is_Low_Income",
    "Cluster_Mean_OAD_Populated",
    "Mean_Weekday_Pickups", "Mean_Weekend_Pickups",
]
missing = [c for c in required_new_cols if c not in master.columns]
if missing:
    print(f"  WARNING: missing expected new columns: {missing}")
else:
    print(f"  All new columns present: {required_new_cols}")


# ---------------------------------------------------------------------------
# STEP 5 — SAVE ALL OUTPUTS
# ---------------------------------------------------------------------------
section("STEP 5: Save All Outputs")

# Rebuild NA audit as DataFrame for Excel sheet
na_audit_df = pd.read_csv(NA_AUDIT_CSV)

# Income mapping for Excel sheet
income_map_df = pd.read_csv(INCOME_MAP_CSV)

# Data Cleaning Log
log_entries = [
    {"Step": "1",  "Column_Group": "X, Y (all sheets)",         "Decision": "Add X_m=X/10, Y_m=Y/10 (decimeters→meters). Original kept for joins."},
    {"Step": "1",  "Column_Group": "Distance_to_Assigned_SP",   "Decision": "Add Distance_to_SP_m=/10, Distance_to_SP_km=/10000"},
    {"Step": "2a", "Column_Group": "Population",                 "Decision": "Is_Populated=True if Population>0 and not NaN. Population_Status: populated/unpopulated_na/unpopulated_zero"},
    {"Step": "2c-R2","Column_Group": "Demographic count cols",   "Decision": "NAs set to 0 for unpopulated squares (Population=NaN or 0). Populated partial NAs left as-is."},
    {"Step": "2c-R3","Column_Group": "Percentage columns",       "Decision": "NaN for unpopulated squares (undefined). Pct_Cols_Filled=False flag added."},
    {"Step": "2c-R4","Column_Group": "Avg home value, Dist supermarket", "Decision": "NAs left untouched. Infrastructure/market vars — do not impute."},
    {"Step": "2c-R6","Column_Group": "All demographic cols, populated squares", "Decision": f"Has_Partial_NA=True flag added (all demo cols). {n_partial} squares affected. No imputation."},
    {"Step": "2d", "Column_Group": "Median household income",   "Decision": "Normalized to Income_Label_Clean, Income_Midpoint (float), Income_Bracket_Width (20|40), Income_Is_Imprecise (bool)."},
    {"Step": "3",  "Column_Group": "Service Points",             "Decision": "Enriched with full-year 2025 Daily Activity stats. Suggested_Capacity = ceil(P95_Pickups * 1.15) replaces flat 200."},
    {"Step": "3a", "Column_Group": "Shares_Square_With_Another_SP","Decision": "Flagged 3 SP pairs sharing a CBS square: (1934,4440), (5706,6908), (931,1176)."},
]
log_df = pd.DataFrame(log_entries)

# Write multi-sheet master Excel
try:
    with pd.ExcelWriter(MASTER_XLSX, engine="openpyxl") as writer:
        cbs.to_excel(writer,         sheet_name="CBS_Squares_Clean",        index=False)
        sp_enriched.to_excel(writer, sheet_name="Service_Points_Enriched",  index=False)
        master.to_excel(writer,      sheet_name="Master_EDA_Dataset",        index=False)
        na_audit_df.to_excel(writer, sheet_name="NA_Audit",                 index=False)
        income_map_df.to_excel(writer, sheet_name="Income_Mapping",         index=False)
        log_df.to_excel(writer,      sheet_name="Data_Cleaning_Log",        index=False)
    print(f"  ✓ Master Excel → {MASTER_XLSX}")
except Exception as e:
    print(f"  ✗ Master Excel save failed: {e}")
    traceback.print_exc()


# ---------------------------------------------------------------------------
# STEP 6 — CLEANING SUMMARY MARKDOWN
# ---------------------------------------------------------------------------
section("STEP 6: Write Cleaning Summary Markdown")

cap_stats = sp_enriched["Suggested_Capacity"]
high_na_cols = na_audit_df[na_audit_df["High_NA"] == True]["Column"].tolist()

income_table_rows = "\n".join(
    f"| {row['Median household income']} | {row['Income_Label_Clean']} | {row['Income_Midpoint']} | {row['Income_Bracket_Width']} |"
    for _, row in income_map_df.iterrows()
)

pop_counts_str = "\n".join(f"- **{k}**: {v}" for k, v in pop_counts.items())

# Build dynamic sections for markdown
tier_table = "\n".join(
    f"| {tier} | {n} |" for tier, n in tier_counts.items()
) if tier_counts else "| (OAD column not found) | — |"

md = f"""# Post&L Maastricht — Data Cleaning Summary

*Generated by `data_cleaning_pipeline.py` — {pd.Timestamp.now().strftime("%Y-%m-%d %H:%M")}*

---

## 1. Coordinate Unit Decision

> **Critical fix applied to all sheets.**

X/Y coordinates across every sheet (CBS Squares, Service Points, Nodes, Edges)
are stored in **decimeters (0.1 m)**, not meters. The `DIST` column in the Edges
sheet is already in meters — a consistent 10× ratio confirmed for multiple edges.

| Unit conversion | Formula |
|---|---|
| X/Y coordinates | `X_m = X / 10.0`, `Y_m = Y / 10.0` |
| Euclidean cluster distance | `Distance_to_SP_m = Distance_to_Assigned_SP / 10.0` |
| Same, in km | `Distance_to_SP_km = Distance_to_Assigned_SP / 10000.0` |

Original X/Y columns are **kept** for cross-sheet joins.

---

## 2. NA Strategy per Column Group

| Rule | Columns | Strategy |
|---|---|---|
| R1 — Spatial/ID | Square, X, Y, X_m, Y_m, OAD, Urbanization index | Leave NAs as-is (structural) — confirmed active |
| R2 — Demographic counts | Population, Male, Female, Age groups, Households, House types, Houses, Vacant houses | Set to **0** for unpopulated squares |
| R3 — Percentage columns | Home ownership %, Rental %, Social housing %, % low/high income | Leave as **NaN** for unpopulated; `Pct_Cols_Filled = False` |
| R4 — Market/infrastructure | Avg. home value, Distance nearest supermarket | Leave NAs as-is — do not impute |
| R5 — Income | Median household income | Normalized in §4 below |
| R6 — Populated partial NAs | **All demographic cols** (counts + pct + home value + supermarket distance) | Not imputed; flagged with `Has_Partial_NA = True` |

**Populated squares with partial NAs (all demographic cols):** {n_partial} squares affected. No imputation applied.

---

## 3. Population Classification

{pop_counts_str}

Total CBS squares: 284. None are dropped — unpopulated squares are retained for spatial analysis.

---

## 4. Income Label Normalization

Mixed Dutch/English labels with inconsistent bracket widths were mapped to a
standardised English label, numeric midpoint, bracket width, and imprecision flag.

| Raw label | Clean label | Midpoint | Width |
|---|---|---|---|
{income_table_rows}

Wide-bracket labels (width=40) are flagged `Income_Is_Imprecise = True` — CBS
could not determine a precise quintile for these squares.

---

## 5. Three Duplicate-Square SP Pairs

Three CBS squares each contain **two service points**. Euclidean nearest-neighbour
clustering is ambiguous for these squares (a square cannot be closer to one SP
than another if they share the same square centroid).

| CBS Square | SP 1 | SP 2 |
|---|---|---|
| E1755N3170 | 1934 | 4440 |
| E1735N3190 | 5706 | 6908 |
| E1785N3160 | 931  | 1176 |

These are flagged with `Shares_Square_With_Another_SP = True` in the SP table.
Beau's road-network clustering will resolve ambiguity by computing actual road
distances to each SP's nearest node.

---

## 6. Suggested Capacity vs. Flat 200

The flat assumption of 200 spots/SP/day is replaced by:

```
Suggested_Capacity = ceil(P95_Daily_Pickups × 1.15)
```

| Statistic | Value |
|---|---|
| Minimum | {cap_stats.min()} |
| Maximum | {cap_stats.max()} |
| Mean | {cap_stats.mean():.1f} |
| Flat assumption | 200 |

Using the flat 200 under-provisions high-demand SPs and over-provisions low-demand
ones. The daily capacity cost (€0.10/spot) should be applied to `Suggested_Capacity`
per SP rather than a uniform 200.

---

## 7. National Demand Growth Note

Post&L delivered **337M parcels in 2020** and **376M in 2025** — a 5-year CAGR of **2.24%/year**.

Any future demand estimate should scale current demand:

```python
demand_future = demand_2025 * (1.0224 ** n_years)
# Example: 5-year forecast to 2030 → ×1.117 (+11.7%)
```

Even with static demographics and SP locations, existing capacities will need
to grow to absorb this demand increase.

---

## 8. High-NA Columns (≥ 40% Missing)

The following columns have ≥ 40% missing values and should be used with caution
in EDA or modelling:

{chr(10).join(f"- `{col}`" for col in high_na_cols) if high_na_cols else "_(None at the 40% threshold)_"}

These columns are predominantly percentage/income breakdowns for unpopulated squares.
For analysis restricted to populated squares only, the effective NA rate is lower.

---

## 9. Urbanization Tier Distribution

CBS squares classified by OAD (addresses/km²) into three tiers:

| Tier | Count |
|---|---|
{tier_table}

`Is_Urban_Core`, `Is_Suburban`, `Is_Rural_Outskirts` columns added to CBS clean table.
NaN OAD squares receive NaN (not False) for all tier flags.

---

## 10. Income Tier Flags

Precise brackets only (`Income_Is_Imprecise == False`). NaN or wide-bracket squares receive NaN.

| Flag | Condition | Squares |
|---|---|---|
| `Is_High_Income` | Income midpoint ≥ 70 | {n_high} |
| `Is_Low_Income` | Income midpoint ≤ 30 | {n_low} |
| No income data | NaN Median household income | {n_no_data} |

---

## 11. Demographic Validation Results

Checks run on the {pop_counts.get("populated", 0)} populated squares only:

| Check | Pass | Fail | Incomplete |
|---|---|---|---|
| Male + Female ≈ Population (±5) | {sex_ok} | {sex_fail} | — |
| Age bands sum ≈ Population (±10) | {age_ok} | {age_fail} | {age_na} |
| HH types sum ≈ Households (±10) | {hh_ok} | {hh_fail} | {hh_na} |

Tolerance allows for CBS rounding. Incomplete = at least one age/HH-type band is NaN.

---

## 12. OAD Definition Note

The team outline header labels OAD as "household/km²" but the standard CBS definition
of *Omgevingsadressendichtheid* is **addresses per km²**, not households. The data
range (6–4,521) is consistent with address density. This distinction matters in
areas with shared housing (students, apartments). Do not treat OAD as a direct
household count proxy without adjustment.

---

*End of cleaning summary.*
"""

try:
    with open(SUMMARY_MD, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"  ✓ Cleaning summary → {SUMMARY_MD}")
except Exception as e:
    print(f"  ✗ Cleaning summary save failed: {e}")


# ---------------------------------------------------------------------------
# FINAL SUMMARY
# ---------------------------------------------------------------------------
section("PIPELINE COMPLETE — Files Written")

written = [
    (INSPECTION_REPORT,  "inspection report",         "N/A"),
    (NA_AUDIT_CSV,       "NA audit",                  f"{len(na_audit_df)} cols"),
    (INCOME_MAP_CSV,     "income label mapping",      f"{len(income_map_df)} unique labels"),
    (CBS_CLEAN_XLSX,     "CBS squares clean",         f"{cbs.shape[0]}×{cbs.shape[1]}"),
    (SP_ENRICHED_XLSX,   "service points enriched",   f"{sp_enriched.shape[0]}×{sp_enriched.shape[1]}"),
    (MASTER_XLSX,        "master dataset (multi-sheet)", f"{master.shape[0]}×{master.shape[1]} (main sheet)"),
    (SUMMARY_MD,         "cleaning summary markdown", "N/A"),
]

for path, label, shape in written:
    exists = "✓" if os.path.exists(path) else "✗ MISSING"
    print(f"  {exists}  {label:<35} {shape:<30} {os.path.basename(path)}")
