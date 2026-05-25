"""
Step 1 — Re-cluster CBS squares on road-network distances
=========================================================
Updates master_demographic_dataset.xlsx so that Assigned_Location_ID
reflects the road-network nearest SP (Dijkstra, from Pathing.py output),
not the Euclidean nearest SP from Initial Clustering.

Run BEFORE demographic_eda_pipeline.py.

Usage:
    python DemographicEDA/step1_recluster.py
"""

import os
import sys
import numpy as np
import pandas as pd

# ── Path resolution (handles both main project and git worktree layouts) ──────
SCRIPT_DIR   = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)


def _resolve_main_root(root: str) -> str:
    norm = root.replace("\\", "/")
    if "/.claude/worktrees/" in norm:
        idx = norm.index("/.claude/worktrees/")
        return norm[:idx].replace("/", os.sep)
    return root


MAIN_ROOT = _resolve_main_root(PROJECT_ROOT)


def find_file(*rel_parts: str) -> str:
    for base in (PROJECT_ROOT, MAIN_ROOT):
        p = os.path.join(base, *rel_parts)
        if os.path.exists(p):
            return p
    tried = "\n".join(f"  {os.path.join(b, *rel_parts)}" for b in (PROJECT_ROOT, MAIN_ROOT))
    raise FileNotFoundError(f"Cannot find: {os.path.join(*rel_parts)}\nChecked:\n{tried}")


MASTER_PATH  = find_file("data_cleaning_processing", "master_demographic_dataset.xlsx")
PATHING_PATH = find_file("Pathing", "data_Maastricht_2025_assigned.xlsx")
SP_PATH      = find_file("data_cleaning_processing", "service_points_enriched.xlsx")

# ── Load ──────────────────────────────────────────────────────────────────────
print("=" * 70)
print("=== STEP 1: Re-cluster on road-network distances")
print("=" * 70)

print("\nLoading data ...")
master  = pd.read_excel(MASTER_PATH,  sheet_name="Master_EDA_Dataset")
pathing = pd.read_excel(PATHING_PATH, sheet_name="Square_Distances")
sp_enr  = pd.read_excel(SP_PATH,      sheet_name="Service_Points_Enriched")

assert len(master)  == 284, f"Expected 284 master rows, got {len(master)}"
assert len(sp_enr)  == 35,  f"Expected 35 SP rows, got {len(sp_enr)}"
print(f"  master  : {master.shape}")
print(f"  pathing : {pathing.shape}  (SQUARE -> main_service_point)")
print(f"  sp_enr  : {sp_enr.shape}")

if "Old_Assigned_Location_ID" in master.columns:
    print("\n  WARNING  Old_Assigned_Location_ID already present — re-running overwrites it.")

# ── 1c  Merge road-network assignment ─────────────────────────────────────────
print("\n[1c] Merging road-network assignments ...")

pathing_slim = (
    pathing[["SQUARE", "main_service_point"]]
    .rename(columns={"SQUARE": "Square", "main_service_point": "Road_SP"})
)
master = master.merge(pathing_slim, on="Square", how="left")

master["Old_Assigned_Location_ID"] = master["Assigned_Location_ID"].copy()
has_road = master["Road_SP"].notna()
master.loc[has_road, "Assigned_Location_ID"] = master.loc[has_road, "Road_SP"]
master["Assignment_Changed"] = (
    master["Assigned_Location_ID"] != master["Old_Assigned_Location_ID"]
)
master.drop(columns=["Road_SP"], inplace=True)

# ── 1d  Change summary ────────────────────────────────────────────────────────
n_changed  = int(master["Assignment_Changed"].sum())
n_total    = len(master)
n_pop_nan  = int(master[master["Is_Populated"] == True]["Assigned_Location_ID"].isna().sum())

print(f"\n[1d] Assignment changed for {n_changed}/{n_total} squares "
      f"({n_changed / n_total:.1%})")

assert n_changed > 0, (
    "ASSERTION FAILED: No assignments changed — verify pathing file has valid main_service_point values."
)
assert n_pop_nan == 0, (
    f"ASSERTION FAILED: {n_pop_nan} populated squares have NaN Assigned_Location_ID after merge."
)

changed_df = master[master["Assignment_Changed"]][
    ["Square", "Old_Assigned_Location_ID", "Assigned_Location_ID", "Distance_to_SP_km"]
].reset_index(drop=True)

print(f"\n  Changed squares (showing first 30 of {len(changed_df)}):")
print(changed_df.head(30).to_string(index=False))

# Summary by cluster direction
from_to = (
    master[master["Assignment_Changed"]]
    .groupby(["Old_Assigned_Location_ID", "Assigned_Location_ID"])
    .size()
    .reset_index(name="n_squares")
    .sort_values("n_squares", ascending=False)
)
print(f"\n  Top reassignment flows (Old SP -> New SP):")
print(from_to.head(10).to_string(index=False))

# ── 1e  Re-join SP-level metrics for updated assignments ──────────────────────
print("\n[1e] Re-joining SP-level metrics ...")

