# eLabs2Case2 — Project Structure
*Last updated: 2026-05-24*

## Directory Overview

```
eLabs2Case2/
├── Available Data/
│   └── data_Maastricht_2025.xlsx          ← source of truth, READ-ONLY
├── Initial Clustering/
│   ├── clustering_assignment.py
│   ├── clustering_assignment.png
│   ├── data_Maastricht_2025_clustered.xlsx ← Euclidean record, DO NOT MODIFY
│   └── data_Maastricht_clusters.xlsx
├── data_cleaning_processing/
│   ├── data_cleaning_pipeline.py
│   ├── 00_data_inspection_report.txt
│   ├── 01_na_audit_cbs_squares.csv
│   ├── 02_income_label_mapping.csv
│   ├── cbs_squares_clean.xlsx
│   ├── service_points_enriched.xlsx
│   ├── master_demographic_dataset.xlsx     ← PRIMARY INPUT (284 × 66 cols)
│   └── cleaning_summary.md
├── Pathing/
│   ├── Pathing.py
│   └── data_Maastricht_2025_assigned.xlsx  ← Dijkstra output (Square_Distances sheet)
├── Daily activity analysis/
│   ├── daily_activity.py
│   ├── final_cluster_summary.xlsx          ← Dominik's SP-level activity summary
│   ├── DAILY_ACTIVITY_ANALYSIS.md
│   ├── plot1_seasonality.png
│   ├── plot2_weekly_rhythm.png
│   ├── plot3_composition.png
│   ├── plot4_monthly_volume.png
│   ├── plot5_peak_capacity.png
│   ├── plot6_sp_distributions.png
│   ├── plot7_dow_by_tier.png
│   └── plot8_heatmap.png
├── DemographicEDA/
│   ├── step1_recluster.py                  ← Run 1st: road-network SP reassignment
│   ├── demographic_eda_pipeline.py         ← Run 2nd: 13 plots + cluster profiles
│   ├── eda_daily_pickup.py                 ← Run 3rd: daily crossref + P(d) model
│   ├── 01_population_density_heatmap.png
│   ├── 02_urbanization_tier_map.png
│   ├── 03_income_choropleth.png
│   ├── 04_elderly_proportion_map.png
│   ├── 05_young_adult_proportion_map.png
│   ├── 06_distance_to_sp_map.png
│   ├── 07_pickup_rate_map.png
│   ├── 08_city_population_pyramid.png
│   ├── 09_cluster_profiles_heatmap.png
│   ├── 10_capacity_stress_chart.png
│   ├── 11_cluster_typology_summary.png
│   ├── network_overlay_map.png             ← plot 12 (naming fix pending: → 12_network_overlay_map.png)
│   ├── 13_cluster_reassignment_map.png     ← NEW: Euclidean vs. road-network assignments
│   ├── da_weekly_by_typology.png           ← NEW: weekly volume by typology
│   ├── da_pickup_vs_cv.png                 ← NEW: volatility vs. pickup rate
│   ├── pickup_vs_distance_scatter.png      ← NEW: logistic P(pickup|d) fit
│   ├── cluster_profiles_summary.xlsx       ← 35 × 50, includes reassignment columns
│   ├── typology_activity_crossref.xlsx     ← NEW: daily activity × typology crossref
│   ├── pickup_probability_params.json      ← NEW: P(pickup|d) model handoff artifact
│   ├── partial_corr_income_distance.csv    ← NEW: income significance after distance control
│   ├── DEMOGRAPHIC_EDA_REPORT.md
│   └── EDA_REVIEW_NOTES.md
├── HANDOFF.md                              ← Project handoff with key numbers + open issues
├── EDA_NextSteps.md                        ← NEW: open questions + next analysis steps
├── dataset_descriptions.md                 ← NEW: column-level documentation of all datasets
├── FOLDER_STRUCTURE.md                     ← this file
├── DATA_CLEANING_REPORT.md
├── PIPELINE_SUMMARY.md
├── PostL_Case_Summary.md
└── Gap_Analysis_PostL.md
```

---

## Detailed Structure

### 📁 `Available Data/`
**Purpose:** Raw input data — never modify any file in this folder.

| File | Description |
|------|-------------|
| `data_Maastricht_2025.xlsx` | Master source: 5 sheets — Service Point Locations (35 rows × 4 cols), Daily Activity (12,775 rows × 6 cols), CBS Squares (284 rows × 28 cols), Nodes (8,098 rows × 4 cols), Edges (10,877 rows × 16 cols). All X/Y coordinates are in decimeters; DIST column in Edges is in meters. |

