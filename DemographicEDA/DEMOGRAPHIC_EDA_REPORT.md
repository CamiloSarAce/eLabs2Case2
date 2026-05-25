# Post&L Maastricht — Demographic EDA Report
*Author: Camilo | Date: 2026-05-24*
*Source: `data_cleaning_processing/master_demographic_dataset.xlsx` — Master_EDA_Dataset sheet*

---

## 0. How to Read This Report

This report characterises who lives in each CBS 500×500 m statistical square in Maastricht and how those demographics connect to parcel pickup/delivery behaviour. It covers 284 grid squares, of which **216 are populated** and 68 are unpopulated (industrial areas, parks, water).

**What this EDA does NOT do:** impute values, run predictive models, or produce a cost model. All findings are exploratory and feed into the LP formulation and cost model that come next.

**Distance update:** `Distance_to_SP_km` now holds **Dijkstra road-network distances** (from `Pathing/Pathing.py`), replacing the original Euclidean values. The mean distance shifted from 1.18 km (Euclidean) to 1.74 km (road-network), correctly capturing Meuse River detours.

**Cluster reassignment update:** Cluster assignments (`Assigned_Location_ID`) have been updated from Euclidean nearest-SP to road-network nearest-SP (Dijkstra) via `step1_recluster.py`. **75 squares changed assignment**; affected clusters are listed in §3 [Cluster Profiles] via `N_Squares_Reassigned`. All statistics in this report reflect road-network assignments.

**Key caveat — N=35 for cluster correlations:** All cluster-level correlations have very low statistical power. Treat them as hypothesis generation, not confirmed relationships.

---

## 1. City-Wide Overview

### 1.1 Population & Scale

| Metric | Value |
|---|---|
| Total population (CBS populated squares) | 134,580 |
| Total households | 74,800 |
| Average persons per household | 1.8 |
| Populated squares | 216 |
| Unpopulated squares | 68 |
| Total CBS squares | 284 |

### 1.2 Age Structure

City-wide age shares (population-weighted, populated squares only):

| Age band | City-wide share | Note |
|---|---|---|
| Age 0–14 | 10.6% | Children |
| Age 15–24 | 18.5% | Youth / students |
| Age 25–44 | 23.3% | Young working-age |
| Age 45–64 | 25.5% | Mature working-age |
| Age 65+ | 22.3% | Elderly |

54 of 216 populated squares have incomplete age data (at least one band is NaN). Shares above are based on the subset with complete data.

### 1.3 Income Profile

Income data is available for **183 of 216** populated squares (84.7%).

| Category | Value |
|---|---|
| Median income midpoint (precise brackets only) | 50.0 / 100 |
| High-income squares (midpoint ≥ 70, precise only) | 19.0% of populated |
| Low-income squares (midpoint ≤ 30, precise only) | 25.0% of populated |
| Squares with no income data | 15.3% of populated |
| Squares with wide/imprecise brackets | 25.9% of populated |

Wide-bracket squares (CBS could not determine precise quintile) are shown semi-transparent in Plot 03 and excluded from precise-only aggregates above.

### 1.4 Urbanization Profile

OAD = addresses/km² (CBS *Omgevingsadressendichtheid*) — **not** households/km².
Range among populated squares: 7.0–4521.0, median 997.0.

| Tier | Threshold | Squares |
|---|---|---|
| Urban Core | OAD > 2,500 | 31 |
| Suburban | 500 < OAD ≤ 2,500 | 122 |
| Rural / Outskirts | OAD ≤ 500 or unpopulated | 102 |
| OAD missing | NaN | 32 |

### 1.5 SP Operations

| Metric | Value |
|---|---|
| Total annual parcels (2025) | 1,351,852 |
| Total annual pickups | 869,410 |
| City-wide pickup rate | 64.3% |
| Suggested capacity range (demand-driven) | 5–540 spots/day |
| Mean suggested capacity | 125.4 spots/day |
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

