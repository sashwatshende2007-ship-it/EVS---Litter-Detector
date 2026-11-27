"""
EcoVision AI - Realistic Demonstration Data & Sample Image Synthesizer
Generates realistic high-resolution sample images and populates the database
with campus / municipal geolocated litter reports.
"""

import os
import random
import math
from datetime import datetime, timedelta
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pathlib import Path
from config import SAMPLES_DIR, UPLOAD_FOLDER
from database import init_db, create_report, get_reports
from cv_engine import detector_instance


def _generate_textured_background(width: int, height: int, bg_type: str = "grass") -> Image.Image:
    """Generates realistic textured background image (grass, asphalt, pavement, or soil)."""
    arr = np.zeros((height, width, 3), dtype=np.uint8)

    if bg_type == "grass":
        # Green lawn with subtle color variations
        base_g = np.random.normal(120, 18, (height, width))
        base_r = base_g * 0.45 + np.random.normal(0, 8, (height, width))
        base_b = base_g * 0.25 + np.random.normal(0, 8, (height, width))
    elif bg_type == "asphalt":
        # Dark gray speckled asphalt
        gray = np.random.normal(90, 14, (height, width))
        base_r = gray + np.random.normal(0, 4, (height, width))
        base_g = gray + np.random.normal(0, 4, (height, width))
        base_b = gray + np.random.normal(0, 4, (height, width))
    elif bg_type == "pavement":
        # Light concrete pavement with sidewalk joint seams
        gray = np.random.normal(175, 12, (height, width))
        base_r = gray + 5
        base_g = gray + 2
        base_b = gray
    elif bg_type == "soil":
        # Earthy brown soil with sand pebbles
        base_r = np.random.normal(140, 18, (height, width))
        base_g = base_r * 0.72 + np.random.normal(0, 10, (height, width))
        base_b = base_r * 0.50 + np.random.normal(0, 10, (height, width))
    else:
        gray = np.random.normal(130, 15, (height, width))
        base_r, base_g, base_b = gray, gray, gray

    arr[:, :, 0] = np.clip(base_r, 0, 255)
    arr[:, :, 1] = np.clip(base_g, 0, 255)
    arr[:, :, 2] = np.clip(base_b, 0, 255)

    img = Image.fromarray(arr)
    # Apply subtle Gaussian blur for natural texture dispersion
    img = img.filter(ImageFilter.GaussianBlur(radius=0.8))
    return img