---

### 📁 `Initial Clustering/`
**Purpose:** Euclidean nearest-neighbour clustering pipeline (historical record). The `data_Maastricht_2025_clustered.xlsx` output is a reference baseline — do NOT use its `Assigned_Location_ID` for any analysis. Road-network assignments supersede it.

| File | Description |
|------|-------------|
| `clustering_assignment.py` | Euclidean distance matrix (284 × 35), nearest-SP assignment, PNG output |
| `clustering_assignment.png` | Cluster assignment scatter plot |
| `data_Maastricht_2025_clustered.xlsx` | CBS squares with Euclidean `Assigned_Location_ID` and `Distance_to_Assigned_SP` (in decimeters, do not use) |
| `data_Maastricht_clusters.xlsx` | Intermediate clustering artefact |

---

### 📁 `data_cleaning_processing/`
**Purpose:** Data cleaning and enrichment pipeline producing the primary analysis dataset.

| File | Rows × Cols | Description |
|------|-------------|-------------|
| `data_cleaning_pipeline.py` | — | 6-step pipeline: inspection, coordinate fix, CBS cleaning, income normalisation, SP enrichment, master assembly |
| `00_data_inspection_report.txt` | — | Shape, dtypes, first 3 rows, NA counts for all input sheets |
| `01_na_audit_cbs_squares.csv` | 28 × 4 | Per-column NA count, NA%, type, High-NA flag (≥40%) |
| `02_income_label_mapping.csv` | 8 × 4 | Raw income label → clean label + midpoint + bracket width |
| `cbs_squares_clean.xlsx` | 284 × 42 | Cleaned CBS squares with coordinate fix, population flags, income normalisation |
| `service_points_enriched.xlsx` | 35 × 30 | SPs with full 2025 Daily Activity stats, cluster sizes, `Suggested_Capacity`, `Pickup_Rate` |
| `master_demographic_dataset.xlsx` | 284 × 66 | **Primary analysis dataset.** CBS square demographics + road-network SP assignments + SP operational stats. Sheet: `Master_EDA_Dataset`. |
| `cleaning_summary.md` | — | Plain-English cleaning report |

---

### 📁 `Pathing/`
**Purpose:** Road-network shortest-path computation (Dijkstra). Replaces Euclidean distances for all downstream analyses.

| File | Description |
|------|-------------|
| `Pathing.py` | Builds directed graph from Nodes + Edges, runs Dijkstra from each SP, computes 284×35 distance matrix, outputs Square_Distances sheet |
| `data_Maastricht_2025_assigned.xlsx` | Sheet `Square_Distances`: 310 rows × 6 cols — `SQUARE`, `main_service_point`, `avg_customer_to_sp_km`, `avg_sp_to_customer_km`, `avg_delivery_cost`, `num_nodes` |

---

### 📁 `Daily activity analysis/`
**Purpose:** Dominik's temporal analysis of SP parcel volumes — final outputs, do not regenerate the 8 plots.

| File | Description |
|------|-------------|
| `daily_activity.py` | 4-step pipeline: city-wide temporal analysis, SP aggregation, bottleneck classification, Excel output |
| `final_cluster_summary.xlsx` | 35 rows × 6 cols: Location ID, Peak_Total_Volume, Avg_Daily_Volume, CV, Num_CBS_Squares, Bottleneck_Flag |
| `DAILY_ACTIVITY_ANALYSIS.md` | Full documentation of the daily_activity.py pipeline |
| `plot1_seasonality.png` | City-wide seasonal trend with 7-day rolling average |
| `plot2_weekly_rhythm.png` | Volume distribution by day of week (boxplots) |
| `plot3_composition.png` | Deliveries vs. pickups stacked bar by day of week |
| `plot4_monthly_volume.png` | Monthly total parcel volume |
| `plot5_peak_capacity.png` | Peak single-day volume ranked per SP |
| `plot6_sp_distributions.png` | Daily volume distribution boxplots per SP |
| `plot7_dow_by_tier.png` | Weekly pattern split by bottleneck tier |
| `plot8_heatmap.png` | SP × day-of-week volume heatmap |

---

### 📁 `DemographicEDA/`
**Purpose:** Demographic EDA pipeline — cluster profiles, typology classification, daily-activity cross-analysis, and P(pickup|d) model fitting. Run the three scripts in order.

#### Scripts (run in this order)