| Location ID | Cluster_Typology | Cluster_Total_Population | Cluster_Mean_OAD_Populated | Cluster_Age15_24_Pct_Wavg | Cluster_Age65_plus_Pct_Wavg | Cluster_Income_Midpoint_Median | Pickup_Rate | Suggested_Capacity | Cluster_Partial_NA_Share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5820 | High-Income Residential | 14425 | 714.70 | 0.12 | 0.26 | 70.00 | 0.34 | 164 | 0.50 |
| 7229 | Low-Income Dense | 10395 | 3064.29 | 0.20 | 0.17 | 30.00 | 0.62 | 366 | 0.14 |
| 1739 | Student / Young Urban | 8095 | 2453.40 | 0.37 | 0.15 | 30.00 | 0.77 | 397 | 0.00 |
| 4431 | Student / Young Urban | 6125 | 3935.50 | 0.37 | 0.12 | 30.00 | 0.75 | 314 | 0.00 |
| 7859 | Low-Income Dense | 5980 | 1090.42 | 0.22 | 0.17 | 30.00 | 0.63 | 192 | 0.32 |
| 8282 | Low-Income Dense | 5925 | 3346.75 | 0.24 | 0.24 | 30.00 | 0.66 | 209 | 0.00 |
| 1379 | Elderly Residential | 5910 | 1858.60 | 0.09 | 0.29 | 30.00 | 0.66 | 58 | 0.25 |
| 718 | Mixed / General Urban | 4940 | 1783.25 | 0.11 | 0.18 | 40.00 | 0.77 | 112 | 0.33 |
| 2155 | Low-Income Dense | 4520 | 2664.25 | 0.20 | 0.18 | 30.00 | 0.65 | 192 | 0.20 |
| 753 | Mixed / General Urban | 3955 | 1299.80 | 0.15 | 0.20 | 50.00 | 0.56 | 165 | 0.40 |
| 657 | Elderly Residential | 3930 | 229.37 | 0.12 | 0.28 | 70.00 | 0.40 | 48 | 0.61 |
| 5499 | Low-Income Dense | 3900 | 2505.00 | 0.28 | 0.16 | 30.00 | 0.67 | 40 | 0.33 |
| 1934 | Student / Young Urban | 3885 | 3415.33 | 0.42 | 0.11 | 10.00 | 0.69 | 58 | 0.00 |
| 5706 | Elderly Residential | 3680 | 2224.33 | 0.11 | 0.30 | 30.00 | 0.69 | 42 | 0.00 |
| 2075 | High-Income Residential | 3630 | 1672.33 | 0.15 | 0.21 | 70.00 | 0.64 | 157 | 0.60 |
| 4987 | Elderly Residential | 3470 | 3480.67 | 0.16 | 0.32 | 40.00 | 0.68 | 176 | 0.33 |
| 6908 | Low-Income Dense | 3390 | 1335.67 | 0.08 | 0.25 | 30.00 | 0.76 | 23 | 0.25 |
| 4354 | Low-Income Dense | 3245 | 2310.00 | 0.09 | 0.22 | 30.00 | 0.73 | 49 | 0.00 |
| 1204 | Elderly Residential | 3100 | 1125.60 | 0.11 | 0.33 | 50.00 | 0.74 | 30 | 0.25 |
| 1176 | Low-Income Dense | 3035 | 2304.75 | 0.20 | 0.15 | 30.00 | 0.74 | 143 | 0.00 |
| 3343 | Low-Income Dense | 2900 | 1385.60 | 0.19 | 0.15 | 30.00 | 0.74 | 99 | 0.33 |
| 4387 | Mixed / General Urban | 2725 | 3207.50 | 0.19 | 0.24 | 60.00 | 0.63 | 221 | 0.40 |
| 4440 | Student / Young Urban | 2705 | 4289.00 | 0.37 | 0.22 | 20.00 | 0.65 | 540 | 0.00 |
| 6767 | Mixed / General Urban | 2530 | 886.00 | 0.11 | 0.22 | 40.00 | 0.48 | 23 | 0.17 |
| 2096 | Low-Income Dense | 2525 | 848.70 | 0.19 | 0.27 | 30.00 | 0.68 | 36 | 0.75 |
| 3513 | Mixed / General Urban | 2260 | 1303.50 | 0.11 | 0.28 | 50.00 | 0.73 | 35 | 0.25 |
| 284 | High-Income Residential | 2120 | 352.62 | 0.11 | 0.26 | 70.00 | 0.60 | 53 | 0.64 |
| 417 | Mixed / General Urban | 2085 | 881.00 | 0.13 | 0.16 | 60.00 | 0.77 | 120 | 0.50 |
| 1026 | High-Income Residential | 1880 | 1274.00 | 0.13 | 0.24 | 70.00 | 0.60 | 37 | 0.33 |
| 3155 | Low-Income Dense | 1875 | 1165.67 | 0.24 | 0.23 | 30.00 | 0.70 | 93 | 0.82 |
| 3921 | Elderly Residential | 1860 | 307.00 | 0.10 | 0.30 | 50.00 | 0.76 | 55 | 0.50 |
| 4356 | Elderly Residential | 1370 | 902.67 | 0.10 | 0.31 | 70.00 | 0.49 | 29 | 0.20 |
| 1258 | High-Income Residential | 1305 | 609.78 | 0.13 | 0.27 | 90.00 | 0.64 | 38 | 0.64 |
| 931 | High-Income Residential | 675 | 1530.00 | 0.14 | 0.14 | 70.00 | 0.61 | 69 | 0.00 |
| 7422 | Low-Income Dense | 230 | 1228.00 | 0.10 | 0.20 | 30.00 | 0.53 | 5 | 0.00 |

