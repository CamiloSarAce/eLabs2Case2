# Post&L Maastricht — Dataset Descriptions & Transformation Log
*Author: Camilo | Date: 2026-05-24*
*Purpose: Full column-level documentation of every dataset, tracing each transformation from the raw source file through every script to every output file. Intended for handoff to team members and AI tools that need full data context.*

---

## How to Read This Document

Each section covers one dataset. The header shows the file path and the script that produced or last modified it. Columns are grouped into:
- **Source columns** — present in the raw input, carried through unchanged
- **Added columns** — computed by the listed script

Units note: Raw X/Y coordinates in all sheets of `data_Maastricht_2025.xlsx` are in **decimeters (dm)**. All downstream scripts convert to meters: `X_m = X / 10`, `Y_m = Y / 10`.

---

## 1. `Available Data/data_Maastricht_2025.xlsx` — Raw Source (READ-ONLY)

**Script:** None — this is the source of truth. Never modify.

### Sheet 1: `Service Point Locations` (35 rows × 4 columns)

Each row is one postal service point (SP) in Maastricht operated by Post&L.

| Column | Type | Unit | Description |
|---|---|---|---|
| `Location ID` | integer | — | Unique SP identifier (e.g., 753, 3343). Used as the primary join key across all datasets. |
| `X` | float | decimeters | Eastings coordinate in the Dutch RD (Rijksdriehoeksmeting) coordinate system. Divide by 10 for meters. |
| `Y` | float | decimeters | Northings coordinate in RD. Divide by 10 for meters. |
| `Containing Square` | string | — | The CBS 500×500 m grid square identifier in which the SP is located (e.g., `E1775N3155`). Three pairs of SPs share the same containing square — see `Shares_Square_With_Another_SP` flag in downstream datasets. |

---

### Sheet 2: `Daily Activity` (12,775 rows × 6 columns)

One row per SP per calendar day in 2025. 35 SPs × 365 days = 12,775 rows. This is the primary operational data source.

| Column | Type | Unit | Description |
|---|---|---|---|
| `Date` | date | YYYY-MM-DD | Calendar date of the observation. Covers 2025-01-01 through 2025-12-31. |
| `Day Index` | integer | days | Sequential day number, 1–365. Day 1 = 2025-01-01. |
| `Day of Week` | string | — | Full English day name (e.g., "Wednesday", "Saturday"). Used in weekly pattern analyses. |
| `Location ID` | integer | — | Foreign key linking to `Service Point Locations.Location ID`. |
| `Deliveries` | integer | parcels | Number of parcels delivered to customers (home delivery) from this SP on this day. |
| `Pickups` | integer | parcels | Number of parcels picked up by customers at this SP on this day. |

**Derived at source:** None — all 6 columns are raw.

**Downstream:** `Deliveries + Pickups = Total_Volume` is computed in `daily_activity.py` and `eda_daily_pickup.py`. `Pickup_Rate = annual Pickups / annual (Deliveries + Pickups)` is computed in `data_cleaning_pipeline.py`.

---

### Sheet 3: `CBS Squares` (284 rows × 28 columns)

CBS (Centraal Bureau voor de Statistiek) 500×500 m statistical grid squares covering the Maastricht study area. Each row is one square. 216 of 284 are populated; 68 are unpopulated (industrial zones, parks, water).

