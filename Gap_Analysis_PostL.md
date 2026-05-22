# Post&L Maastricht — Deep Gap Analysis
## Graph Theory & Linear Programming Perspective

*Camilo — May 2026. Cross-referencing: Outline_Demographic_Exploration.md, PostL_Case_Summary.md, data_Maastricht_2025_1.xlsx (all five sheets), Post_2.pdf.*

---

## 🔴 CRITICAL BUG — Coordinate / Unit System Mismatch

**This needs to be fixed before any distance or cost computation.**

A direct check of the Edges sheet reveals a consistent 10× discrepancy between the Euclidean distance computed from X/Y coordinates and the `DIST` column:

| Edge | Euclidean from X/Y | DIST value | Ratio |
|---|---|---|---|
| e10525 | 500.7 | 50.07 | 10.0× |
| e10940 | 1211.5 | 121.15 | 10.0× |

**Diagnosis:** X/Y coordinates across all sheets are in **decimeters (dm, 0.1m)**, while `DIST` values are in **meters**. The city's X span is ~3,676–130,503 dm = ~367m–13,050m ≈ 12.7 km east-west, which is consistent with Maastricht's actual geographic extent.

**Consequences of ignoring this:**
- Computing Euclidean nearest-node distance using X/Y in raw units gives dm, not m.
- The cost formula €1.50/km will be applied to distances that are 10× too large if X/Y Euclidean is used instead of DIST-derived path lengths.
- A 1 km trip would appear as 10 km → cost inflated 10×.

**Fix:** When snapping square centroids or SP locations to road network nodes using X/Y Euclidean, divide results by 10 to convert dm → m, then divide by 1000 for km. For all shortest-path computations, use the `DIST` column directly (already in meters).

---

## 1. Graph Construction — What's Missing

### 1.1 The Directed Graph Is Not Explicitly Built Anywhere

The task distribution assigns Beau the job of "refining clustering with the actual network (one-way routes)" but **the actual construction of the directed graph G = (V, E) is never formalized**. Specifically:

- **8,098 nodes** (V) from the Nodes sheet.
- **10,877 edges** from the Edges sheet: 8,545 bidirectional + 2,332 one-way.
- In a directed representation, each bidirectional edge becomes **two directed arcs**, yielding up to ~19,422 directed arcs. This must be explicit in code (e.g., NetworkX DiGraph, not Graph).
- No one is assigned to verify graph **connectivity** — whether all 8,098 nodes are reachable from every SP. With 2,332 one-way edges, there may be nodes that can receive deliveries but from which you cannot route back. For cost modeling (round-trips, delivery routes) this matters.

**Recommended check:** Run a weakly-connected-components analysis. Flag any isolated components.

### 1.2 The Square-Centroid → Road Node Snap Is Unassigned

For every CBS square (284 total), you need to find the **nearest road network node** to use as a proxy for that square in shortest-path queries. This step:
- Requires computing 284 × 8,098 = ~2.3 million Euclidean distances (in dm, see §0 above).
- Is not listed in any task in the outline or the task matrix.
- Must be done **before** Beau can compute road-network distances.
- Similarly, the 35 SP coordinates must each be snapped to their nearest node.

### 1.3 The Distance Matrix — Core Computational Artifact

The entire demand model, cost model, and cluster assignment depend on a **284 × 35 distance matrix** D where D[i][j] = shortest road-network path from square i's nearest node to SP j's nearest node.

- Algorithm: Dijkstra's SSSP, run **35 times** (once from each SP node), traversing the directed graph.
- Output: for each of 284 squares, the nearest SP and the road distance to it.
- Complexity: O(35 × (E + V log V)) = O(35 × (19,422 + 8,098 × 13)) ≈ manageable in seconds with a proper priority queue.
- **This computation is not explicitly assigned to anyone.** It's implied by Beau's task but never stated.

### 1.4 Road Type Filtering for Delivery Vehicles

The Edges sheet contains road types including `pedestrian`, `busway`, `service`, and speeds as low as 5 km/h. The case summary flags this as Open Question #6 but it remains unresolved. If pedestrian paths and service roads with 5 km/h limits are included in the graph, delivery vans could be routed through them, producing unrealistically short "shortest paths."

**Suggested rule:** Exclude road types `pedestrian` and `busway` from the delivery graph, or at minimum flag that 5 km/h edges represent approximately 22% of the network and warrant a decision.

### 1.5 Travel Time vs. Distance as the Edge Weight

