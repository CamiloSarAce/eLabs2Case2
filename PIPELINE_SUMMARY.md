# Post&L Maastricht — Full Pipeline Summary
*Last updated: 2026-05-24*

---

## Pipeline Overview

The project pipeline runs in five sequential stages, each building on the outputs of the previous. All stages operate on data rooted at `eLabs2Case2/`.

```
[Stage 1] Initial Clustering (Euclidean)
        ↓
[Stage 2] Data Cleaning & Feature Engineering
        ↓
[Stage 3] Road-Network Pathing (Dijkstra)
        ↓
[Stage 4] Road-Network Re-clustering
        ↓
[Stage 5] Demographic EDA + Daily Activity Integration + P(pickup|d) Model
```

---

## Stage 1 — Initial Clustering (Euclidean)

**Script:** `Initial Clustering/initial_clustering.py`
**Output:** `Initial Clustering/data_Maastricht_2025_clustered.xlsx`

### What it does
- Loads 284 CBS 500×500 m grid squares and 35 service points from `Available Data/data_Maastricht_2025.xlsx`
- Extracts X, Y coordinates (raw decimeter units → divide by 10 for meters)
- Computes full 284×35 Euclidean distance matrix
- Assigns each CBS square to its nearest service point (nearest-neighbor)
- Produces a scatter-plot visualization (`clustering_assignment.png`)

### Key outputs

| Output | Path | Description |
|---|---|---|
| Clustered CBS squares | `Initial Clustering/data_Maastricht_2025_clustered.xlsx` | 284 rows with `Assigned_Location_ID` (Euclidean) and `Distance_to_SP_km` (Euclidean) |
| Visualization | `clustering_assignment.png` | HSV-colored scatter of all 284 squares with SP overlays |

### Key numbers
- 284 CBS squares assigned to 35 SPs
- Mean Euclidean distance to assigned SP: **1.18 km**
- This is the **reference record only** — Euclidean assignments are superseded by Stage 4

---

## Stage 2 — Data Cleaning & Feature Engineering

**Script:** `data_cleaning_processing/data_cleaning_pipeline.py`
**Output:** `data_cleaning_processing/master_demographic_dataset.xlsx`

### What it does
- Merges all five sheets from `Available Data/data_Maastricht_2025.xlsx` into a single flat dataset per CBS square
- Merges Euclidean cluster assignments from Stage 1
- Merges service-point-level enriched attributes from `service_points_enriched.xlsx`
- Derives 20+ engineered columns: `Is_Populated`, `Is_Urban_Core`, `OAD_Tier`, `Male_Pct`, `Age_Dependency_Ratio`, `Income_Midpoint`, `Income_Tier`, cluster aggregates (`Cluster_Square_Count`, `Cluster_Total_Population`, etc.)
- Applies population threshold filter (`Is_Populated = Population > 0`)

### Key outputs

| Output | Path | Description |
|---|---|---|
| Master dataset | `data_cleaning_processing/master_demographic_dataset.xlsx` | 284 rows × 63 cols at Stage 2 completion; grows to 66 cols after Stage 4 |
| SP-enriched summary | `data_cleaning_processing/service_points_enriched.xlsx` | 35 SP rows with activity stats (Euclidean basis) |

### Key numbers
- 284 total CBS squares; 216 populated (`Is_Populated == True`), 68 unpopulated
- 35 service points
- 63 columns at this stage (63 → 66 after Stage 4)

---

## Stage 3 — Road-Network Pathing (Dijkstra)

**Script:** `Pathing/Pathing.py`
**Output:** `Pathing/data_Maastricht_2025_assigned.xlsx` (sheet: `Square_Distances`)

### What it does
- Builds the Maastricht road graph using OSMnx (OpenStreetMap road network)
- Snaps all 284 CBS square centroids and 35 SP locations to nearest road-graph nodes
- Runs Dijkstra's shortest-path algorithm from every SP to every square centroid
- Produces the full 284×35 road-network distance matrix
- Identifies the nearest SP per square under road-network distances (`main_service_point`)

### Key outputs

| Output | Path | Description |
|---|---|---|
| Road-network distance matrix | `Pathing/data_Maastricht_2025_assigned.xlsx` → sheet `Square_Distances` | 284×35 matrix of Dijkstra distances (km); `main_service_point` = road-nearest SP |

### Key numbers
- 284×35 = 9,940 pairwise road-network distances computed
- Road network includes pedestrian paths and busways (5 km/h edges ≈ 22% of network)
- **Note:** If delivery-vehicle routing is needed, exclude road types `pedestrian` and `busway`. Current distances may understate true delivery-vehicle travel times in pedestrian-heavy zones.