| Column | Type | Unit | Description |
|---|---|---|---|
| `Square` | string | — | CBS square identifier (e.g., `E1725N3160`). Encodes the approximate Easting/Northing grid position (in 250 dm units). Primary join key for CBS data. |
| `Population` | float | persons | Total resident population in the square. NaN for unpopulated squares. |
| `Male` | float | persons | Number of male residents. NaN if below CBS disclosure threshold (~< 10 persons). |
| `Female` | float | persons | Number of female residents. Same disclosure rules as `Male`. |
| `Age0-14` | float | persons | Residents aged 0–14. NaN below threshold. |
| `Age15-24` | float | persons | Residents aged 15–24. Used as student/youth area proxy. |
| `Age25-44` | float | persons | Residents aged 25–44 (young working age). |
| `Age45-64` | float | persons | Residents aged 45–64 (mature working age). |
| `Age65+` | float | persons | Residents aged 65+. High values indicate elderly residential areas. |
| `Households` | float | households | Number of private households. Used as demand denominator. |
| `Single-person households` | float | households | One-person households. High in student/young urban areas. |
| `Multi-person households w/o kids` | float | households | Multi-person HH without children (couples, flatmates). |
| `Single parent households` | float | households | Single-parent households. High NA rate (56.7%). |
| `Two-parent households` | float | households | Two-parent households with children. Proxy for family zones. |
| `Houses` | float | dwellings | Total number of dwellings (including non-occupied). |
| `Home ownership %` | float | % | Share of dwellings that are owner-occupied. |
| `Rental %` | float | % | Share of dwellings that are rented. High NA rate (46.8%). |
| `Social housing %` | float | % | Share of dwellings that are social housing. High NA rate (56.7%). |
| `Vacant houses` | float | dwellings | Number of vacant dwellings. High NA rate (57.0%). |
| `Avg. home value k€` | float | thousands € | Average WOZ (property valuation) value per dwelling. Proxy for real estate market. |
| `OAD houses / km2` | float | addresses/km² | CBS *Omgevingsadressendichtheid* — address density per square kilometre. **Note: this is ADDRESSES per km², not households per km².** Range 6–4,521. Used for urbanisation classification. |
| `Urbanization index` | float | — | CBS's own ordinal urbanisation classification (1–5 scale). Not directly used; see `Is_Urban_Core` etc. in master dataset. |
| `Median household income` | string | — | CBS income bracket label in mixed Dutch/English (e.g., "60-80 above middle", "00-40 laag tot onder midden"). **Ordinal categorical, not numeric.** Contains both precise 20-point brackets and imprecise 40-point brackets. Normalised in `data_cleaning_pipeline.py`. |
| `Percentage low income households` | float | % | Share of households in lowest income quintile. High NA rate (57.7%). |
| `Percentage high income households` | float | % | Share of households in highest income quintile. High NA rate (57.7%). |
| `Distance nearest supermarket in km` | float | km | Road or straight-line distance to the nearest supermarket. Proxy for walkability/retail accessibility. Not yet used in modelling. |
| `X` | float | decimeters | Eastings of the CBS square centroid in RD coordinates. **Divide by 10 for meters.** |
| `Y` | float | decimeters | Northings of the CBS square centroid in RD coordinates. **Divide by 10 for meters.** |

---

### Sheet 4: `Nodes` (8,098 rows × 4 columns)

Road network nodes (intersections and endpoints) in the Maastricht road graph.

| Column | Type | Unit | Description |
|---|---|---|---|
| `NODE ID` | integer | — | Unique node identifier. Used as vertex index in graph construction. |
| `X` | float | decimeters | Eastings of the node in RD coordinates. Divide by 10 for meters. |
| `Y` | float | decimeters | Northings of the node in RD coordinates. Divide by 10 for meters. |
| `SQUARE` | string | — | CBS square in which this node falls (e.g., `E1790N3150`). Links road network to CBS grid. |

---

### Sheet 5: `Edges` (10,877 rows × 16 columns)

Road network edges (street segments) connecting pairs of nodes. 8,545 bidirectional + 2,332 one-way edges.

| Column | Type | Unit | Description |
|---|---|---|---|
| `EDGE ID` | string | — | Unique edge identifier (e.g., `e10525`). |
| `V1` | integer | — | Start node ID (foreign key to `Nodes.NODE ID`). |
| `V2` | integer | — | End node ID. For bidirectional edges, both directions are traversable. |
| `DIST` | float | meters | Edge length in meters (already in meters — do NOT divide by 10). Used directly as edge weight in Dijkstra's algorithm. |
| `ONE_WAY` | boolean | — | True = this edge can only be traversed from V1 to V2. False = bidirectional. 2,332 one-way edges in the network. |
| `TYPE` | string | — | Road type (e.g., `residential`, `busway`, `pedestrian`, `service`, `primary`). Used to identify edges unsuitable for delivery vehicles. Pedestrian and busway edges (~22% of network) may be excluded from vehicle routing. |
| `NAME` | string | — | Street name (Dutch). For human reference only. |
| `MAX_SPEED` | integer | km/h | Speed limit on this edge. Used for travel-time calculations. Range 5–50 km/h. 5 km/h edges indicate pedestrian paths. |
| `Unnamed: 8` | — | — | Empty column (artefact of Excel export). Can be ignored. |
| `X1` | float | decimeters | Easting of V1 in RD coordinates. Used for spatial visualisation. |
| `Y1` | float | decimeters | Northing of V1. |
| `X2` | float | decimeters | Easting of V2. |
| `Y2` | float | decimeters | Northing of V2. |
| `Square 1` | string | — | CBS square containing V1. |
| `Square 2` | string | — | CBS square containing V2. |
| `Square mid` | string | — | CBS square containing the midpoint of the edge. |