The cost model uses distance (km) as the weight in the €1.50/parcel/km formula. But for **customer behavior** (pickup probability), travel time is almost certainly a better predictor than raw distance — a 2 km walk on a pedestrian path feels very different from a 2 km car ride. The data includes `MAX_SPEED`, so travel time per edge = `DIST (m) / (MAX_SPEED × 1000/3600)` = `DIST / (MAX_SPEED / 3.6)` seconds.

**Gap:** The team has two distinct edge-weight needs:
1. **Cost computation** → distance-weighted graph (€1.50/km).
2. **Customer behavior / pickup probability** → time-weighted graph.

These should be built as two separate weight vectors on the same graph, or at minimum the distinction should be acknowledged.

---

## 2. Linear Programming — Formulation Gaps

### 2.1 The Pickup Probability Function Is Never Formalized

This is arguably the **single most important modeling gap**. The case presentation explicitly states: *"Customers are more likely to pick up a package themselves the closer they live to the nearest service point"* and *"pickup is significantly cheaper for Post&L than delivery."*

The entire cost model hinges on this. Yet nowhere in the outline, the task matrix, or the case summary is a functional form proposed. What is needed:

**P(pickup | d)** where d = distance from customer's square to nearest SP.

Suggested form (logistic):

```
P(pickup | d) = 1 / (1 + exp(α + β·d))
```

where α and β need to be estimated. Without data to fit this directly, the team must either:
1. Borrow parameters from literature (PostNL/DHL studies on last-mile pickup rates vs. distance exist).
2. Use a reasonable step function assumption (e.g., P=0.7 if d < 500m, P=0.4 if d < 1500m, P=0.1 otherwise).
3. Back-calculate α and β from the existing Daily Activity data: if clusters closer to their SP have systematically higher Pickups/(Pickups+Deliveries) ratios, you can calibrate the function.

**Without this function, the cost model cannot compute how pickup/delivery split changes when you move a service point.** It reduces to a static cost estimate, not an optimization objective.

### 2.2 The p-Median / Facility Location Problem Is Never Formulated

For the final presentation, the team must **optimize service point locations**. The outline mentions this but provides no LP formulation. The correct model is a **capacitated p-median problem**:

**Decision variables:**
- y_j ∈ {0,1}: whether location j hosts a service point (j ∈ candidate locations)
- x_{ij} ∈ {0,1}: whether square i is assigned to SP j
- c_j ≥ 0: capacity allocated to SP j (spots per day)

**Objective (minimize total yearly cost):**
```
min  Σ_j [50,000 · y_j]                      (fixed SP cost)
   + Σ_j [365 · 0.10 · c_j]                  (capacity cost)
   + Σ_i Σ_j [1.50 · d_{ij} · demand_i · (1 - P(pickup|d_{ij})) · x_{ij}]  (delivery cost)
   + Σ_i Σ_j [cost_pickup_per_km · d_{ij} · demand_i · P(pickup|d_{ij}) · x_{ij}]
```

**Constraints:**
```
Σ_j x_{ij} = 1          ∀i   (each square assigned to exactly one SP)
x_{ij} ≤ y_j             ∀i,j (can only assign to open SP)
Σ_j y_j = 35             (keep 35 SPs — or make this a variable for further optimization)
Σ_i demand_i · x_{ij} ≤ c_j  ∀j   (capacity constraint)
c_j ≤ c_max · y_j        ∀j   (capacity only if open)
y_j ∈ {0,1}, x_{ij} ∈ {0,1}, c_j ≥ 0
```

**This is a MILP (Mixed Integer Linear Program).** It can be solved with PuLP + CBC or Google OR-Tools for 284 squares and up to 35 (or more) candidate locations. The computational burden is manageable.

**Key gap:** The outline does not define what the *candidate locations* are. Can service points be opened anywhere in the city, or only at existing commercial locations? This determines whether you need all 284 squares as candidates or a curated subset.

### 2.3 APL Integration Requires a Second Binary Variable Layer

The outline discusses APLs as a cheaper outskirt alternative, but the LP formulation for APL integration is missing. APLs add a second facility type:

- z_k ∈ {0,1}: whether location k has an APL
- x_{ik}^{APL} ∈ {0,1}: whether square i is served by APL k

