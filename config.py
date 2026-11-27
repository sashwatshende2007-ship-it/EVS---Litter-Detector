"""
EcoVision AI - Configuration and System Constants
Intelligent Litter Detection & Environmental Hotspot Mapping
"""

import os
from pathlib import Path

# Base Paths
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "static"
UPLOAD_FOLDER = STATIC_DIR / "uploads"
SAMPLES_DIR = STATIC_DIR / "samples"
DATABASE_PATH = DATA_DIR / "ecovision.db"

# Ensure runtime directories exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

# Upload Settings
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB

# Default Campus / Geographic Center (MIT Academy of Engineering, Alandi, Pune, Maharashtra, India)
DEFAULT_CENTER_LAT = 18.674744
DEFAULT_CENTER_LNG = 73.892006
DEFAULT_ZOOM = 17

# Supported Waste Categories with EPA Environmental Persistence & Hazard Weights
# Weights represent relative persistence, wildlife risk, and degradation time
LITTER_CATEGORIES = {
    'plastic_bottle': {
        'id': 'plastic_bottle',
        'label': 'Plastic Bottle',
        'color': '#2563EB',      # Blue
        'hazard_weight': 1.35,
        'avg_weight_grams': 22,
        'degradation_years': 450,
        'recyclable': True,
        'icon': 'bottle'
    },
    'plastic_bag': {
        'id': 'plastic_bag',
        'label': 'Plastic Bag / Film',
        'color': '#8B5CF6',      # Purple
        'hazard_weight': 1.45,
        'avg_weight_grams': 6,
        'degradation_years': 500,
        'recyclable': False,
        'icon': 'shopping-bag'
    },
    'food_packaging': {
        'id': 'food_packaging',
        'label': 'Food Packaging',
        'color': '#F59E0B',      # Amber
        'hazard_weight': 1.25,
        'avg_weight_grams': 35,
        'degradation_years': 80,
        'recyclable': False,
        'icon': 'box'
    },
    'aluminum_can': {
        'id': 'aluminum_can',
        'label': 'Aluminum Can',
        'color': '#EF4444',      # Red
        'hazard_weight': 1.15,
        'avg_weight_grams': 15,
        'degradation_years': 200,
        'recyclable': True,
        'icon': 'cup-soda'
    },
    'paper_cardboard': {
        'id': 'paper_cardboard',
        'label': 'Paper & Cardboard',
        'color': '#10B981',      # Emerald Green
        'hazard_weight': 0.90,
        'avg_weight_grams': 28,
        'degradation_years': 2,
        'recyclable': True,
        'icon': 'file-text'
    },
    'cup_drink': {
        'id': 'cup_drink',
        'label': 'Beverage Cup',
        'color': '#06B6D4',      # Cyan
        'hazard_weight': 1.10,
        'avg_weight_grams': 18,
        'degradation_years': 50,
        'recyclable': False,
        'icon': 'coffee'
    }
}

# Severity Classification Thresholds (0 to 100)
SEVERITY_LEVELS = {
    'CLEAN': {
        'min': 0,
        'max': 0,
        'label': 'Clean Environment',
        'badge_class': 'bg-emerald-50 text-emerald-800 border-emerald-200',
        'color': '#10B981',
        'priority': 'None Required'
    },
    'LOW': {
        'min': 1,
        'max': 34,
        'label': 'Low Severity',
        'badge_class': 'bg-blue-50 text-blue-800 border-blue-200',
        'color': '#3B82F6',
        'priority': 'Routine Monitoring (Within 5-7 Days)'
    },
    'MEDIUM': {
        'min': 35,
        'max': 69,
        'label': 'Medium Severity',
        'badge_class': 'bg-amber-50 text-amber-800 border-amber-200',
        'color': '#F59E0B',
        'priority': 'Scheduled Dispatch (Within 24-48 Hours)'
    },
    'HIGH': {
        'min': 70,
        'max': 100,
        'label': 'High Severity',
        'badge_class': 'bg-rose-50 text-rose-800 border-rose-200',
        'color': '#EF4444',
        'priority': 'Immediate Priority Action (Within 2-4 Hours)'
    }
}

# Hotspot Intelligence Parameters
HOTSPOT_CONFIG = {
    'dbscan_epsilon_meters': 45.0,   # Radius for spatial grouping on campus
    'dbscan_min_samples': 2,         # Minimum reports to form a cluster
    'recency_half_life_days': 7.0,   # Half-life for temporal recency decay
    'hpi_weights': {
        'frequency': 0.30,           # Cluster report volume
        'severity': 0.35,            # Average severity
        'recency': 0.20,             # Temporal freshness
        'unresolved': 0.15           # Ratio of pending cleanup
    }
}

# Emergency Notification System Configuration (College Supervisor Account)
EMERGENCY_ALERT_CONFIG = {
    'threshold_litter_quantity': 4,       # Trigger notification if detected count >= 4
    'threshold_severity_score': 70,       # Or if severity score >= 70 (High)
    'supervisor': {
        'name': 'Dr. Sarah Mitchell',
        'title': 'Campus Environmental & Facilities Supervisor',
        'department': 'Department of Environmental Safety & Facilities Management',
        'email': 'supervisor.mitchell@greencampus.edu',
        'phone': '+1 (555) 019-4821',
        'office': 'Facilities & Operations Building, Rm 302',
        'employee_id': 'SUP-ENV-2026',
        'demo_password': 'supervisor2026',
        'duty_status': 'Active On Duty'
    }
}