---

## 2. `Initial Clustering/data_Maastricht_2025_clustered.xlsx`

**Script:** `Initial Clustering/clustering_assignment.py`
**Purpose:** Assigns each CBS square to its nearest SP using Euclidean distance.
**Status:** Historical record — do NOT use for road-network analysis. The `Assigned_Location_ID` in this file is Euclidean-based and has been superseded by the road-network assignment in `master_demographic_dataset.xlsx`.

### Sheet: `CBS Squares` (284 rows)

Contains all 28 columns from `data_Maastricht_2025.xlsx` CBS Squares sheet, plus:

| Added Column | Type | Unit | Description |
|---|---|---|---|
| `Assigned_Location_ID` | integer | — | SP that is nearest to this square by Euclidean distance (decimeter units, uncorrected). **Superseded by road-network assignment.** |
| `Distance_to_Assigned_SP` | float | decimeters | Euclidean distance from square centroid to assigned SP, in raw decimeters. **Do NOT use for any cost or analysis computation.** |

---

## 3. `data_cleaning_processing/cbs_squares_clean.xlsx`

**Script:** `data_cleaning_processing/data_cleaning_pipeline.py`
**Purpose:** Cleaned and enriched CBS Squares with coordinate fix, population flags, and income normalisation.
**Rows × Cols:** 284 × 42

### Source columns
All 28 columns from `data_Maastricht_2025.xlsx` CBS Squares, carried through with the following corrections applied:
- `OAD houses / km2` trailing space stripped
- `Avg. home value k€` encoding fixed (was `Avg. home value k�`)

### Added columns

| Added Column | Type | Unit | Source / Formula | Description |
|---|---|---|---|---|
| `X_m` | float | meters | `X / 10` | Easting in meters (corrected unit). Use this for all spatial computations. |
| `Y_m` | float | meters | `Y / 10` | Northing in meters. Use this for all spatial computations. |
| `Is_Populated` | boolean | — | `Population.notna() & Population > 0` | True for 216 squares; False for 68 unpopulated squares. |
| `Population_Status` | string | — | Categorical: "Populated", "No Data (NaN)", "Zero Population" | Verbose version of Is_Populated for reporting. |
| `Pct_Cols_Filled` | float | % | Non-NaN count / 28 columns × 100 | Data completeness score per square. |
| `Has_Partial_NA` | boolean | — | At least one of 28 raw columns is NaN | True for 117 populated squares with incomplete data. |
| `Is_Urban_Core` | boolean | — | `OAD > 2,500` | True for 31 squares classified as urban core. |
| `Is_Suburban` | boolean | — | `500 < OAD ≤ 2,500` | True for 122 squares. |
| `Is_Rural_Outskirts` | boolean | — | `OAD ≤ 500 OR unpopulated` | True for 131 squares. |
| `Income_Label_Clean` | string | — | Normalised from raw `Median household income` string | Standardised English income bracket label (e.g., "60–80 above middle"). NaN where no income data. |
| `Income_Midpoint` | float | 0–100 scale | Midpoint of cleaned income bracket | Numeric proxy for income. Wide brackets (40-point width) receive midpoint but are flagged as imprecise. |
| `Income_Bracket_Width` | integer | points | Width of the income bracket (20 or 40) | 20 = precise CBS bracket; 40 = wide/imprecise bracket. |
| `Income_Is_Imprecise` | boolean | — | `Income_Bracket_Width == 40` | True for squares where CBS could only assign a 40-point bracket. |
| `Is_High_Income` | boolean | — | `Income_Midpoint ≥ 70 AND NOT Is_Imprecise` | True for 41 (19%) of populated squares with precise income data. |
| `Is_Low_Income` | boolean | — | `Income_Midpoint ≤ 30 AND NOT Is_Imprecise` | True for 54 (25%) of populated squares with precise income data. |

---

## 4. `data_cleaning_processing/service_points_enriched.xlsx`

**Script:** `data_cleaning_processing/data_cleaning_pipeline.py`
**Purpose:** Adds full 2025 daily activity statistics and cluster metadata to each SP.
**Rows × Cols:** 35 × 30

### Source columns
All 4 columns from `data_Maastricht_2025.xlsx` Service Point Locations:
`Location ID`, `X`, `Y`, `Containing Square`

### Added columns

