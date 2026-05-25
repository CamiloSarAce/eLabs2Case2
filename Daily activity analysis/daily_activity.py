import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns

print("Starting PostNL Daily Activity Analysis Pipeline...")

# ==============================================================================
# ── PART 1: DATA PREP & FEATURE ENGINEERING ───────────────────────────────────
# ==============================================================================

# 1. Load data locally
df = pd.read_excel('data_Maastricht_2025.xlsx', sheet_name='Daily Activity')
cbs = pd.read_excel('data_Maastricht_clusters.xlsx', sheet_name='CBS Squares')

# 2. Feature engineering
df['Date'] = pd.to_datetime(df['Date'])
df['Total_Volume'] = df['Deliveries'] + df['Pickups']
df['Month'] = df['Date'].dt.month
df['Month_Name'] = df['Date'].dt.strftime('%b')

# FIXED: 3-letter abbreviations
dow_order = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
df['Day of Week'] = pd.Categorical(df['Day of Week'], categories=dow_order, ordered=True)
month_order = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']

sns.set_theme(style='whitegrid')

# ==============================================================================
# ── PART 2: GENERAL TEMPORAL ANALYSIS (CITY-WIDE) ─────────────────────────────
# ==============================================================================

# Create City-wide daily totals dataframe for Plot 1
daily = (df.groupby(['Date', 'Day Index', 'Day of Week'], observed=True)
           .agg(Total_Deliveries=('Deliveries', 'sum'), Total_Pickups=('Pickups', 'sum'))
           .reset_index())
daily['Total_Volume'] = daily['Total_Deliveries'] + daily['Total_Pickups']
daily = daily.sort_values('Day Index').reset_index(drop=True)

# ── PLOT 1: Rolling Average Seasonality ──
plt.figure(figsize=(12, 6))
plt.plot(daily['Day Index'], daily['Total_Volume'], color='steelblue', alpha=0.25, linewidth=0.8, label='Daily total')
rolling = daily['Total_Volume'].rolling(window=7, center=True).mean()
plt.plot(daily['Day Index'], rolling, color='steelblue', linewidth=2.2, label='7-day rolling avg')
plt.title('Plot 1: Seasonal Trend - Total Daily Volume (City-Wide)', fontsize=14, weight='bold')
plt.xlabel('Day of Year', fontsize=12)
plt.ylabel('Parcels (Deliveries + Pickups)', fontsize=12)
plt.legend()
plt.tight_layout()
plt.savefig('plot1_seasonality.png', dpi=200, bbox_inches='tight')
plt.close()

# ── PLOT 2: Day-of-week Box Plots ──
plt.figure(figsize=(10, 6))
sns.boxplot(data=df.groupby(['Date', 'Day of Week'], observed=True).agg(Total_Volume=('Total_Volume', 'sum')).reset_index(),
            x='Day of Week', y='Total_Volume', order=dow_order, hue='Day of Week', palette='Blues', legend=False)
plt.title('Plot 2: Weekly Rhythm - Volume Distribution by Day of Week', fontsize=14, weight='bold')
plt.ylabel('Total Daily Volume (City-Wide)', fontsize=12)
plt.tight_layout()
plt.savefig('plot2_weekly_rhythm.png', dpi=200, bbox_inches='tight')
plt.close()

# ── PLOT 3: Deliveries vs Pickups (Stacked Bar) ──
plt.figure(figsize=(10, 6))
dow_avg = (df.groupby('Day of Week', observed=True).agg(Avg_Deliveries=('Deliveries', 'mean'), Avg_Pickups=('Pickups', 'mean')).reindex(dow_order))
x = np.arange(len(dow_order))
plt.bar(x, dow_avg['Avg_Deliveries'], label='Deliveries', color='steelblue', alpha=0.85)
plt.bar(x, dow_avg['Avg_Pickups'], bottom=dow_avg['Avg_Deliveries'], label='Pickups', color='coral', alpha=0.85)
plt.xticks(x, dow_order)
plt.title('Plot 3: Avg Deliveries vs Pickups per Day of Week', fontsize=14, weight='bold')
plt.ylabel('Avg Parcel Volume', fontsize=12)
plt.legend()
plt.tight_layout()
plt.savefig('plot3_composition.png', dpi=200, bbox_inches='tight')
plt.close()

