"""
EcoVision AI - Database Layer (SQLite)
Manages litter reports, verification logs, and geospatial observation records.
"""

import sqlite3
import json
import csv
import io
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from config import DATABASE_PATH, LITTER_CATEGORIES


def get_db_connection() -> sqlite3.Connection:
    """Returns a connection to the SQLite database with row factory enabled."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initializes database schema and indexes."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_uid TEXT UNIQUE NOT NULL,
                title TEXT,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                location_name TEXT,
                created_at TEXT NOT NULL,
                original_image TEXT,
                annotated_image TEXT,
                detected_items_count INTEGER DEFAULT 0,
                detected_categories TEXT,
                detections_json TEXT,
                severity_score INTEGER DEFAULT 0,
                severity_level TEXT DEFAULT 'LOW',
                cleanup_priority TEXT,
                status TEXT DEFAULT 'unresolved',
                notes TEXT,
                detection_engine TEXT,
                resolved_at TEXT,
                after_image TEXT,
                after_severity_score INTEGER,
                efficiency_pct REAL DEFAULT 0.0
            );
        """)

        # Indexes for fast spatial and status filtering
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_reports_coords ON reports(latitude, longitude);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_reports_status ON reports(status);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_reports_created ON reports(created_at);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_reports_severity ON reports(severity_level);")

        # Notifications table for College Supervisor Emergency Notification System
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_uid TEXT UNIQUE NOT NULL,
                alert_type TEXT NOT NULL DEFAULT 'HIGH_LITTER_ALERT',
                severity_level TEXT NOT NULL DEFAULT 'HIGH',
                litter_quantity INTEGER NOT NULL DEFAULT 0,
                severity_score INTEGER NOT NULL DEFAULT 0,
                location_name TEXT,
                latitude REAL,
                longitude REAL,
                image_path TEXT,
                created_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'PENDING_ACTION',
                acknowledged_at TEXT,
                acknowledged_by TEXT,
                supervisor_notes TEXT,
                report_id INTEGER
            );
        """)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_notifications_status ON notifications(status);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_notifications_created ON notifications(created_at);")
        conn.commit()


def create_report(
    latitude: float,
    longitude: float,
    title: Optional[str] = None,
    location_name: Optional[str] = None,
    original_image: Optional[str] = None,
    annotated_image: Optional[str] = None,
    detected_items_count: int = 0,
    detected_categories: Optional[Dict[str, int]] = None,
    detections: Optional[List[Dict[str, Any]]] = None,
    severity_score: int = 0,
    severity_level: str = "LOW",
    cleanup_priority: Optional[str] = None,
    notes: Optional[str] = None,
    detection_engine: Optional[str] = None,
    created_at: Optional[str] = None,
    status: str = "unresolved"
) -> Dict[str, Any]:
    """Inserts a new litter observation report into the database."""
    now_str = created_at or datetime.now().isoformat()
    # Generate human-friendly sequential UID
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM reports")
        count = cursor.fetchone()[0] + 1
        report_uid = f"ECO-{datetime.now().strftime('%Y')}-{count:04d}"

        loc_label = location_name or f"Coordinates ({latitude:.4f}, {longitude:.4f})"
        report_title = title or f"Litter Report @ {loc_label}"

        cursor.execute("""
            INSERT INTO reports (
                report_uid, title, latitude, longitude, location_name,
                created_at, original_image, annotated_image,
                detected_items_count, detected_categories, detections_json,
                severity_score, severity_level, cleanup_priority,
                status, notes, detection_engine
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            report_uid,
            report_title,
            float(latitude),
            float(longitude),
            loc_label,
            now_str,
            original_image,
            annotated_image,
            int(detected_items_count),
            json.dumps(detected_categories or {}),
            json.dumps(detections or []),
            int(severity_score),
            severity_level,
            cleanup_priority,
            status,
            notes,
            detection_engine
        ))
        conn.commit()
        new_id = cursor.lastrowid

    return get_report_by_id(new_id)


