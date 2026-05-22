# Post&L Maastricht — Data Cleaning Report
**Author:** Camilo | **Date:** May 2026  
**Script:** `data_cleaning_processing/data_cleaning_pipeline.py`  
**Purpose:** Prepare a single analysis-ready master dataset for the Demographic EDA pipeline.

---

## Overview

The raw data for the Maastricht case lives in one Excel file with five sheets and a separate clustering output produced by Ana W. Before any EDA or modelling can begin, several structural problems needed to be resolved: a critical coordinate unit mismatch, inconsistent income label encodings in two languages, ambiguous NA values across 28 demographic columns, and a flat capacity assumption that doesn't reflect actual demand. This report documents every decision made and every column added during that cleaning process.

The final output is a multi-sheet Excel file (`master_demographic_dataset.xlsx`) where each of the 284 CBS statistical squares carries its full demographic profile, its cluster assignment, and the enriched activity statistics of its assigned service point.

---

## Input Files

| File | Sheets used | Key content |
|---|---|---|
| `Available Data/data_Maastricht_2025.xlsx` | Service Point Locations, Daily Activity, CBS Squares | Raw SP coordinates, full-year 2025 parcel activity, demographic grid |
| `Initial Clustering/data_Maastricht_2025_clustered.xlsx` | CBS Squares - Clustered | Cluster assignment + Euclidean distance per square |
| `Initial Clustering/data_Maastricht_clusters.xlsx` | (all) | Intermediate artifact — same columns as above minus `Distance_to_Assigned_SP`; not used as primary source |

The inspection report (`00_data_inspection_report.txt`) captures the full shape, dtypes, and NA counts for every sheet in every input file.

---

## Step 0 — Data Inspection

Before any transformation, all five sheets were loaded and printed for shape, column names, dtypes, and NA counts per column. The key facts confirmed at this stage:

