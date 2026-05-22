# Initial Clustering Pipeline

## Overview
The clustering pipeline assigns CBS (statistical) squares to the nearest service points in Maastricht using Euclidean distance-based nearest neighbor clustering.

## Pipeline Steps

### 1. **Data Loading**
   - Load Service Point Locations from Excel sheet
   - Load CBS Squares (284 squares) from Excel sheet
   - Extract X, Y coordinates from both datasets

### 2. **Distance Computation**
   - Calculate Euclidean distance matrix between all CBS squares and service points
   - Result: 284 × 35 distance matrix

### 3. **Assignment**
   - Assign each CBS square to its closest service point (nearest neighbor)
   - Store assigned location ID and distance to assigned service point

### 4. **Visualization**
   - Plot all CBS squares colored by their assigned service point
   - Overlay service point locations as large stars with location IDs
   - Use HSV colormap to ensure distinct colors for each service point
   - Add legend showing number of squares assigned to each service point

### 5. **Output**
   - **PNG Visualization**: Scatter plot with clustering results and legend
   - **Excel File**: CBS squares with assigned location IDs and distances

## Key Outputs

| Output | Location | Description |
|--------|----------|-------------|
| Visualization | `clustering_assignment.png` | Scatter plot of clustering assignment |
| Data | `data_Maastricht_2025_clustered.xlsx` | CBS squares with assigned service points |

## Summary Statistics Generated
- Total squares assigned
- Total service points
- Distribution of squares per service point
- Distance metrics (min, max, mean, median)