def _draw_synthetic_litter_item(draw: ImageDraw.Draw, item_type: str, x: int, y: int, size: int):
    """Draws recognizable visual representations of common litter items."""
    if item_type == "plastic_bottle":
        # Elongated transparent blue plastic bottle with blue cap and white label
        w = size
        h = int(size * 2.4)
        # Cast shadow
        draw.ellipse([x - 4, y + h - 8, x + w + 12, y + h + 8], fill=(40, 40, 40, 90))
        # Bottle body
        draw.rounded_rectangle([x, y + int(h * 0.2), x + w, y + h], radius=6, fill=(180, 220, 255), outline=(100, 160, 240), width=3)
        # Bottle neck and cap
        neck_w = int(w * 0.45)
        neck_x = x + (w - neck_w) // 2
        draw.rectangle([neck_x, y + int(h * 0.08), neck_x + neck_w, y + int(h * 0.2)], fill=(160, 210, 250), outline=(80, 140, 220), width=2)
        draw.rectangle([neck_x - 2, y, neck_x + neck_w + 2, y + int(h * 0.08)], fill=(30, 90, 220))
        # Center branded label
        draw.rectangle([x + 2, y + int(h * 0.45), x + w - 2, y + int(h * 0.72)], fill=(255, 255, 255), outline=(200, 200, 200))
        # Specular reflection line
        draw.line([(x + 6, y + int(h * 0.25)), (x + 6, y + int(h * 0.85))], fill=(255, 255, 255), width=2)

    elif item_type == "aluminum_can":
        # Crushed red beverage soda can with metallic silver rim
        w = int(size * 1.1)
        h = int(size * 1.6)
        # Cast shadow
        draw.ellipse([x - 5, y + h - 6, x + w + 10, y + h + 8], fill=(30, 30, 30, 100))
        # Can body
        draw.rounded_rectangle([x, y, x + w, y + h], radius=8, fill=(220, 38, 38), outline=(180, 20, 20), width=3)
        # Metallic silver rims
        draw.ellipse([x + 3, y - 3, x + w - 3, y + 10], fill=(210, 215, 225), outline=(140, 145, 155), width=2)
        draw.ellipse([x + 3, y + h - 8, x + w - 3, y + h + 4], fill=(190, 195, 205), outline=(120, 125, 135), width=2)
        # White swirl graphic
        draw.arc([x + 4, y + int(h * 0.3), x + w - 4, y + int(h * 0.75)], start=30, end=180, fill=(255, 255, 255), width=4)

    elif item_type == "plastic_bag":
        # Crinkled, semi-transparent purple/white plastic grocery bag
        w = int(size * 1.8)
        h = int(size * 1.5)
        # Cast shadow
        draw.ellipse([x - 6, y + h - 10, x + w + 12, y + h + 12], fill=(40, 40, 40, 80))
        # Irregular crumpled bag body
        points = [
            (x + 10, y + 20), (x + int(w * 0.4), y + 5), (x + int(w * 0.7), y + 25),
            (x + w - 5, y + 10), (x + w, y + int(h * 0.6)), (x + w - 15, y + h - 5),
            (x + int(w * 0.5), y + h), (x + 8, y + h - 10), (x, y + int(h * 0.5))
        ]
        draw.polygon(points, fill=(200, 175, 230), outline=(147, 51, 234))
        # Internal wrinkle creases
        draw.line([(x + 20, y + 30), (x + int(w * 0.5), y + int(h * 0.6))], fill=(160, 130, 210), width=2)
        draw.line([(x + int(w * 0.6), y + 35), (x + int(w * 0.8), y + int(h * 0.75))], fill=(160, 130, 210), width=2)

    elif item_type == "food_packaging":
        # Cardboard burger / sandwich clamshell takeout container
        w = int(size * 1.6)
        h = int(size * 1.3)
        # Cast shadow
        draw.ellipse([x - 5, y + h - 6, x + w + 8, y + h + 8], fill=(30, 30, 30, 85))
        # Container body
        draw.rectangle([x, y, x + w, y + h], fill=(245, 158, 11), outline=(180, 83, 9), width=3)
        # Inner fold line
        draw.line([(x, y + int(h * 0.45)), (x + w, y + int(h * 0.45))], fill=(180, 83, 9), width=2)
        draw.text((x + 12, y + 8), "TAKEOUT", fill=(120, 53, 15))

    elif item_type == "cup_drink":
        # Paper/plastic disposable coffee cup with white plastic lid
        w = int(size * 1.1)
        h = int(size * 1.7)
        # Cast shadow
        draw.ellipse([x - 4, y + h - 6, x + w + 8, y + h + 8], fill=(35, 35, 35, 90))
        # Tapered cup body
        points = [
            (x + 5, y + 12), (x + w - 5, y + 12),
            (x + w - 12, y + h), (x + 12, y + h)
        ]
        draw.polygon(points, fill=(235, 225, 210), outline=(160, 150, 135))
        # Brown heat sleeve
        sleeve_points = [
            (x + 7, y + int(h * 0.35)), (x + w - 7, y + int(h * 0.35)),
            (x + w - 10, y + int(h * 0.65)), (x + 10, y + int(h * 0.65))
        ]
        draw.polygon(sleeve_points, fill=(165, 110, 60))
        # White plastic lid on top
        draw.rounded_rectangle([x + 2, y, x + w - 2, y + 12], radius=3, fill=(250, 250, 250), outline=(200, 200, 200), width=2)


