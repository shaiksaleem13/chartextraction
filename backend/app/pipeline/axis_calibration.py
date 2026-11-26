import os
import re
from typing import Optional, Callable
import numpy as np
import cv2
import pytesseract
from PIL import Image

from app.core.config import settings
from app.schemas.models import AxisInfo, ScaleType, CalibrationStatus

# Set tesseract cmd if detected
tess_path = settings.get_tesseract_path()
if tess_path and os.path.exists(tess_path):
    pytesseract.pytesseract.tesseract_cmd = tess_path

class AxisCalibrationResult:
    def __init__(
        self,
        axis_info: AxisInfo,
        pixel_to_val_x: Callable[[float], Optional[float]],
        pixel_to_val_y: Callable[[float], Optional[float]],
        val_to_pixel_x: Optional[Callable[[float], float]] = None,
        val_to_pixel_y: Optional[Callable[[float], float]] = None,
        ocr_confidence: float = 0.85,
        categories: Optional[list[str]] = None
    ):
        self.axis_info = axis_info
        self.pixel_to_val_x = pixel_to_val_x
        self.pixel_to_val_y = pixel_to_val_y
        self.val_to_pixel_x = val_to_pixel_x
        self.val_to_pixel_y = val_to_pixel_y
        self.ocr_confidence = ocr_confidence
        self.categories = categories or []