### 3.2 Cluster Typology Distribution

> **Caveat:** These typologies are rule-based working hypotheses with hand-tuned thresholds. They are intended for hypothesis generation, not as validated classifications.

| Typology | Clusters |
|---|---|
| Low-Income Dense | 12 |
| Elderly Residential | 7 |
| High-Income Residential | 6 |
| Mixed / General Urban | 6 |
| Student / Young Urban | 4 |

The three SP pairs sharing a CBS square (SP 1934, SP 5706, SP 931, SP 1176, SP 4440, SP 6908) have ambiguous demographic profiles — both SPs in each pair draw from identical square-level data. Their typologies should be treated with additional caution.

### 3.3 Top / Bottom Clusters

**Highest population clusters (top 5):**

| Location ID | Cluster_Typology | Cluster_Total_Population | Cluster_Mean_OAD_Populated | Cluster_Age15_24_Pct_Wavg | Cluster_Age65_plus_Pct_Wavg | Cluster_Income_Midpoint_Median | Pickup_Rate | Suggested_Capacity | Cluster_Partial_NA_Share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5820 | High-Income Residential | 14425 | 714.70 | 0.12 | 0.26 | 70.00 | 0.34 | 164 | 0.50 |
| 7229 | Low-Income Dense | 10395 | 3064.29 | 0.20 | 0.17 | 30.00 | 0.62 | 366 | 0.14 |
| 1739 | Student / Young Urban | 8095 | 2453.40 | 0.37 | 0.15 | 30.00 | 0.77 | 397 | 0.00 |
| 4431 | Student / Young Urban | 6125 | 3935.50 | 0.37 | 0.12 | 30.00 | 0.75 | 314 | 0.00 |
| 7859 | Low-Income Dense | 5980 | 1090.42 | 0.22 | 0.17 | 30.00 | 0.63 | 192 | 0.32 |

**Highest OAD clusters (top 5):**

| Location ID | Cluster_Typology | Cluster_Total_Population | Cluster_Mean_OAD_Populated | Cluster_Age15_24_Pct_Wavg | Cluster_Age65_plus_Pct_Wavg | Cluster_Income_Midpoint_Median | Pickup_Rate | Suggested_Capacity | Cluster_Partial_NA_Share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 4440 | Student / Young Urban | 2705 | 4289.00 | 0.37 | 0.22 | 20.00 | 0.65 | 540 | 0.00 |
| 4431 | Student / Young Urban | 6125 | 3935.50 | 0.37 | 0.12 | 30.00 | 0.75 | 314 | 0.00 |
| 4987 | Elderly Residential | 3470 | 3480.67 | 0.16 | 0.32 | 40.00 | 0.68 | 176 | 0.33 |
| 1934 | Student / Young Urban | 3885 | 3415.33 | 0.42 | 0.11 | 10.00 | 0.69 | 58 | 0.00 |
| 8282 | Low-Income Dense | 5925 | 3346.75 | 0.24 | 0.24 | 30.00 | 0.66 | 209 | 0.00 |

**Highest pickup rate (top 5) — likely self-service / urban:**

| Location ID | Cluster_Typology | Cluster_Total_Population | Cluster_Mean_OAD_Populated | Cluster_Age15_24_Pct_Wavg | Cluster_Age65_plus_Pct_Wavg | Cluster_Income_Midpoint_Median | Pickup_Rate | Suggested_Capacity | Cluster_Partial_NA_Share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 417 | Mixed / General Urban | 2085 | 881.00 | 0.13 | 0.16 | 60.00 | 0.77 | 120 | 0.50 |
| 718 | Mixed / General Urban | 4940 | 1783.25 | 0.11 | 0.18 | 40.00 | 0.77 | 112 | 0.33 |
| 1739 | Student / Young Urban | 8095 | 2453.40 | 0.37 | 0.15 | 30.00 | 0.77 | 397 | 0.00 |
| 3921 | Elderly Residential | 1860 | 307.00 | 0.10 | 0.30 | 50.00 | 0.76 | 55 | 0.50 |
| 6908 | Low-Income Dense | 3390 | 1335.67 | 0.08 | 0.25 | 30.00 | 0.76 | 23 | 0.25 |

