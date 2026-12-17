"""Shared OpenCV image preprocessing and OCR utilities with Tesseract + RapidOCR fallback."""

from __future__ import annotations

import logging
import shutil
from typing import Any

import cv2
import numpy as np

logger = logging.getLogger(__name__)

_RAPID_OCR_INSTANCE: Any = None


def _get_rapid_ocr() -> Any:
    global _RAPID_OCR_INSTANCE
    if _RAPID_OCR_INSTANCE is None:
        from rapidocr_onnxruntime import RapidOCR
        _RAPID_OCR_INSTANCE = RapidOCR()
    return _RAPID_OCR_INSTANCE


def preprocess_for_ocr(image: np.ndarray, mode: str = "standard") -> np.ndarray:
    """Preprocess an image for OCR.

    Modes:
      - 'standard': grayscale + CLAHE contrast + mild denoise
      - 'dark_hmi': invert dark-background HMI screenshots + upscale 2x
      - 'scanned': grayscale + bilateral denoise + deskew + adaptive threshold
      - 'diagram': grayscale + upscale 2x + CLAHE
    """
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image.copy()

    if mode == "dark_hmi":
        # HMI screenshots have light text on dark background; invert if mean intensity < 110
        if float(np.mean(gray)) < 110.0:
            gray = cv2.bitwise_not(gray)
        gray = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
        return gray

    if mode == "diagram":
        gray = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        return clahe.apply(gray)

    if mode == "scanned":
        denoised = cv2.fastNlMeansDenoising(gray, h=10)
        # Deskew using minAreaRect on inverted binary foreground
        _, thresh = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        coords = np.column_stack(np.where(thresh > 0))
        if len(coords) > 50:
            angle = cv2.minAreaRect(coords)[-1]
            if angle < -45:
                angle = -(90 + angle)
            else:
                angle = -angle
            if 0.3 < abs(angle) < 15.0:
                h, w = denoised.shape[:2]
                center = (w // 2, h // 2)
                M = cv2.getRotationMatrix2D(center, angle, 1.0)
                denoised = cv2.warpAffine(
                    denoised, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
                )
        clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8))
        return clahe.apply(denoised)

    clahe = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(8, 8))
    return clahe.apply(gray)


def run_ocr(image: np.ndarray, mode: str = "standard") -> tuple[list[dict[str, Any]], str]:
    """Run OCR on an image, returning (lines, engine_used).

    Each line dict has: text, confidence (0..1), bbox [x1, y1, x2, y2].
    Uses Tesseract if installed on PATH, otherwise falls back to RapidOCR (ONNX).
    """
    processed = preprocess_for_ocr(image, mode=mode)
    tesseract_bin = shutil.which("tesseract")

    if tesseract_bin:
        try:
            import pytesseract
            data = pytesseract.image_to_data(processed, output_type=pytesseract.Output.DICT)
            lines: dict[tuple[int, int, int], list[tuple[str, float, list[int]]]] = {}
            n = len(data["text"])
            for i in range(n):
                txt = (data["text"][i] or "").strip()
                conf = float(data["conf"][i])
                if not txt or conf < 0:
                    continue
                key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
                bbox = [
                    int(data["left"][i]),
                    int(data["top"][i]),
                    int(data["left"][i] + data["width"][i]),
                    int(data["top"][i] + data["height"][i]),
                ]
                lines.setdefault(key, []).append((txt, conf / 100.0, bbox))

            results = []
            for words in lines.values():
                text = " ".join(w[0] for w in words)
                avg_conf = sum(w[1] for w in words) / len(words)
                x1 = min(w[2][0] for w in words)
                y1 = min(w[2][1] for w in words)
                x2 = max(w[2][2] for w in words)
                y2 = max(w[2][3] for w in words)
                results.append({"text": text, "confidence": round(avg_conf, 4), "bbox": [x1, y1, x2, y2]})
            return results, "tesseract_ocr"
        except Exception as exc:
            logger.warning("Tesseract failed (%s); falling back to RapidOCR.", exc)

    # RapidOCR fallback
    ocr = _get_rapid_ocr()
    raw_result, _ = ocr(processed)
    results = []
    if raw_result:
        for item in raw_result:
            box, text, score = item[0], str(item[1]).strip(), float(item[2])
            if not text:
                continue
            xs = [pt[0] for pt in box]
            ys = [pt[1] for pt in box]
            results.append(
                {
                    "text": text,
                    "confidence": round(score, 4),
                    "bbox": [float(min(xs)), float(min(ys)), float(max(xs)), float(max(ys))],
                }
            )
    return results, "rapidocr_onnxruntime"
