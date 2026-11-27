"""
EcoVision AI - EXIF Geolocation & Metadata Extractor
Extracts GPS coordinates and capture timestamps from image EXIF data.
"""

from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
from typing import Optional, Dict, Any
from datetime import datetime


def _convert_to_degrees(value) -> float:
    """Helper function to convert GPS coordinates stored in EXIF to decimal degrees."""
    try:
        # Check if value is IFDRational or tuple of (degrees, minutes, seconds)
        d = float(value[0])
        m = float(value[1])
        s = float(value[2])
        return d + (m / 60.0) + (s / 3600.0)
    except Exception:
        return 0.0


def extract_exif_metadata(image_path: str) -> Optional[Dict[str, Any]]:
    """
    Reads EXIF metadata from an image file and extracts GPS coordinates and timestamp.
    Returns:
        Dict with 'latitude', 'longitude', 'timestamp', and 'has_gps': True
        or None if no GPS metadata was found.
    """
    try:
        with Image.open(image_path) as img:
            exif_data = img._getexif()
            if not exif_data:
                return None

            gps_info = {}
            capture_time = None

            for tag_id, value in exif_data.items():
                tag_name = TAGS.get(tag_id, tag_id)
                if tag_name == 'GPSInfo':
                    for gps_tag_id in value:
                        sub_tag = GPSTAGS.get(gps_tag_id, gps_tag_id)
                        gps_info[sub_tag] = value[gps_tag_id]
                elif tag_name in ('DateTimeOriginal', 'DateTimeDigitized', 'DateTime'):
                    if not capture_time and isinstance(value, str):
                        try:
                            # EXIF datetime format: "YYYY:MM:DD HH:MM:SS"
                            dt = datetime.strptime(value, "%Y:%m:%d %H:%M:%S")
                            capture_time = dt.isoformat()
                        except Exception:
                            capture_time = value

            if 'GPSLatitude' in gps_info and 'GPSLongitude' in gps_info:
                lat = _convert_to_degrees(gps_info['GPSLatitude'])
                lat_ref = gps_info.get('GPSLatitudeRef', 'N')
                if lat_ref != 'N':
                    lat = -lat

                lng = _convert_to_degrees(gps_info['GPSLongitude'])
                lng_ref = gps_info.get('GPSLongitudeRef', 'E')
                if lng_ref != 'E':
                    lng = -lng

                # Basic coordinate sanity check
                if -90.0 <= lat <= 90.0 and -180.0 <= lng <= 180.0 and not (lat == 0.0 and lng == 0.0):
                    return {
                        'has_gps': True,
                        'latitude': round(lat, 6),
                        'longitude': round(lng, 6),
                        'timestamp': capture_time or datetime.now().isoformat(),
                        'source': 'EXIF Metadata'
                    }

    except Exception as e:
        # Gracefully handle unreadable EXIF or unsupported formats
        pass

    return None
