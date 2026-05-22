# eLabs2Case2 - Project Structure

## Directory Overview

```
eLabs2Case2/
├── Available Data/
│   └── data_Maastricht_2025.xlsx
├── Initial Clustering/
│   ├── clustering_assignment.py
│   ├── clustering_assignment.png
│   ├── data_Maastricht_2025_clustered.xlsx
│   └── data_Maastricht_clusters.xlsx
├── data_cleaning_processing/
│   ├── data_cleaning_pipeline.py
│   ├── 00_data_inspection_report.txt
│   ├── 01_na_audit_cbs_squares.csv
│   ├── 02_income_label_mapping.csv
│   ├── cbs_squares_clean.xlsx
│   ├── service_points_enriched.xlsx
│   ├── master_demographic_dataset.xlsx
│   └── cleaning_summary.md
├── DemographicEDA/
│   ├── demographic_eda_pipeline.py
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
│   ├── cluster_profiles_summary.xlsx
│   └── DEMOGRAPHIC_EDA_REPORT.md
├── FOLDER_STRUCTURE.md (this file)
├── DATA_CLEANING_REPORT.md
├── PIPELINE_SUMMARY.md
├── PostL_Case_Summary.md
└── Gap_Analysis_PostL.md
```

## Detailed Structure

### 📁 `Available Data/`
**Purpose**: Raw input data — do not modify

| File | Description |
|------|-------------|
| `data_Maastricht_2025.xlsx` | Master data: 5 sheets — Service Point Locations (35 rows), Daily Activity (12,775 rows), CBS Squares (284 rows, 28 cols), Nodes (8,098), Edges (10,877) |

### 📁 `Initial Clustering/`
**Purpose**: Ana W.'s nearest-neighbour Euclidean clustering pipeline and outputs

| File | Description |
|------|-------------|
| `clustering_assignment.py` | Pipeline script: loads data, computes distances, assigns CBS squares to nearest SP, plots results |
| `clustering_assignment.png` | 300 DPI scatter plot of cluster assignments |
| `data_Maastricht_2025_clustered.xlsx` | **Primary** clustering output: CBS Squares with `Assigned_Location_ID` and `Distance_to_Assigned_SP` |
| `data_Maastricht_clusters.xlsx` | Alternative/intermediate clustering artifact |

### 📁 `data_cleaning_processing/`
**Purpose**: Camilo's data cleaning pipeline — produces analysis-ready master dataset for EDA

#### Script
| File | Description |
|------|-------------|
| `data_cleaning_pipeline.py` | Full 6-step cleaning pipeline: inspects all files, fixes coordinate units, builds CBS master table, normalises income labels, enriches SPs with activity stats, assembles master dataset |

#### Diagnostic Outputs
| File | Description |
|------|-------------|
| `00_data_inspection_report.txt` | Shape, dtypes, first 3 rows, NA counts for every sheet in every input file |
| `01_na_audit_cbs_squares.csv` | Per-column NA count, NA %, type, and High-NA flag (≥40%) |
| `02_income_label_mapping.csv` | Raw Dutch/English income label → clean English label + midpoint + bracket width |

#### Analysis-Ready Outputs
| File | Rows × Cols | Description |
|------|-------------|-------------|
| `cbs_squares_clean.xlsx` | 284 × 42 | Cleaned CBS Squares with coordinate fix, population flags, income normalisation, NA strategy applied |
| `service_points_enriched.xlsx` | 35 × 25 | SPs with full 2025 Daily Activity stats, cluster sizes, and `Shares_Square_With_Another_SP` flag |
| `master_demographic_dataset.xlsx` | 284 × 56 (main sheet) | Multi-sheet Excel: CBS_Squares_Clean, Service_Points_Enriched, Master_EDA_Dataset, NA_Audit, Income_Mapping, Data_Cleaning_Log |
| `cleaning_summary.md` | — | Plain-English report of all cleaning decisions, unit fix, capacity comparison, growth note |

### 📁 `DemographicEDA/`
**Purpose**: Camilo's demographic EDA pipeline — cluster profiles, typology, and visualisations from the master dataset

#### Script
| File | Description |
|------|-------------|
| `demographic_eda_pipeline.py` | Full 9-step EDA pipeline: loads master dataset, computes derived ratios, builds cluster profiles, assigns typologies, produces 11 PNGs, computes demand baseline, runs correlations, saves Excel + Markdown report |

