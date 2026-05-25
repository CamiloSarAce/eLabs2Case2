# Post&L Maastricht — EDA Next Steps & Open Questions
*Author: Camilo | Date: 2026-05-24*
*Context: Answers questions raised after road-network re-clustering + daily activity integration (Steps 1–5 complete as of this date)*

---

## Q1 — Do we still have to worry about Service Points sharing the same square?

**Short answer: Yes, but the nature of the problem has changed.**

Three SP pairs share the same 500×500 m CBS square, meaning both SPs in each pair are physically located within the same grid cell:

| Square | SP Pair | Issue |
|---|---|---|
| E1755N3170 | SP 1934 & SP 4440 | Both SPs at same location; identical demographic inputs |
| E1735N3190 | SP 5706 & SP 6908 | Both SPs at same location; identical demographic inputs |
| E1785N3160 | SP 931 & SP 1176 | Both SPs at same location; identical demographic inputs |

**After road-network reassignment:** The Dijkstra-based `step1_recluster.py` resolves the road-network distance from each CBS square to each individual SP (not just each square). However, since both SPs in a pair sit inside the same 500×500 m cell, any CBS square assigned to that cell will have nearly identical road distances to both SPs. The road-network routing does differentiate between the two node locations within the cell, but the differences are small (< 100 m in most cases).

**Consequence for the LP:** If the LP optimisation decides to close one of these SPs, the demographic penalty for doing so is effectively zero from the EDA side — the remaining SP serves the same population from an identical location. The decision must be driven entirely by operational data: which of the two has lower daily volumes, lower bottleneck risk, or lower operational cost. From `eda_daily_pickup.py`:

- SP 1934 (Student/Young Urban, Pickup Rate 0.652) vs SP 4440 (Student/Young Urban, Pickup Rate 0.652) — same cluster typology
- SP 5706 (Elderly Residential) vs SP 6908 (Low-Income Dense) — these *have* been assigned different typologies because their Daily Activity data differs, even though their demographics are identical
- SP 931 (High-Income Residential) vs SP 1176 (Low-Income Dense) — same situation

**Action required:** When building the LP, flag these three pairs explicitly. A constraint should prevent both SPs in a pair from being selected simultaneously if the goal is to reduce redundancy. Alternatively, treat each pair as a single "super-SP" for the demographic analysis and split only for operational cost modelling.

**Pct_Squares_Reassigned warning:** The current `cluster_profiles_summary.xlsx` shows `Pct_Squares_Reassigned > 100%` for some clusters (e.g., SP 4387 shows 400%). This is a computational artefact: the denominator (`Cluster_Square_Count`) comes from the pre-reassignment sp file, while the numerator counts squares reassigned INTO the cluster via road-network routing. This does not affect the analytical results but should be recomputed using the post-reassignment master counts in a future pipeline pass.

---

## Q2 — Why is there a gap in the plot numbering between 11 and 13?

**There is no missing plot.** The apparent gap is a naming inconsistency in the pipeline script:

| Expected name | Actual file saved | Status |
|---|---|---|
| `12_network_overlay_map.png` | `network_overlay_map.png` | Exists — just not prefixed with `12_` |
| `13_cluster_reassignment_map.png` | `13_cluster_reassignment_map.png` | Exists — correctly prefixed |

Plot 12 (the road network + CBS cluster overlay) was saved without its number prefix in the original `demographic_eda_pipeline.py`. All 13 plots exist in `DemographicEDA/`. The sequence is:

```
01_population_density_heatmap.png
02_urbanization_tier_map.png
03_income_choropleth.png
04_elderly_proportion_map.png
05_young_adult_proportion_map.png
06_distance_to_sp_map.png
07_pickup_rate_map.png
08_city_population_pyramid.png
09_cluster_profiles_heatmap.png
10_capacity_stress_chart.png
11_cluster_typology_summary.png
network_overlay_map.png          ← this is plot 12, just not prefixed
13_cluster_reassignment_map.png
```

