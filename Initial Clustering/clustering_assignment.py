import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from scipy.spatial.distance import cdist
import matplotlib.cm as cm
import os

# 1. Load data
script_dir = os.path.dirname(os.path.abspath(__file__))
data_path = os.path.join(script_dir, '..', 'Available Data', 'data_Maastricht_2025.xlsx')
sp = pd.read_excel(data_path, sheet_name='Service Point Locations')
cbs = pd.read_excel(data_path, sheet_name='CBS Squares')

# 2. Extract coordinates
sp_coords = sp[['X', 'Y']].values  # (35, 2)
cbs_coords = cbs[['X', 'Y']].values  # (284, 2)

# 3. Compute distance matrix: (284, 35) → each square's distance to all service points
distances = cdist(cbs_coords, sp_coords, metric='euclidean')

# 4. Assign: For each square, find the closest service point
closest_idx = np.argmin(distances, axis=1)  # (284,) array of indices
cbs['Assigned_Location_ID'] = sp.iloc[closest_idx]['Location ID'].values
cbs['Distance_to_Assigned_SP'] = distances[np.arange(len(distances)), closest_idx]

# 5. Create a unique color for each service point using HSV colormap (no repeats)
n_service_points = len(sp)
cmap = plt.get_cmap('hsv', n_service_points)  # HSV gives distinct colors without repetition
color_map = {sp.iloc[i]['Location ID']: cmap(i) for i in range(n_service_points)}

# 6. Visualization
fig, ax = plt.subplots(figsize=(16, 13))

# Plot squares, colored by assigned Location ID
cbs_colors = [color_map[loc_id] for loc_id in cbs['Assigned_Location_ID']]
ax.scatter(cbs['X'], cbs['Y'], c=cbs_colors, s=50, alpha=0.7, label='CBS Squares')

# Overlay service points with colors matching their cluster (original star size)
sp_colors = [color_map[loc_id] for loc_id in sp['Location ID']]
ax.scatter(sp['X'], sp['Y'], c=sp_colors, s=300, marker='*', 
           edgecolors='black', linewidth=2, label='Service Points', zorder=5)

# Add location IDs as text on service points
for _, row in sp.iterrows():
    ax.text(row['X'], row['Y'], str(int(row['Location ID'])), 
            fontsize=8, ha='center', va='center', color='white', weight='bold')

ax.set_xlabel('X Coordinate (m)', fontsize=12)
ax.set_ylabel('Y Coordinate (m)', fontsize=12)
ax.set_title('Clustering: CBS Squares Assigned to Nearest Service Points', 
             fontsize=14, weight='bold')

# Create legend with all service points and their assigned square counts
legend_elements = []
for i, (_, row) in enumerate(sp.iterrows()):
    loc_id = int(row['Location ID'])
    assigned_count = (cbs['Assigned_Location_ID'] == loc_id).sum()
    legend_elements.append(
        Patch(facecolor=sp_colors[i], edgecolor='black', linewidth=1.5,
              label=f'SP {loc_id}: {assigned_count} squares')
    )

# Add legend in multiple columns to fit all service points
ax.legend(handles=legend_elements, loc='center left', bbox_to_anchor=(1.02, 0.5), 
          fontsize=9, ncol=1, frameon=True, title='Service Points', title_fontsize=10)

ax.grid(True, alpha=0.3)
plt.tight_layout()
fig_path = os.path.join(script_dir, 'clustering_assignment.png')
plt.savefig(fig_path, dpi=300, bbox_inches='tight')
print(f"✓ Visualization saved: {fig_path}")
plt.show()

# 7. Summary statistics
print("\n" + "="*80)
print("CLUSTERING SUMMARY STATISTICS")
print("="*80)
print(f"\nTotal squares assigned: {len(cbs)}")
print(f"Total service points: {len(sp)}")
print(f"\nSquares per service point:")
print(cbs['Assigned_Location_ID'].value_counts().sort_index())
print(f"\nAverage distance to assigned service point: {cbs['Distance_to_Assigned_SP'].mean():.2f} units")
print(f"Min distance: {cbs['Distance_to_Assigned_SP'].min():.2f} units")
print(f"Max distance: {cbs['Distance_to_Assigned_SP'].max():.2f} units")
print(f"Median distance: {cbs['Distance_to_Assigned_SP'].median():.2f} units")
print("="*80 + "\n")

# 8. Save results to Excel
output_path = os.path.join(script_dir, 'data_Maastricht_2025_clustered.xlsx')
with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
    cbs.to_excel(writer, sheet_name='CBS Squares - Clustered', index=False)
    sp.to_excel(writer, sheet_name='Service Point Locations', index=False)

print(f"✓ Results saved to: {output_path}")