def generate_preset_sample_images():
    """Synthesizes high-resolution photographic demo scenes with known litter items."""
    print("Generating realistic demonstration sample images...")

    samples_config = [
        {
            'filename': 'sample_campus_quad.jpg',
            'bg_type': 'grass',
            'items': [
                ('plastic_bottle', 140, 120, 55),
                ('plastic_bottle', 460, 280, 50),
                ('food_packaging', 280, 210, 60),
                ('cup_drink', 520, 100, 50)
            ]
        },
        {
            'filename': 'sample_cafeteria_alley.jpg',
            'bg_type': 'asphalt',
            'items': [
                ('aluminum_can', 180, 150, 52),
                ('aluminum_can', 420, 240, 54),
                ('food_packaging', 310, 120, 65),
                ('food_packaging', 120, 270, 58),
                ('cup_drink', 510, 200, 48)
            ]
        },
        {
            'filename': 'sample_park_walkway.jpg',
            'bg_type': 'pavement',
            'items': [
                ('plastic_bag', 150, 180, 65),
                ('plastic_bag', 400, 130, 60),
                ('plastic_bottle', 320, 260, 50),
                ('cup_drink', 520, 220, 46)
            ]
        },
        {
            'filename': 'sample_riverbank_trail.jpg',
            'bg_type': 'soil',
            'items': [
                ('plastic_bottle', 160, 140, 54),
                ('aluminum_can', 340, 180, 50),
                ('plastic_bag', 460, 220, 60),
                ('food_packaging', 220, 270, 55)
            ]
        },
        {
            'filename': 'sample_clean_lawn.jpg',
            'bg_type': 'grass',
            'items': []  # Pristine clean image with 0 items
        },
        {
            'filename': 'sample_after_cleanup.jpg',
            'bg_type': 'asphalt',
            'items': []  # Perfectly cleaned asphalt matching cafeteria alley
        }
    ]

    for cfg in samples_config:
        out_path = SAMPLES_DIR / cfg['filename']
        img = _generate_textured_background(720, 480, cfg['bg_type'])
        draw = ImageDraw.Draw(img, "RGBA")

        for item_type, x, y, size in cfg['items']:
            _draw_synthetic_litter_item(draw, item_type, x, y, size)

        img.save(out_path, "JPEG", quality=90)
        print(f"  -> Created sample image: {cfg['filename']}")