---

## Stage 4 — Road-Network Re-clustering

**Script:** `DemographicEDA/step1_recluster.py`
**Output:** Updates `data_cleaning_processing/master_demographic_dataset.xlsx` in-place (adds 3 columns, recomputes 4 aggregates)

### What it does
- Reads `main_service_point` from the Stage 3 `Square_Distances` sheet
- Merges road-nearest SP as the new `Assigned_Location_ID` in the master dataset
- Preserves the original Euclidean assignment in `Old_Assigned_Location_ID`
- Adds `Assignment_Changed` (bool) flag for the 75 squares that moved clusters
- Re-joins 12 SP-level columns from `service_points_enriched.xlsx` using the new assignment
- Recomputes four cluster aggregate columns using new assignment groups: `Cluster_Square_Count`, `Cluster_Total_Population`, `Cluster_Mean_OAD`, `Cluster_Mean_OAD_Populated`
- Overwrites `Distance_to_SP_km` with the road-network Dijkstra distance (replacing Euclidean)

### Key outputs

| Column added / updated | Description |
|---|---|
| `Assigned_Location_ID` | Road-network nearest SP (was Euclidean) |
| `Old_Assigned_Location_ID` | Original Euclidean assignment (preserved for reference) |
| `Assignment_Changed` | True for 75/284 squares that changed cluster |
| `Distance_to_SP_km` | Road-network Dijkstra distance (replaces Euclidean) |
| `Cluster_Square_Count` | Recomputed on new road-network cluster grouping |
| `Cluster_Total_Population` | Recomputed on new road-network cluster grouping |
| `Cluster_Mean_OAD` | Recomputed on new road-network cluster grouping |
| `Cluster_Mean_OAD_Populated` | Recomputed on new road-network cluster grouping |

### Key numbers
- **75 / 284 squares reassigned** (26.4%) after road-network correction
- Mean Distance to SP (populated squares, road-network): **1.451 km** (vs. 1.18 km Euclidean)
- Reassignments concentrated near the Meuse River and city periphery — areas where Euclidean distances most understate actual road travel
- Master dataset grows from 63 → **66 columns**

---

## Stage 5 — Demographic EDA + Daily Activity Integration + P(pickup|d) Model

**Scripts:** `DemographicEDA/demographic_eda_pipeline.py` → `DemographicEDA/eda_daily_pickup.py`
**Outputs:** 13 plots, 4 structured outputs in `DemographicEDA/`

### Stage 5a — Demographic EDA pipeline

**Script:** `DemographicEDA/demographic_eda_pipeline.py`

- Builds 35-cluster profiles from the road-network master dataset
- Assigns typology labels using K-means on 5 demographic features (Age65+, OAD, Income, Population, Age15–24)
- Produces 13 plots (see plot inventory below)
- Generates `DEMOGRAPHIC_EDA_REPORT.md` with executive summary including road-network reassignment count
- Adds `N_Squares_Reassigned` and `Pct_Squares_Reassigned` columns to cluster profiles (note: `Pct_Squares_Reassigned` > 100% for some SPs is a known artefact — see Known Issues)

**Key output:** `DemographicEDA/cluster_profiles_summary.xlsx` — 35-cluster profiles with typology, pickup rate, Dijkstra distance, capacity, and reassignment counts

### Stage 5b — Daily Activity Integration + P(pickup|d) Model

**Script:** `DemographicEDA/eda_daily_pickup.py`

