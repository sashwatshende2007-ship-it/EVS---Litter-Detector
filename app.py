"""
EcoVision AI - Flask Web Application & REST API
Intelligent Litter Detection & Environmental Hotspot Intelligence System
"""

import os
import json
import uuid
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_from_directory, Response
from werkzeug.utils import secure_filename

from config import (
    UPLOAD_FOLDER, SAMPLES_DIR, ALLOWED_EXTENSIONS,
    DEFAULT_CENTER_LAT, DEFAULT_CENTER_LNG, DEFAULT_ZOOM,
    LITTER_CATEGORIES, SEVERITY_LEVELS, EMERGENCY_ALERT_CONFIG
)
import database as db
from cv_engine import detector_instance
from intelligence import analyze_hotspots, generate_cluster_recommendations

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = str(UPLOAD_FOLDER)
app.config['MAX_CONTENT_LENGTH'] = 24 * 1024 * 1024  # 24 MB limit

# Initialize database schema on startup
db.init_db()


def allowed_file(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def index():
    """Renders the main EcoVision AI single-page application dashboard."""
    return render_template(
        'index.html',
        categories=LITTER_CATEGORIES,
        severity_levels=SEVERITY_LEVELS,
        default_coords={'lat': DEFAULT_CENTER_LAT, 'lng': DEFAULT_CENTER_LNG, 'zoom': DEFAULT_ZOOM}
    )


# ---------------- API: Image Detection & AI Analysis ---------------- #

@app.route('/api/detect', methods=['POST'])
def api_detect():
    """
    Accepts an uploaded image file (or preset sample name) and runs
    real computer vision object detection and severity assessment.
    """
    try:
        sample_name = request.form.get('sample_name')
        image_file = request.files.get('image')

        if sample_name:
            # Using pre-bundled sample image
            source_path = SAMPLES_DIR / sample_name
            if not source_path.exists():
                return jsonify({'error': f'Sample image {sample_name} not found'}), 404
            
            # Copy sample into upload folder with unique name to preserve original
            unique_filename = f"sample_{uuid.uuid4().hex[:8]}_{secure_filename(sample_name)}"
            target_path = UPLOAD_FOLDER / unique_filename
            with open(source_path, 'rb') as f_in, open(target_path, 'wb') as f_out:
                f_out.write(f_in.read())
            image_path = str(target_path)

        elif image_file and image_file.filename != '':
            if not allowed_file(image_file.filename):
                return jsonify({'error': 'Invalid image format. Supported formats: JPG, JPEG, PNG, WEBP'}), 400

            ext = image_file.filename.rsplit('.', 1)[1].lower()
            unique_filename = f"upload_{uuid.uuid4().hex[:10]}.{ext}"
            image_path = str(UPLOAD_FOLDER / unique_filename)
            image_file.save(image_path)

        else:
            return jsonify({'error': 'No image file or sample name provided'}), 400

        # Run real Computer Vision inference
        result = detector_instance.detect(image_path)

        # Build public URLs
        result['original_url'] = f"/static/uploads/{Path(result['original_image_path']).name}"
        result['annotated_url'] = f"/static/uploads/{Path(result['annotated_image_path']).name}"

        # Automatic High Litter Emergency Monitoring
        detected_qty = result.get('detected_count', 0)
        sev_score = result.get('severity', {}).get('severity_score', 0)
        threshold_qty = EMERGENCY_ALERT_CONFIG.get('threshold_litter_quantity', 4)
        threshold_sev = EMERGENCY_ALERT_CONFIG.get('threshold_severity_score', 70)

        alert_triggered = False
        emergency_notif = None

        if detected_qty >= threshold_qty or sev_score >= threshold_sev:
            alert_triggered = True
            loc_label = "Scanner Observation Point"
            if result.get('exif_metadata') and result['exif_metadata'].get('has_gps'):
                loc_label = f"EXIF Coordinates ({result['exif_metadata']['latitude']:.4f}, {result['exif_metadata']['longitude']:.4f})"
            elif sample_name:
                loc_label = sample_name.replace('sample_', '').replace('.jpg', '').replace('_', ' ').title()

            emergency_notif = db.create_emergency_notification(
                litter_quantity=detected_qty,
                severity_score=sev_score,
                location_name=loc_label,
                image_path=result.get('annotated_filename'),
                notes=f"Automated AI High Litter Alert: {detected_qty} items identified (Severity {sev_score}/100) exceeding safety threshold."
            )

        result['emergency_alert_triggered'] = alert_triggered
        result['emergency_notification'] = emergency_notif

        return jsonify(result)

    except Exception as e:
        return jsonify({'error': f'Inference error: {str(e)}'}), 500


@app.route('/api/samples', methods=['GET'])
def get_samples():
    """Returns list of pre-bundled benchmark sample images for demonstration."""
    samples = [
        {
            'id': 'sample_campus_quad.jpg',
            'title': 'MITAOE Main Courtyard',
            'subtitle': 'Lawn with discarded bottles, takeout box & coffee cup',
            'filename': 'sample_campus_quad.jpg',
            'thumbnail_url': '/static/samples/sample_campus_quad.jpg',
            'default_location': 'MITAOE Main Building & Central Courtyard',
            'default_coords': {'lat': 18.674744, 'lng': 73.892006}
        },
        {
            'id': 'sample_cafeteria_alley.jpg',
            'title': 'MITAOE Canteen & Patio',
            'subtitle': 'Pavement with crushed soda cans & takeout packaging',
            'filename': 'sample_cafeteria_alley.jpg',
            'thumbnail_url': '/static/samples/sample_cafeteria_alley.jpg',
            'default_location': 'MITAOE Campus Canteen & Dining Area',
            'default_coords': {'lat': 18.674184, 'lng': 73.891932}
        },
        {
            'id': 'sample_park_walkway.jpg',
            'title': 'Alandi Road Main Gate',
            'subtitle': 'Walkway tiles with crinkled plastic bags & bottles',
            'filename': 'sample_park_walkway.jpg',
            'thumbnail_url': '/static/samples/sample_park_walkway.jpg',
            'default_location': 'Alandi Road Main Gate & Walkway',
            'default_coords': {'lat': 18.675450, 'lng': 73.891350}
        },
        {
            'id': 'sample_riverbank_trail.jpg',
            'title': 'Student Parking & Bus Bay',
            'subtitle': 'Soil & roadside edge with beverage cans & plastic packaging',
            'filename': 'sample_riverbank_trail.jpg',
            'thumbnail_url': '/static/samples/sample_riverbank_trail.jpg',
            'default_location': 'MITAOE Student Parking & Bus Bay',
            'default_coords': {'lat': 18.675600, 'lng': 73.892650}
        },
        {
            'id': 'sample_clean_lawn.jpg',
            'title': 'Pristine Clean Lawn',
            'subtitle': 'Clean grass turf for verifying zero-litter clean detection',
            'filename': 'sample_clean_lawn.jpg',
            'thumbnail_url': '/static/samples/sample_clean_lawn.jpg',
            'default_location': 'MITAOE Sports Ground & Garden',
            'default_coords': {'lat': 18.673850, 'lng': 73.891250}
        },
        {
            'id': 'sample_after_cleanup.jpg',
            'title': 'Cleaned Pavement (After-Cleanup)',
            'subtitle': 'Clean pavement to test before/after verification efficiency',
            'filename': 'sample_after_cleanup.jpg',
            'thumbnail_url': '/static/samples/sample_after_cleanup.jpg',
            'default_location': 'MITAOE Campus Canteen & Dining Area',
            'default_coords': {'lat': 18.674184, 'lng': 73.891932}
        }
    ]
    return jsonify(samples)


# ---------------- API: Reports Management ---------------- #

@app.route('/api/reports', methods=['GET'])
def get_reports_api():
    """Retrieves reports filtered by severity, category, status, or date."""
    severity = request.args.get('severity')
    category = request.args.get('category')
    status = request.args.get('status')
    time_range = request.args.get('time_range')
    search = request.args.get('search')

    reports = db.get_reports(
        severity=severity,
        category=category,
        status=status,
        time_range=time_range,
        search=search
    )
    return jsonify(reports)


@app.route('/api/reports', methods=['POST'])
def create_report_api():
    """Stores a newly logged observation report."""
    data = request.json or {}
    try:
        lat = float(data.get('latitude'))
        lng = float(data.get('longitude'))
    except (TypeError, ValueError):
        return jsonify({'error': 'Valid latitude and longitude coordinates are required.'}), 400

    report = db.create_report(
        latitude=lat,
        longitude=lng,
        title=data.get('title'),
        location_name=data.get('location_name'),
        original_image=data.get('original_image'),
        annotated_image=data.get('annotated_image'),
        detected_items_count=data.get('detected_items_count', 0),
        detected_categories=data.get('detected_categories', {}),
        detections=data.get('detections', []),
        severity_score=data.get('severity_score', 0),
        severity_level=data.get('severity_level', 'LOW'),
        cleanup_priority=data.get('cleanup_priority'),
        notes=data.get('notes'),
        detection_engine=data.get('detection_engine'),
        status=data.get('status', 'unresolved')
    )
    return jsonify(report), 201


@app.route('/api/reports/<int:report_id>', methods=['GET'])
def get_report_detail(report_id):
    """Retrieves full details for a single report."""
    report = db.get_report_by_id(report_id)
    if not report:
        return jsonify({'error': 'Report not found'}), 404
    return jsonify(report)


@app.route('/api/reports/<int:report_id>/status', methods=['PATCH'])
def update_status(report_id):
    """Updates status or logs before/after cleanup verification."""
    data = request.json or {}
    status = data.get('status')
    if not status:
        return jsonify({'error': 'Status is required'}), 400

    notes = data.get('notes')
    after_image = data.get('after_image')
    after_severity = data.get('after_severity_score')
    efficiency_pct = data.get('efficiency_pct')

    updated = db.update_report_status(
        report_id=report_id,
        status=status,
        notes=notes,
        after_image=after_image,
        after_severity_score=after_severity,
        efficiency_pct=efficiency_pct
    )
    if not updated:
        return jsonify({'error': 'Report not found'}), 404

    return jsonify(updated)


@app.route('/api/reports/<int:report_id>', methods=['DELETE'])
def delete_report_api(report_id):
    """Deletes a report."""
    success = db.delete_report(report_id)
    if not success:
        return jsonify({'error': 'Report not found'}), 404
    return jsonify({'success': True, 'message': 'Report successfully deleted'})


# ---------------- API: College Supervisor Emergency Notifications ---------------- #

@app.route('/api/notifications', methods=['GET'])
def get_notifications_api():
    """Returns all emergency notifications and summary statistics."""
    status = request.args.get('status')
    summary = db.get_notifications_summary()
    if status and status.upper() != 'ALL':
        summary['notifications'] = db.get_notifications(status=status)
    return jsonify(summary)


@app.route('/api/notifications/<int:notif_id>/acknowledge', methods=['POST'])
def acknowledge_notification_api(notif_id):
    """Marks an emergency notification as acknowledged by College Supervisor."""
    data = request.json or {}
    supervisor_name = data.get('supervisor_name') or EMERGENCY_ALERT_CONFIG['supervisor']['name']
    notes = data.get('notes') or "Acknowledged by College Supervisor. Inspection and cleanup team dispatched."

    updated = db.acknowledge_notification(notif_id, supervisor_name=supervisor_name, notes=notes)
    if not updated:
        return jsonify({'error': 'Notification not found'}), 404
    return jsonify(updated)


@app.route('/api/supervisor/profile', methods=['GET'])
def get_supervisor_profile_api():
    """Returns dummy College Supervisor account profile and emergency threshold configurations."""
    return jsonify({
        'supervisor': EMERGENCY_ALERT_CONFIG['supervisor'],
        'thresholds': {
            'litter_quantity': EMERGENCY_ALERT_CONFIG['threshold_litter_quantity'],
            'severity_score': EMERGENCY_ALERT_CONFIG['threshold_severity_score']
        }
    })


# ---------------- API: Hotspot Intelligence & Analytics ---------------- #

@app.route('/api/hotspots', methods=['GET'])
def get_hotspots_api():
    """Runs DBSCAN clustering and returns ranked hotspots."""
    reports = db.get_reports(severity='ALL', status='ALL')
    hotspot_results = analyze_hotspots(reports)
    return jsonify(hotspot_results)


@app.route('/api/hotspots/<cluster_id>/recommendations', methods=['GET'])
def get_recommendations_api(cluster_id):
    """Generates rule-based recommendations & work order for a hotspot."""
    reports = db.get_reports(severity='ALL', status='ALL')
    hotspot_results = analyze_hotspots(reports)

    target_hotspot = None
    for h in hotspot_results['all_hotspots']:
        if h['cluster_id'] == cluster_id:
            target_hotspot = h
            break

    if not target_hotspot:
        return jsonify({'error': f'Hotspot cluster {cluster_id} not found'}), 404

    recommendations = generate_cluster_recommendations(target_hotspot)
    return jsonify({
        'cluster': target_hotspot,
        'dispatch_ticket': recommendations
    })


@app.route('/api/analytics', methods=['GET'])
def get_analytics_api():
    """Returns aggregate sustainability and environmental impact metrics."""
    stats = db.get_analytics_summary()
    return jsonify(stats)


# ---------------- API: Data Exports ---------------- #

@app.route('/api/export/csv', methods=['GET'])
def export_csv():
    """Generates downloadable CSV for municipal GIS / civil records."""
    csv_data = db.export_reports_csv()
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-disposition": "attachment; filename=ecovision_litter_reports.csv"}
    )


@app.route('/api/export/geojson', methods=['GET'])
def export_geojson():
    """Generates standard GeoJSON for GIS integration."""
    reports = db.get_reports(severity='ALL', status='ALL')
    features = []

    for r in reports:
        feature = {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [r['longitude'], r['latitude']]
            },
            "properties": {
                "id": r['id'],
                "uid": r['report_uid'],
                "title": r['title'],
                "location": r['location_name'],
                "severity_score": r['severity_score'],
                "severity_level": r['severity_level'],
                "status": r['status'],
                "detected_items": r['detected_items_count'],
                "created_at": r['created_at']
            }
        }
        features.append(feature)

    geojson_data = {
        "type": "FeatureCollection",
        "features": features
    }
    return jsonify(geojson_data)


# ---------------- Static Asset Serving ---------------- #

@app.route('/static/uploads/<filename>')
def serve_upload(filename):
    return send_from_directory(str(UPLOAD_FOLDER), filename)


@app.route('/static/samples/<filename>')
def serve_sample(filename):
    return send_from_directory(str(SAMPLES_DIR), filename)


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f"EcoVision AI Server starting on http://0.0.0.0:{port} ...")
    app.run(host='0.0.0.0', port=port, debug=False)
