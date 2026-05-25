# Post&L Maastricht — Project Recap
*Author: Camilo | Date: 2026-05-22*

---

## Executive Summary

The Post&L Maastricht project ingests raw logistics, geospatial, and demographic
data and transforms it into an integrated analytical dataset suitable for
optimizing parcel delivery networks in Maastricht.

**Data flow:**
```
Available Data/data_Maastricht_2025.xlsx (raw)
  │
  ├──► Daily Activity Analysis/
  │      └─► final_cluster_summary.xlsx (per-SP demand stats)
  │
  ├──► Initial Clustering/
  │      └─► data_Maastricht_2025_clustered.xlsx (Euclidean assignments)
  │
  ├──► Pathing/
  │      └─► data_Maastricht_2025_assigned.xlsx (road-network distances)
  │
  ├──► data_cleaning_processing/
  │      ├─► master_demographic_dataset.xlsx (main analytical dataset)
  │      └─► service_points_enriched.xlsx (SP-level facts)
  │
  └──► DemographicEDA/
         ├─► 11 standard demographic plots (+ 1 road-network overlay)
         ├─► cluster_profiles_summary.xlsx (cluster-level summaries)
         └─► DEMOGRAPHIC_EDA_REPORT.md (full analysis report)
```

---

## 1. Original Data Source

**File:** `Available Data/data_Maastricht_2025.xlsx`

Contains 5 sheets:

| Sheet | Rows | Key Columns | Purpose |
|---|---|---|---|
| `Service Point Locations` | 35 | Location ID, X, Y, Containing Square | 35 service points (parcel lockers / pickup hubs) |
| `Daily Activity` | 12,775 | Date, Location ID, Deliveries, Pickups, Day of Week, Day Index | 365 days × 35 SPs of parcel flow |
| `CBS Squares` | 284 | Square, Population, Age bands, Households, Income, OAD, X, Y | 284 grid cells (500×500 m) with demographics |
| `Nodes` | 8,098 | NODE ID, X, Y, SQUARE | Road-network nodes (intersections, waypoints) |
| `Edges` | 10,877 | V1, V2, DIST, ONE_WAY, X1, Y1, X2, Y2 | Road-network edges (street segments) |

**Units:**
- Coordinates (X, Y): decimeters (divide by 10 to get meters)
- DIST in Edges: meters
- Dates: YYYY-MM-DD format
- Demographic values: counts, percentages, or indices

---

## 2. Transformation by Folder

### 2.1 `Daily Activity Analysis/`

**Process:**
Aggregate daily parcel flow across service points to identify temporal patterns
and capacity bottlenecks.

**Input:** `Daily Activity` sheet (12,775 rows)

**Outputs:**
- `final_cluster_summary.xlsx` — per-SP statistics:
  - `Peak_Total_Volume` (max single-day volume)
  - `Avg_Daily_Volume` (mean daily volume)
  - `CV` (coefficient of variation, volatility)
  - `Num_CBS_Squares` (catchment size)
  - `Bottleneck_Flag` (top 25% by peak volume)
  
- 8 visualisations:
  - `plot1_seasonality.png` — city-wide trend + 7-day rolling avg
  - `plot2_weekly_rhythm.png` — volume distribution by DoW
  - `plot3_composition.png` — deliveries vs pickups stacked bar
  - `plot4_monthly_volume.png` — monthly total bars
  - `plot5_peak_capacity.png` — per-SP peak ranking
  - `plot6_sp_distributions.png` — per-SP distribution boxplots
  - `plot7_dow_by_tier.png` — weekly pattern split by bottleneck tier
  - `plot8_heatmap.png` — SP × DoW volume heatmap

**Key logic:**
- Bottleneck threshold = 75th percentile of peak volumes (flags top-25%)
- Coefficient of Variation = Std / Mean (normalised volatility)
- 7-day rolling average smooths weekday/weekend noise

---

### 2.2 `Initial Clustering/`

**Process:**
Assign each CBS square to its nearest service point using **Euclidean distance**.

**Input:** `CBS Squares` and `Service Point Locations` sheets

