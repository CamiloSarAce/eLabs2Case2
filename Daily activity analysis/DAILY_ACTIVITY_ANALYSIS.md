# Daily Activity Analysis — Folder Documentation
*Author: Camilo | Date: 2026-05-22*

---

## Folder Contents

| File | Type | Description |
|---|---|---|
| `daily_activity.py` | Python script | Full analysis pipeline (8 plots + Excel summary) |
| `final_cluster_summary.xlsx` | Excel output | Per-SP peak volume, volatility, and bottleneck flags |
| `plot1_seasonality.png` | PNG | City-wide seasonal trend with 7-day rolling average |
| `plot2_weekly_rhythm.png` | PNG | Volume distribution by day of week (boxplots) |
| `plot3_composition.png` | PNG | Deliveries vs. pickups stacked bar by day of week |
| `plot4_monthly_volume.png` | PNG | Monthly total parcel volume bar chart |
| `plot5_peak_capacity.png` | PNG | Peak single-day volume ranked per service point |
| `plot6_sp_distributions.png` | PNG | Daily volume distribution boxplots per SP |
| `plot7_dow_by_tier.png` | PNG | Weekly pattern split by bottleneck tier |
| `plot8_heatmap.png` | PNG | SP × day-of-week volume heatmap |

---

## Inputs

| File | Sheet | Key Columns |
|---|---|---|
| `Available Data/data_Maastricht_2025.xlsx` | `Daily Activity` | Date, Day of Week, Day Index, Location ID, Deliveries, Pickups |
| `Initial Clustering/data_Maastricht_clusters.xlsx` | `CBS Squares` | Assigned_Location_ID (links CBS squares → service points) |

---

## Pipeline: `daily_activity.py`

### Step 0 — Data Preparation

Both Excel files are loaded. The following derived columns are added to the
Daily Activity data:

| Derived Column | Formula |
|---|---|
| `Total_Volume` | `Deliveries + Pickups` |
| `Month` | Extracted from `Date` (integer 1–12) |
| `Month_Name` | 3-letter abbreviation (Jan–Dec) |

Day-of-week and month columns are converted to ordered categoricals so that
plots sort chronologically rather than alphabetically.

---

### Step 1 — City-Wide Temporal Analysis (Plots 1–4)

Daily totals are aggregated across all 35 service points before each plot.

#### Plot 1: Seasonal Trend — `plot1_seasonality.png`
- **X-axis:** Day Index (0–364, covering the 2025 calendar year)
- **Y-axis:** Total daily parcel volume (city-wide sum)
- Raw daily values are plotted in light blue (α = 0.25) to show the scatter
- A **7-day rolling average** is overlaid in solid blue to reveal the underlying
  seasonal trend while filtering out weekday/weekend noise

#### Plot 2: Weekly Rhythm — `plot2_weekly_rhythm.png`
- All daily totals are grouped by day of week
- **Boxplots** show the full distribution (median, IQR, outliers) for each day
- Reveals systematic peaks (typically mid-week) vs. weekend drop-off

#### Plot 3: Delivery/Pickup Composition — `plot3_composition.png`
- **Stacked bar chart:** mean Deliveries (steelblue) + mean Pickups (coral) per day
- Separates the two flow directions to show how the mix shifts across the week
- Pickups tend to peak mid-week when customers return from work

#### Plot 4: Monthly Volume — `plot4_monthly_volume.png`
- Total parcel volume per calendar month (summed across all SPs)
- Bars are coloured with a Blues_d gradient from lightest (lowest month) to
  darkest (highest month)
- Value labels on each bar use comma-formatted integers for readability

---

### Step 2 — Service-Point Aggregation (Plots 5–6)

Data is grouped by `Location ID` to compute per-SP statistics:

| Metric | Definition |
|---|---|
| `Peak_Total_Volume` | Maximum single-day volume observed in 2025 |
| `Avg_Daily_Volume` | Mean daily volume across all 365 days |
| `Std_Daily_Volume` | Standard deviation of daily volume |
| `CV` (Coefficient of Variation) | `Std / Avg` — measures demand unpredictability |

#### Plot 5: Peak Capacity Ranking — `plot5_peak_capacity.png`
- Service points sorted descending by `Peak_Total_Volume`
- The highest-peak SP is highlighted in **crimson**; all others in steelblue
- Exact peak values are printed on each bar
- Identifies which SPs are most likely to overflow on a bad day

#### Plot 6: Daily Volume Distributions — `plot6_sp_distributions.png`
- **Boxplot per SP**, ordered by median volume descending
- Outliers rendered as small semi-transparent circles (size 3, α = 0.4)
- Wide figure (18 × 7) to keep all 35 SP labels legible
- Shows not just the average but the spread and tail risk for each location