Additional constraints:
- Each square can be served by either an SP or an APL (or both as fallback)
- APL capacity is lower (Carmen's TBD parameter)
- APL fixed cost is lower, per-parcel cost higher
- Likely constraint: APL only viable if nearest SP distance > threshold (otherwise SP dominates)

Without Carmen's research on APL costs and capacity, this sub-model cannot be parameterized.

### 2.4 Capacity Is Treated as Fixed When It Should Be a Decision Variable

The outline says "capacity (estimate based on demand) 10 cents per capacity spot per day" and assumes 200 spots per SP. But Louis's task note explicitly says: *"costs for the different service points can be derived from peak activity (pickups) + extra wiggle room."*

This means capacity is implicitly a function of demand, but it is **never expressed as a decision variable in the cost formula**. The current model:
```
Daily Fixed Cost = 35 × 200 × 0.10 = €700/day
```
assumes all 35 SPs have capacity 200, regardless of their actual peak demand. In reality, if an SP has peak daily pickups of 688 (maximum observed), it needs capacity ≥ 688, not 200. The cost for that SP is €68.80/day, not €20/day.

**Fix:** Set c_j = peak_pickups_j × (1 + buffer), where buffer ≈ 10-20%. Use the Daily Activity data to compute 95th-percentile daily pickups per SP rather than a flat 200.

### 2.5 The "Benchmark" Is Never Defined

The outline says "CREATE A COST MODEL AND BENCHMARK IT AGAINST OUR OWN MODEL." This is ambiguous:

- Is the benchmark the **current 35 SP layout** (status quo)?
- Is it an **alternative naive layout** (e.g., uniform grid of 35 points)?
- Is it a **competitor's model** (Carmen's APL research)?
- Is it a **lower bound** from LP relaxation?

Without defining what the benchmark is, this is meaningless. The recommendation is to treat the **current 35 SP layout** as the benchmark and compare it against (a) the optimized LP layout with 35 SPs, and (b) a layout with APLs replacing some outskirt SPs.

---

## 3. Demand Modeling Gaps

### 3.1 No Formal Demand-per-Household Model

The outline says "number of parcels depends on demographics" and "OAD (household/sqkm)" is the key variable. But the actual demand estimation model is never written down. What is needed:

```
demand_i = households_i × parcels_per_household_per_day × income_adjustment_i × age_adjustment_i
```

Where `parcels_per_household_per_day` can be calibrated from:
- National figure: 376 million parcels/year ÷ 8.2 million Dutch households ÷ 365 days ≈ **0.126 parcels/household/day**
- Maastricht total: sum of Daily Activity Deliveries + Pickups over 2025, divided by total households in CBS data.

The demographic adjustments (income, age) are qualitative in the current outline. The EDA should test whether high-income or younger-age-group squares show systematically higher parcel demand per household (correlated with Daily Activity data after cluster assignment).

### 3.2 The National Demand Growth Rate Is Left Completely Unspecified

The outline says "follow the general trend of the Netherlands for the demand." The case PDF gives: 337M parcels in 2020 → 376M in 2025 = **5-year CAGR of 2.24%/year**. This should be stated explicitly. For a 5-year forecast to 2030:

```
demand_2030 = demand_2025 × (1.0224)^5 ≈ demand_2025 × 1.117
```

A +11.7% demand increase over 5 years, with constant demographics and SP locations, means **existing capacities will need to increase** even without any optimization.

### 3.3 Pickup/Delivery Split Not Extracted from Existing Data

The Daily Activity sheet contains both `Pickups` and `Deliveries` columns. The average citywide pickup ratio can be directly computed:
```
pickup_rate = total_pickups / (total_pickups + total_deliveries)
```
This gives a baseline. If this is then cross-referenced against the road-network distance from each cluster's centroid to its SP (once Beau's distance matrix is available), you can empirically fit the pickup probability function (§2.1). **This cross-validation step is not in any task description.**

---

## 4. Smaller Gaps and Inconsistencies

### 4.1 Two SPs in the Same Square (Nodes 931 and 1176)

Both Location IDs 931 and 1176 are listed in square `E1785N3160`. Having two SPs in the same 500m × 500m square means any customer in that square is assigned to a square that has two competing SPs. Ana W.'s Voronoi clustering by square would arbitrarily assign the square to one. Beau's road-network clustering should resolve this by computing actual road distance to each SP's node, but this edge case should be explicitly documented and handled.

### 4.2 Graph Has No "Depot" or Hub Node

The case mentions Post&L has a hub from which delivery vans depart. The road network graph has no designated depot/hub. For delivery route optimization (the final optional step), a depot must be identified and added to the graph. This is not addressed anywhere.