# Map sp_enr column names to master column names (X_m/Y_m renamed to *_SP)
SP_COL_MAP = {
    "X_m": "X_m_SP",
    "Y_m": "Y_m_SP",
    "Total_Annual_Pickups":        "Total_Annual_Pickups",
    "Total_Annual_Deliveries":     "Total_Annual_Deliveries",
    "Mean_Daily_Pickups":          "Mean_Daily_Pickups",
    "Mean_Daily_Deliveries":       "Mean_Daily_Deliveries",
    "Peak_Daily_Pickups":          "Peak_Daily_Pickups",
    "Mean_Weekday_Pickups":        "Mean_Weekday_Pickups",
    "Mean_Weekend_Pickups":        "Mean_Weekend_Pickups",
    "Total_Annual_Parcels":        "Total_Annual_Parcels",
    "Pickup_Rate":                 "Pickup_Rate",
    "Suggested_Capacity":          "Suggested_Capacity",
    "Shares_Square_With_Another_SP": "Shares_Square_With_Another_SP",
}
# Only keep source columns that exist in sp_enr
available_map = {k: v for k, v in SP_COL_MAP.items() if k in sp_enr.columns}

sp_join = (
    sp_enr[["Location ID"] + list(available_map.keys())]
    .copy()
    .rename(columns={**available_map, "Location ID": "Assigned_Location_ID"})
)

# Drop stale SP-level columns from master before fresh join
master_sp_cols = [v for v in available_map.values() if v in master.columns]
master.drop(columns=master_sp_cols, inplace=True, errors="ignore")

master = master.merge(sp_join, on="Assigned_Location_ID", how="left")
print(f"  ✓ {len(master_sp_cols)} SP-level columns refreshed from service_points_enriched")

# ── 1e  Recompute cluster-level aggregate columns ─────────────────────────────
print("\n[1e] Recomputing cluster-level aggregates ...")

OAD_COL = next(
    (c for c in master.columns if c.strip().lower().startswith("oad")),
    "OAD houses / km2",
)

# Compute aggregates per new Assigned_Location_ID
cluster_sq = (
    master.groupby("Assigned_Location_ID")
    .size()
    .reset_index(name="Cluster_Square_Count")
)
cluster_pop = (
    master.groupby("Assigned_Location_ID")["Population"]
    .sum()
    .reset_index(name="Cluster_Total_Population")
)
cluster_oad = (
    master.groupby("Assigned_Location_ID")[OAD_COL]
    .mean()
    .reset_index()
    .rename(columns={OAD_COL: "Cluster_Mean_OAD"})
)
pop_mask = master["Is_Populated"] == True
cluster_oad_pop = (
    master[pop_mask]
    .groupby("Assigned_Location_ID")[OAD_COL]
    .mean()
    .reset_index()
    .rename(columns={OAD_COL: "Cluster_Mean_OAD_Populated"})
)

CLUSTER_REGEN = [
    "Cluster_Square_Count", "Cluster_Total_Population",
    "Cluster_Mean_OAD", "Cluster_Mean_OAD_Populated",
]
master.drop(columns=[c for c in CLUSTER_REGEN if c in master.columns], inplace=True)

for agg_df in (cluster_sq, cluster_pop, cluster_oad, cluster_oad_pop):
    master = master.merge(agg_df, on="Assigned_Location_ID", how="left")

print(f"  ✓ Regenerated: {', '.join(CLUSTER_REGEN)}")
print(f"  Clusters present: {master['Assigned_Location_ID'].nunique()} "
      f"(expect 35)")
print(f"  Cluster_Square_Count range: "
      f"{master['Cluster_Square_Count'].min():.0f} – {master['Cluster_Square_Count'].max():.0f}")
print(f"  Cluster_Total_Population: "
      f"min={master['Cluster_Total_Population'].min():.0f}, "
      f"max={master['Cluster_Total_Population'].max():.0f}")

# Quick sanity: Distance_to_SP_km must not be NaN for populated squares
dist_nan = master[pop_mask]["Distance_to_SP_km"].isna().sum()
if dist_nan > 0:
    print(f"  WARNING  {dist_nan} populated squares have NaN Distance_to_SP_km")
else:
    print(f"  ✓ Distance_to_SP_km: no NaN for populated squares")

# ── Save ──────────────────────────────────────────────────────────────────────
print(f"\nSaving to:\n  {MASTER_PATH}")
with pd.ExcelWriter(MASTER_PATH, engine="openpyxl") as writer:
    master.to_excel(writer, sheet_name="Master_EDA_Dataset", index=False)

print(f"  ✓ Saved — {len(master)} rows × {len(master.columns)} columns")

# ── Final summary ─────────────────────────────────────────────────────────────
print("\n" + "=" * 70)
print("STEP 1 COMPLETE")
print("=" * 70)
print(f"  Squares reassigned : {n_changed}/{n_total} ({n_changed / n_total:.1%})")
print(f"  New columns added  : Old_Assigned_Location_ID, Assignment_Changed")
print(f"  SP metrics updated : {len(master_sp_cols)} columns re-joined")
print(f"  Cluster aggs regen : {', '.join(CLUSTER_REGEN)}")
print(f"\n  -> Run demographic_eda_pipeline.py next.")
