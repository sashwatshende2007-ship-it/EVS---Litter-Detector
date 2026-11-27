"""
EcoVision AI - Smart Cleanup & Environmental Policy Recommendation Engine
Translates litter detection patterns, waste compositions, and hotspot metrics
into actionable municipal and campus operational interventions.
"""

from typing import Dict, Any, List
from config import LITTER_CATEGORIES


def generate_cluster_recommendations(hotspot: Dict[str, Any]) -> Dict[str, Any]:
    """
    Analyzes a hotspot cluster and generates specific, rule-based civic
    and campus management recommendations.
    """
    dom_cat = hotspot.get('dominant_category', {}).get('key', '')
    hpi_score = hotspot.get('hpi_score', 50)
    total_reports = hotspot.get('total_reports', 1)
    status_type = hotspot.get('status_type', 'potential')
    unresolved_count = hotspot.get('unresolved_count', 1)
    avg_severity = hotspot.get('average_severity', 50)

    recommendations = []
    infrastructure_actions = []
    operational_schedules = []
    required_equipment = ["Standard heavy-duty waste collection sacks", "Mechanical litter grabber tongs", "Protective puncture-resistant gloves"]

    # Rule 1: Dominant Waste Type Interventions
    if dom_cat == 'plastic_bottle':
        infrastructure_actions.append(
            "Install a dedicated dual-stream plastic bottle recycling station with narrow circular entry slots to prevent contamination."
        )
        recommendations.append(
            "High concentration of beverage bottles detected: Partner with campus/city dining to deploy reverse vending bottle deposit machines or expand water refill stations."
        )
        required_equipment.append("Rolling blue recycling bin container")

    elif dom_cat == 'plastic_bag':
        infrastructure_actions.append(
            "Install closed-top swing-lid or self-closing waste receptacles to prevent lightweight plastic bags and film from dispersing in the wind."
        )
        recommendations.append(
            "Windblown plastic film detected: Inspect perimeter storm drains and shrubs within a 50m radius to prevent blockage and aquatic transport."
        )

    elif dom_cat == 'food_packaging':
        infrastructure_actions.append(
            "Deploy pest-resistant high-capacity covered bins directly near social seating areas, benches, and outdoor cafeteria patios."
        )
        operational_schedules.append(
            "Adjust janitorial schedule: Add targeted peak cleaning rounds at 1:45 PM (post-lunch rush) and 7:30 PM (evening gatherings)."
        )
        recommendations.append(
            "Organics and food packaging attract vermin: Prioritize rapid waste clearance and evaluate packaging sustainability policies with food vendors."
        )

    elif dom_cat == 'aluminum_can':
        infrastructure_actions.append(
            "Deploy aluminum-specific can recycling receptacles with visual signage highlighting that aluminum is 100% infinitely recyclable."
        )
        recommendations.append(
            "High metal beverage container volume: Collaborate with student environmental clubs or local recycling co-ops for scheduled metal salvage pickups."
        )
        required_equipment.append("Magnetic sweeper bar for stray bottle caps and tabs")

    elif dom_cat == 'paper_cardboard':
        infrastructure_actions.append(
            "Install dry-waste recycling bins with weather shelters to prevent cardboard soggy degradation during rain."
        )

    # Rule 2: Chronic vs Emerging Hotspot Rules
    if status_type == 'confirmed':
        infrastructure_actions.append(
            "Install persistent high-visibility anti-littering educational signage with QR code reporting to discourage habitual dumping."
        )
        recommendations.append(
            f"Chronic litter accumulation confirmed over multiple days ({total_reports} incidents): Designate as an official 'Adopt-A-Spot' eco-patrol zone for regular community inspection."
        )
    elif status_type == 'potential':
        recommendations.append(
            "Emerging litter cluster: Conduct a 3-day observational audit to determine whether waste originates from nearby foot traffic or missing receptacle coverage."
        )

    # Rule 3: Severity & Immediate Dispatch Urgency
    if hpi_score >= 70 or avg_severity >= 70:
        recommended_crew = "Priority Grounds Dispatch (2-3 workers with utility cart)"
        urgency_level = "IMMEDIATE (Within 2-4 Hours)"
        urgency_badge = "bg-rose-600 text-white"
        required_equipment.append("Biohazard / puncture-resistant PPE kit")
    elif hpi_score >= 45 or avg_severity >= 40:
        recommended_crew = "Standard Janitorial Crew (1-2 workers)"
        urgency_level = "SCHEDULED (Within 24 Hours)"
        urgency_badge = "bg-amber-600 text-white"
    else:
        recommended_crew = "Routine Patrol Sweep"
        urgency_level = "MONITORED (Within 3-5 Days)"
        urgency_badge = "bg-blue-600 text-white"

    # Default fallbacks if empty
    if not operational_schedules:
        operational_schedules.append("Standard twice-weekly maintenance sweep.")
    if not infrastructure_actions:
        infrastructure_actions.append("Ensure existing waste bins are emptied prior to exceeding 75% capacity.")

    # Generate Structured Work Order / Dispatch Ticket
    dispatch_ticket = {
        'ticket_id': f"WO-{hotspot.get('cluster_id', 'CLUST-01')}-{hotspot.get('hpi_score', 50)}",
        'target_location': hotspot.get('location_name', 'Designated Coordinates'),
        'gps_coordinates': f"{hotspot.get('centroid_lat', 0.0):.6f}, {hotspot.get('centroid_lng', 0.0):.6f}",
        'urgency_level': urgency_level,
        'urgency_badge': urgency_badge,
        'recommended_crew': recommended_crew,
        'unresolved_reports_count': unresolved_count,
        'total_cluster_items': hotspot.get('total_items_in_cluster', 0),
        'dominant_material': hotspot.get('dominant_category', {}).get('label', 'Mixed Waste'),
        'required_equipment': required_equipment,
        'infrastructure_actions': infrastructure_actions,
        'operational_schedules': operational_schedules,
        'recommendations': recommendations
    }

    return dispatch_ticket
