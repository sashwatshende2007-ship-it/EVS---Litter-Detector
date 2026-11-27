"""
EcoVision AI - Geospatial Clustering Engine
Implements spatial DBSCAN (Density-Based Spatial Clustering of Applications with Noise)
and Grid-Based spatial binning using Haversine geodesic distance.
"""

import math
from typing import List, Dict, Any, Tuple


def haversine_distance_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Computes great-circle distance between two GPS coordinates in meters
    using the Haversine trigonometric formula.
    """
    R = 6371000.0  # Earth's mean radius in meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (math.sin(delta_phi / 2.0) ** 2 +
         math.cos(phi1) * math.cos(phi2) * (math.sin(delta_lambda / 2.0) ** 2))
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return R * c


def run_spatial_dbscan(
    reports: List[Dict[str, Any]],
    epsilon_meters: float = 80.0,
    min_samples: int = 2
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Clusters geo-referenced litter reports into dense spatial clusters.
    Args:
        reports: List of report dictionaries with 'latitude' and 'longitude'.
        epsilon_meters: Neighborhood search radius in meters (default: 80m).
        min_samples: Minimum reports required to form a core cluster (default: 2).
    Returns:
        Tuple of (clusters_list, noise_reports_list)
    """
    n = len(reports)
    if n == 0:
        return [], []

    # Precompute pairwise distance matrix
    dist_matrix = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            d = haversine_distance_meters(
                reports[i]['latitude'], reports[i]['longitude'],
                reports[j]['latitude'], reports[j]['longitude']
            )
            dist_matrix[i][j] = d
            dist_matrix[j][i] = d

    # Find neighbors for each point
    neighbors = []
    for i in range(n):
        nb = [j for j in range(n) if dist_matrix[i][j] <= epsilon_meters]
        neighbors.append(nb)

    # DBSCAN State: None = unvisited, -1 = noise, >=0 = cluster_id
    cluster_labels = [None] * n
    cluster_id = 0

    for i in range(n):
        if cluster_labels[i] is not None:
            continue

        if len(neighbors[i]) < min_samples:
            cluster_labels[i] = -1  # Mark temporarily as noise
            continue

        # Start a new cluster
        cluster_labels[i] = cluster_id
        seed_set = [j for j in neighbors[i] if j != i]

        # Expand cluster
        queue_idx = 0
        while queue_idx < len(seed_set):
            current_point = seed_set[queue_idx]
            queue_idx += 1

            if cluster_labels[current_point] == -1:
                cluster_labels[current_point] = cluster_id

            if cluster_labels[current_point] is not None:
                continue

            cluster_labels[current_point] = cluster_id

            if len(neighbors[current_point]) >= min_samples:
                for nb in neighbors[current_point]:
                    if nb not in seed_set and cluster_labels[nb] is None:
                        seed_set.append(nb)

        cluster_id += 1

    # Aggregate clusters
    clusters_dict = {}
    noise_reports = []

    for i, r in enumerate(reports):
        lbl = cluster_labels[i]
        if lbl is None or lbl == -1:
            noise_reports.append(r)
        else:
            if lbl not in clusters_dict:
                clusters_dict[lbl] = []
            clusters_dict[lbl].append(r)

    # Format cluster outputs with centroids, radii, and metrics
    clusters_list = []
    for cid, members in clusters_dict.items():
        avg_lat = sum(m['latitude'] for m in members) / len(members)
        avg_lng = sum(m['longitude'] for m in members) / len(members)

        # Calculate cluster radius (max distance from centroid)
        max_dist = max(
            haversine_distance_meters(avg_lat, avg_lng, m['latitude'], m['longitude'])
            for m in members
        )
        cluster_radius = max(25.0, round(max_dist, 1))

        clusters_list.append({
            'cluster_id': f"HOTSPOT-CLUST-{cid + 1:02d}",
            'centroid_lat': round(avg_lat, 6),
            'centroid_lng': round(avg_lng, 6),
            'radius_meters': cluster_radius,
            'reports': members,
            'report_count': len(members)
        })

    return clusters_list, noise_reports