**Output:** `data_Maastricht_2025_clustered.xlsx`
- `Assigned_Location_ID` — the nearest SP (by Euclidean distance)
- `Distance_to_Assigned_SP` — distance in decimeters

**Algorithm:**
- Compute 284 × 35 Euclidean distance matrix
- For each square: argmin to find closest SP

**Limitation:**
Euclidean distances underestimate road distances, especially near the Meuse River
(by factors of 1.5–3×).

---

### 2.3 `Pathing/`

**Process:**
Replace Euclidean distances with **Dijkstra shortest-path distances** on the
actual road network.

**Inputs:**
- `Service Point Locations` sheet (35 SPs)
- `Nodes` sheet (8,098 nodes)
- `Edges` sheet (10,877 edges)

**Algorithm:**
1. Build directed graph from Edges; account for one-way streets
2. Match each SP to its nearest network node
3. Run `single_source_dijkstra_path_length` from each of 35 SPs to all nodes
4. Score each node with blended distance: `α × customer_to_sp + (1−α) × sp_to_customer` (α = 0.5)
5. Assign each node to its best-scoring (closest by road) SP
6. Aggregate by CBS square to get per-square mean road distances

**Output:** `Pathing/data_Maastricht_2025_assigned.xlsx`
- `Nodes` sheet (with `service_point_id` added)
- `Edges` sheet (copy)
- `Service Point Locations` sheet (copy)
- **NEW:** `Square_Distances` sheet:
  - `SQUARE`, `main_service_point`, `avg_customer_to_sp_km`, `avg_sp_to_customer_km`, `num_nodes`

**Key change from initial clustering:**
- Mean distance increased ~48 % (1.18 km Euclidean → 1.74 km road-network)
- Max distance 4.78 km → 6.58 km (Meuse River detours now visible)

---

### 2.4 `data_cleaning_processing/`

**Process:**
Integrate all prior outputs into a single master analytical dataset with cleaned
demographics and enriched SP facts.

**Main script:** `data_cleaning_pipeline.py`

**Inputs:**
- Raw `data_Maastricht_2025.xlsx` (all 5 sheets)
- `Initial Clustering/data_Maastricht_2025_clustered.xlsx` (Euclidean assignments)
- `Daily Activity Analysis/final_cluster_summary.xlsx` (peak volumes, etc.)

**Outputs:**

1. **`cbs_squares_clean.xlsx`**
   - CBS demographics with NAs audited and income brackets standardised
   - Added: `X_m`, `Y_m` (coordinates in meters)

2. **`service_points_enriched.xlsx`**
   - 35 SPs with daily activity stats
   - Added: total annual pickups/deliveries, peak daily pickups, pickup rate, suggested capacity
   - Suggested capacity = P95 daily pickups × 1.15 (demand-driven, not flat 200)

3. **`master_demographic_dataset.xlsx` — THE MAIN ANALYTICAL DATASET**
   - 284 rows (one per CBS square)
   - 63 columns including:
     - **Geography:** Square, X, Y, X_m, Y_m
     - **Demographics:** Population, Households, Age bands, Income, OAD, Urbanization tier
     - **Distances (UPDATED):**
       - `Distance_to_SP_km` = road-network Dijkstra distance (from Pathing/)
       - `Distance_to_SP_m` = `Distance_to_SP_km * 1000`
     - **Assignments:** `Assigned_Location_ID` (still Euclidean-based; not yet re-clustered on roads)
     - **Demand:** Pickup_Rate, Suggested_Capacity, Mean_Weekday_Pickups, Mean_Weekend_Pickups, Peak_Daily_Pickups
     - **Cluster stats:** Cluster_Total_Population, Cluster_Mean_OAD, Mean_Weekday_Pickups per cluster
     - **Data quality flags:** Is_Populated, Is_Urban_Core, Is_Suburban, Is_Rural_Outskirts, Income_Is_Imprecise, Has_Partial_NA

---

### 2.5 `DemographicEDA/`

**Process:**
Exploratory analysis of demographics and their relationship to parcel demand,
using the master dataset as input.

**Main script:** `demographic_eda_pipeline.py`

