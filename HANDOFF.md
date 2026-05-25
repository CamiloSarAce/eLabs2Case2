# Post&L Maastricht — Project Handoff
*Author: Camilo | Last updated: 2026-05-22*

---

## Status Table

| Deliverable | Status | Output file |
|---|---|---|
| Data cleaning pipeline | ✓ Complete | `data_cleaning_processing/master_demographic_dataset.xlsx` |
| Road-network distance matrix (Dijkstra 284×35) | ✓ Complete | `Pathing/data_Maastricht_2025_assigned.xlsx` → `Square_Distances` |
| Replace `Distance_to_SP_km` with road distances | ✓ Complete | Updated in master (col `Distance_to_SP_km`) |
| Re-cluster CBS squares on road-network proximity | ✓ Complete | `step1_recluster.py` — `Assigned_Location_ID` updated |
| Demographic EDA pipeline (12 plots + report) | ✓ Complete | `DemographicEDA/` |
| Daily Activity × Typology cross-analysis | ✓ Complete | `DemographicEDA/typology_activity_crossref.xlsx` |
| Fit P(pickup \| d) logistic model | ✓ Complete | `DemographicEDA/pickup_probability_params.json` |
| Capacitated p-median LP formulation | ⏳ Pending | Louis |
| APL integration sub-model | ⏳ Pending | Louis + Carmen |
| Demand growth model (2025 → 2030) | ⏳ Pending | Carmen |

---

## § P(pickup | d) Model

Parameters fitted from N=35 cluster-level means using road-network Dijkstra distances.

**Logistic form:**
```
P(pickup | d) = 1 / (1 + exp(α + β·d))
```

**Fitted parameters (N=35 cluster-level means, road-network distances):**

| Parameter | Value |
|---|---|
| α (alpha) | −1.086 |
| β (beta) | 0.402 |
| R² | 0.426 |
| P(d=0.5 km) | 0.708 |
| P(d=1.0 km) | 0.665 |
| P(d=1.5 km) | 0.618 |
| P(d=2.0 km) | 0.570 |
| P(d=3.0 km) | 0.470 |
| P(d=0) check | 0.748 ✓ (target 0.7–1.0) |

See `DemographicEDA/pickup_probability_params.json` for full output.

**Step function fallback** (available in params JSON):
| Distance bracket | P(pickup) |
|---|---|
| d < 0.75 km | 0.694 |
| 0.75–1.5 km | 0.664 |
| > 1.5 km | 0.556 |

**Key notes:**
- β should be positive (more distance → lower pickup probability)
- P(d=0) should be 0.7–1.0; P(d=3 km) should be 0.2–0.6
- SP 5820 sensitivity: see `sp5820_sensitivity_delta_beta` in params JSON
- Income partial correlation after controlling for distance: see `partial_corr_income_distance.csv`
- **All correlations at N=35 are working hypotheses, not confirmed relationships.**

---

## Key Numbers (updated after road-network integration)

| Metric | Value | Notes |
|---|---|---|
| Total CBS squares | 284 | |
| Populated squares | 216 | `Is_Populated == True` |
| Service points | 35 | |
| Mean Distance to SP (Euclidean) | 1.18 km | Before road-network update |
| Mean Distance to SP (road-network, populated sq.) | 1.451 km | After Dijkstra + reassignment |
| City-wide pickup rate | ~64.3% | From Daily Activity data |
| Squares reassigned (road vs. Euclidean) | 75 / 284 (26.4%) | From `step1_recluster.py` |
| Pearson r (Distance vs. Pickup Rate) | −0.647 | p < 0.001, N=35 (road-network assignments) |
| P(d=1.0 km) | 0.665 | From logistic fit (α=−1.086, β=0.402) |
| P(d=2.0 km) | 0.570 | From logistic fit |
| Annual parcels (2025) | 1,351,852 | Sum across 35 SPs |
| Demand multiplier 2030 | ×1.117 | 2.24% CAGR × 5 years |

---

## Open Issues

### Issue 1 — OAD definition discrepancy
OAD = addresses/km² (CBS *Omgevingsadressendichtheid*), not households/km² as
sometimes described in the outline. The data range (6–4,521) is consistent with
addresses/km². Document this clearly in the LP formulation.

### Issue 2 — SP 5820 leverage (borderline, not material)
SP 5820 has 48 CBS squares (vs. median ~5) and mean road distance ~3× the next
highest. **Δβ = 20.0% when SP 5820 is excluded — at the materiality threshold.**
- β = 0.402 (full model) vs. β = 0.322 (ex-SP5820 fit).
- Borderline result: treat with caution in any optimisation that is sensitive to the
  distance-decay slope. Step function fallback is available as a robustness check.
