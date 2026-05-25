# Post&L Maastricht — EDA Review Notes
*Camilo | Updated 2026-05-24 | For internal team use*

---

## 🔴 Critical — Fix Before Milestone

### 1. Demand Ratio (0.39× national) Is Unexplained
Maastricht shows 0.0495 parcels/HH/day vs. the national 0.1256. A city running at
39% of national intensity is implausible — the most likely causes are:
- Post&L's 35 SPs don't represent the full city parcel market (DHL, UPS, GLS also operate here)
- The CBS squares in the dataset don't cover the full Maastricht postal boundary, inflating the household denominator

**Action:** Before using this number in any demand model, determine whether the Daily
Activity data represents Post&L's market share only. If so, the national benchmark
comparison is apples to oranges. Confirm with the case briefing or customer questions.

### 2. ~~SP 5820 Is Dominating Both Key Correlations~~ — CHECKED, BORDERLINE

SP 5820 sensitivity was tested in `eda_daily_pickup.py` Step 4e (2026-05-24).

**Result:** Δβ = **20.0%** (β = 0.402 full model vs. β = 0.322 excluding SP 5820). This is
exactly at the 20% materiality threshold — borderline, not confirmed material. The
step-function fallback in `pickup_probability_params.json` is available as a robustness
check. Income–pickup correlation (r = −0.647 → distance, not income) is robust.

**Decision:** Treat β = 0.402 as the primary estimate. If the LP is sensitive to the
distance-decay slope, use the step-function fallback. SP 5820 should be flagged in the
LP if optimising locations (48 squares vs. median ~5; mean distance 3× the next highest).

### 3. Elderly High Pickup Rate — PARTIALLY RESOLVED

**Income tested:** After controlling for road distance, income partial r = −0.260, p = 0.131.
Income does not retain significance → **income dropped from pickup probability model**.
Distance alone (r = −0.647, p < 0.001, N=35) is sufficient.

**Age 65+ NOT yet tested:** The analogous partial correlation of Age65+ vs. pickup rate
controlling for distance has not been run. This is the top remaining analytical priority.

**Action:** Run `partial_corr(Cluster_Age65_plus_Pct_Wavg, Pickup_Rate, covar=Cluster_Mean_Distance_km)`
on the 35-row cluster profiles. If age65+ loses significance after controlling for distance,
the elderly high-pickup observation is entirely explained by proximity. See `EDA_NextSteps.md` Q7.

---

## 🟠 Missing Analyses — Add to EDA Supplement

### 4. Parcels/HH/Day as Dependent Variable
The 28× spread across clusters (0.0087 for SP 6908 → 0.2470 for SP 4440) is never
analyzed. High-demand clusters drive capacity and routing costs regardless of the
pickup split. Run the same correlation analysis with `Cluster_Parcels_per_HH_per_Day`
as the outcome. Age15-24 % and OAD will likely be the strongest predictors.

### 5. Weekday/Weekend Split — Recommended Next Step
`Mean_Weekday_Pickups` and `Mean_Weekend_Pickups` exist in Dominik's `final_cluster_summary.xlsx`.
Key hypothesis: Student clusters show a weekend surge; Elderly clusters peak on weekdays.
If confirmed, capacity planning needs two separate size estimates per SP.

**Action:** Compute `Weekday_Pickup_Share = Mean_Weekday_Pickups / (Mean_Weekday_Pickups + Mean_Weekend_Pickups)`
per SP, merge with cluster profiles on typology, and plot as a box chart by typology.
Use `Day of Week` column in the raw `Daily Activity` sheet for the disaggregation.
See `EDA_NextSteps.md` Q6 for full recommended code snippet.

### 6. SP Location vs. Cluster Population Centroid
No analysis checks whether each SP is well-positioned within its own cluster.
A population-weighted centroid (X_m, Y_m weighted by Population across cluster squares)
compared against the SP's actual coordinates gives a "displacement score."
Poorly positioned SPs are the strongest relocation candidates for the LP.

### 7. Small SP APL Replacement Candidates — Never Flagged Explicitly
SPs with Suggested_Capacity ≤ 30 and low population are indefensible at €50,000/year:

| SP | Capacity | Pop | Parcels/HH/day |
|---|---|---|---|
| 7422 | 5 | 230 | 0.031 |
| 6767 | 23 | 2,530 | 0.017 |
| 6908 | 23 | 3,390 | 0.009 |
| 4356 | 29 | 1,370 | 0.045 |