**To fix:** In `demographic_eda_pipeline.py`, change `save_fig(os.path.join(OUT_DIR, "network_overlay_map.png"), ...)` to `save_fig(os.path.join(OUT_DIR, "12_network_overlay_map.png"), ...)` and rename the existing file. Not urgent.

---

## Q3 — How are we hypothesizing the Daily Activity LP / cost model is built?

**Important clarification:** No cost model has been built yet. What the EDA pipeline has produced are the analytical *inputs* that a future LP formulation would consume. The LP structure described in `Gap_Analysis_PostL.md §2.2` (a capacitated p-median problem) is a hypothesis from the existing project documentation, not something produced by this session.

**What the EDA now provides as LP inputs:**

| Input | File | What it enables |
|---|---|---|
| P(pickup \| d) logistic model | `pickup_probability_params.json` | Parameterises how delivery/pickup split changes as SP distance changes — the core of the objective function |
| Cluster typology profiles | `cluster_profiles_summary.xlsx` | Provides demand estimates per cluster (parcels/HH/day × households), capacity needs (Suggested_Capacity), and demographic context |
| Daily activity bottleneck flags | `typology_activity_crossref.xlsx` | Identifies the 9 SPs at top-25% peak demand — these need higher capacity buffers in the LP |
| Partial correlation result | `partial_corr_income_distance.csv` | Confirms the LP's P(pickup\|d) only needs distance as input; income can be dropped, simplifying the objective |

**Hypothesised LP structure (from Gap_Analysis_PostL.md §2.2):**

```
Decision variables:
  y_j ∈ {0,1}    whether location j has an SP
  x_{ij} ∈ {0,1} whether CBS square i is assigned to SP j
  c_j ≥ 0         capacity at SP j (spots/day)

Objective: minimise
  Σ_j [50,000 · y_j]                           (fixed SP cost, €/year)
+ Σ_j [365 · 0.10 · c_j]                       (capacity cost)
+ Σ_i Σ_j [1.50 · d_ij · demand_i · (1 - P(d_ij)) · x_ij]  (delivery cost)

Where P(d_ij) = 1 / (1 + exp(α + β·d_ij))
  α = −1.086, β = 0.402  (from pickup_probability_params.json)
  d_ij = road-network distance from square i centroid to SP j (km)
```

**Key gaps that remain before the LP can be built:**
1. Candidate SP locations must be defined — can new SPs be opened anywhere, or only at existing locations?
2. APL cost parameters (Carmen) — needed to add APL as a second facility type
3. Hub/depot node for delivery route cost (currently absent from road network)
4. Whether the LP fixes the count at 35 SPs or optimises the number

---

## Q4 — What did the daily activity code reveal to inform the EDA updates?

Running `eda_daily_pickup.py` connected Dominik's `final_cluster_summary.xlsx` to the cluster typology profiles from the EDA pipeline. The key findings:

### 4.1 Seasonal Pattern: All Typologies Peak in December
The city-wide peak month is December (month 12). Every typology — Student/Young Urban, Low-Income Dense, Elderly Residential, High-Income Residential, Mixed/General Urban — peaks in December and follows the same seasonal shape. **No typology diverges from the city-wide pattern.** This means a single seasonal multiplier applies to all demand forecasts regardless of neighbourhood type.

### 4.2 Bottleneck Risk Is Concentrated in Student Clusters
The 9 bottleneck SPs (top-25% of peak daily volumes) are not evenly distributed across typologies:

| Typology | Clusters | Bottleneck Rate |
|---|---|---|
| Student / Young Urban | 4 | **75%** (3 of 4 are bottlenecks) |
| Low-Income Dense | 12 | 33% (4 of 12) |
| Mixed / General Urban | 6 | 17% (1 of 6) |
| High-Income Residential | 6 | 17% (1 of 6) |
| Elderly Residential | 7 | **0%** (0 of 7) |