---

### Step 3 — Bottleneck Classification & Advanced Visualisation (Plots 7–8)

#### Bottleneck Flag Definition
After merging SP statistics with CBS square counts:

```
p75 = 75th percentile of Peak_Total_Volume across all 35 SPs
Bottleneck_Flag = (Peak_Total_Volume > p75)
```

SPs above the 75th percentile are labelled **"High-Bottleneck (top 25%)"**;
the rest are **"Low-Bottleneck (bottom 75%)"**. This threshold was chosen to
flag SPs where a single bad day could cause a capacity breach, without
over-flagging routine variance.

#### Plot 7: Weekly Pattern by Tier — `plot7_dow_by_tier.png`
- Side-by-side bar charts: **left = High-Bottleneck** (crimson), **right = Low-Bottleneck** (steelblue)
- Each panel shows mean `Total_Volume` per day of week for its tier
- A dashed reference line marks the Tuesday value in each panel, making it
  easy to see how each day deviates from the early-week baseline
- Reveals whether bottleneck SPs have a different weekly shape (e.g. sharper
  mid-week spikes) compared to lower-demand locations

#### Plot 8: Volume Heatmap — `plot8_heatmap.png`
- Pivot table: **rows = Location IDs**, **columns = Day of Week**
- Cell values: mean daily volume per SP × day combination
- Colour scale: YlOrRd (Yellow → Orange → Red), so high-volume cells stand out
- Rows are sorted: high-bottleneck SPs first (by peak volume desc), then
  low-bottleneck SPs — a **horizontal dashed line** separates the two groups
- Annotations print the exact mean inside each cell

---

### Step 4 — Excel Summary Output

`final_cluster_summary.xlsx` is written with the following columns,
sorted descending by `Peak_Total_Volume`:

| Column | Description |
|---|---|
| `Location ID` | Service point identifier |
| `Peak_Total_Volume` | Maximum single-day volume (parcels) observed in 2025 |
| `Avg_Daily_Volume` | Mean daily volume across the year |
| `CV` | Coefficient of Variation (volatility proxy) |
| `Num_CBS_Squares` | Number of CBS 500×500 m squares assigned to this SP |
| `Bottleneck_Flag` | `True` = top-25% peak SP, `False` = bottom-75% |

---

## Key Design Decisions

| Decision | Rationale |
|---|---|
| **7-day rolling average (Plot 1)** | Smooths the Mon/Sun volume cliff without distorting the seasonal shape |
| **CV as volatility metric** | Normalises by mean so small and large SPs are comparable |
| **75th-percentile bottleneck cutoff** | Flags the worst quarter of SPs without over-alerting on routine peaks |
| **Ordered categoricals for DoW / Month** | Prevents matplotlib/seaborn from sorting axes alphabetically |
| **Crimson vs. steelblue** | Visual hierarchy: crimson signals urgency (bottleneck), steelblue signals normal |
| **Tuesday reference line (Plot 7)** | Tuesday is the modal peak day in Dutch parcel networks — using it as baseline makes deviations legible |
| **Heatmap row sort (Plot 8)** | Placing high-bottleneck rows first lets the eye immediately compare the top tier without scanning |

---

## Relationship to Other Pipeline Stages

```
Available Data/data_Maastricht_2025.xlsx  ──────────────────────┐
                                                                 │
Initial Clustering/data_Maastricht_clusters.xlsx  ─────────────►│  daily_activity.py
                                                                 │
                                               ┌─────────────────┘
                                               │
                              ┌────────────────▼──────────────────┐
                              │  final_cluster_summary.xlsx        │
                              │  plot1_seasonality.png             │
                              │  plot2_weekly_rhythm.png           │
                              │  plot3_composition.png             │
                              │  plot4_monthly_volume.png          │
                              │  plot5_peak_capacity.png           │
                              │  plot6_sp_distributions.png        │
                              │  plot7_dow_by_tier.png             │
                              │  plot8_heatmap.png                 │
                              └───────────────────────────────────┘
```

The `Peak_Total_Volume` and `Avg_Daily_Volume` values produced here feed directly
into `data_cleaning_processing/data_cleaning_pipeline.py`, which uses them to
compute `Suggested_Capacity` and `Pickup_Rate` for every service point — columns
that then appear in `master_demographic_dataset.xlsx` and drive the Demographic EDA.

---

*Generated 2026-05-22 — `Daily Activity Analysis/DAILY_ACTIVITY_ANALYSIS.md`*