def get_reports(
    severity: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    time_range: Optional[str] = None,
    search: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Retrieves reports matching the provided filter criteria."""
    query = "SELECT * FROM reports WHERE 1=1"
    params = []

    if severity and severity.upper() != 'ALL':
        query += " AND severity_level = ?"
        params.append(severity.upper())

    if status and status.lower() != 'all':
        query += " AND status = ?"
        params.append(status.lower())

    if search:
        query += " AND (title LIKE ? OR location_name LIKE ? OR notes LIKE ? OR report_uid LIKE ?)"
        term = f"%{search}%"
        params.extend([term, term, term, term])

    if time_range and time_range != 'all':
        now = datetime.now()
        if time_range == 'today':
            cutoff = (now - timedelta(days=1)).isoformat()
        elif time_range == 'week':
            cutoff = (now - timedelta(days=7)).isoformat()
        elif time_range == 'month':
            cutoff = (now - timedelta(days=30)).isoformat()
        else:
            cutoff = None

        if cutoff:
            query += " AND created_at >= ?"
            params.append(cutoff)

    query += " ORDER BY created_at DESC"

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()

    results = []
    for row in rows:
        r = dict(row)
        # Parse JSON fields
        try:
            r['detected_categories'] = json.loads(r['detected_categories'] or '{}')
        except Exception:
            r['detected_categories'] = {}
        try:
            r['detections'] = json.loads(r['detections_json'] or '[]')
        except Exception:
            r['detections'] = []

        # Category filter check if specified
        if category and category.lower() != 'all':
            if category not in r['detected_categories'] or r['detected_categories'][category] <= 0:
                continue

        results.append(r)

    return results


def get_report_by_id(report_id: int) -> Optional[Dict[str, Any]]:
    """Fetches a single report by its ID."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM reports WHERE id = ?", (report_id,))
        row = cursor.fetchone()
        if not row:
            return None
        r = dict(row)
        try:
            r['detected_categories'] = json.loads(r['detected_categories'] or '{}')
        except Exception:
            r['detected_categories'] = {}
        try:
            r['detections'] = json.loads(r['detections_json'] or '[]')
        except Exception:
            r['detections'] = []
        return r


def update_report_status(
    report_id: int,
    status: str,
    notes: Optional[str] = None,
    after_image: Optional[str] = None,
    after_severity_score: Optional[int] = None,
    efficiency_pct: Optional[float] = None
) -> Optional[Dict[str, Any]]:
    """Updates status and post-cleanup verification metrics for a report."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        resolved_at = datetime.now().isoformat() if status.lower() == 'resolved' else None

        fields = ["status = ?"]
        values = [status.lower()]

        if resolved_at:
            fields.append("resolved_at = ?")
            values.append(resolved_at)

        if notes is not None:
            fields.append("notes = ?")
            values.append(notes)

        if after_image is not None:
            fields.append("after_image = ?")
            values.append(after_image)

        if after_severity_score is not None:
            fields.append("after_severity_score = ?")
            values.append(after_severity_score)

        if efficiency_pct is not None:
            fields.append("efficiency_pct = ?")
            values.append(efficiency_pct)

        values.append(report_id)
        query = f"UPDATE reports SET {', '.join(fields)} WHERE id = ?"
        cursor.execute(query, values)
        conn.commit()

    return get_report_by_id(report_id)


def delete_report(report_id: int) -> bool:
    """Deletes a report by ID."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM reports WHERE id = ?", (report_id,))
        conn.commit()
        return cursor.rowcount > 0


def get_analytics_summary() -> Dict[str, Any]:
    """Computes comprehensive environmental metrics across all reports."""
    reports = get_reports(severity='ALL', status='ALL', time_range='all')
    total_reports = len(reports)

    if total_reports == 0:
        return {
            'total_reports': 0,
            'unresolved_count': 0,
            'in_progress_count': 0,
            'resolved_count': 0,
            'resolution_rate_pct': 0.0,
            'total_items_detected': 0,
            'average_severity': 0.0,
            'category_totals': {},
            'estimated_total_weight_kg': 0.0,
            'plastic_diverted_kg': 0.0,
            'co2_saved_kg': 0.0
        }

    unresolved = sum(1 for r in reports if r['status'] == 'unresolved')
    in_progress = sum(1 for r in reports if r['status'] == 'in_progress')
    resolved = sum(1 for r in reports if r['status'] == 'resolved')
    resolution_rate = round((resolved / total_reports) * 100, 1)

    total_items = sum(r['detected_items_count'] for r in reports)
    avg_severity = round(sum(r['severity_score'] for r in reports) / total_reports, 1)

    # Aggregate categories
    category_totals = {}
    total_weight_grams = 0
    plastic_grams = 0
    metal_grams = 0

    for r in reports:
        cats = r['detected_categories']
        for cat_k, count in cats.items():
            category_totals[cat_k] = category_totals.get(cat_k, 0) + count
            cat_meta = LITTER_CATEGORIES.get(cat_k, {'avg_weight_grams': 20})
            item_weight = cat_meta.get('avg_weight_grams', 20) * count
            total_weight_grams += item_weight

            if 'plastic' in cat_k:
                plastic_grams += item_weight
            elif 'aluminum' in cat_k or 'metal' in cat_k:
                metal_grams += item_weight

    # Environmental impact factors (EPA conversion factors):
    # 1 kg recycled plastic saves approx 1.5 kg CO2e
    # 1 kg recycled aluminum saves approx 9.0 kg CO2e
    plastic_kg = round(plastic_grams / 1000.0, 2)
    metal_kg = round(metal_grams / 1000.0, 2)
    total_weight_kg = round(total_weight_grams / 1000.0, 2)
    co2_saved = round((plastic_kg * 1.5) + (metal_kg * 9.0), 2)

    return {
        'total_reports': total_reports,
        'unresolved_count': unresolved,
        'in_progress_count': in_progress,
        'resolved_count': resolved,
        'resolution_rate_pct': resolution_rate,
        'total_items_detected': total_items,
        'average_severity': avg_severity,
        'category_totals': category_totals,
        'estimated_total_weight_kg': total_weight_kg,
        'plastic_diverted_kg': plastic_kg,
        'co2_saved_kg': co2_saved
    }


