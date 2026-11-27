"""
EcoVision AI - Image Annotation & Visualization Engine
Renders bounding boxes, category color tags, and confidence scores onto images using Pillow.
"""

from PIL import Image, ImageDraw, ImageFont
from typing import List, Dict, Any
from pathlib import Path
from config import LITTER_CATEGORIES


def draw_detection_annotations(
    image_path: str,
    output_path: str,
    detections: List[Dict[str, Any]],
    show_labels: bool = True
) -> str:
    """
    Renders high-visibility bounding boxes and category pills over the original image.
    Handles dynamic font scaling based on image dimensions.
    """
    with Image.open(image_path).convert("RGBA") as base_img:
        width, height = base_img.size

        # Create overlay for semi-transparent box highlights
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw_overlay = ImageDraw.Draw(overlay)
        draw = ImageDraw.Draw(base_img)

        # Scale stroke and font based on image resolution
        diag = (width**2 + height**2)**0.5
        box_thickness = max(2, int(diag * 0.003))
        font_size = max(13, int(diag * 0.016))

        try:
            # Try to load standard TrueType font, fall back to default
            font = ImageFont.truetype("arial.ttf", font_size)
        except Exception:
            try:
                font = ImageFont.truetype("DejaVuSans.ttf", font_size)
            except Exception:
                font = ImageFont.load_default()

        # Parse category color hex to RGBA
        def hex_to_rgba(hex_code: str, alpha: int = 255):
            hex_code = hex_code.lstrip('#')
            if len(hex_code) == 6:
                r, g, b = tuple(int(hex_code[i:i+2], 16) for i in (0, 2, 4))
                return (r, g, b, alpha)
            return (59, 130, 246, alpha)

        for item in detections:
            bbox = item.get('bbox', [0, 0, 0, 0])
            x1, y1, x2, y2 = [int(v) for v in bbox]

            # Ensure valid bounds
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(width - 1, x2), min(height - 1, y2)
            if x2 <= x1 or y2 <= y1:
                continue

            category = item.get('category', 'food_packaging')
            cat_info = LITTER_CATEGORIES.get(category, {
                'label': category.replace('_', ' ').title(),
                'color': '#3B82F6'
            })
            cat_color_hex = cat_info.get('color', '#3B82F6')
            box_color = hex_to_rgba(cat_color_hex, 240)
            fill_tint = hex_to_rgba(cat_color_hex, 45)

            # Draw semi-transparent bounding fill
            draw_overlay.rectangle([x1, y1, x2, y2], fill=fill_tint)

            # Draw crisp outline
            draw.rectangle([x1, y1, x2, y2], outline=box_color[:3], width=box_thickness)

            # Draw corner emphasis brackets
            corner_len = min(20, int(min(x2 - x1, y2 - y1) * 0.25))
            c_thick = box_thickness + 2
            # Top-left
            draw.line([(x1, y1), (x1 + corner_len, y1)], fill=box_color[:3], width=c_thick)
            draw.line([(x1, y1), (x1, y1 + corner_len)], fill=box_color[:3], width=c_thick)
            # Top-right
            draw.line([(x2, y1), (x2 - corner_len, y1)], fill=box_color[:3], width=c_thick)
            draw.line([(x2, y1), (x2, y1 + corner_len)], fill=box_color[:3], width=c_thick)
            # Bottom-left
            draw.line([(x1, y2), (x1 + corner_len, y2)], fill=box_color[:3], width=c_thick)
            draw.line([(x1, y2), (x1, y2 - corner_len)], fill=box_color[:3], width=c_thick)
            # Bottom-right
            draw.line([(x2, y2), (x2 - corner_len, y2)], fill=box_color[:3], width=c_thick)
            draw.line([(x2, y2), (x2, y2 - corner_len)], fill=box_color[:3], width=c_thick)

            if show_labels:
                conf_pct = int(item.get('confidence', 0.8) * 100)
                label_text = f"{cat_info.get('label', category)}  {conf_pct}%"

                # Measure label text size
                try:
                    left, top, right, bottom = font.getbbox(label_text)
                    t_w, t_h = right - left, bottom - top
                except Exception:
                    t_w, t_h = len(label_text) * (font_size * 0.6), font_size

                padding_x = 8
                padding_y = 4
                tag_w = t_w + padding_x * 2
                tag_h = t_h + padding_y * 2

                # Position label above bounding box if room, otherwise inside
                tag_y1 = y1 - tag_h - 2 if y1 - tag_h - 2 >= 0 else y1 + 2
                tag_y2 = tag_y1 + tag_h
                tag_x1 = x1
                tag_x2 = min(width - 1, x1 + tag_w)

                # Draw solid tag background pill
                draw.rectangle([tag_x1, tag_y1, tag_x2, tag_y2], fill=box_color[:3])
                # Draw white label text
                text_y = tag_y1 + padding_y
                draw.text((tag_x1 + padding_x, text_y), label_text, fill=(255, 255, 255), font=font)

        # Composite the overlay onto base image
        final_img = Image.alpha_composite(base_img, overlay).convert("RGB")
        final_img.save(output_path, "JPEG", quality=92)

    return output_path