- **CBS Squares**: 284 rows, 28 columns. X/Y have zero NAs; demographic columns have between 68 and 164 NAs each.
- **Daily Activity**: 12,775 rows (35 SPs × 365 days). Zero NAs anywhere. Complete.
- **Service Point Locations**: 35 rows. Zero NAs.
- **Nodes / Edges**: 8,098 nodes and 10,877 edges. Not used in this pipeline (reserved for Beau's routing work).
- The alternative clustering file (`data_Maastricht_clusters.xlsx`) has the same columns as the primary clustered file except it lacks `Distance_to_Assigned_SP`. The primary source was chosen accordingly.

---

## Step 1 — Critical: Coordinate Unit Fix

**This was the highest-priority problem in the dataset.**

All X/Y coordinates across every sheet are stored in **decimeters (0.1 m)**, not meters. This was confirmed by comparing Euclidean distances computed from raw X/Y against the `DIST` column in the Edges sheet — a consistent 10× ratio across all tested edges (e.g., X/Y gives 500.7 units for edge e10525, while `DIST = 50.07 m`).

The upstream clustering script (`clustering_assignment.py`) labels its plot axes as *"X Coordinate (m)"* — this label is wrong. The `Distance_to_Assigned_SP` column it produces is also in decimeters.

**Fix applied everywhere:**

| Derived column | Formula | Unit |
|---|---|---|
| `X_m` | `X / 10.0` | meters |
| `Y_m` | `Y / 10.0` | meters |
| `Distance_to_SP_m` | `Distance_to_Assigned_SP / 10.0` | meters |
| `Distance_to_SP_km` | `Distance_to_Assigned_SP / 10000.0` | km |

Original `X` and `Y` columns are kept intact for cross-sheet joins. **Do not use `Distance_to_Assigned_SP` directly in any cost or distance formula** — always use `Distance_to_SP_km`.

---

## Step 2 — CBS Squares Master Table

The CBS Squares raw data (28 demographic columns, 284 rows) was merged with the clustering output on the `Square` key to add `Assigned_Location_ID` and the distance columns. The result is a 34-column base table before any transformations.

### 2a — Population Classification

Each square was classified into one of three categories:

| Status | Count | Meaning |
|---|---|---|
| `populated` | 216 | Population > 0 and not NaN |
| `unpopulated_na` | 68 | Population is NaN (likely industrial, water, parks) |
| `unpopulated_zero` | 0 | Population explicitly = 0 |

None of the 284 squares are dropped — unpopulated squares are retained for spatial analysis and demand modelling.

A boolean column `Is_Populated` was added (`True` for the 216 populated squares).

### 2b — NA Audit

Every column was assessed for NA count, NA percentage, and whether it exceeded the 40% threshold. The six high-NA columns (≥ 40% missing) are:

| Column | NA Count | NA % |
|---|---|---|
| `Percentage low income households` | 164 | 57.7% |
| `Percentage high income households` | 164 | 57.7% |
| `Vacant houses` | 162 | 57.0% |
| `Single parent households` | 161 | 56.7% |
| `Social housing %` | 161 | 56.7% |
| `Rental %` | 133 | 46.8% |

These columns should be used with caution in EDA. Most of their NAs come from unpopulated squares; the effective NA rate among populated squares only is meaningfully lower.

### 2c — NA Strategy

Six rules were applied. Populated squares with partial NAs were **never imputed** — they are flagged for the analyst to handle per-column in EDA.

| Rule | Columns affected | Action |
|---|---|---|
| R1 — Spatial/ID | Square, X, Y, X_m, Y_m, OAD, Urbanization index | Leave all NAs as-is (structural) |
| R2 — Demographic counts | Population, Male, Female, age groups, household types, Houses, Vacant houses | Set NaN → `0` for the 68 unpopulated squares |
| R3 — Percentage columns | Home ownership %, Rental %, Social housing %, % low/high income | Leave as NaN for unpopulated; add `Pct_Cols_Filled = False` flag |
| R4 — Market/infrastructure | Avg. home value, Distance nearest supermarket | Leave NAs for all squares — do not impute |
| R5 — Income | Median household income | Normalised (see §2d) |
| R6 — Populated partial NAs | All demographic cols (counts + pct + home value + supermarket) | Not imputed; add `Has_Partial_NA = True` flag |

**117 populated squares** have at least one NA in a demographic column after applying Rules 1–4. These are flagged with `Has_Partial_NA = True` and left untouched.

### 2d — Income Label Normalisation

The `Median household income` column contained a mix of Dutch and English labels with inconsistent bracket widths — some squares had a precise 20-point bracket, others had a 40-point bracket indicating CBS could not determine a precise income quintile.

All 9 distinct raw labels were mapped to a standard English form with numeric midpoint:

| Raw label | Clean label | Midpoint | Bracket width | Imprecise? |
|---|---|---|---|---|
| 00-20 low | 00-20 low | 10 | 20 | No |
| 00-40 laag tot onder midden | 00-40 low-to-below-middle | 20 | 40 | **Yes** |
| 20-40 below middle | 20-40 below middle | 30 | 20 | No |
| 20-60 below middle to middle | 20-60 below-middle-to-middle | 40 | 40 | **Yes** |
| 40-60 midden | 40-60 middle | 50 | 20 | No |
| 40-80 middle to above middle | 40-80 middle-to-above-middle | 60 | 40 | **Yes** |
| 60-80 above middle | 60-80 above middle | 70 | 20 | No |
| 60-100 above middle to high | 60-100 above-middle-to-high | 80 | 40 | **Yes** |
| 80-100 high | 80-100 high | 90 | 20 | No |

Four derived columns were added: `Income_Label_Clean`, `Income_Midpoint`, `Income_Bracket_Width`, `Income_Is_Imprecise`.  
**All labels matched — zero unmatched raw values.**

Distribution of cleaned labels:
- 101 squares: no income data (NaN)
- 48 squares: 20-40 below middle
- 32 squares: 40-60 middle
- 31 squares: 60-80 above middle
- 23 squares: 20-60 (wide bracket)
- 16 squares: 40-80 (wide bracket)
- 13 squares: 00-40 (wide bracket)
- 10 squares: 80-100 high
- 6 squares: 00-20 low
- 4 squares: 60-100 (wide bracket)

### 2e — Demographic Consistency Validation

Three internal consistency checks were run on the 216 populated squares:

| Check | Pass | Fail | Incomplete |
|---|---|---|---|
| Male + Female ≈ Population (±5) | 214 | 2 | — |
| Age bands sum ≈ Population (±10) | 162 | 0 | 54 |
| HH types sum ≈ Households (±10) | 118 | 5 | 93 |

Failures are within expected CBS rounding tolerances. Incomplete = at least one sub-column is NaN. The 2 sex-sum failures and 5 HH-type failures should be noted but do not warrant dropping those squares.

### 2f — Urbanization Tier Flags

Based on OAD (addresses/km² — note: **not** households/km², despite the team outline's label), each square was assigned a tier. NaN OAD squares receive NaN tier flags, not False.

| Tier | Threshold | Squares |
|---|---|---|
| `Is_Urban_Core` | OAD > 2,500 | 31 |
| `Is_Suburban` | 500 < OAD ≤ 2,500 | 122 |
| `Is_Rural_Outskirts` | OAD ≤ 500 or unpopulated | 102 |
| OAD missing | NaN | 32 |

### Income Tier Flags

Precise brackets only (wide-bracket and NaN squares receive NaN flags):

| Flag | Condition | Squares |
|---|---|---|
| `Is_High_Income` | Midpoint ≥ 70 | 41 |
| `Is_Low_Income` | Midpoint ≤ 30 | 54 |
| No income data | NaN | 101 |

---

## Step 3 — Service Point Enrichment

Each of the 35 service points was enriched with full-year 2025 statistics computed from the Daily Activity sheet (12,775 rows, zero NAs).

**Activity statistics added per SP:**

| Statistic | Description |
|---|---|
| `Total_Annual_Pickups / Deliveries` | Full-year sums |
| `Mean_Daily_Pickups / Deliveries` | Daily averages |
| `Mean_Weekday / Weekend_Pickups / Deliveries` | Split by day type |
| `Peak_Daily_Pickups / Deliveries` | 95th-percentile daily volume |
| `Max_Daily_Pickups / Deliveries` | Single-day maximum |
| `Std_Daily_Pickups / Deliveries` | Day-to-day variability |
| `Total_Annual_Parcels` | Pickups + Deliveries |
| `Pickup_Rate` | Pickups / Total parcels (zero-division safe) |
| `Suggested_Capacity` | `ceil(P95_Pickups × 1.15)` — replaces flat 200 |

**Cluster statistics merged from CBS:**

| Column | Description |
|---|---|
| `Cluster_Square_Count` | Total CBS squares assigned to this SP |
| `Cluster_Populated_Squares` | How many of those squares are populated |
| `Cluster_Total_Population` | Sum of population across the cluster |
| `Cluster_Total_Households` | Sum of households across the cluster |
| `Cluster_Mean_OAD` | Mean OAD across all cluster squares (including unpopulated) |
| `Cluster_Mean_OAD_Populated` | Mean OAD restricted to populated squares only (demand proxy) |

### Suggested Capacity vs. Flat 200

The original assumption of 200 spots per SP per day was replaced by a demand-driven estimate:

```
Suggested_Capacity = ceil(95th-percentile daily pickups × 1.15 buffer)
```

| Statistic | Flat assumption | Demand-driven |
|---|---|---|
| Minimum | 200 | 5 |
| Maximum | 200 | 540 |
| Mean | 200 | 125.4 |

Several SPs are severely under-provisioned (peak demand far exceeds 200) while others are heavily over-provisioned. The daily capacity cost of €0.10/spot should be applied to `Suggested_Capacity`, not a uniform 200.

### Duplicate-Square SP Pairs

Three CBS squares each contain two service points. Euclidean clustering is ambiguous for these squares — both SPs share the same centroid, so neither is provably "closer".

| CBS Square | SP pair |
|---|---|
| E1755N3170 | SP 1934 and SP 4440 |
| E1735N3190 | SP 5706 and SP 6908 |
| E1785N3160 | SP 931 and SP 1176 |

These are flagged with `Shares_Square_With_Another_SP = True`. Beau's road-network clustering will resolve the ambiguity by computing actual road distances to each SP's nearest node.

---

## Step 4 — Master Dataset Assembly

The cleaned CBS Squares table was left-joined to the enriched SP table on `Assigned_Location_ID`. Every CBS square receives its full demographic profile plus its assigned SP's activity stats and cluster sizes in a single row.

The redundant `Location ID` column (identical to `Assigned_Location_ID`) was dropped after the merge.

**Final master shape: 284 rows × 63 columns.**

---

## Output Files

All outputs are in `data_cleaning_processing/`:

| File | Size | Contents |
|---|---|---|
| `00_data_inspection_report.txt` | — | Shape, dtypes, first 3 rows, NA counts for every sheet |
| `01_na_audit_cbs_squares.csv` | 36 cols | NA count, NA %, type, High-NA flag per column |
| `02_income_label_mapping.csv` | 9 labels | Raw → clean label, midpoint, width, imprecision flag |
| `cbs_squares_clean.xlsx` | 284 × 47 | All demographic cols + all derived cleaning columns |
| `service_points_enriched.xlsx` | 35 × 30 | SP coords + activity stats + cluster sizes + capacity |
| `master_demographic_dataset.xlsx` | Multi-sheet | **Primary EDA input** — see sheet breakdown below |
| `cleaning_summary.md` | — | Auto-generated technical log with all run-time numbers |

### Master Excel Sheet Structure

| Sheet | Rows × Cols | Description |
|---|---|---|
| `CBS_Squares_Clean` | 284 × 47 | Cleaned CBS squares with all flags |
| `Service_Points_Enriched` | 35 × 30 | SPs with activity + cluster stats |
| `Master_EDA_Dataset` | 284 × 63 | CBS squares joined with SP stats — use this for EDA |
| `NA_Audit` | 36 × 5 | NA counts per column |
| `Income_Mapping` | 9 × 5 | Income label normalisation reference table |
| `Data_Cleaning_Log` | 10 × 3 | One row per cleaning decision |

---

## Key Numbers at a Glance

| Metric | Value |
|---|---|
| Total CBS squares | 284 |
| Populated squares | 216 |
| Unpopulated squares (NaN population) | 68 |
| Squares with partial demographic NAs (populated) | 117 |
| Squares with no income data | 101 |
| High-NA columns (≥ 40% missing) | 6 |
| Urban core squares (OAD > 2,500) | 31 |
| Suburban squares | 122 |
| Rural/outskirts squares | 102 |
| Service points | 35 |
| SP pairs sharing a CBS square | 3 pairs |
| Suggested capacity range | 5 – 540 (mean 125.4) |
| National parcel growth CAGR (2020–2025) | 2.24%/year |

---

## What Is NOT Done Here (Intentional)

- No imputation for populated squares with partial NAs — flagged only
- No EDA visualisations
- No predictive or cost models
- No modification of the Nodes or Edges sheets (Beau's work)
- No modification of original files in `Available Data/`
- No dropping of any of the 284 CBS squares

---

## What Comes Next

1. **Beau** — road-network distance matrix (284 × 35) using Dijkstra on the directed graph; re-run cluster assignments with actual road distances
2. **Camilo** — Demographic EDA using `Master_EDA_Dataset` sheet: population density maps, cluster profiles, income/age/household-type breakdowns
3. **Ana B. / Dominik** — Daily Activity analysis cross-referenced against cluster demographics
4. **Louis** — Cost model using `Suggested_Capacity` per SP instead of flat 200; benchmark current layout vs. optimised LP layout
5. **Carmen** — Plug in APL capacity/cost parameters once researched; apply 2.24% CAGR for future demand forecasts

---

*For technical details on each step, see `data_cleaning_processing/cleaning_summary.md` (auto-generated by the pipeline) and the inline comments in `data_cleaning_pipeline.py`.*