| Added Column | Type | Unit | Source / Formula | Description |
|---|---|---|---|---|
| `X_m` | float | meters | `X / 10` | Easting in meters. |
| `Y_m` | float | meters | `Y / 10` | Northing in meters. |
| `Total_Annual_Pickups` | integer | parcels | Sum of `Pickups` over all 365 days | Total parcels picked up at this SP in 2025. |
| `Total_Annual_Deliveries` | integer | parcels | Sum of `Deliveries` over all 365 days | Total parcels delivered from this SP in 2025. |
| `Mean_Daily_Pickups` | float | parcels/day | Annual pickups / 365 | Average daily pickup volume. |
| `Mean_Daily_Deliveries` | float | parcels/day | Annual deliveries / 365 | Average daily delivery volume. |
| `Peak_Daily_Pickups` | float | parcels | 95th percentile of daily pickup counts | P95 daily pickup demand — used for capacity estimation. |
| `Peak_Daily_Deliveries` | float | parcels | 95th percentile of daily delivery counts | P95 daily delivery demand. |
| `Max_Daily_Pickups` | integer | parcels | Maximum single-day pickups in 2025 | Absolute peak — useful for stress testing. |
| `Max_Daily_Deliveries` | integer | parcels | Maximum single-day deliveries | Absolute peak for deliveries. |
| `Std_Daily_Pickups` | float | parcels | Standard deviation of daily pickups | Volatility measure. |
| `Std_Daily_Deliveries` | float | parcels | Standard deviation of daily deliveries | Volatility measure. |
| `Mean_Weekday_Pickups` | float | parcels/day | Mean pickups on Mon–Fri only | Weekday-specific demand. Used for operating-hours analysis. |
| `Mean_Weekday_Deliveries` | float | parcels/day | Mean deliveries on Mon–Fri only | Weekday deliveries. |
| `Mean_Weekend_Pickups` | float | parcels/day | Mean pickups on Sat–Sun only | Weekend demand. |
| `Mean_Weekend_Deliveries` | float | parcels/day | Mean deliveries on Sat–Sun only | Weekend deliveries. |
| `Total_Annual_Parcels` | integer | parcels | `Total_Annual_Pickups + Total_Annual_Deliveries` | Total parcel throughput for capacity benchmarking. |
| `Pickup_Rate` | float | proportion (0–1) | `Total_Annual_Pickups / Total_Annual_Parcels` | Fraction of parcels that were picked up (vs. delivered). City-wide average = 0.643. |
| `Suggested_Capacity` | integer | spots/day | `ceil(Peak_Daily_Pickups × 1.15)` | Demand-driven capacity estimate with 15% buffer above P95. Replaces old flat assumption of 200 spots/SP. |
| `Cluster_Square_Count` | integer | squares | Count of CBS squares assigned to this SP | From Euclidean clustering output. Updated in step1_recluster.py for road-network clusters. |
| `Cluster_Populated_Squares` | integer | squares | Count of populated squares in cluster | `Is_Populated == True` within cluster. |
| `Cluster_Total_Population` | integer | persons | Sum of `Population` across cluster squares | Total residents served by this SP (populated squares only). |
| `Cluster_Total_Households` | integer | households | Sum of `Households` across cluster squares | Total households for demand estimation. |
| `Cluster_Mean_OAD` | float | addresses/km² | Mean OAD across all squares in cluster | All-squares (including unpopulated) OAD average. |
| `Cluster_Mean_OAD_Populated` | float | addresses/km² | Mean OAD for populated squares in cluster | More reliable urbanisation indicator. |
| `Shares_Square_With_Another_SP` | boolean | — | True if Containing Square also contains another SP | Flags the 3 duplicate-square SP pairs (SP 1934/4440, SP 5706/6908, SP 931/1176). |

---

## 5. `data_cleaning_processing/master_demographic_dataset.xlsx` — Sheet: `Master_EDA_Dataset`

**Script (initial build):** `data_cleaning_processing/data_cleaning_pipeline.py`
**Script (road-network update):** `DemographicEDA/step1_recluster.py`
**Purpose:** Primary analysis dataset combining CBS square demographics with SP operational data and road-network cluster assignments.
**Rows × Cols:** 284 rows × 66 columns (after step1_recluster.py)

### Columns 1–28: CBS raw data
Identical to columns in `CBS Squares` sheet of `data_Maastricht_2025.xlsx`. See §1 Sheet 3 above for descriptions.

### Columns 29–47: Added by `data_cleaning_pipeline.py`

