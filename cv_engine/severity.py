"""
EcoVision AI - Intelligent Litter Severity Assessment Engine
Calculates transparent litter severity scores, confidence statistics,
and recommended cleanup priorities.
"""

from typing import List, Dict, Any
from config import LITTER_CATEGORIES, SEVERITY_LEVELS


def calculate_severity(detections: List[Dict[str, Any]], image_width: int, image_height: int) -> Dict[str, Any]:
    """
    Computes an environmental severity score based on:
    1. Count and category of detected litter items.
    2. Environmental hazard persistence weights (e.g., plastics vs biodegradables).
    3. Detection confidence scores.
    4. Proportion of image surface area occupied by litter.

    Returns a rich, transparent severity breakdown dictionary.
    """
    total_items = len(detections)

    if total_items == 0:
        return {
            'severity_score': 0,
            'severity_level': 'CLEAN',
            'level_info': SEVERITY_LEVELS['CLEAN'],
            'total_items': 0,
            'category_counts': {},
            'category_breakdown': [],
            'area_coverage_pct': 0.0,
            'confidence_stats': {
                'average': 0.0,
                'min': 0.0,
                'max': 0.0
            },
            'cleanup_priority': SEVERITY_LEVELS['CLEAN']['priority'],
            'estimated_waste_weight_grams': 0,
            'formula_explanation': {
                'item_count_contribution': 0.0,
                'hazard_weighted_sum': 0.0,
                'area_coverage_contribution': 0.0,
                'raw_score': 0.0,
                'normalized_score': 0,
                'formula': 'Severity = min(100, round( Σ(hazard_weight_i × confidence_i × 11.0) + (area_ratio × 140.0) ))',
                'disclaimer': (
                    'Notice: Image-based severity is an optical surface estimation based on detected litter count, '
                    'bounding surface area, and environmental persistence weights. It is not a direct laboratory measurement '
                    'of total waste mass, density, or chemical toxicity.'
                )
            }
        }

    # Aggregate category counts & metrics
    category_counts = {}
    category_weights_sum = 0.0
    confidences = []
    total_bbox_area = 0.0
    total_image_area = max(1.0, float(image_width * image_height))
    estimated_weight_g = 0

    for item in detections:
        cat_key = item.get('category', 'food_packaging')
        conf = float(item.get('confidence', 0.8))
        confidences.append(conf)

        cat_info = LITTER_CATEGORIES.get(cat_key, {
            'label': cat_key.replace('_', ' ').title(),
            'hazard_weight': 1.0,
            'avg_weight_grams': 20,
            'color': '#64748B'
        })

        category_counts[cat_key] = category_counts.get(cat_key, 0) + 1
        category_weights_sum += cat_info['hazard_weight'] * conf
        estimated_weight_g += cat_info.get('avg_weight_grams', 20)

        # Calculate bounding box area
        bbox = item.get('bbox', [0, 0, 0, 0])
        w = max(0, bbox[2] - bbox[0])
        h = max(0, bbox[3] - bbox[1])
        total_bbox_area += (w * h)

    # Area coverage proportion (clamped between 0 and 1)
    area_ratio = min(1.0, total_bbox_area / total_image_area)
    area_coverage_pct = round(area_ratio * 100.0, 2)

    # Scoring Formula:
    # 1. Item Count & Hazard Contribution: each weighted detection adds ~11 points (scaled by confidence)
    # 2. Area Coverage Contribution: large debris / scatter adds up to 140 * area_ratio points
    item_score = category_weights_sum * 11.0
    area_score = area_ratio * 140.0
    raw_score = item_score + area_score

    # Normalized score between 1 and 100
    normalized_score = max(1, min(100, round(raw_score)))

    # Determine Severity Classification
    if normalized_score < 35:
        severity_level = 'LOW'
    elif normalized_score < 70:
        severity_level = 'MEDIUM'
    else:
        severity_level = 'HIGH'

    level_meta = SEVERITY_LEVELS[severity_level]

    # Category breakdown list with UI attributes
    category_breakdown = []
    for cat_key, count in category_counts.items():
        cat_info = LITTER_CATEGORIES.get(cat_key, {})
        category_breakdown.append({
            'category': cat_key,
            'label': cat_info.get('label', cat_key.title()),
            'count': count,
            'color': cat_info.get('color', '#64748B'),
            'hazard_weight': cat_info.get('hazard_weight', 1.0),
            'degradation_years': cat_info.get('degradation_years', 'N/A')
        })

    # Sort categories by count descending
    category_breakdown.sort(key=lambda x: x['count'], reverse=True)

    confidence_stats = {
        'average': round(sum(confidences) / len(confidences) * 100, 1),
        'min': round(min(confidences) * 100, 1),
        'max': round(max(confidences) * 100, 1)
    }

    return {
        'severity_score': normalized_score,
        'severity_level': severity_level,
        'level_info': level_meta,
        'total_items': total_items,
        'category_counts': category_counts,
        'category_breakdown': category_breakdown,
        'area_coverage_pct': area_coverage_pct,
        'confidence_stats': confidence_stats,
        'cleanup_priority': level_meta['priority'],
        'estimated_waste_weight_grams': estimated_weight_g,
        'formula_explanation': {
            'item_count_contribution': round(item_score, 2),
            'hazard_weighted_sum': round(category_weights_sum, 2),
            'area_coverage_contribution': round(area_score, 2),
            'raw_score': round(raw_score, 2),
            'normalized_score': normalized_score,
            'formula': 'Severity = min(100, round( Σ(hazard_weight_i × confidence_i × 11.0) + (area_ratio × 140.0) ))',
            'disclaimer': (
                'Notice: Image-based severity is an optical surface estimation based on detected litter count, '
                'bounding surface area, and environmental persistence weights. It is not a direct laboratory measurement '
                'of total waste mass, density, or chemical toxicity.'
            )
        }
    }