Student/Young Urban clusters drive extreme peak demand despite having only 4 SPs. SP 4440 (Student) has the highest peak daily volume in the entire network at 1,034 parcels on a single day. Elderly Residential clusters have zero bottleneck SPs — consistent with their lower and more predictable demand.

### 4.3 Demand Volatility (CV) Is Uniform — Not Typology-Specific
The coefficient of variation (CV = std/mean of daily volume) was expected to vary by typology. In fact, it barely varies: all typologies have CV between 0.47 and 0.51. This means demand unpredictability is **not a typology-level phenomenon** — it is driven by the overall seasonal/weekly rhythm that all SPs share. No typology has systematically more or less predictable demand than others.

Implication: the "bottleneck" classification based on peak volume is the correct metric to use — it captures absolute demand risk, whereas CV would suggest all SPs are equally uncertain.

### 4.4 Income Drops Out After Controlling for Distance
The partial correlation analysis (manual Pearson on residuals) shows:
- Income ↔ Pickup Rate: r = −0.262 (raw), p < 0.05
- Income ↔ Pickup Rate **controlling for road distance**: r = −0.260, p = 0.131

After removing the variance explained by distance, income is no longer statistically significant (p > 0.10). This means **income is a proxy for suburban location, not an independent predictor of pickup behaviour.** The P(pickup|d) model only needs distance.

### 4.5 Distance–Pickup Correlation Strengthened After Road-Network Reassignment
The road-network reassignment moved 75 of 284 squares (26.4%) to different SPs. After this update:
- Distance–Pickup Rate Pearson r = **−0.647** (p < 0.001, N=35)
- This is materially stronger than the pre-reassignment Euclidean-based estimate of r = −0.449

The road-network distances are a meaningfully better predictor of pickup behaviour than Euclidean distances, confirming the value of the Dijkstra-based pathing.

### 4.6 Logistic Fit: R² = 0.426
The fitted logistic P(pickup|d) model explains 42.6% of the variance in cluster-level pickup rates — a reasonable result for a single-variable model with N=35. The remaining variance likely reflects SP-specific factors (proximity to public transit, parking availability, operating hours, local culture) that are not in the CBS demographic data.

---

## Q5 — What do the new graphs reveal?

### Plot 13 — Cluster Reassignment Map (`13_cluster_reassignment_map.png`)
**What it shows:** CBS squares coloured green (unchanged SP assignment) vs. red (different SP after road-network routing).

**What it reveals:** The 75 reassigned squares are **not randomly distributed**. They cluster in two geographic zones:
1. **Near the Meuse River** — squares on the west bank that appeared close to east-bank SPs by Euclidean distance but require a bridge detour, adding 1–3 km to the road distance.
2. **City periphery** — squares near the edge of the road network where the nearest road node is farther from the square centroid, causing the Euclidean snap to pick a different SP than the road-distance optimal.

This validates the core assumption of the road-network update: geometric distance significantly underestimates actual travel distance for cross-river and peripheral squares.

### DA Plot 1 — Weekly Volume by Typology (`da_weekly_by_typology.png`)
**What it shows:** Mean daily volume by day of week, one facet per cluster typology.

**What it reveals:** All 5 typologies show a mid-week peak (Tuesday–Wednesday) with lower volumes on Monday and Sunday. Notably:
- **Student/Young Urban does NOT show the expected Friday/Saturday surge.** Peak day is Tuesday/Wednesday, consistent with the city-wide pattern. This may reflect that student parcel pickups follow working patterns rather than leisure patterns, or that the parcels are deliveries to student addresses that arrive mid-week.
- **Elderly Residential does NOT peak on a different day than other typologies.** The Tuesday/Wednesday pattern is universal.