These should be named as APL replacement candidates in the report regardless of
Carmen's APL cost research — the business case is clear from the capacity data alone.

### 8. ~~Income–Pickup Causal Mechanism Not Tested~~ — RESOLVED

Tested via partial correlation in `eda_daily_pickup.py` Step 4d (2026-05-24).
Income partial r = −0.260, p = 0.131 after controlling for road distance.
**Income is not significant after controlling for distance — drop from all models.**
See `DemographicEDA/partial_corr_income_distance.csv` for full output.

### 9. No Urbanization Tier × Typology Cross-Tabulation
Unclear whether "Low-Income Dense" and "Student / Young Urban" are meaningfully
distinct from each other or just different names for high-OAD clusters. A simple
count table by tier × typology with mean Pickup_Rate per cell would either validate
or collapse the typology classification.

---

## 🆕 New Findings — Daily Activity Integration (2026-05-24)

Added after `eda_daily_pickup.py` was run:

### DA-1: No Day-of-Week Split by Typology
Plot DA-1 (faceted weekly bar chart by typology) shows no systematic day-of-week
pattern difference across typologies. Student/Young Urban does NOT show a weekend surge,
and Elderly Residential does NOT peak on weekdays. All typologies show a roughly
flat weekday pattern. This directly challenges the weekday/weekend split hypothesis —
the raw data from `final_cluster_summary.xlsx` may already be averaged or aggregated.

**Action:** Verify whether `final_cluster_summary.xlsx` contains raw daily totals or
pre-averaged means. If the latter, the weekday/weekend split analysis (Item 5 above)
requires the raw `Daily Activity` sheet, not the summary file.

### DA-2: No CV–Pickup Rate Correlation
Plot DA-2 shows no meaningful correlation between demand variability (CV) and pickup
rate across SPs. All typologies show low, uniform CV (≈ 0.05–0.15). This means
variability-based capacity stress is not systematically related to pickup behaviour —
capacity planning can treat demand as stable across typologies.

### DA-3: Universal December Peak
All 5 typologies peak in December (month 12) with no divergence. Seasonal planning
can apply a uniform December multiplier city-wide without typology segmentation.

### DA-4: Student/Young Urban Bottleneck Concentration
75% of Student/Young Urban SPs are classified as bottlenecks (top 25% peak volume).
Low-Income Dense follows at 42%. Elderly Residential has the lowest bottleneck rate.
High peak volume in student areas is not accompanied by higher CV — it is a persistent
elevated baseline, not volatile spikes.

---

## 🟡 Data Columns Not Yet Used

These columns exist in the master dataset and are relevant but unused:

| Column | Why It Matters | Suggested Use |
|---|---|---|
| `Distance nearest supermarket in km` | Supermarket proximity is a proxy for walkability and retail density — areas far from a supermarket are also likely far from the SP, and customers there are less likely to pick up. Correlated with OAD but captures a different dimension. | Add to the pickup rate correlation table. Flag as a secondary demand predictor. |
| `Home ownership %` | Renters (students, transient population) have different parcel patterns than homeowners (stable long-term residents). High rental → higher pickup propensity hypothesis. | Plot against Pickup_Rate by cluster. Partially overlaps with Single-Person HH %. |
| `Rental %` | Direct complement to ownership %. High NA rate (47%) but coverage is good for urban core squares where it matters most. | Use for the student area validation — if a cluster has high Age15-24 AND high Rental %, the student classification is more defensible. |
| `Avg. home value k€` | Proxy for real estate value, correlated with income but at the square level rather than the CBS income bracket level. Fewer NAs than `Median household income` in some squares. | Use as a continuous income proxy where `Income_Midpoint` is NaN or imprecise. |
| `Vacant houses` | High vacancy → transient population or industrial area. NAs in this column are concentrated in unpopulated squares. For populated squares with vacancy data, high vacancy may indicate areas where CBS household counts overstate actual demand. | Flag clusters with high vacancy rates — their household-based demand estimates are overstated. |
| `Social housing %` | Highly relevant for income profiling. High social housing concentration aligns with low income and may correlate with delivery preference (less flexibility to pick up during business hours). | Add to typology validation for Low-Income Dense clusters where coverage is adequate. |
| `Male_Pct` (derived) | Sex ratio at square level. Not used in any analysis. Some evidence exists that female-headed households have different parcel behaviour (more likely to be home, different product categories). | Low priority — but worth a quick correlation check against Pickup_Rate if time permits. |
| `Urbanization index` (raw CBS column) | CBS provides its own urbanization classification — may differ from the OAD-based tier flags added in cleaning. Cross-check whether CBS's own index agrees with the `Is_Urban_Core` flags. | Validation only — not a new analysis. |