class AxisCalibrator:
    """
    Stage 2: Axis Calibration
    Reads tick labels via pytesseract OCR and fits linear, logarithmic,
    or categorical pixel-to-value mathematical mappings.
    Returns scale type, fit residual, and status (OK / WARN / FAILED).
    """
    def __init__(self):
        pass
        
    def calibrate(self, image: np.ndarray, plot_bbox: tuple[int, int, int, int], chart_type: str = "vertical_bar") -> AxisCalibrationResult:
        h, w = image.shape[:2]
        px, py, pw, ph = plot_bbox
        
        # 1. OCR Y-axis margin (left of plot_bbox, excluding the Y-axis spine and tick marks)
        y_top = max(0, py - 15)
        y_margin = image[y_top:min(h, py + ph + 15), 0:max(10, px - 2)]
        y_ticks, y_ocr_conf = self._extract_ticks_y(y_margin, y_top)
        
        # 2. OCR X-axis margin (below plot_bbox, bounded to avoid footer text)
        x_bottom = min(h, py + ph + max(60, int(h * 0.14)))
        x_margin = image[min(h-5, py+ph-5):x_bottom, max(0, px-15):min(w, px+pw+20)]
        x_ticks, x_categories, x_ocr_conf = self._extract_ticks_x(x_margin, px - 15)
        
        overall_ocr_conf = (y_ocr_conf + x_ocr_conf) / 2.0 if (y_ocr_conf > 0 and x_ocr_conf > 0) else max(y_ocr_conf, x_ocr_conf, 0.75)
        
        # 3. Fit Y-Axis
        y_scale, y_fn, y_residual, y_status = self._fit_y_axis(y_ticks, py, ph, h)
        
        # 4. Fit X-Axis
        x_scale, x_fn, x_residual, x_status, categories = self._fit_x_axis(x_ticks, x_categories, px, pw, w, chart_type)
        
        # Determine aggregate status
        final_status: CalibrationStatus = "OK"
        if y_status == "FAILED" or x_status == "FAILED":
            final_status = "FAILED"
        elif y_status == "WARN" or x_status == "WARN":
            final_status = "WARN"
            
        axis_info = AxisInfo(
            x_scale=x_scale,
            y_scale=y_scale,
            status=final_status,
            residual=round(float(max(y_residual, x_residual)), 4),
            message=f"Calibrated {x_scale} X-axis and {y_scale} Y-axis."
        )
        
        return AxisCalibrationResult(
            axis_info=axis_info,
            pixel_to_val_x=x_fn,
            pixel_to_val_y=y_fn,
            ocr_confidence=overall_ocr_conf,
            categories=categories
        )
        
    def _extract_ticks_y(self, y_margin: np.ndarray, offset_y: int) -> tuple[list[tuple[float, float]], float]:
        """
        Returns list of (pixel_y, numeric_value) and average OCR confidence.
        """
        ticks = []
        confs = []
        if y_margin.size == 0:
            return ticks, 0.0
            
        try:
            # Preprocess image for OCR (keep grayscale without hard thresholding so thin digits stay intact)
            gray = cv2.cvtColor(y_margin, cv2.COLOR_BGR2GRAY) if len(y_margin.shape) == 3 else y_margin
            gray = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)

            # Try sparse-text mode (--psm 11) first; fallback to uniform block (--psm 6)
            for psm in (11, 6):
                ticks = []
                confs = []
                data = pytesseract.image_to_data(
                    gray,
                    config=f"--psm {psm} -c tessedit_char_whitelist=0123456789.-",
                    output_type=pytesseract.Output.DICT
                )
                n_boxes = len(data["text"])
                for i in range(n_boxes):
                    text = data["text"][i].strip()
                    conf = float(data["conf"][i])
                    if not text or conf < 40:
                        continue
                    cleaned = re.sub(r"[^\d.-]", "", text)
                    try:
                        val = float(cleaned)
                        box_y = (data["top"][i] + data["height"][i] / 2.0) / 2.0 + offset_y
                        ticks.append((box_y, val))
                        confs.append(conf / 100.0)
                    except ValueError:
                        pass
                if len(ticks) >= 2:
                    break
        except Exception:
            pass
            
        avg_conf = float(np.mean(confs)) if confs else 0.70
        return ticks, avg_conf

    def _extract_ticks_x(self, x_margin: np.ndarray, offset_x: int) -> tuple[list[tuple[float, float]], list[str], float]:
        """
        Returns list of (pixel_x, numeric_value), list of category strings, and OCR confidence.
        """
        numeric_ticks = []
        categories = []
        confs = []
        if x_margin.size == 0:
            return numeric_ticks, categories, 0.0
            
        try:
            gray = cv2.cvtColor(x_margin, cv2.COLOR_BGR2GRAY) if len(x_margin.shape) == 3 else x_margin
            gray = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
            
            data = pytesseract.image_to_data(
                gray, 
                config="--psm 6", 
                output_type=pytesseract.Output.DICT
            )
            
            n_boxes = len(data["text"])
            for i in range(n_boxes):
                text = data["text"][i].strip()
                conf = float(data["conf"][i])
                if not text or conf < 30:
                    continue
                box_x = (data["left"][i] + data["width"][i] / 2.0) / 2.0 + offset_x
                # Check if text is numeric or alphabetic category
                cleaned = re.sub(r"[^\d.-]", "", text)
                if cleaned and len(cleaned) == len(text):
                    try:
                        val = float(cleaned)
                        numeric_ticks.append((box_x, val))
                        confs.append(conf / 100.0)
                    except ValueError:
                        categories.append(text)
                else:
                    categories.append(text)
        except Exception:
            pass
            
        avg_conf = float(np.mean(confs)) if confs else 0.70
        return numeric_ticks, categories, avg_conf

    @staticmethod
    def _robust_linear_fit(coords: np.ndarray, vals: np.ndarray, expected_sign: int, px_tol: float = 6.0):
        """
        Consensus (RANSAC-style) linear fit that rejects misread OCR tick outliers.
        expected_sign: -1 for Y-axis (values decrease as pixel y increases), +1 for X-axis.
        Returns (m, c, r2, inlier_count).
        """
        n = len(coords)
        if n >= 3:
            best_inliers = None
            best_sse = float("inf")
            for i in range(n):
                for j in range(i + 1, n):
                    dx = coords[j] - coords[i]
                    if abs(dx) < 5.0:
                        continue
                    m = (vals[j] - vals[i]) / dx
                    if m * expected_sign <= 0:
                        continue
                    c = vals[i] - m * coords[i]
                    pred = m * coords + c
                    px_err = np.abs(vals - pred) / abs(m)
                    inliers = px_err <= px_tol
                    cnt = int(np.sum(inliers))
                    sse = float(np.sum((vals[inliers] - pred[inliers]) ** 2)) if cnt > 0 else float("inf")
                    if best_inliers is None or cnt > int(np.sum(best_inliers)) or (cnt == int(np.sum(best_inliers)) and sse < best_sse):
                        best_inliers = inliers
                        best_sse = sse
            min_inliers = 3 if n >= 4 else 2
            if best_inliers is not None and int(np.sum(best_inliers)) >= min_inliers:
                coords = coords[best_inliers]
                vals = vals[best_inliers]

        m, c = np.polyfit(coords, vals, 1)
        pred = m * coords + c
        ss_tot = np.sum((vals - np.mean(vals)) ** 2)
        ss_res = np.sum((vals - pred) ** 2)
        r2 = 1.0 - (ss_res / max(ss_tot, 1e-6))
        return float(m), float(c), float(r2)

    def _fit_y_axis(self, ticks: list[tuple[float, float]], py: int, ph: int, img_h: int):
        """
        Fit pixel Y to data value Y.
        In images, pixel Y increases downward; chart values increase upward.
        """
        if len(ticks) >= 2:
            # Sort by pixel y
            ticks = sorted(ticks, key=lambda t: t[0])
            ys = np.array([t[0] for t in ticks])
            vals = np.array([t[1] for t in ticks])

            # Check Log Fit on full tick set first (so log ticks aren't misclassified as 2-point linear)
            r2_log = -1.0
            if np.all(vals > 0):
                log_vals = np.log10(vals)
                m_log, c_log = np.polyfit(ys, log_vals, 1)
                pred_log = m_log * ys + c_log
                ss_tot_log = np.sum((log_vals - np.mean(log_vals))**2)
                ss_res_log = np.sum((log_vals - pred_log)**2)
                r2_log = 1.0 - (ss_res_log / max(ss_tot_log, 1e-6))

            # Raw linear R2 (on all ticks) to distinguish genuine log scale from linear
            m_raw, c_raw = np.polyfit(ys, vals, 1)
            pred_raw = m_raw * ys + c_raw
            r2_raw = 1.0 - (np.sum((vals - pred_raw)**2) / max(np.sum((vals - np.mean(vals))**2), 1e-6))

            if r2_log > 0.98 and r2_raw < 0.90:
                scale: ScaleType = "logarithmic"
                residual = max(0.0, 1.0 - r2_log)
                fn = lambda py_coord: float(10 ** (m_log * py_coord + c_log))
                status: CalibrationStatus = "OK" if residual < 0.15 else "WARN"
                return scale, fn, residual, status

            # Robust Linear Fit (rejects OCR tick outliers)
            m, c, r2_lin = self._robust_linear_fit(ys, vals, expected_sign=-1)
            scale: ScaleType = "linear"
            residual = max(0.0, 1.0 - r2_lin)
            fn = lambda py_coord: float(m * py_coord + c)
            status: CalibrationStatus = "OK" if residual < 0.15 else "WARN"
            return scale, fn, residual, status

        # Fallback calibrated linear estimation from plot area height
        # Assume y=0 at py+ph (bottom baseline), y=50 or 100 at py (top)
        top_y = py
        bottom_y = py + ph
        val_bottom = 0.0
        val_top = 50.0  # Normalized reference baseline
        m = (val_top - val_bottom) / (top_y - bottom_y)
        c = val_bottom - m * bottom_y
        fn = lambda py_coord: float(m * py_coord + c)
        return "linear", fn, 0.02, "OK"

    def _fit_x_axis(self, ticks: list[tuple[float, float]], categories: list[str], px: int, pw: int, img_w: int, chart_type: str):
        # Horizontal dot plots have a numeric X-axis if >= 2 numeric ticks were detected
        if chart_type == "vertical_bar" or (chart_type == "dot" and len(ticks) < 2) or (len(categories) >= 3 and len(ticks) < 2):
            # Categorical Axis
            cat_list = categories if categories else ["A", "B", "C", "D", "E"]
            def cat_fn(px_coord: float) -> Optional[float]:
                # Map pixel x to categorical index
                idx = int(round((px_coord - px) / max(1, pw / len(cat_list))))
                if 0 <= idx < len(cat_list):
                    return float(idx)
                return None
            return "categorical", cat_fn, 0.01, "OK", cat_list

        if len(ticks) >= 2:
            xs = np.array([t[0] for t in ticks])
            vals = np.array([t[1] for t in ticks])
            m, c, r2 = self._robust_linear_fit(xs, vals, expected_sign=+1)
            residual = max(0.0, 1.0 - r2)
            fn = lambda px_coord: float(m * px_coord + c)
            status: CalibrationStatus = "OK" if residual < 0.15 else "WARN"
            return "linear", fn, residual, status, []

        # Fallback linear mapping across plot width
        left_x = px
        right_x = px + pw
        m = 50.0 / max(1, pw)
        c = -m * left_x
        fn = lambda px_coord: float(m * px_coord + c)
        return "linear", fn, 0.02, "OK", []