# ── PLOT 4: Monthly City-Wide Volume ──
monthly = (df.groupby(['Month', 'Month_Name'], observed=True)['Total_Volume'].sum().reset_index().sort_values('Month'))
monthly['Month_Name'] = pd.Categorical(monthly['Month_Name'], categories=month_order, ordered=True)
fig, ax = plt.subplots(figsize=(12, 5))
bars = ax.bar(monthly['Month_Name'], monthly['Total_Volume'], color=sns.color_palette('Blues_d', n_colors=len(monthly)), edgecolor='white')
ax.bar_label(bars, fmt='{:,.0f}', padding=4, fontsize=9)
ax.set_title('Plot 4: Monthly Total Parcel Volume (2025)', fontsize=13, weight='bold')
ax.set_ylabel('Total Parcels (Deliveries + Pickups)')
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'{x:,.0f}'))
plt.tight_layout()
plt.savefig('plot4_monthly_volume.png', dpi=200, bbox_inches='tight')
plt.close()

# ==============================================================================
# ── PART 3: CLUSTER AGGREGATION & BOTTLENECK IDENTIFICATION ───────────────────
# ==============================================================================

# Calculate peak capacities per service point
peak_df = (df.groupby('Location ID')
             .agg(Peak_Total_Volume=('Total_Volume', 'max'), Avg_Daily_Volume=('Total_Volume', 'mean'), Std_Daily_Volume=('Total_Volume', 'std'))
             .reset_index())
peak_df['CV'] = peak_df['Std_Daily_Volume'] / peak_df['Avg_Daily_Volume']

# ── PLOT 5: Peak Capacity Ranked Bar ──
peak_sorted = peak_df.sort_values('Peak_Total_Volume', ascending=False)
colors = ['crimson' if v == peak_sorted['Peak_Total_Volume'].max() else 'steelblue' for v in peak_sorted['Peak_Total_Volume']]
fig, ax = plt.subplots(figsize=(16, 6))
bars = ax.bar(peak_sorted['Location ID'].astype(str), peak_sorted['Peak_Total_Volume'], color=colors, edgecolor='white')
ax.bar_label(bars, fmt='{:,.0f}', padding=3, fontsize=8)
ax.set_title('Plot 5: Peak Single-Day Volume per Service Point', fontsize=13, weight='bold')
ax.set_ylabel('Peak Parcels')
ax.tick_params(axis='x', rotation=45)
plt.tight_layout()
plt.savefig('plot5_peak_capacity.png', dpi=200, bbox_inches='tight')
plt.close()

# ── PLOT 6: Daily Volume Distribution Boxplots (Per SP) ──
fig, ax = plt.subplots(figsize=(18, 7))
sp_order = df.groupby('Location ID')['Total_Volume'].median().sort_values(ascending=False).index.astype(str)
df_plot = df.copy()
df_plot['Location ID'] = df_plot['Location ID'].astype(str)
sns.boxplot(data=df_plot, x='Location ID', y='Total_Volume', order=sp_order, hue='Location ID', palette='Blues_r', legend=False, ax=ax, flierprops=dict(marker='o', markersize=3, alpha=0.4))
ax.set_title('Plot 6: Daily Volume Distribution per Service Point', fontsize=13, weight='bold')
ax.tick_params(axis='x', rotation=45)
plt.tight_layout()
plt.savefig('plot6_sp_distributions.png', dpi=200, bbox_inches='tight')
plt.close()

# ==============================================================================
# ── PART 4: DEMOGRAPHIC MERGE & ADVANCED VISUALIZATIONS ───────────────────────
# ==============================================================================