def export_reports_csv() -> str:
    """Exports all reports in CSV format for municipal and GIS tools."""
    reports = get_reports(severity='ALL', status='ALL')
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        'Report UID', 'Title', 'Latitude', 'Longitude', 'Location Name',
        'Date & Time', 'Detected Items Count', 'Severity Score',
        'Severity Level', 'Status', 'Dominant Waste Categories', 'Detection Engine'
    ])

    for r in reports:
        cats_str = "; ".join([f"{k}: {v}" for k, v in r['detected_categories'].items()])
        writer.writerow([
            r['report_uid'], r['title'], r['latitude'], r['longitude'],
            r['location_name'], r['created_at'], r['detected_items_count'],
            r['severity_score'], r['severity_level'], r['status'],
            cats_str, r['detection_engine']
        ])

    return output.getvalue()


# ---------------- Supervisor Emergency Notification System ---------------- #

def create_emergency_notification(
    litter_quantity: int,
    severity_score: int,
    location_name: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    image_path: Optional[str] = None,
    report_id: Optional[int] = None,
    notes: Optional[str] = None,
    created_at: Optional[str] = None,
    status: str = "PENDING_ACTION",
    acknowledged_at: Optional[str] = None,
    acknowledged_by: Optional[str] = None
) -> Dict[str, Any]:
    """Creates a new emergency notification dispatched to the College Supervisor."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM notifications")
        count = cursor.fetchone()[0] + 1
        alert_uid = f"ALERT-{datetime.now().strftime('%Y')}-{count:04d}"
        now_str = created_at or datetime.now().isoformat()

        cursor.execute("""
            INSERT INTO notifications (
                alert_uid, alert_type, severity_level, litter_quantity,
                severity_score, location_name, latitude, longitude,
                image_path, created_at, status, acknowledged_at,
                acknowledged_by, supervisor_notes, report_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            alert_uid,
            'HIGH_LITTER_ALERT',
            'HIGH',
            int(litter_quantity),
            int(severity_score),
            location_name or "Campus Location (Awaiting Coordinates)",
            float(latitude) if latitude is not None else None,
            float(longitude) if longitude is not None else None,
            image_path,
            now_str,
            status,
            acknowledged_at,
            acknowledged_by,
            notes,
            report_id
        ))
        conn.commit()
        new_id = cursor.lastrowid

    return get_notification_by_id(new_id)


def get_notifications(status: Optional[str] = None) -> List[Dict[str, Any]]:
    """Retrieves all notifications, optionally filtered by status."""
    query = "SELECT * FROM notifications WHERE 1=1"
    params = []
    if status and status.upper() != 'ALL':
        query += " AND status = ?"
        params.append(status.upper())
    query += " ORDER BY created_at DESC"

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()

    return [dict(r) for r in rows]


def get_notification_by_id(notif_id: int) -> Optional[Dict[str, Any]]:
    """Fetches a single notification by ID."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM notifications WHERE id = ?", (notif_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def acknowledge_notification(
    notif_id: int,
    supervisor_name: str = "Dr. Sarah Mitchell",
    notes: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """Marks a notification as acknowledged by the College Supervisor."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        now_str = datetime.now().isoformat()
        cursor.execute("""
            UPDATE notifications
            SET status = 'ACKNOWLEDGED',
                acknowledged_at = ?,
                acknowledged_by = ?,
                supervisor_notes = COALESCE(?, supervisor_notes)
            WHERE id = ?
        """, (now_str, supervisor_name, notes, notif_id))
        conn.commit()

    return get_notification_by_id(notif_id)


def get_notifications_summary() -> Dict[str, Any]:
    """Returns total, pending, and acknowledged notification counts."""
    notifications = get_notifications(status='ALL')
    total = len(notifications)
    pending = sum(1 for n in notifications if n['status'] == 'PENDING_ACTION')
    acknowledged = sum(1 for n in notifications if n['status'] == 'ACKNOWLEDGED')

    return {
        'total_count': total,
        'pending_count': pending,
        'acknowledged_count': acknowledged,
        'notifications': notifications
    }