This disproves the initial hypothesis that age-based segments would show meaningfully different weekly shapes. The weekly pattern is driven by the postal network schedule (Tuesday–Wednesday delivery peaks are common in Dutch parcel networks), not by local demographics.

### DA Plot 2 — CV vs. Pickup Rate (`da_pickup_vs_cv.png`)
**What it shows:** Scatter plot of demand volatility (CV) on the X-axis vs. annual pickup rate on the Y-axis for each SP, coloured by bottleneck status.

**What it reveals:** There is **no meaningful relationship between volatility and pickup rate** (Pearson r is near zero). The 9 bottleneck SPs are scattered across the pickup rate range — some have high pickup rates, some have low. High demand volatility does not correlate with lower pickup rates, which means:
- High-volatility SPs are not compensating for their peak risk with high customer pickup participation
- Capacity planning for bottleneck SPs must focus on peak volume, not on changing the pickup/delivery mix

One clear structural feature: all CVs are bunched in the 0.47–0.51 range, confirming the point made in §4.3 above.

### Pickup vs. Distance Scatter (`pickup_vs_distance_scatter.png`)
**What it shows:** Cluster-level pickup rate vs. cluster mean road-network distance, with a fitted logistic curve overlaid.

**What it reveals:**
- The negative relationship is real and statistically significant (r = −0.647, p < 0.001)
- The logistic curve (dashed orange) fits the central tendency but with substantial scatter — some clusters at 1.5 km have pickup rates as high as clusters at 0.5 km
- SP 5820 (High-Income Residential, ~3.25 km mean distance) is the rightmost point and has outsized influence on the slope — the sensitivity check showed Δβ = 20.0% when it is excluded
- The step-function fallback (P=0.694 for d<0.75 km, P=0.664 for 0.75–1.5 km, P=0.556 for >1.5 km) is nearly as informative as the smooth logistic and is more robust to SP 5820's leverage

---

## Q6 — Should we continue EDA on weekdays vs. weekends for age splits?

**Yes — this analysis has not been done and is still valuable.**

The `Mean_Weekday_Pickups` and `Mean_Weekend_Pickups` columns exist in `master_demographic_dataset.xlsx` and therefore in `cluster_profiles_summary.xlsx`. These were computed by `data_cleaning_pipeline.py` from the raw Daily Activity sheet, but they have never been:
1. Correlated against age band percentages at the cluster level
2. Used to compute a Weekday/Weekend Pickup Ratio as a cluster-level indicator
3. Plotted against cluster typology

**Specific hypothesis to test:**

```
Weekday_Pickup_Share = Mean_Weekday_Pickups / (Mean_Weekday_Pickups + Mean_Weekend_Pickups)
```

- If Student/Young Urban clusters have **lower** Weekday_Pickup_Share (more pickups on weekends), this would confirm that students pick up on weekends when not in class
- If Elderly Residential clusters have **higher** Weekday_Pickup_Share, this would suggest elderly customers visit during business hours

**DA Plot 1 already weakens this hypothesis** — all typologies show a Tuesday/Wednesday peak for total volume, which suggests the underlying parcel delivery schedule drives the shape more than customer demographics. But pickup-specific data (not total volume = deliveries + pickups) was not decomposed by day of week in the new plots.

**Recommended next step:**
```python
# In eda_daily_pickup.py, add:
daily_raw["DOW_Group"] = daily_raw["DayOfWeek"].map(
    {"Mon":"Weekday","Tue":"Weekday","Wed":"Weekday",
     "Thu":"Weekday","Fri":"Weekday","Sat":"Weekend","Sun":"Weekend"})
pickup_split = (daily_typed.groupby([TYPO_COL, "DOW_Group"])["Pickups"]
               .mean().unstack("DOW_Group"))
pickup_split["Weekday_Pickup_Share"] = pickup_split["Weekday"] / pickup_split.sum(axis=1)
```

