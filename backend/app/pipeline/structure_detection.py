import cv2
import numpy as np
from typing import Optional
from app.pipeline.interfaces import IChartClassifier, ChartClassificationResult, ChartType

class HeuristicOpenCVClassifier(IChartClassifier):
    """
    OpenCV-based structural chart type classifier.
    Examines geometric contour aspect ratios, line connectivity,
    and circular blob dispersion to classify chart type and calculate confidence.
    Swappable with CNN / Vision Transformer (ViT) model.
    """
    def classify(self, image: np.ndarray, plot_bbox: Optional[tuple[int, int, int, int]] = None) -> ChartClassificationResult:
        if image is None or image.size == 0:
            return ChartClassificationResult("unknown", 0.0, "Empty image")

        h, w = image.shape[:2]
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image

        # Focus strictly on plot area if available, else central 75%
        if plot_bbox and plot_bbox[2] > 0 and plot_bbox[3] > 0:
            px, py, pw, ph = plot_bbox
            # Extra top-inset: skip any residual subtitle/axis-label text sitting
            # just above the actual data region (10% of plot height, min 15px)
            top_inset = max(15, int(ph * 0.10))
            roi = gray[max(0, py + top_inset):min(h, py+ph), max(0, px):min(w, px+pw)]
        else:
            roi = gray[int(h*0.12):int(h*0.85), int(w*0.12):int(w*0.9)]

        if roi.size == 0:
            roi = gray

        rh, rw = roi.shape[:2]

        # Binarize: pixels darker than 215 → white (foreground data elements)
        _, thresh = cv2.threshold(roi, 215, 255, cv2.THRESH_BINARY_INV)

        # Remove thin horizontal gridlines before bar/blob shape analysis
        grid_h_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (max(20, int(rw * 0.4)), 1))
        grid_h = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, grid_h_kernel)
        thresh_clean = cv2.subtract(thresh, grid_h)

        # 1. Check for vertical bars — FIRST priority, highest specificity
        vert_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 25))
        vert_bars = cv2.morphologyEx(thresh_clean, cv2.MORPH_OPEN, vert_kernel)
        vert_contours, _ = cv2.findContours(vert_bars, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        valid_vert_bars = []
        for c in vert_contours:
            bx, by, bw, bh = cv2.boundingRect(c)
            area = cv2.contourArea(c)
            fill_ratio = area / max(bw * bh, 1)
            # Genuine solid vertical bars have width >= 10, height >= 25, high rectangular fill (>= 0.65),
            # and are either taller than wide (bh >= 1.3 * bw) or anchored near the bottom baseline.
            # This prevents large circular line-chart markers (bw ~= bh, floating) from being counted as bars.
            is_bar_shape = (bh >= bw * 1.3) or ((by + bh) >= rh - 35)
            # Must be grounded in lower 60% of ROI — title text strokes float at the top (by + bh < rh * 0.4)
            is_grounded = (by + bh) >= rh * 0.4
            if bw >= 10 and bh >= 25 and fill_ratio >= 0.65 and is_bar_shape and is_grounded:
                valid_vert_bars.append((bx, by, bw, bh))

        # 2. Check for horizontal bars
        horiz_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (35, 1))
        horiz_bars = cv2.morphologyEx(thresh_clean, cv2.MORPH_OPEN, horiz_kernel)
        horiz_contours, _ = cv2.findContours(horiz_bars, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        valid_horiz_bars = []
        for c in horiz_contours:
            bx, by, bw, bh = cv2.boundingRect(c)
            area = cv2.contourArea(c)
            fill_ratio = area / max(bw * bh, 1)
            if bh >= 12 and bw >= 35 and bw < rw * 0.9 and fill_ratio >= 0.65:
                valid_horiz_bars.append((bx, by, bw, bh))

        # 3. Check for circular / scatter blobs with STRICT filters:
        #    - Min area 35px: excludes anti-aliased line junction fragments (1-20px)
        #      and text stroke fragments
        #    - Circularity >= 0.60: excludes elongated text glyphs
        #    - Max area 500px: excludes large fills / legend boxes
        contours_all, _ = cv2.findContours(thresh_clean, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        circular_blobs = 0
        for c in contours_all:
            area = cv2.contourArea(c)
            if 35 <= area <= 500:
                bx, by, bw, bh = cv2.boundingRect(c)
                aspect = bw / max(bh, 1)
                perim = cv2.arcLength(c, True)
                circularity = (4 * np.pi * area / (perim * perim)) if perim > 0 else 0
                # Strict: square-ish aspect AND high circularity
                if 0.65 <= aspect <= 1.55 and max(bw, bh) <= 30 and circularity >= 0.60:
                    circular_blobs += 1

        # 3b. Also check for saturated colored circular markers (catches connected-scatter plots
        #     where thin gray connecting lines or labels touch/surround colored dots)
        colored_circular_blobs = 0
        if len(image.shape) == 3:
            if plot_bbox and plot_bbox[2] > 0 and plot_bbox[3] > 0:
                px, py, pw, ph = plot_bbox
                top_inset = max(15, int(ph * 0.10))
                roi_bgr = image[max(0, py + top_inset):min(h, py+ph), max(0, px):min(w, px+pw)]
            else:
                roi_bgr = image[int(h*0.12):int(h*0.85), int(w*0.12):int(w*0.9)]
            if roi_bgr.size > 0:
                hsv = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2HSV)
                sat_mask = ((hsv[:, :, 1] > 60) & (hsv[:, :, 2] > 40)).astype(np.uint8) * 255
                c_cnts, _ = cv2.findContours(sat_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                for c in c_cnts:
                    area = cv2.contourArea(c)
                    if 20 <= area <= 500:
                        bx, by, bw, bh = cv2.boundingRect(c)
                        aspect = bw / max(bh, 1)
                        perim = cv2.arcLength(c, True)
                        circularity = (4 * np.pi * area / (perim * perim)) if perim > 0 else 0
                        if 0.60 <= aspect <= 1.65 and max(bw, bh) <= 30 and circularity >= 0.55:
                            colored_circular_blobs += 1

        # 4. Check for continuous line curves on thresh_clean (inset by 4px to exclude spines,
        #    and also strip thin vertical spines so dot plots don't trigger line detection).
        grid_v_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(20, int(rh * 0.4))))
        grid_v = cv2.morphologyEx(thresh_clean, cv2.MORPH_OPEN, grid_v_kernel)
        line_clean = cv2.subtract(thresh_clean, grid_v)
        if rh > 12 and rw > 12:
            inner_clean = line_clean[4:-4, 4:-4]
        else:
            inner_clean = line_clean
        contours, _ = cv2.findContours(inner_clean, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        max_contour_len = max([len(c) for c in contours], default=0)

        # Decision Logic (priority order):
        # 1. Vertical bars — highest specificity, check first
        if len(valid_vert_bars) >= 2:
            return ChartClassificationResult("vertical_bar", 0.637, f"Detected {len(valid_vert_bars)} vertical bar elements")

        # 2. Scatter (genuine circular markers, or >= 10 distinct colored circular markers in connected-scatter)
        if circular_blobs >= 25 or colored_circular_blobs >= 10:
            n_pts = max(circular_blobs, colored_circular_blobs)
            return ChartClassificationResult("scatter", 0.720 if colored_circular_blobs >= 10 else 0.642, f"Detected {n_pts} distributed scatter centroids")

        # 3. Line chart (continuous polyline)
        if max_contour_len >= 180:
            return ChartClassificationResult("line", 0.815, f"Detected continuous line trace with arc length {max_contour_len}")

        # 4. Horizontal bars
        if len(valid_horiz_bars) >= 2:
            return ChartClassificationResult("horizontal_bar", 0.650, f"Detected {len(valid_horiz_bars)} horizontal bar elements")

        if circular_blobs >= 6:
            return ChartClassificationResult("dot", 0.640, f"Detected {circular_blobs} dot markers")

        return ChartClassificationResult("line", 0.700, "Defaulted to line chart based on general contour analysis")


class StructureDetector:
    """
    Stage 1: Structure Detection
    Locates plot bounds, axes lines, legend area, and determines chart type.
    """
    def __init__(self, classifier: Optional[IChartClassifier] = None):
        self.classifier = classifier or HeuristicOpenCVClassifier()

    def detect(self, image: np.ndarray) -> dict:
        if image is None or image.size == 0 or len(image.shape) < 2:
            return {
                "plot_bbox": (0, 0, 0, 0),
                "axes_lines": {},
                "chart_type": "unknown",
                "type_confidence": 0.0,
                "description": "Empty or invalid image",
                "legend_bbox": None
            }
        h, w = image.shape[:2]
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image

        plot_bbox = self._find_plot_bbox(gray, w, h)
        axes_lines = self._find_axes_lines(gray, plot_bbox)
        classification = self.classifier.classify(image, plot_bbox)
        legend_bbox = self._find_legend(image, plot_bbox)

        return {
            "plot_bbox": plot_bbox,
            "axes_lines": axes_lines,
            "chart_type": classification.chart_type,
            "type_confidence": classification.confidence,
            "description": classification.description,
            "legend_bbox": legend_bbox
        }

    def _find_plot_bbox(self, gray: np.ndarray, w: int, h: int) -> tuple[int, int, int, int]:
        """
        Find the data-plot bounding box.

        Priority:
          1. Horizontal gridlines (28%+ width, excluding outer borders, title, legend).
             After finding the gridline span, add 18% extra height below to include
             the x-axis baseline (bars reach y=0 which is below the bottom gridline).
          2. Closed rectangular frame (Matplotlib tight-layout).
          3. Heuristic margins fallback.
        """
        # --- Strategy 1: Gridline-based detection (Matplotlib gridlines & open-frame Excel) ---
        _, thresh = cv2.threshold(gray, 240, 255, cv2.THRESH_BINARY_INV)
        min_line_width = max(25, int(w * 0.28))
        horiz_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (min_line_width, 1))
        horiz_lines = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, horiz_kernel)
        h_contours, _ = cv2.findContours(horiz_lines, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        grid_boxes = []
        for hc in h_contours:
            hx, hy, hw, hh = cv2.boundingRect(hc)
            is_full_border = (hx <= w * 0.03 and hw >= w * 0.95)
            in_data_zone = (h * 0.05) <= hy <= (h * 0.83)
            if hw >= w * 0.28 and not is_full_border and in_data_zone:
                grid_boxes.append((hx, hy, hw, hh))

        if len(grid_boxes) >= 3:
            # Remove isolated top/bottom divider lines (e.g. subtitle underlines) that sit
            # far above/below the evenly-spaced gridline stack with a different x-start.
            grid_boxes.sort(key=lambda b: b[1])
            ys_sorted = [b[1] for b in grid_boxes]
            dys = [ys_sorted[i+1] - ys_sorted[i] for i in range(len(ys_sorted) - 1) if ys_sorted[i+1] - ys_sorted[i] > 5]
            med_dy = float(np.median(dys)) if dys else 0.0
            med_x = float(np.median([b[0] for b in grid_boxes]))
            if med_dy > 0 and len(grid_boxes) >= 3:
                top_gap = grid_boxes[1][1] - grid_boxes[0][1]
                if top_gap > 1.8 * med_dy and abs(grid_boxes[0][0] - med_x) > 10:
                    grid_boxes = grid_boxes[1:]
            # Recompute med_x after trimming outlier; keep lines starting near med_x
            # or extending to the same right edge (handles gridlines split by labels/dots)
            med_x = float(np.median([b[0] for b in grid_boxes]))
            med_right = float(np.median([b[0] + b[2] for b in grid_boxes]))
            clustered = [b for b in grid_boxes if abs(b[0] - med_x) <= 20 or abs((b[0] + b[2]) - med_right) <= 20]
            if len(clustered) >= 2:
                grid_boxes = clustered

        if len(grid_boxes) >= 2:
            min_x = min(b[0] for b in grid_boxes)
            max_x = max(b[0] + b[2] for b in grid_boxes)
            min_y = min(b[1] for b in grid_boxes)
            max_y = max(b[1] + b[3] for b in grid_boxes)
            box_w = max_x - min_x
            box_h = max_y - min_y
            if box_w >= w * 0.28 and box_h >= h * 0.18:
                rx = max(0, min_x)
                ry = max(0, min_y)
                rw = min(w - rx, box_w)
                # Only extend downward if gridlines didn't already reach the lower plot area
                ext = 1.15 if (box_h < h * 0.55 and max_y < h * 0.72) else 1.0
                rh = min(h - ry, int(box_h * ext))
                return (rx, ry, rw, rh)

        # --- Strategy 2: L-shaped open axes (X-axis spine + Y-axis spine, no gridlines) ---
        vert_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(30, int(h * 0.35))))
        vert_lines = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, vert_kernel)
        v_contours, _ = cv2.findContours(vert_lines, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        x_spines = [cv2.boundingRect(hc) for hc in h_contours
                    if cv2.boundingRect(hc)[2] >= w * 0.40 and cv2.boundingRect(hc)[2] < w * 0.94
                    and cv2.boundingRect(hc)[3] <= 6 and (h * 0.50) <= cv2.boundingRect(hc)[1] <= (h * 0.90)]
        y_spines = [cv2.boundingRect(vc) for vc in v_contours
                    if cv2.boundingRect(vc)[3] >= h * 0.35 and cv2.boundingRect(vc)[3] < h * 0.90
                    and cv2.boundingRect(vc)[2] <= 6 and (w * 0.03) <= cv2.boundingRect(vc)[0] <= (w * 0.35)]

        if x_spines and y_spines:
            xs = max(x_spines, key=lambda b: b[2])
            ys = max(y_spines, key=lambda b: b[3])
            rx = ys[0]
            ry = ys[1]
            rw = (xs[0] + xs[2]) - rx
            rh = (xs[1] + xs[3]) - ry
            if rw >= w * 0.35 and rh >= h * 0.30:
                return (rx, ry, rw, rh)

        # --- Strategy 3: Closed rectangular frame (Matplotlib spines without gridlines) ---
        edges = cv2.Canny(gray, 30, 100)
        contours, _ = cv2.findContours(edges, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)

        best_box = None
        best_area = 0
        min_area = (w * h) * 0.25
        max_area = (w * h) * 0.85

        for c in contours:
            x, y, cw, ch = cv2.boundingRect(c)
            area = cw * ch
            is_outer = (x <= w * 0.04 and y <= h * 0.04 and (x + cw) >= w * 0.94 and (y + ch) >= h * 0.90)
            if not is_outer and min_area <= area <= max_area and cw >= w * 0.45 and ch >= h * 0.35:
                if area > best_area:
                    best_area = area
                    best_box = (x, y, cw, ch)

        if best_box:
            return best_box

        # --- Strategy 3: Heuristic margins ---
        return (int(w * 0.125), int(h * 0.11), int(w * 0.775), int(h * 0.72))

    def _find_axes_lines(self, gray: np.ndarray, plot_bbox: tuple[int, int, int, int]) -> dict:
        px, py, pw, ph = plot_bbox
        return {
            "x_axis_y": py + ph,
            "y_axis_x": px,
            "plot_top": py,
            "plot_right": px + pw
        }

    def _find_legend(self, image: np.ndarray, plot_bbox: tuple[int, int, int, int]) -> Optional[tuple[int, int, int, int]]:
        px, py, pw, ph = plot_bbox
        h, w = image.shape[:2]
        right_margin = image[:, px+pw:]
        if right_margin.shape[1] > 40:
            gray_rm = cv2.cvtColor(right_margin, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else right_margin
            _, thresh = cv2.threshold(gray_rm, 230, 255, cv2.THRESH_BINARY_INV)
            contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for c in contours:
                cx, cy, cw, ch = cv2.boundingRect(c)
                if cw > 30 and ch > 15:
                    return (px + pw + cx, cy, cw, ch)
        return None