---

## 🟢 Visual Fixes Needed

| Plot | Issue |
|---|---|
| **07** — Pickup Rate Map | SP label collision in the western cluster (SPs 6908, 5706, 3343, 7859 all overlap). Use `adjustText` library or offset labels manually. |
| **09** — Cluster Heatmap | Colorbar overlaps with right-side typology labels. Move colorbar below the plot or reduce its height. |
| **08** — Age Pyramid | Single-sided only. Can produce an approximate two-sided version by scaling age bands by the city-wide Male/Female ratio (Male_Pct ≈ known from CBS). Not perfect but more readable. |
| **03** — Income Map | Large NE geographic gap (X > 10,000) is all grey — no income data. This gap is never mentioned in the report text. Add a note acknowledging the eastern city has no income coverage. |
| **05** — Young Adult Map | Square E1760N3185 at ~80% Age15-24 is almost certainly a student dormitory. Annotate it with a note in the report — it's analytically significant, not just the top-3 label. |
| **12** — Network Overlay | Saved as `network_overlay_map.png` without the `12_` prefix. No plot is missing — this is a naming inconsistency. Rename output in `demographic_eda_pipeline.py` and re-run. |

---

## Known Data Issues

| Issue | Description | Workaround |
|---|---|---|
| `Pct_Squares_Reassigned` > 100% | Numerator = squares newly assigned INTO cluster after road-network re-clustering; denominator = old pre-reassignment `Cluster_Square_Count` from `service_points_enriched.xlsx`. SP 4387 = 400%, SP 3343 = 116.7%. | Use `N_Squares_Reassigned` (absolute count) instead. Fix denominator in a future `step1_recluster.py` pass. |
| Three SP pairs share the same CBS square | E1755N3170: SP 1934 & SP 4440; E1735N3190: SP 5706 & SP 6908; E1785N3160: SP 931 & SP 1176. Their typology assignments rely only on daily activity differences. | Flag in LP formulation — these pairs cannot be distinguished by geographic catchment. Add explicit LP constraint. |
| OAD definition | OAD = addresses/km² (CBS *Omgevingsadressendichtheid*), not households/km² as sometimes described. Range 6–4,521 is consistent with addresses/km². | Document clearly in LP formulation. |

---

## 👥 What We Need From Teammates

| Item | From | Why Needed | Status |
|---|---|---|---|
| ~~Road-network distance matrix (284×35, Dijkstra)~~ | ~~Beau~~ | ~~Replaces Euclidean distances~~ | **DONE — integrated in Stage 3/4** |
| ~~Cluster re-assignment on road distances~~ | ~~Beau~~ | ~~Revises cluster membership~~ | **DONE — step1_recluster.py** |
| APL unit economics (fixed cost, per-parcel cost, capacity) | **Carmen** | Needed to formally evaluate the 4 low-capacity SP replacement candidates. Without cost data, the APL case is narrative only. | Open |
| National parcel growth breakdown (by segment, if available) | **Carmen** | The 2.24% CAGR is an aggregate. If growth is concentrated in online retail (younger/urban buyers), demand growth for Student clusters may exceed Elderly Residential. | Open |
| Confirmation of Post&L market share in Maastricht | **Customer / case briefing** | Needed to resolve the 0.39× demand ratio anomaly. Is the Daily Activity data Post&L-only or full-market? | Open |
| Hour-of-day pickup data (if available) | **Dominik** | If pickup peaks are in the evening for student clusters and daytime for elderly, capacity stress windows differ by typology. Daily Activity summary already received; hour-level breakdown is the remaining gap. | Open |

---

## One-Line Summary

Road-network integration is complete and the P(pickup|d) logistic model is fitted.
The three things that most need doing before the milestone are: (1) resolve the 0.39× demand ratio,
(2) run the age65+ partial correlation to close the elderly paradox, and (3) name the 4 low-capacity
SPs as APL candidates with numbers attached.

---

*Cross-reference: `HANDOFF.md`, `EDA_NextSteps.md`, `PIPELINE_SUMMARY.md`, `Gap_Analysis_PostL.md`, `DEMOGRAPHIC_EDA_REPORT.md`*