**Inputs:**
- `master_demographic_dataset.xlsx` (Master_EDA_Dataset sheet)
- `service_points_enriched.xlsx` (Service_Points_Enriched sheet)
- Raw data for network overlay

**Outputs:**

1. **12 PNG visualisations:**
   - Plots 1–11: Standard demographic EDA
     - Plot 01: Population density heatmap (OAD + population)
     - Plot 02: Urbanization tier map (urban core / suburban / rural)
     - Plot 03: Income choropleth (by income midpoint)
     - Plot 04: Elderly population map (Age 65+)
     - Plot 05: Young adult map (Age 15–24)
     - Plot 06: **Distance to SP map** (now road-network, not Euclidean)
     - Plot 07: Pickup rate map
     - Plot 08: City-wide age pyramid
     - Plot 09: Cluster profiles heatmap (normalised)
     - Plot 10: SP capacity stress chart
     - Plot 11: Cluster typology summary
   
   - **Plot 12 (new):** `network_overlay_map.png`
     - Full road network (edges + nodes) as backdrop
     - CBS squares coloured by cluster assignment (HSV colormap)
     - SP stars with Location ID labels
     - Reveals spatial correlation between road network, demographics, and cluster boundaries

2. **`cluster_profiles_summary.xlsx`**
   - 35 rows (one per SP cluster)
   - ~45 columns: population, OAD, age distribution, income, pickup rate, capacity, distance, etc.
   - Includes correlation analysis (Pearson & Spearman) between cluster demographics and pickup behavior

3. **`DEMOGRAPHIC_EDA_REPORT.md`**
   - Comprehensive written analysis (~1,100 lines)
   - Sections:
     - Executive summary (reading guide)
     - City-wide overview (population, age, income, urbanization, operations)
     - Spatial distribution (7 maps described)
     - Cluster profiles (35 SPs × ~45 metrics)
     - Cluster typology (6 working hypotheses: Student/Young Urban, Elderly Residential, etc.)
     - Demand baseline (Maastricht vs. national parcel intensity)
     - Pickup behavior cross-analysis (correlations with demographic variables)
     - Data quality notes (missing data by variable and tier)
     - Limitations and next steps

---

## 3. Key Transformations & Changes

### 3.1 Coordinate Systems

| Source | Original Unit | In Master Dataset | Usage |
|---|---|---|---|
| CBS X, Y | Decimeters | X_m = X/10 (meters) | All spatial plots |
| Nodes X, Y | Decimeters | X_m = X/10 (meters) | Road network overlay |
| SP X, Y | Decimeters | X_m = X/10 (meters) | SP star positions |

### 3.2 Distance Metrics

| Metric | Definition | Used in |
|---|---|---|
| `Distance_to_SP_km` (original) | Euclidean, from square centroid to assigned SP | Plots 1–11 in first EDA run |
| `Distance_to_SP_km` (updated) | Dijkstra road-network, customer→SP, mean for square | Current master_demographic_dataset.xlsx |
| `Cluster_Mean_Distance_km` | Per-cluster aggregate of Distance_to_SP_km | Cluster profiles, correlation analysis |

**Impact:** Road-network correlation with pickup rate = −0.449 (p = 0.007),
vs. weaker Euclidean signal. Suggests road friction is a real driver of pickup propensity.

### 3.3 Cluster Assignments

| Stage | Method | Rationale | Current Status |
|---|---|---|---|
| Initial | Euclidean nearest SP | Fast, baseline | Still in master_demographic_dataset.xlsx |
| Intermediate (Pathing) | Dijkstra road-network nearest SP | Realistic travel costs | Computed but NOT in master |
| Proposed (v2) | Re-cluster on road distances | Consistency with new distance metric | Flagged as next step |

**Note:** Current assignments in `Assigned_Location_ID` reflect initial Euclidean clustering.
Re-running assignments on road-network distances is listed as a future step.

---

## 4. State of Key Files

### 4.1 `master_demographic_dataset.xlsx`

**Current (May 2026):**
- 284 CBS squares × 63 columns
- `Distance_to_SP_km` = **road-network Dijkstra distances** (updated via Pathing output)
- `Assigned_Location_ID` = **still Euclidean-based** (not re-clustered)
- All cluster aggregations reflect Euclidean catchments

