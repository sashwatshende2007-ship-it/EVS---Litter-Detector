import json
from app import app
import database as db

client = app.test_client()

print("1. Testing /api/samples...")
res = client.get('/api/samples')
assert res.status_code == 200
samples = res.get_json()
print(f"   -> Found {len(samples)} samples.")

print("\n2. Testing /api/detect with sample_cafeteria_alley.jpg (real YOLOv8 inference)...")
res = client.post('/api/detect', data={'sample_name': 'sample_cafeteria_alley.jpg'})
assert res.status_code == 200
data = res.get_json()
print(f"   -> Success: {data['success']}")
print(f"   -> Detections: {data['detected_count']} items")
print(f"   -> Engine used: {data['engine_used']}")
print(f"   -> Severity: {data['severity']['severity_level']} ({data['severity']['severity_score']}/100)")
print(f"   -> Emergency Alert Triggered: {data['emergency_alert_triggered']}")
if data['emergency_alert_triggered']:
    print(f"   -> Emergency Notification ID: {data['emergency_notification']['id']}")
    print(f"   -> Supervisor Alert Status: {data['emergency_notification']['status']}")

print("\n3. Testing /api/detect with clean image sample_clean_lawn.jpg...")
res_clean = client.post('/api/detect', data={'sample_name': 'sample_clean_lawn.jpg'})
assert res_clean.status_code == 200
data_clean = res_clean.get_json()
print(f"   -> Is Clean: {data_clean['is_clean']}")
print(f"   -> Detections: {data_clean['detected_count']} items")
print(f"   -> Emergency Alert Triggered: {data_clean['emergency_alert_triggered']}")

print("\n4. Testing /api/supervisor/profile...")
res_prof = client.get('/api/supervisor/profile')
assert res_prof.status_code == 200
prof_data = res_prof.get_json()
print(f"   -> Supervisor: {prof_data['supervisor']['name']} ({prof_data['supervisor']['title']})")

print("\n5. Testing /api/notifications...")
res_notifs = client.get('/api/notifications')
assert res_notifs.status_code == 200
notifs_data = res_notifs.get_json()
print(f"   -> Notifications: {notifs_data['total_count']} total, {notifs_data['pending_count']} pending")

print("\n6. Testing /api/notifications/acknowledge...")
if notifs_data['pending_count'] > 0:
    first_pending = [n for n in notifs_data['notifications'] if n['status'] == 'PENDING_ACTION'][0]
    res_ack = client.post(f"/api/notifications/{first_pending['id']}/acknowledge", 
                          data=json.dumps({'notes': 'Acknowledged by Dr. Mitchell during verification'}),
                          content_type='application/json')
    assert res_ack.status_code == 200
    ack_res = res_ack.get_json()
    print(f"   -> Acknowledged notification #{first_pending['id']}: status = {ack_res.get('status')}")

print("\n7. Testing /api/hotspots...")
res_hotspots = client.get('/api/hotspots')
assert res_hotspots.status_code == 200
hotspots_data = res_hotspots.get_json()
print(f"   -> Generated {hotspots_data['total_clusters_found']} clusters, {len(hotspots_data['top_hotspots'])} top hotspots.")

print("\n8. Testing /api/analytics...")
res_analytics = client.get('/api/analytics')
assert res_analytics.status_code == 200
analytics_data = res_analytics.get_json()
print(f"   -> Total reports: {analytics_data['total_reports']}")
print(f"   -> Resolved reports: {analytics_data['resolved_count']}")
print(f"   -> Plastic diverted: {analytics_data['plastic_diverted_kg']} kg")
print(f"   -> CO2 saved: {analytics_data['co2_saved_kg']} kg")

print("\n ALL SYSTEM TESTS PASSED 100% SUCCESSFULLY!")
