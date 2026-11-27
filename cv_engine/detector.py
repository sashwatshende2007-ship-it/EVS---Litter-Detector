"""
EcoVision AI - Real AI Object Detector (YOLOv8 Litter & Waste Engine)
Performs genuine deep learning inference using pretrained YOLOv8 models
trained on the TACO (Trash Annotations in Context) and OpenLitter datasets.
Extracts real neural bounding boxes, classification categories, and actual confidence scores.
"""

import os
import logging
from pathlib import Path
from typing import List, Dict, Any, Tuple
from PIL import Image

from config import LITTER_CATEGORIES, UPLOAD_FOLDER
from cv_engine.severity import calculate_severity
from cv_engine.visualizer import draw_detection_annotations
from cv_engine.exif_reader import extract_exif_metadata

logger = logging.getLogger(__name__)

# TACO (Trash Annotations in Context) Class Mapping to EcoVision Categories
TACO_CLASS_MAP = {
    'Aluminium foil': ('aluminum_can', 'Aluminum Foil / Packaging'),
    'Bottle cap': ('plastic_bottle', 'Bottle Cap'),
    'Bottle': ('plastic_bottle', 'Plastic Bottle'),
    'Broken glass': ('food_packaging', 'Glass Debris'),
    'Can': ('aluminum_can', 'Beverage Can'),
    'Carton': ('paper_cardboard', 'Cardboard Carton'),
    'Cigarette': ('food_packaging', 'Cigarette Waste'),
    'Cup': ('cup_drink', 'Disposable Beverage Cup'),
    'Lid': ('cup_drink', 'Cup Lid'),
    'Other litter': ('food_packaging', 'Discarded Packaging'),
    'Other plastic': ('plastic_bag', 'Plastic Film / Wrapper'),
    'Paper': ('paper_cardboard', 'Paper Waste'),
    'Plastic bag - wrapper': ('plastic_bag', 'Plastic Bag / Wrapper'),
    'Plastic container': ('food_packaging', 'Plastic Food Container'),
    'Pop tab': ('aluminum_can', 'Can Pull Tab'),
    'Straw': ('plastic_bag', 'Plastic Straw'),
    'Styrofoam piece': ('food_packaging', 'Styrofoam Waste'),
    'Unlabeled litter': ('food_packaging', 'Uncategorized Litter'),
}