**Rationale for mixed approach:**
- Conservative: only update distance values, not cluster assignments
- Avoids cascading re-computation of cluster statistics
- Allows correlation analysis to isolate effect of distance metric

### 4.2 `data_Maastricht_2025.xlsx` (original)

**Status:** Unchanged. Acts as the immutable source of truth.

**Usage:** Re-read fresh by each pipeline stage to ensure consistency.

---

## 5. Process Summary by Objective

### If building DemographicsEDAV2 or a new master_dataset:

**Step 1: Choose distance metric**
- Current: road-network (Pathing output)
- Future option: add "distance to nearest competitor SP" for market analysis

**Step 2: Decide on cluster assignments**
- Option A (current): keep Euclidean assignments (Assigned_Location_ID), swap distance metrics only
- Option B: re-cluster on road distances (Pathing main_service_point), recompute all cluster stats
- Option C: introduce assignment flexibility (e.g. consider 2nd/3rd nearest SPs)

**Step 3: Enrich demographics**
- Add derived ratios: age dependency, HH type percentages, income groups
- Current: done in data_cleaning_pipeline.py (lines 145–190)
- Future: add housing type analysis, immigrant share, economic concentration

**Step 4: Link demand to catchment**
- Current: via Assigned_Location_ID (one SP per square)
- Future: via weighted allocation (square split across multiple SPs)

**Step 5: Run EDA**
- Current: demographic_eda_pipeline.py (12 plots + cluster profiles + report)
- Future: add time-series stability analysis, competitor proximity, cannibalization metrics

---

## 6. Data Quality Notes

| Issue | Scope | Impact | Workaround |
|---|---|---|---|
| Age data incomplete | 54/216 populated squares | Some age-based clusters have NaN | Filter to `Age*_Pct.notna()` subsets |
| Income data missing | 68/216 squares no data, 56/216 imprecise | Income-based segmentation unreliable | Use OAD and age as proxies |
| Vacant houses NaN | 162/284 squares (57%) | Household-based metrics weak | Use Population / Households ratio instead |
| CBS assigns some squares to >1 SP | 3 "dual" squares | Cluster stats ambiguous for these SPs | Keep 2 SPs in analysis; note dependency |
| Meuse River data gaps | 5 northern grid cells | Sparse network coverage | No road-route possible for some pairs |

---

## 7. Critical Decisions & Assumptions

| Decision | Assumption | Sensitivity |
|---|---|---|
| **Bottleneck = 75th percentile** | Top 25% of SPs face critical capacity risk | Tunable; could use 80th or 90th percentile |
| **Pickup rate = annual pickups / parcels** | Rate is stable within year; no strong seasonality | Check via monthly breakdown (Plot 4) |
| **Single SP per square** | Customers always go to nearest; no choice | Reality: customers may drive to preferred SP |
| **Road distance = customer→SP only** | Pickup cost = delivery cost (symmetric); α=0.5 | Could weight delivery higher in cost model |
| **Euclidean cluster assignments retained** | Cluster labels are stable under road-distance re-clustering | May not hold near Meuse River |

---

## 8. Recommended Next Steps

### For DemographicsEDAV2:
1. Re-cluster CBS squares on Pathing output (main_service_point)
2. Recompute cluster aggregates (population, OAD, age, income, demand)
3. Add market-analysis plots: competitor proximity, cannibalization risk
4. Segment by income + urbanization × distance (9-cell matrix)

### For new master_dataset:
1. Decide: keep Euclidean assignments or switch to road-network?
2. If switching: also update all cluster statistics (do not mix)
3. Add columns:
   - `Distance_to_2nd_Nearest_SP` (for multi-modal routing scenarios)
   - `Num_Nearby_SPs_within_5km` (for consolidation analysis)
   - `Market_Share_Estimate` (if external data available)
4. Validate: re-run EDA, verify correlation patterns remain sensible

---

*Generated 2026-05-22 — `PROJECT_RECAP.md`*
*Reference for DemographicsEDAV2 and future master_dataset iterations.*