#### Spatial / Map Visualisations (PNGs)
| File | Description |
|------|-------------|
| `01_population_density_heatmap.png` | Bubble map of population per CBS square sized by population, coloured by OAD |
| `02_urbanization_tier_map.png` | Scatter plot coloured by urbanization tier (Urban Core / Suburban / Rural) |
| `03_income_choropleth.png` | Income midpoint choropleth; grey = no data |
| `04_elderly_proportion_map.png` | Share of population aged 65+ per square |
| `05_young_adult_proportion_map.png` | Share of population aged 15–24 per square |
| `06_distance_to_sp_map.png` | CBS square colour-coded by distance to assigned SP (km) |
| `07_pickup_rate_map.png` | SP locations sized by suggested capacity, coloured by pickup rate |

#### Summary Visualisations (PNGs)
| File | Description |
|------|-------------|
| `08_city_population_pyramid.png` | City-wide age pyramid (Male vs. Female by 5 age bands) |
| `09_cluster_profiles_heatmap.png` | 35-cluster × 6-indicator z-score heatmap |
| `10_capacity_stress_chart.png` | Horizontal bar chart: suggested capacity vs. P95 daily demand per SP |
| `11_cluster_typology_summary.png` | Bar chart of cluster typology distribution |

#### Analysis Outputs
| File | Rows × Cols | Description |
|------|-------------|-------------|
| `cluster_profiles_summary.xlsx` | Multi-sheet | Sheets: Cluster_Profiles (35 × 45), Pickup_Rate_Correlations, Capacity_Correlations, City_Stats |
| `DEMOGRAPHIC_EDA_REPORT.md` | — | Full narrative EDA report with all computed city-wide stats, typology breakdown, demand baseline, and correlation findings |

---

### 📄 Root-Level Documents

| File | Description |
|------|-------------|
| `DATA_CLEANING_REPORT.md` | Full narrative report of the data cleaning process: all decisions, numbers, and outputs |
| `PIPELINE_SUMMARY.md` | Technical summary of the Initial Clustering pipeline |
| `PostL_Case_Summary.md` | Full project briefing: business problem, dataset descriptions, team tasks, open questions |
| `Gap_Analysis_PostL.md` | Deep gap analysis: coordinate unit bug, LP formulation gaps, demand model gaps, income encoding issues |

## Data Flow

```
Available Data/data_Maastricht_2025.xlsx
  │
  ├─[CBS Squares + SP Locations]──► Initial Clustering/clustering_assignment.py
  │                                         │
  │                                         ▼
  │                          data_Maastricht_2025_clustered.xlsx
  │                                         │
  └─[All 5 sheets + clustered output]──► data_cleaning_processing/data_cleaning_pipeline.py
                                                  │
                            ┌─────────────────────┼──────────────────────┐
                            ▼                     ▼                      ▼
               cbs_squares_clean.xlsx  service_points_enriched.xlsx  master_demographic_dataset.xlsx
                                                  │
                                                  ▼
                                    DemographicEDA/demographic_eda_pipeline.py
                                                  │
                            ┌─────────────────────┼──────────────────────┐
                            ▼                     ▼                      ▼
                     11 PNG plots     cluster_profiles_summary.xlsx  DEMOGRAPHIC_EDA_REPORT.md
```

## Key Numbers

| Metric | Value |
|--------|-------|
| CBS Squares | 284 |
| Service Points | 35 |
| Populated Squares | 216 |
| Unpopulated Squares (NA pop) | 68 |
| Daily Activity rows | 12,775 (35 SP × 365 days) |
| Clustering Method | Euclidean Distance (Nearest Neighbour) |
| Coordinate unit | Decimeters (X/Y raw) → meters (X_m/Y_m) |
| Squares sharing SP with another SP | 3 pairs flagged |
| High-NA columns (≥40% missing) | 6 (social housing, vacancies, income %, single parent HH) |
| Total city population | 134,580 |
| Total city households | 74,800 |
| Avg persons per household | 1.8 |
| Total annual parcels (2025) | 1,351,852 |
| Maastricht demand vs. national benchmark | 0.39× (0.050 vs. 0.126 parcels/HH/day) |
| Cluster typologies assigned | 6 (Low-Income Dense, Elderly Residential, Mixed, Student/Young Urban, High-Income Residential, Family Suburban) |
| Strongest capacity predictor | Young adult % (Pearson r=0.75, p<0.001) |
