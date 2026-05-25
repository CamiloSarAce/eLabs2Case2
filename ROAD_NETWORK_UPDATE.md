# Road-Network Distance Integration — Edit Summary
*Author: Camilo | Date: 2026-05-22*

---

## Overview

This update replaces Euclidean (straight-line) distances with Dijkstra road-network
distances throughout the Post&L Maastricht pipeline, and adds a full road-network
overlay map to the Demographic EDA outputs.

---

## 1. `Pathing/Pathing.py`

### 1.1 Output path fix
| Before | After |
|---|---|
| `"Data/data_Maastricht_2025_assigned.xlsx"` (relative, CWD-dependent) | `os.path.join(SCRIPT_DIR, "data_Maastricht_2025_assigned.xlsx")` |
| `os.makedirs("Data", exist_ok=True)` | *(removed — no longer needed)* |

The output now saves to `Pathing/data_Maastricht_2025_assigned.xlsx` regardless of
which directory the script is run from.

### 1.2 Absolute input path
Added `SCRIPT_DIR` and `PROJECT_ROOT` at the top of the file so the input path
(`Available Data/data_Maastricht_2025.xlsx`) is resolved relative to the script,
not the current working directory.

```python
SCRIPT_DIR   = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
data = pd.read_excel(os.path.join(PROJECT_ROOT, "Available Data", "data_Maastricht_2025.xlsx"), ...)
```

### 1.3 New output sheet: `Square_Distances`
`square_summary` (previously only printed) is now written as a fourth sheet in the
output workbook. This makes the road-network distances available to downstream scripts
without re-running Dijkstra.

| Column | Description |
|---|---|
| `SQUARE` | CBS square code (e.g. `E1735N3160`) |
| `main_service_point` | Road-network assigned SP (most common SP among nodes in square) |
| `avg_customer_to_sp_km` | Mean Dijkstra distance, customer → SP, for all nodes in square |
| `avg_sp_to_customer_km` | Mean Dijkstra distance, SP → customer |
| `avg_delivery_cost` | `1.50 × avg_sp_to_customer_km` |
| `num_nodes` | Road-network nodes contained in the square |

---

## 2. `data_cleaning_processing/master_demographic_dataset.xlsx`

### Sheet: `Master_EDA_Dataset`

Two columns updated for all 284 CBS squares by merging on `Square` from
`Pathing/data_Maastricht_2025_assigned.xlsx → Square_Distances`:

| Column | Old value | New value |
|---|---|---|
| `Distance_to_SP_km` | Euclidean distance ÷ 10 000 (dm → km) | `avg_customer_to_sp_km` (Dijkstra, km) |
| `Distance_to_SP_m` | Euclidean distance ÷ 10 (dm → m) | `Distance_to_SP_km × 1 000` |

### Distance distribution shift

| Statistic | Euclidean (before) | Road-Network (after) |
|---|---|---|
| Mean | 1.180 km | 1.744 km |
| Median | 0.857 km | 1.262 km |
| Max | 4.775 km | 6.582 km |
| Min | 0.033 km | 0.189 km |

The ~48 % increase in the mean reflects legitimate road detours. The largest
absolute increases occur in squares separated from their SP by the Meuse River,
where Euclidean distances previously understated true travel by 1.5–3×.

---

## 3. `DemographicEDA/demographic_eda_pipeline.py`

### 3.1 Docstring / unit note
Updated the `UNIT NOTE` block to state that `Distance_to_SP_km` now holds
Dijkstra road-network distances replacing the original Euclidean values.

### 3.2 Step 2 comment
```python
# Before: Cluster mean distance (Euclidean, from master per-square distances)
# After:  Cluster mean distance (road-network Dijkstra, from master per-square distances)
```

### 3.3 Plot 06 — Distance to SP map
| Element | Before | After |
|---|---|---|
| Colorbar label | `"Euclidean Distance to Nearest SP (km) — NOTE: road distance pending"` | `"Road-Network Distance to Nearest SP (km)"` |
| Plot title | `"Distance to Nearest Service Point (Euclidean, km)"` | `"Distance to Nearest Service Point (Road-Network Dijkstra, km)"` |
| Yellow warning box | Present (⚠ Euclidean note) | Removed |

