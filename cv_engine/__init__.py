"""
EcoVision AI - Computer Vision Package
"""
from cv_engine.detector import detector_instance, LitterDetector
from cv_engine.severity import calculate_severity
from cv_engine.visualizer import draw_detection_annotations
from cv_engine.exif_reader import extract_exif_metadata

__all__ = [
    'detector_instance',
    'LitterDetector',
    'calculate_severity',
    'draw_detection_annotations',
    'extract_exif_metadata'
]