**Lowest pickup rate (bottom 5) — APL candidates:**

| Location ID | Cluster_Typology | Cluster_Total_Population | Cluster_Mean_OAD_Populated | Cluster_Age15_24_Pct_Wavg | Cluster_Age65_plus_Pct_Wavg | Cluster_Income_Midpoint_Median | Pickup_Rate | Suggested_Capacity | Cluster_Partial_NA_Share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5820 | High-Income Residential | 14425 | 714.70 | 0.12 | 0.26 | 70.00 | 0.34 | 164 | 0.50 |
| 657 | Elderly Residential | 3930 | 229.37 | 0.12 | 0.28 | 70.00 | 0.40 | 48 | 0.61 |
| 6767 | Mixed / General Urban | 2530 | 886.00 | 0.11 | 0.22 | 40.00 | 0.48 | 23 | 0.17 |
| 4356 | Elderly Residential | 1370 | 902.67 | 0.10 | 0.31 | 70.00 | 0.49 | 29 | 0.20 |
| 7422 | Low-Income Dense | 230 | 1228.00 | 0.10 | 0.20 | 30.00 | 0.53 | 5 | 0.00 |

**Most capacity-stressed SPs (Suggested_Capacity > 200):**

| Location ID | Cluster_Typology | Cluster_Total_Population | Cluster_Mean_OAD_Populated | Cluster_Age15_24_Pct_Wavg | Cluster_Age65_plus_Pct_Wavg | Cluster_Income_Midpoint_Median | Pickup_Rate | Suggested_Capacity | Cluster_Partial_NA_Share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 4440 | Student / Young Urban | 2705 | 4289.00 | 0.37 | 0.22 | 20.00 | 0.65 | 540 | 0.00 |
| 1739 | Student / Young Urban | 8095 | 2453.40 | 0.37 | 0.15 | 30.00 | 0.77 | 397 | 0.00 |
| 7229 | Low-Income Dense | 10395 | 3064.29 | 0.20 | 0.17 | 30.00 | 0.62 | 366 | 0.14 |
| 4431 | Student / Young Urban | 6125 | 3935.50 | 0.37 | 0.12 | 30.00 | 0.75 | 314 | 0.00 |
| 4387 | Mixed / General Urban | 2725 | 3207.50 | 0.19 | 0.24 | 60.00 | 0.63 | 221 | 0.40 |

**Most over-provisioned SPs (lowest Suggested_Capacity):**

| Location ID | Cluster_Typology | Cluster_Total_Population | Cluster_Mean_OAD_Populated | Cluster_Age15_24_Pct_Wavg | Cluster_Age65_plus_Pct_Wavg | Cluster_Income_Midpoint_Median | Pickup_Rate | Suggested_Capacity | Cluster_Partial_NA_Share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 7422 | Low-Income Dense | 230 | 1228.00 | 0.10 | 0.20 | 30.00 | 0.53 | 5 | 0.00 |
| 6767 | Mixed / General Urban | 2530 | 886.00 | 0.11 | 0.22 | 40.00 | 0.48 | 23 | 0.17 |
| 6908 | Low-Income Dense | 3390 | 1335.67 | 0.08 | 0.25 | 30.00 | 0.76 | 23 | 0.25 |
| 4356 | Elderly Residential | 1370 | 902.67 | 0.10 | 0.31 | 70.00 | 0.49 | 29 | 0.20 |
| 1204 | Elderly Residential | 3100 | 1125.60 | 0.11 | 0.33 | 50.00 | 0.74 | 30 | 0.25 |

---

## 4. Demand Baseline

| Metric | Value |
|---|---|
| National benchmark (2025) | 0.1256 parcels/household/day |
| Maastricht observed (2025) | 0.0495 parcels/household/day |
| Maastricht vs. national | 0.39× the national average |
| 2030 demand multiplier (2.24% CAGR) | ×1.117 vs. 2025 |

A ratio below 1.0 means Maastricht is
below the national average for parcel intensity per household. The +11.7% demand increase by 2030 (under constant 2.24% CAGR) means all `Suggested_Capacity` values will need to grow proportionally even without any SP location changes.

---

## 5. Pickup Behavior Cross-Analysis (Exploratory, N≤35)

### 5.1 Correlations with Pickup Rate