| Column | Type | Unit | Description |
|---|---|---|---|
| `Assigned_Location_ID` | integer | — | SP assigned to this square. **After step1_recluster.py, this is the road-network nearest SP (Dijkstra).** Before that script, it was Euclidean-based. |
| `Distance_to_Assigned_SP` | float | decimeters | Euclidean distance to original assigned SP. **Superseded — do NOT use for distances.** Left in for historical comparison only. |
| `X_m` | float | meters | `X / 10` — easting in meters. |
| `Y_m` | float | meters | `Y / 10` — northing in meters. |
| `Distance_to_SP_m` | float | meters | Road-network Dijkstra distance to assigned SP in meters. `Distance_to_SP_km × 1000`. |
| `Distance_to_SP_km` | float | km | **Road-network Dijkstra distance to assigned SP in km.** This is the authoritative distance column — use this for all analyses and model fitting. Populated from `Pathing/data_Maastricht_2025_assigned.xlsx`. City mean (populated squares): 1.451 km. |
| `Is_Populated` | boolean | — | True for 216 squares; False for 68 unpopulated. Filter on this before any population-weighted computation. |
| `Population_Status` | string | — | Verbose categorisation: "Populated", "No Data (NaN)", "Zero Population". |
| `Pct_Cols_Filled` | float | % | Data completeness score (0–100%). |
| `Has_Partial_NA` | boolean | — | True if any of the 28 raw CBS columns is NaN. |
| `Is_Urban_Core` | boolean | — | OAD > 2,500. |
| `Is_Suburban` | boolean | — | 500 < OAD ≤ 2,500. |
| `Is_Rural_Outskirts` | boolean | — | OAD ≤ 500 or unpopulated. |
| `Income_Label_Clean` | string | — | Normalised income bracket label. |
| `Income_Midpoint` | float | 0–100 | Numeric midpoint of income bracket. |
| `Income_Bracket_Width` | integer | — | 20 (precise) or 40 (imprecise). |
| `Income_Is_Imprecise` | boolean | — | True for wide CBS brackets. |
| `Is_High_Income` | boolean | — | Income_Midpoint ≥ 70 and not imprecise. |
| `Is_Low_Income` | boolean | — | Income_Midpoint ≤ 30 and not imprecise. |

### Columns 48–49: Added by `step1_recluster.py`

| Column | Type | Unit | Description |
|---|---|---|---|
| `Old_Assigned_Location_ID` | integer | — | The Euclidean-based SP assignment from before road-network re-clustering. Preserved for comparison and change detection. |
| `Assignment_Changed` | boolean | — | True for squares where the road-network assignment differs from the Euclidean assignment. **75 of 284 squares (26.4%) changed assignment.** |

### Columns 50–62: Added by `step1_recluster.py` (re-joined from `service_points_enriched.xlsx`)

These columns are SP-level statistics joined to each CBS square via the updated `Assigned_Location_ID`. When a square's assignment changes, these columns update to reflect the NEW SP's statistics.

| Column | Type | Unit | Description |
|---|---|---|---|
| `X_m_SP` | float | meters | Easting of the assigned SP in meters. |
| `Y_m_SP` | float | meters | Northing of the assigned SP in meters. |
| `Total_Annual_Pickups` | integer | parcels | Total pickups at the assigned SP in 2025. Inherited from SP — all squares in a cluster share this value. |
| `Total_Annual_Deliveries` | integer | parcels | Total deliveries at the assigned SP. |
| `Mean_Daily_Pickups` | float | parcels/day | Mean daily pickups at the assigned SP. |
| `Mean_Daily_Deliveries` | float | parcels/day | Mean daily deliveries at the assigned SP. |
| `Peak_Daily_Pickups` | float | parcels | P95 peak daily pickups at the assigned SP. |
| `Mean_Weekday_Pickups` | float | parcels/day | Mean weekday pickups at the assigned SP. |
| `Mean_Weekend_Pickups` | float | parcels/day | Mean weekend pickups at the assigned SP. |
| `Total_Annual_Parcels` | integer | parcels | Total annual parcels at the assigned SP. |
| `Pickup_Rate` | float | 0–1 | Annual pickup rate of the assigned SP. Inherited by all squares in the cluster. |
| `Suggested_Capacity` | integer | spots/day | Demand-driven capacity estimate for the assigned SP. |
| `Shares_Square_With_Another_SP` | boolean | — | True if the assigned SP shares its containing square with another SP. |

### Columns 63–66: Added by `step1_recluster.py` (recomputed cluster aggregates)

| Column | Type | Unit | Description |
|---|---|---|---|
| `Cluster_Square_Count` | integer | squares | Number of CBS squares assigned to the same SP (road-network based). |
| `Cluster_Total_Population` | integer | persons | Sum of Population across all squares in the cluster. |
| `Cluster_Mean_OAD` | float | addresses/km² | Mean OAD across all squares in the cluster (including unpopulated). |
| `Cluster_Mean_OAD_Populated` | float | addresses/km² | Mean OAD for populated squares in the cluster only. |