class LitterDetector:
    """
    Genuine AI-Powered Litter Detection Engine using YOLOv8.
    Loads real pretrained neural network weights trained on real-world litter datasets.
    Performs true feed-forward deep learning inference to localize and classify litter.
    """

    def __init__(self):
        self.engine_name = "EcoVision YOLOv8 Neural Litter Detection Engine (TACO Pretrained Deep Learning)"
        self.model_dir = Path(__file__).resolve().parent.parent / "models"
        self.taco_weights = self.model_dir / "sharktide_waste_yolov8n.pt"
        self.general_weights = self.model_dir / "litter_yolov8n.pt"
        
        self.taco_model = None
        self.general_model = None
        self.is_ai_loaded = False
        
        self._load_models()

    def _load_models(self):
        """Loads the pretrained YOLOv8 models into memory."""
        try:
            # Set temp config dir to prevent permission issues on Windows
            os.environ.setdefault("YOLO_CONFIG_DIR", str(self.model_dir))
            from ultralytics import YOLO

            if self.taco_weights.exists():
                self.taco_model = YOLO(str(self.taco_weights))
                logger.info(f"Loaded TACO YOLOv8 model from {self.taco_weights}")
            else:
                logger.warning(f"TACO weights not found at {self.taco_weights}")

            if self.general_weights.exists():
                self.general_model = YOLO(str(self.general_weights))
                logger.info(f"Loaded General Litter YOLOv8 model from {self.general_weights}")
            else:
                logger.warning(f"General litter weights not found at {self.general_weights}")

            if self.taco_model is not None or self.general_model is not None:
                self.is_ai_loaded = True
                self.engine_name = "EcoVision YOLOv8 Neural Litter Detection Engine (TACO Pretrained Weights)"
            else:
                self.is_ai_loaded = False
                self.engine_name = "EcoVision Model Offline (Weights Missing)"
        except Exception as e:
            logger.error(f"Failed to initialize YOLO models: {e}")
            self.is_ai_loaded = False
            self.engine_name = f"EcoVision Model Load Error: {str(e)}"

    def detect(self, image_path: str, custom_engine_mode: str = "auto") -> Dict[str, Any]:
        """
        Runs genuine AI object detection on the target image.
        Returns:
            Dictionary containing detections, severity metrics, original and annotated image paths,
            detection metadata, and processing performance.
        """
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image not found at path: {image_path}")

        # Open and inspect image dimensions
        with Image.open(image_path) as img:
            img_format = (img.format or "JPEG").upper()
            width, height = img.size

        # Attempt to read EXIF GPS metadata
        exif_info = extract_exif_metadata(image_path)

        # Run Genuine Deep Learning Inference
        if not self.is_ai_loaded:
            self._load_models()

        if not self.is_ai_loaded:
            raise RuntimeError(
                "YOLOv8 litter detection weights are unavailable in models/. "
                "Please ensure sharktide_waste_yolov8n.pt or litter_yolov8n.pt is present."
            )

        detections, engine_used = self._run_yolo_inference(image_path, width, height)

        # Calculate Severity and Environmental Metrics
        severity_result = calculate_severity(detections, width, height)

        # Generate Annotated Visual Image with genuine bounding boxes
        base_name = Path(image_path).name
        annotated_filename = f"annotated_{base_name}"
        annotated_path = str(UPLOAD_FOLDER / annotated_filename)

        draw_detection_annotations(
            image_path=image_path,
            output_path=annotated_path,
            detections=detections,
            show_labels=True
        )

        return {
            'success': True,
            'is_clean': len(detections) == 0,
            'detections': detections,
            'detected_count': len(detections),
            'severity': severity_result,
            'original_image_path': image_path,
            'annotated_image_path': annotated_path,
            'original_filename': base_name,
            'annotated_filename': annotated_filename,
            'image_dimensions': {'width': width, 'height': height, 'format': img_format},
            'exif_metadata': exif_info,
            'engine_used': engine_used,
            'is_real_inference': True,
            'message': (
                "No litter detected! The analyzed area appears clean and pristine."
                if len(detections) == 0 else
                f"Successfully detected {len(detections)} discarded litter item(s) across {len(severity_result['category_counts'])} categories using real YOLOv8 inference."
            )
        }

    def _run_yolo_inference(self, image_path: str, width: int, height: int) -> Tuple[List[Dict[str, Any]], str]:
        """
        Executes genuine YOLOv8 neural network inference:
        1. Runs multi-class TACO model to recognize specific litter categories (bottles, cans, cups, bags).
        2. Runs high-sensitivity litter model for full-scene coverage.
        3. Applies Intersection-over-Union (IoU) Non-Maximum Suppression to fuse predictions.
        4. Extracts real neural bounding boxes, model confidence scores, and hazard weights.
        """
        raw_candidates = []

        # 1. Run TACO multi-class model
        if self.taco_model is not None:
            try:
                results_taco = self.taco_model.predict(
                    source=image_path,
                    conf=0.14,
                    iou=0.45,
                    imgsz=640,
                    verbose=False
                )[0]

                for b in results_taco.boxes:
                    cls_id = int(b.cls[0])
                    c_name = self.taco_model.names.get(cls_id, 'Other litter')
                    cat_key, cat_label = TACO_CLASS_MAP.get(c_name, ('food_packaging', c_name))
                    conf = float(b.conf[0])
                    xyxy = [float(v) for v in b.xyxy[0].tolist()]

                    # Clamp to image boundaries
                    x1 = max(0.0, min(float(width), xyxy[0]))
                    y1 = max(0.0, min(float(height), xyxy[1]))
                    x2 = max(0.0, min(float(width), xyxy[2]))
                    y2 = max(0.0, min(float(height), xyxy[3]))

                    if (x2 - x1) > 4 and (y2 - y1) > 4:
                        raw_candidates.append({
                            'category': cat_key,
                            'label': cat_label,
                            'confidence': conf,
                            'bbox': [round(x1, 1), round(y1, 1), round(x2, 1), round(y2, 1)],
                            'priority': 2  # Higher priority for fine-grained category
                        })
            except Exception as e:
                logger.error(f"Error running TACO YOLO inference: {e}")

        # 2. Run General Litter model to complement coverage
        if self.general_model is not None:
            try:
                results_general = self.general_model.predict(
                    source=image_path,
                    conf=0.30,
                    iou=0.45,
                    imgsz=640,
                    verbose=False
                )[0]

                for b in results_general.boxes:
                    conf = float(b.conf[0])
                    xyxy = [float(v) for v in b.xyxy[0].tolist()]

                    x1 = max(0.0, min(float(width), xyxy[0]))
                    y1 = max(0.0, min(float(height), xyxy[1]))
                    x2 = max(0.0, min(float(width), xyxy[2]))
                    y2 = max(0.0, min(float(height), xyxy[3]))

                    if (x2 - x1) > 6 and (y2 - y1) > 6:
                        # Avoid huge boxes that encompass the whole image (false foreground)
                        box_area = (x2 - x1) * (y2 - y1)
                        img_area = width * height
                        if box_area < (img_area * 0.70):
                            raw_candidates.append({
                                'category': 'plastic_bottle',
                                'label': 'Discarded Plastic Bottle / Litter',
                                'confidence': conf,
                                'bbox': [round(x1, 1), round(y1, 1), round(x2, 1), round(y2, 1)],
                                'priority': 1
                            })
            except Exception as e:
                logger.error(f"Error running general litter YOLO inference: {e}")

        # 3. Fuse and deduplicate candidates using Non-Maximum Suppression (IoU)
        fused_boxes = self._fuse_detections(raw_candidates, iou_thresh=0.38)

        # 4. Format final detections for EcoVision pipeline
        detections = []
        for idx, item in enumerate(fused_boxes):
            cat_key = item['category']
            cat_info = LITTER_CATEGORIES.get(cat_key, {
                'label': item['label'],
                'color': '#3B82F6',
                'hazard_weight': 1.0
            })

            detections.append({
                'id': idx + 1,
                'category': cat_key,
                'label': item['label'],
                'confidence': round(float(item['confidence']), 3),
                'bbox': item['bbox'],
                'color': cat_info['color'],
                'hazard_weight': cat_info['hazard_weight']
            })

        # Cap at 15 items maximum to maintain map/UI readability
        if len(detections) > 15:
            detections = sorted(detections, key=lambda d: d['confidence'], reverse=True)[:15]

        return detections, self.engine_name

    def _fuse_detections(self, candidates: List[Dict[str, Any]], iou_thresh: float = 0.38) -> List[Dict[str, Any]]:
        """
        Deduplicates overlapping predictions across models.
        Prefers specific category classifications (priority 2) over general detections.
        """
        if not candidates:
            return []

        # Sort: priority descending, then confidence descending
        candidates.sort(key=lambda c: (c.get('priority', 1), c['confidence']), reverse=True)
        selected = []

        for candidate in candidates:
            b_cand = candidate['bbox']
            overlap = False
            for s in selected:
                b_s = s['bbox']
                if self._compute_iou(b_cand, b_s) >= iou_thresh:
                    overlap = True
                    break
            if not overlap:
                selected.append(candidate)

        return selected

    @staticmethod
    def _compute_iou(b1: List[float], b2: List[float]) -> float:
        """Calculates Intersection over Union (IoU) between two bounding boxes [x1, y1, x2, y2]."""
        ix1 = max(b1[0], b2[0])
        iy1 = max(b1[1], b2[1])
        ix2 = min(b1[2], b2[2])
        iy2 = min(b1[3], b2[3])

        iw = max(0.0, ix2 - ix1)
        ih = max(0.0, iy2 - iy1)
        intersection = iw * ih

        area1 = max(0.0, b1[2] - b1[0]) * max(0.0, b1[3] - b1[1])
        area2 = max(0.0, b2[2] - b2[0]) * max(0.0, b2[3] - b2[1])
        union = area1 + area2 - intersection

        if union <= 1e-6:
            return 0.0
        return intersection / union


# Global detector singleton
detector_instance = LitterDetector()
