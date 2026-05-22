# Post&L Maastricht — Case Summary & EDA Preparation Guide

> **Purpose:** This document summarizes all three project files (introductory presentation, team outline, and Excel dataset) into a single reference for the upcoming Demographic EDA pipeline. It covers the business problem, the data structure, known issues, and everything that needs to happen before/during the EDA. Do not start any analysis yet — this is the briefing document.

---

## 1. The Business Problem

**Client:** Post&L — the largest parcel delivery company in the Netherlands.

**Context:** Post&L delivered 337 million parcels in 2020 and 376 million in 2025. Mail revenue is declining, making parcel delivery increasingly critical to profitability. Competition is intensifying. The delivery network is built around **35 service points** in Maastricht (shops such as supermarkets and corner stores) where customers either pick up their parcel directly or receive it if they were not home during a home delivery attempt.

**Core question:** *How can Post&L's network in Maastricht be adapted — locations, capacities, routes — to minimize costs while serving demand optimally?*

**Pilot scope:** Maastricht only, before scaling to other cities.

### Four sub-questions (from the presentation)
1. How much money is being lost by not operating optimally?
2. What is the optimal network layout (service point locations + capacities)?
3. How can we model the use of Automated Parcel Lockers (APLs)?
4. How should APLs be incorporated into the network?

### Why locations matter
- Customers who live **closer** to a service point are **more likely to choose pickup** over home delivery.
- Pickup is **significantly cheaper** for Post&L than home delivery.
- Distance to the service point also directly influences **delivery cost** (€1.50 per parcel per km).

---

## 2. The Two Facility Types

### Service Points (current)
- Located in existing shops (supermarket, corner store, etc.)
- Fixed yearly cost: **€50,000 per service point per year**
- Capacity cost: **€0.10 per capacity spot per day**
- Estimated daily capacity per point: ~200 spots (to be confirmed)
- Preliminary yearly fixed cost for 35 SPs: **€2,005,500/year**
  - Yearly leasing: 35 × €50,000 = €1,750,000
  - Daily capacity: 35 × 200 × €0.10 = €700/day → €255,500/year
- Customers are always assigned to their **nearest** service point