### 3.4 Plot 12 — `network_overlay_map.png` (new)
Added after Plot 11 in Step 5. Specification:

| Property | Value |
|---|---|
| Figure size | 16 × 13 (matches `clustering_assignment.png`) |
| Road network edges | `LineCollection`, grey, `linewidth=0.3`, `alpha=0.4`, `zorder=1` |
| Road network nodes | `scatter`, grey, `s=1`, `alpha=0.2`, `zorder=2` |
| CBS squares | `scatter`, colored by `Assigned_Location_ID`, `s=50`, `alpha=0.7`, `zorder=3` |
| SP markers | White stars, black edge, `s=1200`, `zorder=5` |
| SP labels | Location ID centered on star, `fontsize=6`, bold, `zorder=6` |
| Colormap | HSV with 35 bins — identical construction to `clustering_assignment.py` |
| Coordinates | All `X_m = X / 10`, `Y_m = Y / 10` (decimeters → meters) |
| Output | `DemographicEDA/network_overlay_map.png` |

The HSV color mapping is rebuilt from the raw `Service Point Locations` sheet in
the same row order as the original clustering script, so cluster colours match
`Initial Clustering/clustering_assignment.png` exactly.

### 3.5 Markdown report (`DEMOGRAPHIC_EDA_REPORT.md`)
All references to Euclidean distances updated:

| Location | Change |
|---|---|
| Key caveat (intro) | Replaced Euclidean caveat with road-distance update note |
| §2 Plot 06 description | Updated to describe road-network distances and Meuse River effect |
| §5.2 Distance vs. Pickup Rate | Updated to state `Distance_to_SP_km` now holds road distances |
| §7 Limitation 1 | Reworded: road distances are now in use; remaining caveat is that cluster *assignments* still use Euclidean proximity |
| §7 Limitation 3 | Clarified that re-*clustering* on road distances is the remaining open step |
| §8 Next Steps table | Marked road-distance steps as done (✓); updated P(pickup&#124;d) row |

---

## 4. Outputs Regenerated

| File | Type | Notes |
|---|---|---|
| `Pathing/data_Maastricht_2025_assigned.xlsx` | XLSX | Now saves to `Pathing/`; new `Square_Distances` sheet |
| `DemographicEDA/network_overlay_map.png` | PNG | New — 909 KB |
| `DemographicEDA/06_distance_to_sp_map.png` | PNG | Updated labels and title |
| All other 10 EDA PNGs | PNG | Re-generated with road-distance values |
| `DemographicEDA/cluster_profiles_summary.xlsx` | XLSX | Cluster mean distances now road-network |
| `DemographicEDA/DEMOGRAPHIC_EDA_REPORT.md` | MD | All Euclidean references updated |

---

## 5. Key Analytical Finding

With road-network distances, the correlation between `Distance_to_SP_km` and
pickup rate strengthened:

| Metric | Pearson r | p-value |
|---|---|---|
| Distance vs. Pickup Rate (road-network) | −0.449 | 0.007 |
| Distance vs. Suggested Capacity (road-network) | −0.329 | 0.054 |

The negative relationship (closer SP → higher pickup rate) is now statistically
significant at the 1 % level, consistent with the expected friction-distance model
used in the P(pickup|d) formulation.

---

## 6. What Was NOT Changed

- `Assigned_Location_ID` in `master_demographic_dataset.xlsx` — cluster assignments
  still reflect Euclidean-nearest SP from `Initial Clustering/clustering_assignment.py`.
  Re-clustering on road distances is logged as the next open step.
- `service_points_enriched.xlsx` — SP-level statistics (pickup rates, capacities)
  are unchanged; they derive from Daily Activity data, not distances.
- `Initial Clustering/clustering_assignment.py` or its output PNG — not in scope.

---

*Generated following the road-network integration session on 2026-05-22.*