**Step 3 — Daily Activity integration:**
- Loads `Daily activity analysis/final_cluster_summary.xlsx` (Dominik's SP-level activity summary)
- Merges with cluster profiles on `Assigned_Location_ID`
- Produces `typology_activity_crossref.xlsx`: pivot of mean weekly volume, pickup rate, CV, peak day by typology
- Plot DA-1: faceted weekly bar chart with peak day highlighted per typology
- Plot DA-2: CV vs. pickup rate scatter with Pearson r annotation
- Seasonal cross-check: all 5 typologies peak in December (month 12); no divergence from city-wide seasonal pattern

**Step 4 — P(pickup|d) logistic model:**
- Builds 35-row regression dataset from cluster profiles (road-network distances, pickup rates)
- Fits `P(pickup|d) = 1 / (1 + exp(α + β·d))` via `scipy.optimize.curve_fit`
- Computes step-function fallback (3 distance brackets)
- Partial correlation: income vs. pickup rate controlling for road distance (manual Pearson on residuals)
- SP 5820 sensitivity: re-fits logistic excluding SP 5820, computes Δβ
- Saves all results to `pickup_probability_params.json`

### Plot inventory

| # | Filename | Description |
|---|---|---|
| 01 | `01_population_map.png` | CBS square population density map |
| 02 | `02_oad_map.png` | Address density (OAD) map |
| 03 | `03_income_map.png` | Income tier map (NE gap = no CBS income data) |
| 04 | `04_age65_map.png` | Age 65+ percentage map |
| 05 | `05_age_young_map.png` | Age 15–24 percentage map |
| 06 | `06_typology_map.png` | K-means typology assignment map |
| 07 | `07_pickup_rate_map.png` | SP-level pickup rate choropleth |
| 08 | `08_age_pyramid.png` | City-wide age distribution pyramid |
| 09 | `09_cluster_heatmap.png` | Cluster × demographic feature heatmap |
| 10 | `10_capacity_stress.png` | SP capacity vs. demand stress chart |
| 11 | `11_parcels_per_hh.png` | Parcels per household per SP |
| 12 | `network_overlay_map.png` | Road-network overlay (missing `12_` prefix — known issue) |
| 13 | `13_cluster_reassignment_map.png` | Euclidean→road-network reassignment map (green=unchanged, red=reassigned) |
| DA-1 | `da_weekly_by_typology.png` | Weekly volume by typology (faceted, peak day in crimson) |
| DA-2 | `da_pickup_vs_cv.png` | CV vs. pickup rate scatter by typology |
| — | `pickup_vs_distance_scatter.png` | Logistic P(pickup|d) curve overlay on SP-level data |

### Key model results

| Metric | Value |
|---|---|
| Pearson r (Distance vs. Pickup Rate) | −0.647 (p < 0.001, N=35) |
| Logistic α | −1.086 |
| Logistic β | 0.402 |
| R² | 0.426 |
| P(d=0) check | 0.748 ✓ |
| P(d=1.0 km) | 0.665 |
| P(d=2.0 km) | 0.570 |
| P(d=3.0 km) | 0.470 |
| SP 5820 sensitivity Δβ | 20.0% (borderline — step function available) |
| Income partial r | −0.260, p = 0.131 → **drop income from model** |
| City-wide pickup rate | ~64.3% |
| Annual parcels (2025) | 1,351,852 across 35 SPs |
| Demand multiplier 2030 | ×1.117 (2.24% CAGR × 5 years) |

### Structured output files

| File | Description |
|---|---|
| `cluster_profiles_summary.xlsx` | 35-cluster profiles: typology, pickup rate, capacity, distance, N_Squares_Reassigned |
| `typology_activity_crossref.xlsx` | Daily activity × typology pivot + seasonal notes |
| `pickup_probability_params.json` | α, β, R², step function, sensitivity — handoff artifact |
| `partial_corr_income_distance.csv` | Income partial correlation result |

---

## Execution Order

```powershell
# Stage 2 — rebuild master demographic dataset (if needed)
python data_cleaning_processing/data_cleaning_pipeline.py

# Stage 4 — re-cluster on road-network distances (updates master)
python DemographicEDA/step1_recluster.py

# Stage 5a — full EDA pipeline (13 plots + cluster_profiles_summary.xlsx)
python DemographicEDA/demographic_eda_pipeline.py

# Stage 5b — daily activity integration + pickup model
python DemographicEDA/eda_daily_pickup.py
```

Stage 1 (`initial_clustering.py`) and Stage 3 (`Pathing.py`) produce static outputs that do not need re-running unless the source data changes.

---

## Known Issues

| Issue | Description | Status |
|---|---|---|
| `Pct_Squares_Reassigned` > 100% | Numerator = squares newly assigned INTO cluster; denominator = old pre-reassignment cluster count from `service_points_enriched.xlsx`. Affects SP 4387 (400%) and SP 3343 (116.7%). | Open — use `N_Squares_Reassigned` (absolute count) instead |
| Plot 12 naming | `network_overlay_map.png` lacks the `12_` prefix. No plot is missing — this is a naming inconsistency only. | Open — low priority |
| Pedestrian/busway road edges | Dijkstra distances include pedestrian paths (5 km/h ≈ 22% of network). May understate delivery-vehicle travel times. | Open — exclude `pedestrian` + `busway` if routing is needed |

---

*See `HANDOFF.md` for the full artifact handoff table and LP cost model formula.*
*See `dataset_descriptions.md` for column-level documentation of every dataset.*