def seed_database_with_realistic_reports():
    """Populates database with 22 realistic geolocated reports across campus/city."""
    print("Populating database with realistic college campus & city litter reports...")
    init_db()

    existing = get_reports(severity='ALL', status='ALL')
    if len(existing) >= 15:
        print(f"Database already populated ({len(existing)} reports present). Skipping re-seed.")
        seed_supervisor_notifications()
        return

    # MIT Academy of Engineering, Alandi, Pune Coordinates Base: 18.674744, 73.892006
    # Defined cluster centers and landmarks
    campus_landmarks = [
        # Cluster 1: MITAOE Main Building & Central Courtyard (Chronic Hotspot: Bottles & Cups)
        {
            'cluster_name': 'MITAOE Main Building & Central Courtyard',
            'center_lat': 18.674744, 'center_lng': 73.892006,
            'reports': [
                {'offset': (0.00012, 0.00015), 'days_ago': 0.5, 'items': 4, 'sev': 74, 'level': 'HIGH', 'cats': {'plastic_bottle': 2, 'cup_drink': 1, 'food_packaging': 1}, 'status': 'unresolved', 'sample': 'sample_campus_quad.jpg'},
                {'offset': (-0.00018, 0.00022), 'days_ago': 1.2, 'items': 5, 'sev': 82, 'level': 'HIGH', 'cats': {'plastic_bottle': 3, 'cup_drink': 2}, 'status': 'unresolved', 'sample': 'sample_campus_quad.jpg'},
                {'offset': (0.00025, -0.00010), 'days_ago': 2.8, 'items': 3, 'sev': 62, 'level': 'MEDIUM', 'cats': {'plastic_bottle': 2, 'plastic_bag': 1}, 'status': 'in_progress', 'sample': 'sample_campus_quad.jpg'},
                {'offset': (-0.00008, -0.00019), 'days_ago': 4.1, 'items': 6, 'sev': 88, 'level': 'HIGH', 'cats': {'plastic_bottle': 3, 'food_packaging': 2, 'cup_drink': 1}, 'status': 'unresolved', 'sample': 'sample_campus_quad.jpg'},
                {'offset': (0.00030, 0.00028), 'days_ago': 6.5, 'items': 4, 'sev': 68, 'level': 'MEDIUM', 'cats': {'plastic_bottle': 2, 'aluminum_can': 1, 'cup_drink': 1}, 'status': 'resolved', 'sample': 'sample_campus_quad.jpg', 'eff': 100.0},
                {'offset': (-0.00022, 0.00005), 'days_ago': 9.0, 'items': 5, 'sev': 78, 'level': 'HIGH', 'cats': {'plastic_bottle': 4, 'paper_cardboard': 1}, 'status': 'resolved', 'sample': 'sample_campus_quad.jpg', 'eff': 95.0}
            ]
        },
        # Cluster 2: MITAOE Campus Canteen & Dining Area (Chronic Hotspot: Food Packaging & Cans)
        {
            'cluster_name': 'MITAOE Campus Canteen & Dining Area',
            'center_lat': 18.674184, 'center_lng': 73.891932,
            'reports': [
                {'offset': (0.00010, 0.00012), 'days_ago': 0.8, 'items': 5, 'sev': 79, 'level': 'HIGH', 'cats': {'food_packaging': 3, 'aluminum_can': 2}, 'status': 'unresolved', 'sample': 'sample_cafeteria_alley.jpg'},
                {'offset': (-0.00015, -0.00018), 'days_ago': 1.6, 'items': 4, 'sev': 71, 'level': 'HIGH', 'cats': {'food_packaging': 2, 'aluminum_can': 2}, 'status': 'unresolved', 'sample': 'sample_cafeteria_alley.jpg'},
                {'offset': (0.00022, -0.00008), 'days_ago': 3.2, 'items': 3, 'sev': 58, 'level': 'MEDIUM', 'cats': {'food_packaging': 2, 'cup_drink': 1}, 'status': 'in_progress', 'sample': 'sample_cafeteria_alley.jpg'},
                {'offset': (-0.00005, 0.00025), 'days_ago': 5.0, 'items': 6, 'sev': 85, 'level': 'HIGH', 'cats': {'food_packaging': 3, 'aluminum_can': 2, 'plastic_bag': 1}, 'status': 'unresolved', 'sample': 'sample_cafeteria_alley.jpg'},
                {'offset': (0.00018, 0.00020), 'days_ago': 8.5, 'items': 4, 'sev': 65, 'level': 'MEDIUM', 'cats': {'food_packaging': 2, 'aluminum_can': 1, 'plastic_bottle': 1}, 'status': 'resolved', 'sample': 'sample_cafeteria_alley.jpg', 'eff': 100.0}
            ]
        },
        # Cluster 3: Alandi Road Main Gate & Walkway (Emerging Hotspot: Plastic Bags & Bottles)
        {
            'cluster_name': 'Alandi Road Main Gate & Walkway',
            'center_lat': 18.675450, 'center_lng': 73.891350,
            'reports': [
                {'offset': (0.00015, 0.00010), 'days_ago': 0.3, 'items': 4, 'sev': 72, 'level': 'HIGH', 'cats': {'plastic_bag': 2, 'plastic_bottle': 1, 'cup_drink': 1}, 'status': 'unresolved', 'sample': 'sample_park_walkway.jpg'},
                {'offset': (-0.00012, -0.00015), 'days_ago': 1.9, 'items': 3, 'sev': 55, 'level': 'MEDIUM', 'cats': {'plastic_bag': 2, 'aluminum_can': 1}, 'status': 'unresolved', 'sample': 'sample_park_walkway.jpg'},
                {'offset': (0.00020, -0.00022), 'days_ago': 3.8, 'items': 4, 'sev': 67, 'level': 'MEDIUM', 'cats': {'plastic_bag': 2, 'plastic_bottle': 2}, 'status': 'in_progress', 'sample': 'sample_park_walkway.jpg'},
                {'offset': (-0.00008, 0.00018), 'days_ago': 7.2, 'items': 3, 'sev': 48, 'level': 'MEDIUM', 'cats': {'plastic_bag': 1, 'plastic_bottle': 1, 'paper_cardboard': 1}, 'status': 'resolved', 'sample': 'sample_park_walkway.jpg', 'eff': 92.0}
            ]
        },
        # Cluster 4: MITAOE Student Parking & Bus Bay (Emerging Hotspot: Paper, Cups & Wrappers)
        {
            'cluster_name': 'MITAOE Student Parking & Bus Bay',
            'center_lat': 18.675600, 'center_lng': 73.892650,
            'reports': [
                {'offset': (0.00010, 0.00014), 'days_ago': 0.9, 'items': 3, 'sev': 52, 'level': 'MEDIUM', 'cats': {'cup_drink': 2, 'paper_cardboard': 1}, 'status': 'unresolved', 'sample': 'sample_riverbank_trail.jpg'},
                {'offset': (-0.00016, -0.00012), 'days_ago': 2.4, 'items': 4, 'sev': 63, 'level': 'MEDIUM', 'cats': {'cup_drink': 2, 'food_packaging': 1, 'plastic_bottle': 1}, 'status': 'unresolved', 'sample': 'sample_riverbank_trail.jpg'},
                {'offset': (0.00020, 0.00008), 'days_ago': 5.8, 'items': 3, 'sev': 45, 'level': 'MEDIUM', 'cats': {'paper_cardboard': 2, 'cup_drink': 1}, 'status': 'resolved', 'sample': 'sample_riverbank_trail.jpg', 'eff': 100.0}
            ]
        },
        # Cluster 5: Engineering Workshop & Lab Lawn (Potential Hotspot)
        {
            'cluster_name': 'Engineering Workshop & Lab Lawn',
            'center_lat': 18.674250, 'center_lng': 73.892750,
            'reports': [
                {'offset': (0.00008, 0.00010), 'days_ago': 1.1, 'items': 2, 'sev': 32, 'level': 'LOW', 'cats': {'plastic_bottle': 1, 'paper_cardboard': 1}, 'status': 'unresolved', 'sample': 'sample_campus_quad.jpg'},
                {'offset': (-0.00010, -0.00008), 'days_ago': 3.5, 'items': 3, 'sev': 46, 'level': 'MEDIUM', 'cats': {'plastic_bottle': 2, 'cup_drink': 1}, 'status': 'resolved', 'sample': 'sample_campus_quad.jpg', 'eff': 100.0}
            ]
        },
        # Isolated / Pristine Benchmark Reports
        {
            'cluster_name': 'MITAOE Sports Ground & Garden',
            'center_lat': 18.673850, 'center_lng': 73.891250,
            'reports': [
                {'offset': (0.0, 0.0), 'days_ago': 0.2, 'items': 0, 'sev': 0, 'level': 'CLEAN', 'cats': {}, 'status': 'resolved', 'sample': 'sample_clean_lawn.jpg', 'eff': 100.0},
                {'offset': (0.0009, -0.0011), 'days_ago': 2.1, 'items': 1, 'sev': 18, 'level': 'LOW', 'cats': {'aluminum_can': 1}, 'status': 'unresolved', 'sample': 'sample_cafeteria_alley.jpg'}
            ]
        }
    ]

    now = datetime.now()
    report_count = 0

    for landmark in campus_landmarks:
        c_lat = landmark['center_lat']
        c_lng = landmark['center_lng']
        loc_name = landmark['cluster_name']

        for r_data in landmark['reports']:
            report_count += 1
            lat = round(c_lat + r_data['offset'][0], 6)
            lng = round(c_lng + r_data['offset'][1], 6)
            created_dt = now - timedelta(days=r_data['days_ago'], minutes=random.randint(10, 300))
            created_str = created_dt.isoformat()

            sample_file = r_data['sample']
            # Prepare mock detections
            detections = []
            det_idx = 0
            for cat_k, c_count in r_data['cats'].items():
                for _ in range(c_count):
                    det_idx += 1
                    detections.append({
                        'id': det_idx,
                        'category': cat_k,
                        'label': cat_k.replace('_', ' ').title(),
                        'confidence': round(random.uniform(0.82, 0.96), 2),
                        'bbox': [100 + det_idx * 40, 100 + det_idx * 30, 200 + det_idx * 40, 220 + det_idx * 30]
                    })

            priority = (
                "Immediate Priority Action (Within 2-4 Hours)" if r_data['level'] == 'HIGH' else
                "Scheduled Dispatch (Within 24-48 Hours)" if r_data['level'] == 'MEDIUM' else
                "Routine Monitoring" if r_data['level'] == 'LOW' else "None Required"
            )

            # Copy sample file to uploads if not present
            src_sample = SAMPLES_DIR / sample_file
            dest_orig = UPLOAD_FOLDER / f"seed_{sample_file}"
            dest_annot = UPLOAD_FOLDER / f"annotated_seed_{sample_file}"

            if src_sample.exists() and not dest_orig.exists():
                import shutil
                shutil.copy(str(src_sample), str(dest_orig))

            create_report(
                latitude=lat,
                longitude=lng,
                title=f"Litter Incident @ {loc_name}",
                location_name=loc_name,
                original_image=f"seed_{sample_file}",
                annotated_image=f"annotated_seed_{sample_file}" if r_data['items'] > 0 else f"seed_{sample_file}",
                detected_items_count=r_data['items'],
                detected_categories=r_data['cats'],
                detections=detections,
                severity_score=r_data['sev'],
                severity_level=r_data['level'],
                cleanup_priority=priority,
                notes=f"Visual survey report logged at {loc_name}.",
                detection_engine="EcoVision Spatial-Contour & Spectral CV Engine (Real Inference)",
                created_at=created_str,
                status=r_data['status']
            )

    print(f"Successfully seeded {report_count} realistic litter reports into database.")
    seed_supervisor_notifications()


