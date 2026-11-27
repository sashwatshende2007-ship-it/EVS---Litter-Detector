from cv_engine.detector import detector_instance
import glob

print("Engine name:", detector_instance.engine_name)
print("AI loaded:", detector_instance.is_ai_loaded)

for img in sorted(glob.glob("static/samples/*.jpg")):
    res = detector_instance.detect(img)
    print(f"\n=== {img} ===")
    print(f"  Count: {res['detected_count']}")
    print(f"  Severity: {res['severity']['severity_level']} ({res['severity']['severity_score']}/100)")
    print(f"  Priority: {res['severity']['cleanup_priority']}")
    print(f"  Engine: {res['engine_used']}")
    print(f"  Real inference: {res['is_real_inference']}")
    for d in res['detections'][:3]:
        print(f"    - {d['label']} ({d['category']}): conf {d['confidence']} at {d['bbox']}")