- See `eda_daily_pickup.py` Step 4e for full sensitivity output.

### Issue 3 — Income vs. distance (elderly paradox — resolved)
Income and age 65+ show negative correlation with pickup rate at the SP level.
**Partial correlation result: r = −0.260, p = 0.131** (controlling for road distance).
p > 0.10, so income does not retain significance after controlling for distance.
**Decision: drop income from any pickup probability model; distance alone suffices.**
Distance Pearson r with pickup rate = −0.647 (p < 0.001, N=35).

### Issue 4 — Duplicate-square SP pairs
Three SP pairs share the same CBS square (identical demographic inputs):
- E1755N3170: SP 1934 & SP 4440
- E1735N3190: SP 5706 & SP 6908
- E1785N3160: SP 931 & SP 1176

Their typology assignments are based solely on Daily Activity data differences,
not distinct geographic catchment areas. Flag in LP if optimising locations.

### Issue 5 — Pedestrian/busway edges in road graph
Pathing.py uses the full road network including pedestrian paths and bus lanes
(5 km/h edges ≈ 22% of network). If delivery vehicle routing is needed, exclude
road types `pedestrian` and `busway`. Current Dijkstra distances may understate
true delivery-vehicle travel distances in pedestrian-heavy zones.

---

## Handoff to Louis (Cost Model)

Louis needs the following artifacts from this pipeline:

| Artifact | Path | What it contains |
|---|---|---|
| Pickup probability params | `DemographicEDA/pickup_probability_params.json` | α, β, R², implied P at key distances |
| Cluster profiles | `DemographicEDA/cluster_profiles_summary.xlsx` | SP-level: typology, pickup rate, capacity, distance |
| Daily activity crossref | `DemographicEDA/typology_activity_crossref.xlsx` | Bottleneck flags, peak volumes, CV by typology |
| Partial correlation | `DemographicEDA/partial_corr_income_distance.csv` | Whether income is needed beyond distance |

**Cost model formula (from Gap Analysis §2.2):**
```
min  Σ_j [50,000 · y_j]                          (fixed SP cost, €/year)
   + Σ_j [365 · 0.10 · c_j]                      (capacity cost)
   + Σ_i Σ_j [1.50 · d_ij · demand_i · (1 - P(d_ij)) · x_ij]  (delivery cost)
```
where `P(d_ij)` = pickup probability from `pickup_probability_params.json`.

**Demand-driven capacity:** Use `Suggested_Capacity` from cluster profiles
(P95 peak × 1.15 buffer) rather than the old flat 200 spots/SP assumption.

---

## Pipeline Execution Order

To reproduce all outputs from scratch:

```powershell
# 1. Rebuild master demographic dataset (if needed)
python data_cleaning_processing/data_cleaning_pipeline.py

# 2. Re-cluster on road-network distances (updates master)
python DemographicEDA/step1_recluster.py

# 3. Full EDA pipeline (generates cluster_profiles_summary.xlsx + 13 plots)
python DemographicEDA/demographic_eda_pipeline.py

# 4. Daily activity integration + pickup model
python DemographicEDA/eda_daily_pickup.py
```

---

## File Map

```
eLabs2Case2/
├── Available Data/
│   └── data_Maastricht_2025.xlsx          ← source of truth, READ-ONLY
├── data_cleaning_processing/
│   ├── master_demographic_dataset.xlsx    ← PRIMARY INPUT (284×65+ cols)
│   └── service_points_enriched.xlsx       ← 35 SP rows with activity stats
├── Initial Clustering/
│   └── data_Maastricht_2025_clustered.xlsx  ← Euclidean record, DO NOT MODIFY
├── Pathing/
│   └── data_Maastricht_2025_assigned.xlsx   ← Dijkstra output (Square_Distances sheet)
├── Daily activity analysis/
│   └── final_cluster_summary.xlsx         ← Dominik's SP-level activity summary
├── DemographicEDA/
│   ├── step1_recluster.py                 ← Step 1: road-network reassignment
│   ├── demographic_eda_pipeline.py        ← Step 2: full EDA (13 plots)
│   ├── eda_daily_pickup.py                ← Steps 3+4: daily crossref + model
│   ├── cluster_profiles_summary.xlsx      ← 35-cluster profiles (EDA output)
│   ├── typology_activity_crossref.xlsx    ← Daily × typology crossref
│   ├── pickup_probability_params.json     ← P(pickup|d) model handoff artifact
│   └── partial_corr_income_distance.csv   ← Income partial correlation result
└── HANDOFF.md                             ← this file
```

---

*Generated by Camilo following the road-network integration + EDA next-steps session on 2026-05-22.*