# Merge with CBS Data
squares_per_sp = cbs.groupby('Assigned_Location_ID').size().reset_index(name='Num_CBS_Squares')
cluster_profiles = peak_df.merge(squares_per_sp, left_on='Location ID', right_on='Assigned_Location_ID', how='left').drop(columns='Assigned_Location_ID')

# Flag high-bottlenecks (Top 25%)
p75 = cluster_profiles['Peak_Total_Volume'].quantile(0.75)
cluster_profiles['Bottleneck_Flag'] = cluster_profiles['Peak_Total_Volume'] > p75
flag_map = cluster_profiles.set_index('Location ID')['Bottleneck_Flag'].to_dict()
df['Bottleneck'] = df['Location ID'].map(flag_map).map({True: 'High-Bottleneck (top 25%)', False: 'Low-Bottleneck (bottom 75%)'})

# ── PLOT 7: DoW patterns by bottleneck tier ──
dow_tier = df.groupby(['Day of Week', 'Bottleneck'], observed=True)['Total_Volume'].mean().reset_index()
fig, axes = plt.subplots(1, 2, figsize=(14, 5), sharey=False)
fig.suptitle('Plot 7: Weekly Activity Pattern (High vs. Low Bottleneck)', fontsize=13, weight='bold')
palette = {'High-Bottleneck (top 25%)': 'crimson', 'Low-Bottleneck (bottom 75%)': 'steelblue'}

for ax, tier in zip(axes, ['High-Bottleneck (top 25%)', 'Low-Bottleneck (bottom 75%)']):
    subset = dow_tier[dow_tier['Bottleneck'] == tier]
    bars = ax.bar(subset['Day of Week'], subset['Total_Volume'], color=palette[tier], alpha=0.85, edgecolor='white')
    ax.bar_label(bars, fmt='{:.0f}', padding=3, fontsize=8)
    ax.set_title(tier, fontsize=11, color=palette[tier], weight='bold')
    ax.tick_params(axis='x', rotation=30)
    tue_val = subset[subset['Day of Week'] == 'Tue']['Total_Volume'].values
    if len(tue_val): ax.axhline(tue_val[0], color='gray', linestyle='--', linewidth=0.8, alpha=0.6)
plt.tight_layout()
plt.savefig('plot7_dow_by_tier.png', dpi=200, bbox_inches='tight')
plt.close()

# ── PLOT 8: Heatmap ──
heatmap_data = df.groupby(['Location ID', 'Day of Week'], observed=True)['Total_Volume'].mean().unstack('Day of Week').reindex(columns=dow_order)
sp_order = cluster_profiles.sort_values(['Bottleneck_Flag', 'Peak_Total_Volume'], ascending=[False, False])['Location ID'].values
heatmap_data = heatmap_data.reindex(sp_order)

fig, ax = plt.subplots(figsize=(13, 11))
sns.heatmap(heatmap_data, ax=ax, cmap='YlOrRd', linewidths=0.4, linecolor='white', annot=True, fmt='.0f', annot_kws={'size': 8}, cbar_kws={'label': 'Avg Daily Volume', 'shrink': 0.6})
ax.set_title('Plot 8: Avg Daily Volume Heatmap (sorted by bottleneck)', fontsize=13, weight='bold')
n_high = cluster_profiles['Bottleneck_Flag'].sum()
ax.axhline(n_high, color='black', linewidth=2.5, linestyle='--')
plt.tight_layout()
plt.savefig('plot8_heatmap.png', dpi=200, bbox_inches='tight')
plt.close()

# ── Final Export ──
summary = cluster_profiles[['Location ID', 'Peak_Total_Volume', 'Avg_Daily_Volume', 'CV', 'Num_CBS_Squares', 'Bottleneck_Flag']].sort_values('Peak_Total_Volume', ascending=False)
summary.to_excel('final_cluster_summary.xlsx', index=False)
print("✓ All 8 plots and final Excel summary saved successfully")