| File | Description |
|------|-------------|
| `step1_recluster.py` | **Step 1:** Updates `master_demographic_dataset.xlsx` — replaces Euclidean `Assigned_Location_ID` with road-network nearest SP. Adds `Old_Assigned_Location_ID` and `Assignment_Changed`. Re-joins SP metrics and recomputes cluster aggregates. Result: 75 of 284 squares (26.4%) changed assignment. |
| `demographic_eda_pipeline.py` | **Step 2:** Full 9-step EDA — loads master, computes derived ratios, builds cluster profiles (35 × 50), assigns typologies, produces 13 PNGs, computes demand baseline, runs correlations, saves Excel + Markdown report. |
| `eda_daily_pickup.py` | **Step 3:** Integrates `final_cluster_summary.xlsx` with cluster typology. Produces DA-1 and DA-2 plots. Fits P(pickup|d) logistic model. Runs partial correlation for income. Saves JSON parameters. |

#### Spatial / Map Plots (PNGs)

| File | Plot # | Description |
|------|--------|-------------|
| `01_population_density_heatmap.png` | 1 | OAD and population per CBS square (2-panel) |
| `02_urbanization_tier_map.png` | 2 | Urban Core / Suburban / Rural classification |
| `03_income_choropleth.png` | 3 | Median household income by square; semi-transparent = imprecise bracket |
| `04_elderly_proportion_map.png` | 4 | Proportion aged 65+ per square |
| `05_young_adult_proportion_map.png` | 5 | Proportion aged 15–24 per square |
| `06_distance_to_sp_map.png` | 6 | Road-network Dijkstra distance to nearest SP (km) |
| `07_pickup_rate_map.png` | 7 | Pickup rate map; star size ∝ suggested capacity |
| `08_city_population_pyramid.png` | 8 | City-wide age distribution (total population by band) |
| `09_cluster_profiles_heatmap.png` | 9 | 35-cluster × 11-indicator normalised heatmap |
| `10_capacity_stress_chart.png` | 10 | Suggested capacity vs. P95 daily demand vs. old 200-spot assumption |
| `11_cluster_typology_summary.png` | 11 | Count and mean pickup rate by typology |
| `network_overlay_map.png` | 12 | Road network + CBS cluster overlay (naming fix pending → `12_network_overlay_map.png`) |
| `13_cluster_reassignment_map.png` | 13 | **NEW:** Green = unchanged SP; Red = reassigned square (75 total) |
| `da_weekly_by_typology.png` | DA-1 | **NEW:** Mean daily volume by day of week, one panel per typology |
| `da_pickup_vs_cv.png` | DA-2 | **NEW:** CV vs. pickup rate scatter, coloured by bottleneck status |
| `pickup_vs_distance_scatter.png` | DA-3 | **NEW:** Pickup rate vs. road distance with logistic curve overlay |

#### Analysis Outputs

| File | Rows × Cols | Description |
|------|-------------|-------------|
| `cluster_profiles_summary.xlsx` | 35 × 50 | Sheets: Cluster_Profiles, Pickup_Rate_Correlations, Capacity_Correlations, City_Stats |
| `typology_activity_crossref.xlsx` | 35 × 10 | **NEW.** Sheets: Crossref, Typology_Pivot (bottleneck % and mean volumes by typology), Seasonal_Notes |
| `pickup_probability_params.json` | — | **NEW.** Fitted P(pickup\|d): α=−1.086, β=0.402, R²=0.426. Handoff artifact for LP formulation. |
| `partial_corr_income_distance.csv` | 1 row | **NEW.** Income partial r=−0.260, p=0.131 → drop income from model |
| `DEMOGRAPHIC_EDA_REPORT.md` | — | Full narrative EDA report (updated with reassignment note) |
| `EDA_REVIEW_NOTES.md` | — | Critical issues, missing analyses, unused columns, visual fixes |

---

### 📄 Root-Level Documents

| File | Status | Description |
|------|--------|-------------|
| `HANDOFF.md` | **NEW** | Project handoff: status table, P(pickup\|d) model parameters, key numbers, open issues, execution order |
| `EDA_NextSteps.md` | **NEW** | Answers to 7 open questions: SP sharing, plot gap, LP model hypothesis, DA findings, new plot interpretations, weekday/weekend EDA, elderly paradox |
| `dataset_descriptions.md` | **NEW** | Column-level documentation of every dataset and every transformation from raw source to final outputs |
| `DATA_CLEANING_REPORT.md` | Existing | Full narrative report of the data cleaning process |
| `PIPELINE_SUMMARY.md` | Updated | Full pipeline overview across all 5 stages |
| `PostL_Case_Summary.md` | Existing | Business problem, dataset descriptions, team tasks |
| `Gap_Analysis_PostL.md` | Existing | Deep gap analysis: coordinate bug, LP formulation gaps, demand model gaps |
| `FOLDER_STRUCTURE.md` | **This file** | Directory map with descriptions |