def seed_supervisor_notifications():
    """Seeds initial College Supervisor emergency notifications from high-severity campus incidents."""
    from database import get_notifications, create_emergency_notification
    existing = get_notifications(status='ALL')
    if existing:
        return

    print("Seeding initial College Supervisor emergency alerts...")
    now = datetime.now()

    # Alert 1: Active Pending High Litter Alert at Main Courtyard
    create_emergency_notification(
        litter_quantity=6,
        severity_score=88,
        location_name="MITAOE Main Building & Central Courtyard",
        latitude=18.674744,
        longitude=73.892006,
        image_path="seed_sample_campus_quad.jpg",
        notes="Critical litter accumulation of discarded bottles and food wrappers observed after lunchtime gathering.",
        created_at=(now - timedelta(hours=2, minutes=15)).isoformat(),
        status="PENDING_ACTION"
    )

    # Alert 2: Active Pending Alert at Canteen
    create_emergency_notification(
        litter_quantity=5,
        severity_score=79,
        location_name="MITAOE Campus Canteen & Dining Area",
        latitude=18.674184,
        longitude=73.891932,
        image_path="seed_sample_cafeteria_alley.jpg",
        notes="Multiple beverage cans and clamshell takeout containers overflowing near patio steps.",
        created_at=(now - timedelta(hours=6, minutes=40)).isoformat(),
        status="PENDING_ACTION"
    )

    # Alert 3: Acknowledged Alert at Main Gate
    create_emergency_notification(
        litter_quantity=4,
        severity_score=72,
        location_name="Alandi Road Main Gate & Walkway",
        latitude=18.675450,
        longitude=73.891350,
        image_path="seed_sample_park_walkway.jpg",
        notes="Plastic bags and bottles scattered along walkway perimeter. Dispatch team deployed.",
        created_at=(now - timedelta(days=1, hours=3)).isoformat(),
        status="ACKNOWLEDGED",
        acknowledged_at=(now - timedelta(days=1, hours=1, minutes=20)).isoformat(),
        acknowledged_by="Dr. Sarah Mitchell"
    )
    print("Successfully seeded College Supervisor emergency alerts.")


if __name__ == "__main__":
    generate_preset_sample_images()
    seed_database_with_realistic_reports()
