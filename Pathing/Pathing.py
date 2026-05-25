import os
import pandas as pd
import numpy as np
import networkx as nx

SCRIPT_DIR   = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)

data = pd.read_excel(os.path.join(PROJECT_ROOT, "Available Data", "data_Maastricht_2025.xlsx"), sheet_name=None)

nodes = data['Nodes']
edges = data['Edges']
sp_loc = data['Service Point Locations']

# Normalize node identifiers so join keys are consistent
nodes["NODE ID"] = nodes["NODE ID"].astype(str)

# 1. Build directed graph
G = nx.DiGraph()

for _, row in edges.iterrows():
    u = str(row["V1"])
    v = str(row["V2"])
    d = row["DIST"]

    G.add_edge(u, v, weight=d)

    if row["ONE_WAY"] == 0:
        G.add_edge(v, u, weight=d)


# 2. Match each service point to nearest network node
sp_nodes = []

for _, sp in sp_loc.iterrows():
    nodes["euclidean_dist"] = np.sqrt(
        (nodes["X"] - sp["X"])**2 +
        (nodes["Y"] - sp["Y"])**2
    )

    nearest_node = nodes.loc[nodes["euclidean_dist"].idxmin()]

    sp_nodes.append({
        "Location ID": sp["Location ID"],
        "sp_node": str(nearest_node["NODE ID"])
    })

sp_nodes_df = pd.DataFrame(sp_nodes)


# 3. Compute distances for every service point
results = []

G_reverse = G.reverse(copy=False)

for _, sp in sp_nodes_df.iterrows():
    sp_id = sp["Location ID"]
    sp_node = sp["sp_node"]

    # SP -> customer
    dist_sp_to_customer = nx.single_source_dijkstra_path_length(
        G, sp_node, weight="weight"
    )

    # customer -> SP
    dist_customer_to_sp = nx.single_source_dijkstra_path_length(
        G_reverse, sp_node, weight="weight"
    )

    for node in nodes["NODE ID"]:
        results.append({
            "NODE ID": node,
            "Location ID": sp_id,
            "customer_to_sp_km": dist_customer_to_sp.get(node, np.inf) / 1000,
            "sp_to_customer_km": dist_sp_to_customer.get(node, np.inf) / 1000
        })

distances_df = pd.DataFrame(results)


# 4. Assign nodes based on alpha
alpha = 0.5

distances_df["score"] = (
    alpha * distances_df["customer_to_sp_km"] +
    (1 - alpha) * distances_df["sp_to_customer_km"]
)

node_assignments = (
    distances_df
    .replace([np.inf, -np.inf], np.nan)
    .dropna(subset=["score"])
    .sort_values(["NODE ID", "score"])
    .groupby("NODE ID", as_index=False)
    .first()
)

node_assignments["delivery_cost"] = 1.50 * node_assignments["sp_to_customer_km"]

# Add square information and keep node-level assignments for EDA
node_assignments = node_assignments.merge(
    nodes[["NODE ID", "SQUARE"]],
    on="NODE ID",
    how="left"
)

# Use a consistent service-point label for reporting
node_assignments = node_assignments.rename(columns={"Location ID": "service_point_id"})

# 6. Aggregate to square level
square_summary = (
    node_assignments
    .groupby("SQUARE")
    .agg(
        main_service_point=("service_point_id", lambda x: x.value_counts().idxmax()),
        avg_customer_to_sp_km=("customer_to_sp_km", "mean"),
        avg_sp_to_customer_km=("sp_to_customer_km", "mean"),
        avg_delivery_cost=("delivery_cost", "mean"),
        num_nodes=("NODE ID", "count")
    )
    .reset_index()
)

print(node_assignments.head())
print(square_summary.head())

# 7. Create a workbook with the same original sheets,
#    plus an assigned service point column for each node.
nodes_with_assignments = nodes.drop(columns=["euclidean_dist"], errors="ignore").merge(
    node_assignments[["NODE ID", "service_point_id"]],
    on="NODE ID",
    how="left"
)

output_path = os.path.join(SCRIPT_DIR, "data_Maastricht_2025_assigned.xlsx")
with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
    nodes_with_assignments.to_excel(writer, sheet_name="Nodes", index=False)
    edges.to_excel(writer, sheet_name="Edges", index=False)
    sp_loc.to_excel(writer, sheet_name="Service Point Locations", index=False)
    square_summary.to_excel(writer, sheet_name="Square_Distances", index=False)

print(f"Saved assigned workbook to {output_path}")