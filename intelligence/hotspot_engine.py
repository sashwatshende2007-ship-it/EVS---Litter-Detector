"""
EcoVision AI - Hotspot Intelligence Engine
Calculates the Hotspot Priority Index (HPI), ranks priority areas,
and distinguishes confirmed persistent hotspots from emerging potential hotspots.
"""

from datetime import datetime
import math
from typing import List, Dict, Any, Optional
from config import HOTSPOT_CONFIG, LITTER_CATEGORIES
from intelligence.clustering import run_spatial_dbscan


def compute_hotspot_priority_index(cluster: Dict[str, Any]) -> Dict[str, Any]:
    """
    Computes a transparent Hotspot Priority Index (HPI, scale 0 to 100) based on:
    1. Observation Frequency (Volume of reports in cluster)
    2. Average Severity Score of incidents
    3. Temporal Recency (decay over days since newest report)
    4. Unresolved Backlog Ratio (proportion of pending cleanup tasks)
    5. Recurrence Diversity (reports logged on distinct calendar days)
    """
    reports = cluster['reports']
    total_count = len(reports)

    # 1. Frequency Score (Clamped: 5+ reports yields maximum volume score)
    freq_norm = min(100.0, (total_count / 5.0) * 100.0)

    # 2. Average Severity Score (0 to 100)
    avg_severity = sum(r['severity_score'] for r in reports) / total_count

    # 3. Recency Score (Exponential decay based on newest report)
    now = datetime.now()
    dates = []
    distinct_days = set()

    for r in reports:
        try:
            dt = datetime.fromisoformat(r['created_at'].replace('Z', ''))
            dates.append(dt)
            distinct_days.add(dt.strftime("%Y-%m-%d"))
        except Exception:
            dates.append(now)

    newest_dt = max(dates) if dates else now
    days_since_newest = max(0.0, (now - newest_dt).total_seconds() / 86400.0)

    # Half-life decay: e^(-0.1 * days)
    recency_factor = math.exp(-0.1 * days_since_newest)
    recency_score = min(100.0, recency_factor * 100.0)

    # 4. Unresolved Backlog Ratio
    unresolved_count = sum(1 for r in reports if r['status'] == 'unresolved')
    in_progress_count = sum(1 for r in reports if r['status'] == 'in_progress')
    resolved_count = sum(1 for r in reports if r['status'] == 'resolved')
    unresolved_ratio = (unresolved_count + in_progress_count * 0.5) / total_count
    backlog_score = unresolved_ratio * 100.0

    # 5. Temporal Recurrence (Observed across multiple days)
    is_multi_day = len(distinct_days) > 1

    # Weighted Priority Formula
    weights = HOTSPOT_CONFIG['hpi_weights']
    hpi_raw = (
        weights['frequency'] * freq_norm +
        weights['severity'] * avg_severity +
        weights['recency'] * recency_score +
        weights['unresolved'] * backlog_score
    )

    # Bonus for repeated chronic multi-day recurrence (+10% max)
    if is_multi_day and total_count >= 3:
        hpi_raw = min(100.0, hpi_raw * 1.10)

    hpi_score = max(1, min(100, round(hpi_raw)))

    # Classification: Distinguish Confirmed Persistent Hotspot vs Potential Emerging Hotspot
    if total_count >= 3 and is_multi_day:
        hotspot_status = "Confirmed Chronic Hotspot"
        status_type = "confirmed"
        badge_style = "bg-rose-500 text-white"
    elif total_count >= 2:
        hotspot_status = "Potential Emerging Hotspot"
        status_type = "potential"
        badge_style = "bg-amber-500 text-white"
    else:
        hotspot_status = "Isolated Incident Zone"
        status_type = "isolated"
        badge_style = "bg-blue-500 text-white"

    # Action Priority Level
    if hpi_score >= 70:
        action_priority = "Critical Cleanup Required"
        priority_level = "CRITICAL"
        priority_color = "#EF4444"
    elif hpi_score >= 45:
        action_priority = "High Priority Dispatch"
        priority_level = "HIGH"
        priority_color = "#F59E0B"
    else:
        action_priority = "Moderate / Scheduled Monitoring"
        priority_level = "MODERATE"
        priority_color = "#3B82F6"

    # Determine Dominant Waste Category
    cat_totals = {}
    for r in reports:
        cats = r.get('detected_categories', {})
        for c, count in cats.items():
            cat_totals[c] = cat_totals.get(c, 0) + count

    if cat_totals:
        dominant_cat = max(cat_totals, key=cat_totals.get)
        dominant_count = cat_totals[dominant_cat]
        dominant_label = LITTER_CATEGORIES.get(dominant_cat, {}).get('label', dominant_cat.title())
        total_cluster_items = sum(cat_totals.values())
        dominant_pct = round((dominant_count / max(1, total_cluster_items)) * 100, 1)
    else:
        dominant_cat = 'unspecified'
        dominant_label = 'Mixed Waste'
        dominant_pct = 0.0
        total_cluster_items = sum(r['detected_items_count'] for r in reports)

    # Location naming resolution (pick most frequent or closest title)
    location_names = [r.get('location_name') for r in reports if r.get('location_name')]
    location_label = max(set(location_names), key=location_names.count) if location_names else f"Cluster ({cluster['centroid_lat']:.4f}, {cluster['centroid_lng']:.4f})"

    return {
        'hpi_score': hpi_score,
        'hotspot_status': hotspot_status,
        'status_type': status_type,
        'badge_style': badge_style,
        'action_priority': action_priority,
        'priority_level': priority_level,
        'priority_color': priority_color,
        'location_name': location_label,
        'total_reports': total_count,
        'unresolved_count': unresolved_count,
        'in_progress_count': in_progress_count,
        'resolved_count': resolved_count,
        'total_items_in_cluster': total_cluster_items,
        'average_severity': round(avg_severity, 1),
        'days_since_latest_report': round(days_since_newest, 1),
        'distinct_observation_days': len(distinct_days),
        'dominant_category': {
            'key': dominant_cat,
            'label': dominant_label,
            'percentage': dominant_pct
        },
        'formula_breakdown': {
            'frequency_component': round(weights['frequency'] * freq_norm, 1),
            'severity_component': round(weights['severity'] * avg_severity, 1),
            'recency_component': round(weights['recency'] * recency_score, 1),
            'backlog_component': round(weights['unresolved'] * backlog_score, 1),
            'weights': weights,
            'formula': 'HPI = 0.30×F_norm + 0.35×S_avg + 0.20×Recency + 0.15×Backlog (+ recurrence bonus)'
        }
    }


def analyze_hotspots(reports: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Executes DBSCAN spatial clustering and ranks priority hotspots.
    Returns:
        Dictionary containing top 5 hotspots, all ranked clusters,
        and noise points.
    """
    if len(reports) == 0:
        return {
            'top_hotspots': [],
            'all_hotspots': [],
            'unclustered_reports_count': 0,
            'total_clusters_found': 0
        }

    clusters, noise_reports = run_spatial_dbscan(
        reports,
        epsilon_meters=HOTSPOT_CONFIG['dbscan_epsilon_meters'],
        min_samples=HOTSPOT_CONFIG['dbscan_min_samples']
    )

    ranked_hotspots = []
    for c in clusters:
        metrics = compute_hotspot_priority_index(c)
        c.update(metrics)
        ranked_hotspots.append(c)

    # Sort hotspots by HPI Score descending
    ranked_hotspots.sort(key=lambda x: x['hpi_score'], reverse=True)

    # Extract Top 5 Priority Hotspots
    top_5 = ranked_hotspots[:5]

    return {
        'top_hotspots': top_5,
        'all_hotspots': ranked_hotspots,
        'unclustered_reports_count': len(noise_reports),
        'total_clusters_found': len(ranked_hotspots)
    }