---

## Data Flow Diagram

```
Available Data/data_Maastricht_2025.xlsx  (READ-ONLY source of truth)
  │
  ├─[Daily Activity]──────────────────────────────────────────────────────────┐
  │                                                                             │
  ├─[CBS Squares + SP Locations]──► Initial Clustering/clustering_assignment.py │
  │                                         │ (Euclidean clustering)            │
  │                          data_Maastricht_2025_clustered.xlsx               │
  │                          (Euclidean record — DO NOT USE for analysis)       │
  │                                         │                                   │
  ├─[Nodes + Edges]──────────────► Pathing/Pathing.py                          │
  │                                         │ (Dijkstra 284×35)                 │
  │                          Pathing/data_Maastricht_2025_assigned.xlsx        │
  │                          (road-network nearest SP + distances)              │
  │                                         │                                   ▼
  └─[All 5 sheets + clustered output]──► data_cleaning_pipeline.py ◄── Daily Activity
                                                  │
                            ┌─────────────────────┼──────────────────────┐
                            ▼                     ▼                      ▼
               cbs_squares_clean.xlsx  service_points_enriched.xlsx  master_demographic_dataset.xlsx
               (284 × 42)             (35 × 30)                      (284 × 63 initially)
                                                                           │
                                                                           ▼
                                                         step1_recluster.py  ◄── Pathing output
                                                                           │
                                                         master_demographic_dataset.xlsx
                                                         (284 × 66: road-network assignments,
                                                          75 squares reassigned)
                                                                           │
                                                                           ▼
                                               demographic_eda_pipeline.py
                                                                           │
                           ┌───────────────────────────┼───────────────────────────────┐
                           ▼                           ▼                               ▼
                    13 PNG plots          cluster_profiles_summary.xlsx    DEMOGRAPHIC_EDA_REPORT.md
                                          (35 × 50)
                                                  │
                                                  ▼
                         eda_daily_pickup.py  ◄── final_cluster_summary.xlsx
                                                  │
              ┌────────────────────────────────────┼───────────────────────────┐
              ▼                                    ▼                            ▼
typology_activity_crossref.xlsx   pickup_probability_params.json  partial_corr_income_distance.csv
+ 3 new PNG plots                 (α=−1.086, β=0.402, R²=0.426)
```

---

## Pipeline Execution Order

To reproduce all outputs from scratch:
```powershell
# 1. Rebuild master demographic dataset (if needed)
python data_cleaning_processing/data_cleaning_pipeline.py

# 2. Re-cluster on road-network distances (updates master)
python DemographicEDA/step1_recluster.py

# 3. Full EDA pipeline (generates 13 plots + cluster profiles)
python DemographicEDA/demographic_eda_pipeline.py

# 4. Daily activity integration + P(pickup|d) model
python DemographicEDA/eda_daily_pickup.py
```

---

## Key Numbers

| Metric | Value |
|--------|-------|
| CBS Squares | 284 total (216 populated, 68 unpopulated) |
| Service Points | 35 |
| Road network nodes | 8,098 |
| Road network edges | 10,877 (8,545 bidirectional + 2,332 one-way) |
| Daily Activity rows | 12,775 (35 SPs × 365 days) |
| Initial clustering method | Euclidean nearest-neighbour (decimeters) |
| Road-network clustering | Dijkstra shortest path (meters/km) |
| Squares reassigned (Euclidean → road-network) | 75 / 284 (26.4%) |
| Mean road-network distance to SP (populated squares) | 1.451 km |
| City-wide pickup rate | 64.3% |
| Total annual parcels (2025) | 1,351,852 |
| Cluster typologies | 5: Low-Income Dense (12), Elderly Residential (7), Mixed/General Urban (6), High-Income Residential (6), Student/Young Urban (4) |
| P(pickup\|d) logistic model | α=−1.086, β=0.402, R²=0.426 |
| Distance–pickup Pearson r | −0.647 (p < 0.001, N=35) |
| SP pairs sharing a CBS square | 3 pairs: (1934, 4440), (5706, 6908), (931, 1176) |
| Bottleneck SPs (top-25% peak volume) | 9 of 35 |
| Demand vs. national benchmark | 0.39× (Post&L market share, not full city) |
| 2030 demand multiplier | ×1.117 (2.24% CAGR × 5 years) |