---

## 6. `Pathing/data_Maastricht_2025_assigned.xlsx` — Sheet: `Square_Distances`

**Script:** `Pathing/Pathing.py`
**Purpose:** Dijkstra shortest-path road-network distances from each CBS square centroid to each SP. This is the output of the graph routing computation.
**Rows × Cols:** 310 rows × 6 columns (310 includes all 284 CBS squares plus some road network nodes used internally; the 284 CBS squares are identified by matching `SQUARE` to the CBS square IDs)

| Column | Type | Unit | Description |
|---|---|---|---|
| `SQUARE` | string | — | CBS square identifier. Foreign key linking to `CBS Squares.Square`. Not all 284 squares may appear if some were unreachable in the road network. |
| `main_service_point` | integer | — | The SP (Location ID) with the shortest road-network distance from this square. This becomes `Assigned_Location_ID` in the master dataset after `step1_recluster.py` runs. |
| `avg_customer_to_sp_km` | float | km | Average road-network distance from customer nodes within this square to the assigned SP (customer → SP direction). |
| `avg_sp_to_customer_km` | float | km | Average road-network distance from the assigned SP to customer nodes in this square (SP → customer direction). Typically equals `avg_customer_to_sp_km` for bidirectional roads but may differ near one-way streets. |
| `avg_delivery_cost` | float | € | Estimated delivery cost for this square using the €1.50/km formula: `avg_sp_to_customer_km × 1.50`. |
| `num_nodes` | integer | nodes | Number of road network nodes snapped to this square and used to compute the average distances. |

**Downstream:** `main_service_point` feeds `Assigned_Location_ID` in `master_demographic_dataset.xlsx` via `step1_recluster.py`. `avg_customer_to_sp_km` feeds `Distance_to_SP_km` in the master dataset.

---

## 7. `Daily activity analysis/final_cluster_summary.xlsx`

**Script:** `Daily activity analysis/daily_activity.py`
**Purpose:** Per-SP aggregated daily activity statistics and bottleneck classification.
**Rows × Cols:** 35 rows × 6 columns