### Automated Parcel Lockers (APLs) — new alternative
- 24/7 pickup, no human staff required
- Lower total cost than service points, but also **lower capacity**
- More expensive on a **per-parcel** basis
- Likely to be placed in **outskirts** where service point density is low
- Business case is still unclear — capacity and cost parameters require external research (Carmen's task)

---

## 3. Milestone vs. Final Deliverables

### Milestone (current phase)
- Model **consumer behavior**: given current service point locations, predict daily pickups and deliveries and total costs
- Key insight: *pickup vs. delivery decision is a function of distance to the nearest service point*
- Prediction of future demand (demographics stay the same; overall demand follows the national Dutch growth trend)

### Final presentation
- Optimize service point **locations** and **number**
- Optimize **capacities**
- Integrate APLs optimally
- Optionally: optimize delivery routes

---

## 4. The Dataset — `data_Maastricht_2025_1.xlsx`

The file has **five sheets**. Below is a complete description of each.

---

### Sheet 1: `Service Point Locations`
**Rows:** 35 (one per service point)  
**Columns:**

| Column | Type | Description |
|---|---|---|
| `Location ID` | Integer | Unique ID for the service point (also used in Daily Activity) |
| `X` | Float | Easting coordinate (Dutch RD New / Rijksdriehoek system) |
| `Y` | Float | Northing coordinate (Dutch RD New) |
| `Containing Square` | String | CBS 500m grid square the SP falls in (e.g., `E1775N3155`) |

**Key observations:**
- All 35 service point squares are present in the CBS Squares sheet — no orphaned SPs.
- Coordinates are in **RD New** (EPSG:28992), not WGS84 lat/lon. All spatial joins must use this CRS or a consistent projection.
- The square naming convention is `E{easting_in_hundreds_of_meters}N{northing_in_hundreds_of_meters}` on a 500m grid.

---

### Sheet 2: `Daily Activity`
**Rows:** 12,775 (35 service points × 365 days = 12,775 — complete, no gaps)  
**Columns:**

| Column | Type | Description |
|---|---|---|
| `Date` | Date | Calendar date (2025-01-01 to 2025-12-31) |
| `Day Index` | Integer | Sequential day number (1–365) |
| `Day of Week` | String | Mon/Tue/Wed/Thu/Fri/Sat/Sun |
| `Location ID` | Integer | Foreign key → Service Point Locations |
| `Deliveries` | Integer | Daily home deliveries attributed to this SP's cluster |
| `Pickups` | Integer | Daily pickups at this SP |

**Key observations:**
- **No NAs** in either `Deliveries` or `Pickups` — clean dataset.
- Full year 2025, all 7 days of the week present.
- Deliveries range: 0–392; Pickups range: 0–688. Pickups max higher than deliveries, suggesting high pickup demand at certain SPs.
- This sheet is the foundation for the demand model and cost estimation.
- Dominik and Ana are responsible for the Daily Activity Analysis.

---

### Sheet 3: `CBS Squares`
**Rows:** 284 (500×500 m grid squares covering Maastricht and surroundings)  
**Columns (28 total):**

| Column | Type | Notes |
|---|---|---|
| `Square` | String | Grid ID, e.g., `E1775N3155` |
| `Population` | Float | Total residents in square. **68 NAs** |
| `Male` / `Female` | Float | Sex breakdown. **81 / 84 NAs** |
| `Age0-14`, `Age15-24`, `Age25-44`, `Age45-64`, `Age65+` | Float | Age groups. 92–112 NAs each |
| `Households` | Float | Total household count. **83 NAs** |
| `Single-person households` | Float | 107 NAs |
| `Multi-person households w/o kids` | Float | 108 NAs |
| `Single parent households` | Float | 161 NAs |
| `Two-parent households` | Float | 110 NAs |
| `Houses` | Float | Total housing units. 86 NAs |
| `Home ownership %` / `Rental %` / `Social housing %` | Float | Tenure split. 107/133/161 NAs |
| `Vacant houses` | Float | 162 NAs |
| `Avg. home value k€` | Float | Average WOZ value in thousands of €. 96 NAs |
| `OAD` | Float | **Omgevingsadressendichtheid** = address density (addresses/km²). **32 NAs** — most complete spatial variable |
| `Urbanization index` | Float | CBS urbanization score. 32 NAs |
| `Median household income` | String | **Ordinal categorical** (not numeric!). 9 income bracket labels (Dutch/English mixed). 101 NAs |
| `Percentage low income households` | Float | 164 NAs |
| `Percentage high income households` | Float | 164 NAs |
| `Distance nearest supermarket in km` | Float | 68 NAs |
| `X` / `Y` | Float | Center coordinates of the square (RD New). **0 NAs** |

**Key observations:**
- **Population:** ranges 5–3,090 per square, total ~134,580 across non-NA squares. 68 squares have no population data — these likely represent unpopulated zones (industrial areas, water, parks) and should be treated as zero-population for modeling purposes, **not dropped**.
- **OAD (address density):** the most complete spatial variable after Square and coordinates. Range: 6–4,521 addresses/km². This is the key density metric for demand estimation as noted in the outline.
- **Median household income:** is a **string/categorical** column with ordinal brackets (e.g., "00-20 low", "20-40 below middle", "40-60 midden" [Dutch], up through "80-100 high"). It will need encoding or ordering for analysis. Some labels are in Dutch ("40-60 midden", "00-40 laag tot onder midden"), indicating mixed-language CBS export — needs normalization.
- **NA strategy (from team outline):** Assume squares with NAs in demographic columns represent little-to-no population (rural outskirts, nature areas). Do not drop these squares from spatial analysis; treat demographic NAs as 0 or flag them as "unpopulated."
- **High NA rate** in: single parent households (161), social housing % (161), vacant houses (162), low/high income percentages (164). These columns are the least reliable.

---

### Sheet 4: `Nodes`
**Rows:** 8,098 (road network nodes)  
**Columns:**

| Column | Type | Description |
|---|---|---|
| `NODE ID` | Integer | Unique node identifier |
| `X` / `Y` | Float | RD New coordinates |
| `SQUARE` | String | CBS square the node falls in |

**Key observations:**
- No NAs anywhere — complete graph node data.
- Nodes are the vertices of the road network graph. Service points and customer locations are mapped to their nearest node for routing.

---

### Sheet 5: `Edges`
**Rows:** 10,877 (road segments)  
**Columns:**

| Column | Type | Description |
|---|---|---|
| `EDGE ID` | String | Unique edge identifier (e.g., `e10525`) |
| `V1` / `V2` | Integer | Node IDs at each end (→ joins to Nodes) |
| `DIST` | Float | Segment length in **meters** (range: 0.0–2,661 m) |
| `ONE_WAY` | Boolean | `True` = one-way street (2,332 edges); `False` = bidirectional (8,545 edges) |
| `TYPE` | String | OSM road type (residential, service, tertiary, secondary, primary, motorway, pedestrian, etc.) |
| `NAME` | String | Street name |
| `MAX_SPEED` | Integer | Speed limit in km/h (5, 10, 15, 30, 50, 60, 70, 80, 100, 130) |
| `Unnamed: 8` | — | **Empty column — can be dropped** |
| `X1`, `Y1`, `X2`, `Y2` | Float | Endpoint coordinates (RD New) |
| `Square 1` / `Square 2` | String | CBS squares of V1 and V2 endpoints |
| `Square mid` | String | CBS square of the edge midpoint |

**Key observations:**
- No NAs in core columns (EDGE ID, V1, V2, DIST, ONE_WAY, TYPE). `Unnamed: 8` is fully empty.
- **One-way streets are critical** for Beau's routing refinement — shortest-path algorithms must respect `ONE_WAY = True` as directed edges.
- Dominant road types: residential (45%), service roads (16%), tertiary (12%). Motorways and trunk roads are a small fraction (~2%).
- Speed limits: predominantly 30 km/h (44%) and 50 km/h (23%). The 5 km/h category (22%) likely corresponds to pedestrian areas and service roads — likely not traversable by delivery vehicles.
- This graph is the basis for computing **shortest-path distances** between every CBS square centroid and its nearest service point node.

---

## 5. Coordinate System & Grid Convention

All spatial data uses **RD New (EPSG:28992)**, the Dutch national coordinate system. Key conventions:

- CBS square IDs encode their lower-left corner: `E{easting/100}N{northing/100}` → each square is 500m × 500m.
  - Example: `E1775N3155` has lower-left corner at easting=177,500m, northing=315,500m.
  - Center of that square: easting=177,750m, northing=315,750m.
- Service point coordinates (X, Y) and node coordinates (X, Y) are in the same RD New system.
- For any distance calculations, use RD New coordinates directly (units are meters).

---

## 6. Team Task Breakdown & EDA Responsibilities

| Person | Task | Status | Data Involved |
|---|---|---|---|
| Ana W. | Clustering squares around service points (Voronoi/nearest-SP assignment) | ✅ Done | CBS Squares + Service Points |
| Beau | Refine clustering using actual road network (respecting one-way streets) | In progress | Nodes + Edges + Service Points |
| Dominik | Daily Activity Analysis — general trends and per-cluster | In progress | Daily Activity |
| Carmen | Research national demand growth % + APL capacity/cost benchmarks | In progress | External research |
| **Camilo** | **Demographic general EDA + cluster-specific demographics** | **Your task** | CBS Squares + cluster assignments |
| Louis | Canva presentation + cost recalculation + APL location proposals | In progress | Daily Activity + cost model |
| Ana (B) | Daily Activity Analysis + cluster profiles from demographic results | In progress | Daily Activity + CBS Squares |

---

## 7. Camilo's Demographic EDA — What Needs to Happen

This is the central task for the next pipeline session. Here is what must be done, in order:

### Step 1 — NA Audit & Data Cleaning
- Load CBS Squares sheet.
- Count NAs per column (already done above — use this document as reference).
- Classify each square as "populated" (Population > 0 or not NaN) vs. "unpopulated/rural."
- For unpopulated squares: **do not drop from spatial analysis**; keep them but flag or zero-fill demographics for modeling.
- For populated squares with partial NAs (e.g., age breakdown missing but population exists): document which columns are affected and decide per-column whether to impute (median/mean) or leave as NaN.
- **Special case — Median household income:** normalize the mixed Dutch/English labels into a consistent ordered categorical scale (0–8 or similar). Example mapping needed:
  - "00-20 low" / "00-40 laag tot onder midden" → lowest brackets
  - "80-100 high" → highest bracket

### Step 2 — Assign CBS Squares to Clusters
- Use Ana W.'s output (cluster assignments — one cluster per service point).
- Join cluster ID to CBS Squares using the `Square` column.
- Each CBS square belongs to exactly one cluster (the one whose service point is nearest).
- This creates the "sections" mentioned in the outline.

### Step 3 — Demographic Description per Cluster
For each of the 35 clusters, compute and summarize:
- Total population and household count
- Age distribution (stacked bar or pyramid)
- Household type breakdown (single, couples, families, single parents)
- Housing tenure (ownership %, rental %, social housing %)
- Income profile (median income bracket + % low/high income)
- OAD (address density) — proxy for urbanization and parcel demand intensity
- Average home value
- Distance to nearest supermarket (proxy for general service accessibility)

### Step 4 — City-Wide EDA Visualizations
Per the outline, the following plots are required:
1. **Population density heatmap** — OAD or Population per square overlaid on the Maastricht grid
2. **Service point map** — 35 SPs plotted on the grid with cluster boundaries (Voronoi regions)
3. **Parcel demand heatmap** — total annual deliveries + pickups per cluster mapped back to squares
4. **Distance-to-service-point map** — for each square, color by road-network distance to its nearest SP
5. **Population pyramid** — for the entire city AND per cluster (or representative clusters)
6. **Median household income map** — choropleth of income brackets across the grid

### Step 5 — Cluster Profiles
- Based on the cluster-level demographics, identify whether clusters group into meaningful typologies (e.g., student-heavy urban center, family suburban, elderly outskirts, low-income high-density, etc.).
- These profiles feed into Ana (B)'s combined demographic + activity analysis and into the demand prediction model.

---

## 8. Open Questions & Clarifications Needed

| # | Question | Owner | Impact |
|---|---|---|---|
| 1 | What exactly is Ana W.'s cluster assignment output? (file format, column names) | Ana W. | Blocks Step 2 of EDA |
| 2 | Is the `Median household income` encoding intentional (mixed Dutch/English)? Does CBS have a numeric version? | Camilo | Step 1 cleaning |
| 3 | Should unpopulated squares (NaN population) be included in cluster demand calculations or excluded? | Team | Demand model |
| 4 | For Beau's refined clustering — does it replace Ana W.'s assignment or supplement it? | Beau + Ana W. | Step 2 of EDA |
| 5 | What are the actual APL capacity and cost parameters? (Carmen's research) | Carmen | Cost model |
| 6 | Are pedestrian/service road edges traversable for delivery vans? Should they be excluded from routing? | Beau | Shortest-path distances |
| 7 | The `Unnamed: 8` column in Edges is empty — confirm it can be dropped | Anyone | Data cleaning |
| 8 | Is the coordinate system confirmed as RD New (EPSG:28992) for all sheets? | Team | All spatial joins |

---

## 9. Cost Model Summary (Current Estimates)

| Cost Component | Value | Notes |
|---|---|---|
| Fixed cost per SP per year | €50,000 | Estimated |
| Capacity cost | €0.10 per spot per day | Estimated; ~200 spots/SP assumed |
| Delivery cost | €1.50 per parcel per km | Distance to SP drives this |
| Total yearly fixed cost (35 SPs) | **€2,005,500** | Leasing + capacity combined |
| APL fixed cost | Lower than SP | TBD — Carmen's research |
| APL per-parcel cost | Higher than SP | TBD |

The cost model must eventually be **benchmarked against an alternative configuration** (different SP locations and/or APL inclusion). Peak daily pickup activity (from Daily Activity sheet) determines required capacity per SP, with a buffer.

---

## 10. Quick Data Reference Card

| Sheet | Rows | Key Join Column | NAs? |
|---|---|---|---|
| Service Point Locations | 35 | `Location ID`, `Containing Square` | None |
| Daily Activity | 12,775 | `Location ID`, `Date` | None |
| CBS Squares | 284 | `Square`, `X`/`Y` | Many — see §4 |
| Nodes | 8,098 | `NODE ID`, `SQUARE` | None |
| Edges | 10,877 | `EDGE ID`, `V1`/`V2` | None (except `Unnamed: 8`) |

---

*Document prepared by Camilo — May 2026. To be used as briefing for the Demographic EDA Claude Code session.*