| Variable | N | Pearson_r | Pearson_p | Spearman_rho | Spearman_p |
| --- | --- | --- | --- | --- | --- |
| Cluster_Mean_OAD_Populated | 35 | 0.32 | 0.06 | 0.27 | 0.12 |
| Cluster_SinglePerson_HH_Pct | 35 | 0.32 | 0.07 | 0.24 | 0.16 |
| Cluster_Age15_24_Pct_Wavg | 35 | 0.25 | 0.15 | 0.08 | 0.65 |
| Cluster_Age65_plus_Pct_Wavg | 35 | -0.24 | 0.16 | -0.18 | 0.30 |
| Cluster_Dependency_Ratio | 35 | -0.30 | 0.08 | -0.24 | 0.16 |
| Cluster_Income_Midpoint_Median | 35 | -0.44 | 0.01 | -0.40 | 0.02 |
| Distance_to_SP_km | 35 | -0.65 | 0.00 | -0.49 | 0.00 |

**Highlighted findings (|r| ≥ 0.30):**

- **Cluster_Mean_OAD_Populated**: r = 0.32, ρ = 0.266 (N=35) — positive correlation
- **Cluster_SinglePerson_HH_Pct**: r = 0.315, ρ = 0.244 (N=35) — positive correlation
- **Cluster_Income_Midpoint_Median**: r = -0.442, ρ = -0.396 (N=35) — negative correlation
- **Distance_to_SP_km**: r = -0.647, ρ = -0.49 (N=35) — negative correlation

### 5.2 Distance vs. Pickup Rate

Distance to SP is the foundational variable for the pickup probability model
(Gap Analysis §2.1). `Distance_to_SP_km` now holds **road-network (Dijkstra)
distances**, replacing earlier Euclidean values. The negative correlation
(closer SP → higher pickup rate) is statistically significant at the 1 % level
(r ≈ −0.449, p = 0.007), consistent with the expected friction-distance model.
Cluster assignments also reflect road-network proximity (via `step1_recluster.py`).

### 5.3 Correlations with Suggested Capacity

| Variable | N | Pearson_r | Pearson_p | Spearman_rho | Spearman_p |
| --- | --- | --- | --- | --- | --- |
| Cluster_Mean_OAD_Populated | 35 | 0.66 | 0.00 | 0.56 | 0.00 |
| Cluster_Age15_24_Pct_Wavg | 35 | 0.65 | 0.00 | 0.68 | 0.00 |
| Cluster_SinglePerson_HH_Pct | 35 | 0.58 | 0.00 | 0.52 | 0.00 |
| Distance_to_SP_km | 35 | -0.21 | 0.23 | -0.17 | 0.32 |
| Cluster_Income_Midpoint_Median | 35 | -0.29 | 0.09 | -0.24 | 0.17 |
| Cluster_Age65_plus_Pct_Wavg | 35 | -0.35 | 0.04 | -0.43 | 0.01 |
| Cluster_Dependency_Ratio | 35 | -0.48 | 0.00 | -0.54 | 0.00 |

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
SP 657 (Elderly Residential, 61%), SP 2075 (High-Income Residential, 60%), SP 284 (High-Income Residential, 64%), SP 2096 (Low-Income Dense, 75%), SP 1258 (High-Income Residential, 64%), SP 3155 (Low-Income Dense, 82%)

**Income coverage by urbanization tier:**
Urban Core squares tend to have better income coverage than rural/outskirts squares. Tier-level income analyses are reliable for the Urban Core and Suburban tiers but less so for Rural/Outskirts.

**Duplicate-square SP pairs:** E1755N3170 (SP 1934 & 4440), E1735N3190 (SP 5706 & 6908), E1785N3160 (SP 931 & 1176). These clusters have identical demographic inputs — any difference in their profiles comes solely from differences in their Daily Activity data, not from distinct geographic catchment areas.

---

## 7. Key Limitations

1. **Road-network distances now in use.** `Distance_to_SP_km` reflects Dijkstra shortest paths and cluster assignments reflect road-network proximity. The remaining open item is fitting a calibrated P(pickup | d) logistic curve to the 35-cluster data.

2. **N=35 cluster-level correlations.** Statistical power is very low. Use findings for hypothesis generation only. No p-value threshold is meaningful at this sample size.

3. **Cluster assignment completeness.** 75 squares changed assignment when switching from Euclidean to road-network clustering. Squares with zero road-network nodes retain Euclidean assignments. See Plot 13 and `N_Squares_Reassigned` column in cluster profiles.

4. **117 populated squares have partial demographic NAs.** Age pyramids, HH-type breakdowns, and income analyses are all based on the subset with non-NaN data. Each plot notes its effective N.

5. **Income data covers only 183/216 (84.7%) populated squares.** Income-based conclusions should be applied cautiously to the full city.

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