| Column | Type | Unit | Description |
|---|---|---|---|
| `Location ID` | integer | — | SP identifier. Foreign key to all other datasets. |
| `Peak_Total_Volume` | integer | parcels | Maximum single-day total volume (Deliveries + Pickups) observed in 2025. Used to rank SPs by demand risk. |
| `Avg_Daily_Volume` | float | parcels/day | Mean daily total volume across all 365 days. |
| `CV` | float | — | Coefficient of Variation = Std_Daily_Volume / Avg_Daily_Volume. Measures demand unpredictability. City range: 0.467–0.755 (most SPs between 0.47 and 0.51). |
| `Num_CBS_Squares` | integer | squares | Number of CBS squares assigned to this SP (from Euclidean clustering, Dominik's input). May differ slightly from road-network counts. |
| `Bottleneck_Flag` | boolean | — | True if `Peak_Total_Volume > 75th percentile` across all 35 SPs. 9 of 35 SPs are flagged. Student/Young Urban typology has 75% bottleneck rate. |

**Downstream:** Merged with cluster profiles in `eda_daily_pickup.py` to produce `typology_activity_crossref.xlsx`.

---

## 8. `DemographicEDA/cluster_profiles_summary.xlsx` — Sheet: `Cluster_Profiles`

**Script:** `DemographicEDA/demographic_eda_pipeline.py`
**Purpose:** One row per SP cluster (N=35) summarising demographics, activity statistics, typology classification, and reassignment metadata.
**Rows × Cols:** 35 rows × 50 columns

### Source columns (from `service_points_enriched.xlsx`)
All 30 columns from service_points_enriched: `Location ID`, `X`, `Y`, `Containing Square`, `X_m`, `Y_m`, and all activity/capacity/cluster columns listed in §4.

### Added by `demographic_eda_pipeline.py`

| Added Column | Type | Unit | Description |
|---|---|---|---|
| `Cluster_Age0_14_Pct_Wavg` | float | proportion | Population-weighted average proportion of residents aged 0–14 across cluster squares. |
| `Cluster_Age15_24_Pct_Wavg` | float | proportion | Population-weighted average proportion aged 15–24. Key student area indicator. |
| `Cluster_Age25_44_Pct_Wavg` | float | proportion | Population-weighted average proportion aged 25–44. |
| `Cluster_Age45_64_Pct_Wavg` | float | proportion | Population-weighted average proportion aged 45–64. |
| `Cluster_Age65_plus_Pct_Wavg` | float | proportion | Population-weighted average proportion aged 65+. Key elderly area indicator. |
| `Cluster_Dependency_Ratio` | float | ratio | (Under-15 + 65+) / (15–64 age group). Higher = more dependents relative to working-age. |
| `Cluster_SinglePerson_HH_Pct` | float | proportion | HH-weighted average proportion of single-person households. High in student/young urban areas. |
| `Cluster_TwoParent_HH_Pct` | float | proportion | HH-weighted average proportion of two-parent households. High in family suburban areas. |
| `Cluster_Income_Midpoint_Median` | float | 0–100 | Median income midpoint among precise-bracket squares in the cluster. NaN if all squares have imprecise income. |
| `Cluster_Income_Imprecise_Share` | float | proportion | Share of cluster squares with imprecise income brackets. |
| `Cluster_HighIncome_Share` | float | proportion | Share of cluster squares classified as high-income. |
| `Cluster_LowIncome_Share` | float | proportion | Share of cluster squares classified as low-income. |
| `Cluster_Urban_Core_Share` | float | proportion | Share of cluster squares classified as urban core (OAD > 2,500). |
| `Cluster_Partial_NA_Share` | float | proportion | Share of cluster squares with at least one missing demographic field. |
| `Cluster_Mean_Distance_km` | float | km | Mean road-network Dijkstra distance from squares in this cluster to the SP. Computed from `Distance_to_SP_km` in master dataset. |
| `N_Squares_Reassigned` | integer | squares | Number of squares in this cluster whose assignment changed from Euclidean to road-network. **Note: currently uses old Cluster_Square_Count as denominator — may produce Pct > 100% for clusters that gained many squares via reassignment.** |
| `Pct_Squares_Reassigned` | float | % | `N_Squares_Reassigned / Cluster_Square_Count × 100`. See note above. |
| `Cluster_Typology` | string | — | Rule-based cluster classification. 5 types used (see below). |
| `Cluster_Parcels_per_HH_per_Day` | float | parcels/HH/day | `Total_Annual_Parcels / Cluster_Total_Households / 365`. Demand intensity per household. |
| `Distance_to_SP_km` | float | km | Alias for `Cluster_Mean_Distance_km`. Added for correlation analysis compatibility. |

**Typology classification rules** (first-match, applied in order):
1. `Student / Young Urban` — `Cluster_Age15_24_Pct_Wavg > 0.28`
2. `Elderly Residential` — `Cluster_Age65_plus_Pct_Wavg > 0.28`
3. `Family Suburban` — `Cluster_TwoParent_HH_Pct > 0.38`
4. `Family (Child-Rich)` — `Cluster_Age0_14_Pct_Wavg > 0.22`
5. `High-Income Residential` — `Cluster_Income_Midpoint_Median ≥ 70`
6. `Low-Income Dense` — `Cluster_Income_Midpoint_Median ≤ 30 AND OAD > 800`
7. `Rural / Sparse Outskirts` — `Population < 500 OR OAD < 300`
8. `Mixed / General Urban` — default fallback

**Typology distribution (2026-05-24 run):** Low-Income Dense: 12, Elderly Residential: 7, Mixed/General Urban: 6, High-Income Residential: 6, Student/Young Urban: 4. Total: 35.

---

## 9. `DemographicEDA/typology_activity_crossref.xlsx`

**Script:** `DemographicEDA/eda_daily_pickup.py`
**Purpose:** Cross-reference between cluster typology profiles and Dominik's daily activity summary.

### Sheet: `Crossref` (35 rows)
Merges `cluster_profiles_summary.xlsx` with `final_cluster_summary.xlsx` on `Location ID`.

Key columns: `Location ID`, `Cluster_Typology`, `Pickup_Rate`, `Cluster_Mean_Distance_km`, `Peak_Total_Volume`, `Avg_Daily_Volume`, `CV`, `Bottleneck_Flag`, `Demand_Risk_Score` (`CV × (1 - Pickup_Rate)` — composite risk indicator).

### Sheet: `Typology_Pivot` (5 rows)
Aggregated by `Cluster_Typology`:

| Column | Description |
|---|---|
| `Count` | Number of clusters in this typology |
| `Mean_Peak_Volume` | Mean peak single-day volume |
| `CV` | Mean coefficient of variation |
| `Mean_Pickup_Rate` | Mean annual pickup rate (%) |
| `Pct_Bottleneck` | % of clusters in this typology that are bottlenecks |

### Sheet: `Seasonal_Notes` (5 rows)
One row per typology showing peak month vs. city-wide peak month. All typologies peak in December (month 12), consistent with the city-wide pattern.

---

## 10. `DemographicEDA/pickup_probability_params.json`

**Script:** `DemographicEDA/eda_daily_pickup.py`
**Purpose:** Fitted P(pickup|d) logistic model parameters — the primary quantitative handoff artifact.

```json
{
  "model_type": "logistic",
  "alpha": -1.086,
  "beta": 0.402,
  "r_squared": 0.426,
  "n_clusters": 35,
  "distance_unit": "km",
  "distance_metric": "road_network_dijkstra",
  "sp5820_sensitivity_delta_beta": 0.200,
  "step_function_fallback": {
    "p_near_lt_075km": 0.694,
    "p_mid_075_15km": 0.664,
    "p_far_gt_15km": 0.556
  },
  "implied_pickup_rates": {
    "d_0_5km": 0.708,
    "d_1_0km": 0.665,
    "d_1_5km": 0.618,
    "d_2_0km": 0.570,
    "d_3_0km": 0.470
  }
}
```

**Model form:** `P(pickup | d) = 1 / (1 + exp(α + β·d))`
- P(d=0): 0.748 — expected rate at zero distance (theoretical upper bound)
- β positive and significant: more distance → lower pickup probability
- SP 5820 sensitivity: Δβ = 20.0% (borderline, use step function for robustness)

---

## 11. `DemographicEDA/partial_corr_income_distance.csv`

**Script:** `DemographicEDA/eda_daily_pickup.py`
**Purpose:** Tests whether income remains a significant predictor of pickup rate after controlling for road-network distance.

| Column | Description |
|---|---|
| `r` | Partial correlation coefficient: −0.260 |
| `p-val` | p-value: 0.131 (not significant at p ≤ 0.10) |
| `n` | Sample size: N=35 clusters with non-NaN income and distance |
| `method` | `manual_pearson_on_residuals` (used because `pingouin` not installed) |

**Interpretation:** Income does NOT retain significance after controlling for distance. Use distance alone in P(pickup|d). Income is a proxy for suburban location, not an independent driver of pickup behaviour.

---

## Data Flow Summary

```
Available Data/data_Maastricht_2025.xlsx
│
├─[Service Point Locations + Daily Activity]──► daily_activity.py
│                                                       │
│                                         final_cluster_summary.xlsx
│                                               (35 × 6)
│
├─[CBS Squares + SP Locations]──► Initial Clustering/clustering_assignment.py
│                                         │
│                          data_Maastricht_2025_clustered.xlsx
│                          (Euclidean Assigned_Location_ID — historical record)
│
├─[All 5 sheets + clustered output]──► data_cleaning_pipeline.py
│                                              │
│                     ┌─────────────────────────┼───────────────────────┐
│                     ▼                         ▼                       ▼
│          cbs_squares_clean.xlsx   service_points_enriched.xlsx  master_demographic_dataset.xlsx
│          (284 × 42)               (35 × 30)                     (284 × 63 initially)
│
├─[Pathing graph computation]──► Pathing/Pathing.py
│                                      │
│                       data_Maastricht_2025_assigned.xlsx
│                       (310 × 6, Square_Distances sheet)
│
└─[master + pathing output]──► DemographicEDA/step1_recluster.py
                                      │
                        master_demographic_dataset.xlsx
                        (284 × 66: adds Old_Assigned_Location_ID,
                         Assignment_Changed, re-joins SP metrics,
                         recomputes cluster aggregates)
                                      │
                                      ▼
                    DemographicEDA/demographic_eda_pipeline.py
                                      │
               ┌──────────────────────┼─────────────────────────┐
               ▼                      ▼                          ▼
        13 PNG plots     cluster_profiles_summary.xlsx    DEMOGRAPHIC_EDA_REPORT.md
                         (35 × 50)
                                      │
                                      ▼
                    DemographicEDA/eda_daily_pickup.py
                    (+ final_cluster_summary.xlsx)
                                      │
         ┌────────────────────────────┼────────────────────────────┐
         ▼                            ▼                             ▼
typology_activity_crossref.xlsx  pickup_probability_params.json  partial_corr_income_distance.csv
(+ 3 new PNG plots)
```

---

*Generated: 2026-05-24 | Cross-reference: `FOLDER_STRUCTURE.md`, `HANDOFF.md`, `EDA_NextSteps.md`*