### 4.3 The Cost Model Ignores Pickup Transport Cost

The cost formula has:
- Fixed SP cost: €50,000/year
- Capacity cost: €0.10/spot/day
- **Delivery cost: €1.50/parcel/km** (home delivery)

But what about **pickup cost** — the cost for a delivery van to bring parcels *to* the service point? The cost of driving from the hub to each SP to deposit parcels is not included. This is non-trivial, especially for remote SPs. The current model only penalizes distance for home deliveries, but depositing parcels at remote SPs also costs fuel and driver time.

### 4.4 Ana W.'s Euclidean Clustering Will Be Materially Wrong for Edge Cases

Ana W.'s cluster assignments use straight-line (Euclidean) distances. Due to the Meuse River, one-way streets, and geographic barriers, road-network distances in Maastricht can be 1.5–3× straight-line distances for cross-river trips. Clusters near the Meuse will likely shift significantly when Beau applies road-network distances. The demographic EDA (Camilo's task) should **wait for or be run twice**: once with Ana's clusters, once with Beau's, to see how much the cluster profiles change.

### 4.5 The Median Household Income Is Ordinal — Cannot Be Averaged

The CBS Squares `Median household income` column uses mixed-language string labels with inconsistent bracket widths:

| Label | Issues |
|---|---|
| "00-20 low" | Width 20 |
| "20-40 below middle" | Width 20 |
| "20-60 below middle to middle" | Width 40 — double-width bracket |
| "40-60 midden" (Dutch) | Width 20 |
| "60-80 above middle" | Width 20 |
| "60-100 above middle to high" | Width 40 — double-width bracket |
| "80-100 high" | Width 20 |
| "00-40 laag tot onder midden" (Dutch) | Width 40 — overlaps with first two |

The wide-bracket labels ("00-40", "20-60", "60-100") represent squares where CBS could not determine a precise income quintile. **These cannot be assigned a single ordinal value without information loss.** The recommendation is to map each label to its midpoint (00-20→10, 20-40→30, 00-40→20, etc.) and flag the wide-bracket squares as "imprecise income estimate" rather than treating them as a clean ordinal scale.

### 4.6 OAD Definition Discrepancy

The outline header says "OAD (household/sqkm)" but the standard CBS definition of OAD (*Omgevingsadressendichtheid*) is **addresses per km²**, not households per km². The data range (6–4,521) is consistent with addresses/km². The distinction matters: in student-heavy areas, the number of addresses may be similar to households, but in areas with shared housing, they diverge. This should be clarified before using OAD as a demand proxy.

---

## 5. Summary of Gaps by Priority

| # | Gap | Blocking? | Owner Suggestion |
|---|---|---|---|
| 🔴 | X/Y coords are in decimeters; DIST in meters (10× mismatch) | Yes — blocks all distance/cost computations | Beau / anyone doing spatial work |
| 🔴 | Pickup probability function P(pickup\|d) never formalized | Yes — blocks milestone cost model | Team (Ana B. + Camilo with Daily Activity data) |
| 🔴 | Distance matrix (284×35) not assigned to anyone | Yes — blocks cluster refinement + cost model | Beau |
| 🟠 | p-Median LP never formulated | No (final presentation) | Louis + Beau |
| 🟠 | Capacity is fixed at 200 instead of demand-driven | No (but inflates cost by wrong amount) | Louis |
| 🟠 | Benchmark for cost comparison undefined | No | Louis |
| 🟡 | Directed graph connectivity not checked | No | Beau |
| 🟡 | National growth rate (2.24% CAGR) not stated explicitly | No | Carmen |
| 🟡 | Demand-per-household model not formalized | No | Camilo + Carmen |
| 🟡 | Two SPs in same square (931 + 1176) edge case | No | Beau |
| 🟡 | Pedestrian/busway edges should be excluded from vehicle routing | No | Beau |
| 🟡 | Pickup transport cost (hub → SP) missing from cost formula | No | Louis |
| 🟡 | Median household income bracket inconsistency | No | Camilo |
| 🟡 | OAD definition: addresses/km² ≠ households/km² | No | Camilo |
| 🟡 | Travel time vs. distance for customer behavior model | No | Beau + team |
| 🟡 | APL MILP sub-model needs formulation | No (final presentation) | Louis + Carmen |
| 🟡 | No depot node defined for delivery route optimization | No (optional final step) | Beau |