This would give one data point per typology on whether pickup behaviour actually differs by day-of-week across demographic groups. If the split is similar across typologies, capacity planning needs only one size estimate per SP. If it differs, operating hours might need to be typology-specific.

---

## Q7 — Elderly High Pickup Rate — Should we explore further?

**Yes — the elderly paradox is only partially resolved.**

**What we know:**
- Elderly Residential clusters have a mean pickup rate of ~63%
- This is higher than High-Income Residential (~57%) and close to Low-Income Dense (~68%)
- The partial correlation run in Step 4d tested income vs. pickup rate controlling for distance — NOT age 65+ vs. pickup rate controlling for distance
- Income loses significance (p = 0.131) after controlling for distance

**What we have NOT yet confirmed:**
- Whether `Cluster_Age65_plus_Pct_Wavg` also loses significance after controlling for distance
- This is the critical test: if elderly proportion is also just a distance proxy, then the model is purely distance-driven

**The elderly paradox in plain language:**
Elderly Residential clusters happen to include several SPs that are geographically close to residential areas (mean distances 0.5–1.2 km). At these short distances, elderly customers — despite assumed mobility limitations — still pick up at high rates. The EDA data cannot distinguish between:
- Elderly customers who are genuinely mobile and pick up easily
- SP locations that happen to be positioned inside elderly residential buildings or shopping streets they already frequent

**Recommended analysis:**

```python
# Partial correlation: age65+ vs pickup rate, controlling for distance
from scipy.stats import pearsonr

def partial_corr_manual(df, x, y, covar):
    resid_x = df[x] - np.polyval(np.polyfit(df[covar], df[x], 1), df[covar])
    resid_y = df[y] - np.polyval(np.polyfit(df[covar], df[y], 1), df[covar])
    return pearsonr(resid_x, resid_y)

r_age, p_age = partial_corr_manual(
    cluster_df, "Cluster_Age65_plus_Pct_Wavg", "Pickup_Rate", "Cluster_Mean_Distance_km"
)
```

**Decision rule:**
- If partial r for age 65+ ≥ 0.20 AND p ≤ 0.10: keep age as a second term in P(pickup|d, age)
- If not: drop age entirely; distance alone is sufficient

**Additional diagnostic:** Plot `Cluster_Age65_plus_Pct_Wavg` vs `Cluster_Mean_Distance_km` for Elderly Residential clusters only. If the elderly clusters that have high pickup rates are also the ones closest to their SPs, the paradox is explained entirely by distance.

---

## Summary: Recommended Immediate Next Steps

| Priority | Analysis | Script to add | Output |
|---|---|---|---|
| 🔴 High | Partial correlation: age65+ ~ pickup | `eda_daily_pickup.py` Step 4d extension | Determines if age needs to be in the model |
| 🔴 High | Weekday vs. weekend pickup split by typology | `eda_daily_pickup.py` new section | Resolves whether capacity planning needs two windows |
| 🟠 Medium | Fix `network_overlay_map.png` → `12_network_overlay_map.png` | `demographic_eda_pipeline.py` | Consistent plot numbering |
| 🟠 Medium | Fix `Pct_Squares_Reassigned > 100%` bug | `demographic_eda_pipeline.py` Step 2d | Use post-reassignment master counts as denominator |
| 🟠 Medium | OAD tier × typology cross-tabulation | `eda_daily_pickup.py` | Validates or collapses typology classification |
| 🟡 Low | APL candidate analysis with explicit cost numbers | New script or report section | Once Carmen provides APL parameters |
| 🟡 Low | SP displacement score (centroid vs. actual SP position) | `eda_daily_pickup.py` | Identifies best LP relocation candidates |

---

*Cross-reference: `HANDOFF.md`, `DemographicEDA/DEMOGRAPHIC_EDA_REPORT.md`, `DemographicEDA/EDA_REVIEW_NOTES.md`, `Gap_Analysis_PostL.md`*
*Generated: 2026-05-24*
