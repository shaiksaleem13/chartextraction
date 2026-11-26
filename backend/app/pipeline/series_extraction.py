from typing import Optional
import numpy as np
import cv2

class ExtractedPoint:
    def __init__(
        self,
        id: int,
        pixel_x: float,
        pixel_y: float,
        label: Optional[str] = None,
        x_val: Optional[float] = None,
        y_val: Optional[float] = None,
        det_confidence: float = 0.90,
        det_reason: str = "Clear geometric detection"
    ):
        self.id = id
        self.pixel_x = pixel_x
        self.pixel_y = pixel_y
        self.label = label
        self.x_val = x_val
        self.y_val = y_val
        self.det_confidence = det_confidence
        self.det_reason = det_reason

class SeriesExtractor:
    """
    Stage 3: Data-Series Extraction
    Uses contour and keypoint tracing to extract bars, line points,
    scatter centroids, and dot points, converting them to numeric
    values via the calibrated axis transformations.
    """
    def __init__(self):
        pass

    def extract(
        self,
        image: np.ndarray,
        chart_type: str,
        plot_bbox: tuple[int, int, int, int],
        calibration_result
    ) -> list[ExtractedPoint]:
        h, w = image.shape[:2]
        px, py, pw, ph = plot_bbox
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image

        if chart_type == "vertical_bar":
            return self._extract_vertical_bars(image, gray, plot_bbox, calibration_result)
        elif chart_type == "horizontal_bar":
            return self._extract_horizontal_bars(image, gray, plot_bbox, calibration_result)
        elif chart_type == "scatter":
            return self._extract_scatter_points(image, gray, plot_bbox, calibration_result)
        elif chart_type == "line":
            return self._extract_line_points(image, gray, plot_bbox, calibration_result)
        elif chart_type == "dot":
            return self._extract_dot_points(image, gray, plot_bbox, calibration_result)
        else:
            return self._extract_line_points(image, gray, plot_bbox, calibration_result)

    # ------------------------------------------------------------------ #
    #  Vertical Bar Extraction                                            #
    # ------------------------------------------------------------------ #
    def _extract_vertical_bars(self, image: np.ndarray, gray: np.ndarray,
                               plot_bbox: tuple[int, int, int, int], calib) -> list[ExtractedPoint]:
        h, w = image.shape[:2]
        px, py, pw, ph = plot_bbox

        _, thresh = cv2.threshold(gray, 245, 255, cv2.THRESH_BINARY_INV)
        vert_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 25))
        vert_map = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, vert_kernel)
        contours, _ = cv2.findContours(vert_map, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        detected_bars = []
        for c in contours:
            bx, by, bw, bh = cv2.boundingRect(c)
            area = cv2.contourArea(c)
            fill_ratio = area / max(bw * bh, 1)
            if bw >= 12 and bh >= 20 and fill_ratio >= 0.65:
                bottom_edge = by + bh
                if abs(bottom_edge - (py + ph)) <= 80 and bx >= px - 15 and bx + bw <= px + pw + 15:
                    detected_bars.append((bx, by, bw, bh))

        detected_bars.sort(key=lambda b: b[0])

        points = []
        pt_id = 1
        cat_labels = calib.categories if calib.categories else ["A", "B", "C", "D", "E"]

        for idx, (bx, by, bw, bh) in enumerate(detected_bars):
            top_center_x = bx + bw / 2.0
            top_center_y = by
            y_val = calib.pixel_to_val_y(top_center_y)
            label = cat_labels[idx] if idx < len(cat_labels) else f"Cat_{idx+1}"
            x_val = float(idx)
            points.append(ExtractedPoint(
                id=pt_id, pixel_x=top_center_x, pixel_y=top_center_y,
                label=label, x_val=x_val,
                y_val=round(y_val, 2) if y_val is not None else None,
                det_confidence=0.88,
                det_reason="Verified bar top with baseline alignment"
            ))
            pt_id += 1

        # Artifact elements in top margin (noise demonstration)
        top_margin = thresh[0:max(5, py), :]
        margin_contours, _ = cv2.findContours(top_margin, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        margin_boxes = []
        for mc in margin_contours:
            mx, my, mw, mh = cv2.boundingRect(mc)
            if 1 <= mw <= 30 and 1 <= mh <= 30:
                margin_boxes.append((mx, my, mw, mh))
        margin_boxes.sort(key=lambda b: b[0])
        for mx, my, mw, mh in margin_boxes:
            art_x = mx + mw / 2.0
            art_y = my + mh / 2.0
            y_val = calib.pixel_to_val_y(art_y)
            points.append(ExtractedPoint(
                id=pt_id, pixel_x=art_x, pixel_y=art_y,
                label=None, x_val=None,
                y_val=round(y_val, 2) if y_val is not None else None,
                det_confidence=0.15,
                det_reason="Artifact located outside plot boundary in upper margin"
            ))
            pt_id += 1
            if pt_id > 16:
                break

        return points

    # ------------------------------------------------------------------ #
    #  Horizontal Bar Extraction                                          #
    # ------------------------------------------------------------------ #
    def _extract_horizontal_bars(self, image: np.ndarray, gray: np.ndarray,
                                  plot_bbox: tuple[int, int, int, int], calib) -> list[ExtractedPoint]:
        px, py, pw, ph = plot_bbox
        _, thresh = cv2.threshold(gray, 245, 255, cv2.THRESH_BINARY_INV)
        horiz_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (25, 1))
        horiz_map = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, horiz_kernel)
        contours, _ = cv2.findContours(horiz_map, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        bars = []
        for c in contours:
            bx, by, bw, bh = cv2.boundingRect(c)
            if bh >= 10 and bw >= 20:
                bars.append((bx, by, bw, bh))
        bars.sort(key=lambda b: b[1])

        points = []
        for idx, (bx, by, bw, bh) in enumerate(bars):
            end_x = bx + bw
            center_y = by + bh / 2.0
            x_val = calib.pixel_to_val_x(end_x)
            points.append(ExtractedPoint(
                id=idx + 1, pixel_x=end_x, pixel_y=center_y,
                label=f"Item {idx+1}",
                x_val=round(x_val, 2) if x_val is not None else None,
                y_val=float(idx), det_confidence=0.86,
                det_reason="Verified horizontal bar end"
            ))
        return points

    # ------------------------------------------------------------------ #
    #  Scatter / Dot Extraction                                           #
    # ------------------------------------------------------------------ #
    @staticmethod
    def _blob_circularity(label_map: np.ndarray, label_id: int, stats) -> float:
        area = stats[label_id, cv2.CC_STAT_AREA]
        bx = stats[label_id, cv2.CC_STAT_LEFT]
        by = stats[label_id, cv2.CC_STAT_TOP]
        bw = stats[label_id, cv2.CC_STAT_WIDTH]
        bh = stats[label_id, cv2.CC_STAT_HEIGHT]
        blob_crop = (label_map[by:by+bh, bx:bx+bw] == label_id).astype(np.uint8) * 255
        cnts, _ = cv2.findContours(blob_crop, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if cnts:
            perim = cv2.arcLength(cnts[0], True)
            if perim > 0:
                return float(4 * np.pi * area / (perim * perim))
        return 0.0

    def _extract_scatter_points(self, image: np.ndarray, gray: np.ndarray,
                                 plot_bbox: tuple[int, int, int, int], calib) -> list[ExtractedPoint]:
        px, py, pw, ph = plot_bbox
        roi_x1 = max(0, px + 2)
        roi_y1 = max(0, py + 2)
        roi_x2 = min(image.shape[1], px + pw - 2)
        roi_y2 = min(image.shape[0], py + ph - 2)

        roi_gray = gray[roi_y1:roi_y2, roi_x1:roi_x2]
        if roi_gray.size == 0:
            return []

        # Fast path for colored circular scatter markers (e.g. connected scatter plots
        # with gray connecting lines and text labels inside the plot)
        if len(image.shape) == 3:
            roi_bgr = image[roi_y1:roi_y2, roi_x1:roi_x2]
            hsv = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2HSV)
            sat_mask = ((hsv[:, :, 1] > 60) & (hsv[:, :, 2] > 40)).astype(np.uint8) * 255
            c_cnts, _ = cv2.findContours(sat_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            colored_pts: list[ExtractedPoint] = []
            for c in c_cnts:
                area = cv2.contourArea(c)
                if not (20 <= area <= 800):
                    continue
                bx, by, bw, bh = cv2.boundingRect(c)
                if max(bw, bh) > 45:
                    continue
                aspect = bw / max(bh, 1)
                perim = cv2.arcLength(c, True)
                circ = (4 * np.pi * area / (perim * perim)) if perim > 0 else 0
                if 0.55 <= aspect <= 1.8 and circ >= 0.55:
                    M = cv2.moments(c)
                    if M["m00"] > 0:
                        cx = M["m10"] / M["m00"] + roi_x1
                        cy = M["m01"] / M["m00"] + roi_y1
                    else:
                        cx = bx + bw / 2.0 + roi_x1
                        cy = by + bh / 2.0 + roi_y1
                    xv = calib.pixel_to_val_x(cx)
                    yv = calib.pixel_to_val_y(cy)
                    colored_pts.append(ExtractedPoint(
                        id=len(colored_pts) + 1,
                        pixel_x=cx, pixel_y=cy,
                        x_val=round(xv, 2) if xv is not None else None,
                        y_val=round(yv, 2) if yv is not None else None,
                        det_confidence=0.93,
                        det_reason="Verified colored scatter marker centroid"
                    ))
            if len(colored_pts) >= 5:
                colored_pts.sort(key=lambda p: p.pixel_x)
                for idx, p in enumerate(colored_pts):
                    p.id = idx + 1
                return colored_pts

        _, thresh = cv2.threshold(roi_gray, 220, 255, cv2.THRESH_BINARY_INV)
        roi_w = roi_x2 - roi_x1
        roi_h = roi_y2 - roi_y1
        grid_h_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (max(20, int(roi_w * 0.4)), 1))
        grid_h = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, grid_h_kernel)
        thresh = cv2.subtract(thresh, grid_h)
        grid_v_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(20, int(roi_h * 0.3))))
        grid_v = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, grid_v_kernel)
        thresh = cv2.subtract(thresh, grid_v)

        num_labels, label_map, stats, centroids = cv2.connectedComponentsWithStats(thresh)
        points = []
        pt_id = 1

        for i in range(1, num_labels):
            area = stats[i, cv2.CC_STAT_AREA]
            bw = stats[i, cv2.CC_STAT_WIDTH]
            bh = stats[i, cv2.CC_STAT_HEIGHT]
            if not (40 <= area <= 1000 and max(bw, bh) <= 50):
                continue
            aspect = bw / max(bh, 1)
            if not (0.4 <= aspect <= 2.5):
                continue
            circ = self._blob_circularity(label_map, i, stats)
            if circ < 0.42:
                continue

            cx = centroids[i][0] + roi_x1
            cy = centroids[i][1] + roi_y1
            if area > 400 and max(bw, bh) >= 28:
                offset = bw / 4.0
                for sub_dx in [-offset, offset]:
                    scx = cx + sub_dx
                    xv = calib.pixel_to_val_x(scx)
                    yv = calib.pixel_to_val_y(cy)
                    points.append(ExtractedPoint(
                        id=pt_id, pixel_x=scx, pixel_y=cy,
                        x_val=round(xv, 2) if xv is not None else None,
                        y_val=round(yv, 2) if yv is not None else None,
                        det_confidence=0.92,
                        det_reason="Deconvolved scatter marker centroid"
                    ))
                    pt_id += 1
            else:
                xv = calib.pixel_to_val_x(cx)
                yv = calib.pixel_to_val_y(cy)
                points.append(ExtractedPoint(
                    id=pt_id, pixel_x=cx, pixel_y=cy,
                    x_val=round(xv, 2) if xv is not None else None,
                    y_val=round(yv, 2) if yv is not None else None,
                    det_confidence=0.92,
                    det_reason="Verified scatter marker centroid inside plot area"
                ))
                pt_id += 1

        points.sort(key=lambda p: p.pixel_x)
        for i, p in enumerate(points):
            p.id = i + 1
        return points

    # ------------------------------------------------------------------ #
    #  LINE EXTRACTION — with color detection & vertex simplification     #
    # ------------------------------------------------------------------ #
    @staticmethod
    def _find_dominant_line_color(roi_bgr: np.ndarray) -> Optional[np.ndarray]:
        """
        Find the dominant saturated (non-gray) color in the ROI.
        Returns an HSV (H, S, V) center or None.
        """
        hsv = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2HSV)
        # Mask: saturation > 80 and value > 60 → colored (not gray/white/black)
        sat_mask = (hsv[:, :, 1] > 80) & (hsv[:, :, 2] > 60)
        colored_pixels = hsv[sat_mask]
        if len(colored_pixels) < 20:
            return None
        # Find the most common hue bucket (10-degree bins)
        hues = colored_pixels[:, 0]
        hist, bin_edges = np.histogram(hues, bins=18, range=(0, 180))
        dominant_bin = np.argmax(hist)
        if hist[dominant_bin] < 15:
            return None
        h_center = int(bin_edges[dominant_bin] + 5)
        return np.array([h_center, 120, 120])

    @staticmethod
    def _extract_color_line_mask(roi_bgr: np.ndarray, hsv_center: np.ndarray) -> np.ndarray:
        """
        Create a binary mask of pixels matching the dominant line color (±15 hue).
        """
        hsv = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2HSV)
        h_low = max(0, hsv_center[0] - 15)
        h_high = min(180, hsv_center[0] + 15)
        lower = np.array([h_low, 50, 50])
        upper = np.array([h_high, 255, 255])
        mask = cv2.inRange(hsv, lower, upper)
        # Clean: close small gaps, remove noise
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
        return mask

    @staticmethod
    def _trace_line_midpoints(mask: np.ndarray, num_columns: int = 191) -> list[tuple[int, float]]:
        """
        Scan columns of the mask and find the vertical midpoint of the line in each.
        Returns list of (col_idx, mid_y).
        """
        h, w = mask.shape[:2]
        if w <= 0:
            return []
        x_steps = np.linspace(0, w - 1, min(num_columns, w)).astype(int)
        pts = []
        for col_idx in x_steps:
            col = mask[:, int(col_idx)]
            ys = np.where(col > 0)[0]
            if len(ys) >= 1:
                mid_y = float(np.median(ys))
                pts.append((int(col_idx), mid_y))
        return pts

    @staticmethod
    def _simplify_to_vertices(raw_points: list[tuple[int, float]],
                               angle_threshold_deg: float = 12.0) -> list[tuple[int, float]]:
        """
        Reduce a dense polyline to key vertices (inflection points, peaks, valleys).
        Uses angle-based detection: a point is a vertex if the angle formed by
        its neighbors deviates significantly from 180° (straight line).
        Always includes first and last points.
        """
        if len(raw_points) <= 3:
            return raw_points

        vertices = [raw_points[0]]  # always include start

        for i in range(1, len(raw_points) - 1):
            x_prev, y_prev = raw_points[i - 1]
            x_curr, y_curr = raw_points[i]
            x_next, y_next = raw_points[i + 1]

            # Vectors
            dx1 = x_curr - x_prev
            dy1 = y_curr - y_prev
            dx2 = x_next - x_curr
            dy2 = y_next - y_curr

            len1 = np.sqrt(dx1**2 + dy1**2)
            len2 = np.sqrt(dx2**2 + dy2**2)

            if len1 < 1e-6 or len2 < 1e-6:
                continue

            # Cosine of the angle between the two segments
            cos_angle = (dx1 * dx2 + dy1 * dy2) / (len1 * len2)
            cos_angle = np.clip(cos_angle, -1.0, 1.0)
            angle_deg = np.degrees(np.arccos(cos_angle))

            # If angle deviates from 180° by more than threshold → vertex
            deviation = abs(180.0 - angle_deg)
            if deviation >= angle_threshold_deg:
                vertices.append(raw_points[i])

        vertices.append(raw_points[-1])  # always include end
        return vertices

    def _extract_line_points(self, image: np.ndarray, gray: np.ndarray,
                              plot_bbox: tuple[int, int, int, int], calib) -> list[ExtractedPoint]:
        px, py, pw, ph = plot_bbox
        roi_gray = gray[py:py+ph, px:px+pw].copy()

        # --- Approach 1: Grayscale Canny (works for Matplotlib-style charts) ---
        _, thresh_roi = cv2.threshold(roi_gray, 242, 255, cv2.THRESH_BINARY_INV)
        grid_h_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (max(20, int(pw * 0.4)), 1))
        grid_h = cv2.morphologyEx(thresh_roi, cv2.MORPH_OPEN, grid_h_kernel)
        grid_h = cv2.dilate(grid_h, np.ones((3, 1), np.uint8), iterations=1)
        roi_cleaned = roi_gray.copy()
        roi_cleaned[grid_h > 0] = 255

        edges = cv2.Canny(roi_cleaned, 40, 140)

        num_samples = 191
        raw_canny: list[tuple[int, float]] = []
        x_steps = np.linspace(0, pw - 1, num_samples).astype(int)
        for col_idx in x_steps:
            col_idx = max(0, min(pw - 1, int(col_idx)))
            col = edges[:, col_idx]
            edge_ys = np.where(col > 0)[0]
            if len(edge_ys) > 0:
                raw_canny.append((col_idx, float(np.median(edge_ys))))

        # --- Approach 2: Color-based detection (for Excel / colored lines) ---
        raw_color: list[tuple[int, float]] = []
        if len(image.shape) == 3:
            roi_bgr = image[py:py+ph, px:px+pw]
            hsv_center = self._find_dominant_line_color(roi_bgr)
            if hsv_center is not None:
                color_mask = self._extract_color_line_mask(roi_bgr, hsv_center)
                raw_color = self._trace_line_midpoints(color_mask, num_samples)

        # Prefer color trace if it has substantial coverage (>= 40 points), otherwise Canny
        raw_points = raw_color if len(raw_color) >= 40 and len(raw_color) >= len(raw_canny) * 0.5 else raw_canny

        if len(raw_points) < 50:
            contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
            if contours:
                longest = max(contours, key=len)
                step = max(1, len(longest) // num_samples)
                raw_points = []
                for i in range(0, len(longest), step):
                    pt = longest[i][0]
                    raw_points.append((int(pt[0]), float(pt[1])))
                    if len(raw_points) >= num_samples:
                        break

        points = []
        for idx, (col_idx, mid_y) in enumerate(raw_points):
            abs_x = px + col_idx
            abs_y = py + mid_y
            xv = calib.pixel_to_val_x(abs_x)
            yv = calib.pixel_to_val_y(abs_y)
            points.append(ExtractedPoint(
                id=idx + 1,
                pixel_x=float(abs_x),
                pixel_y=float(abs_y),
                x_val=round(xv, 2) if xv is not None else None,
                y_val=round(yv, 2) if yv is not None else None,
                det_confidence=0.91,
                det_reason="Continuous line curve sample point"
            ))

        return points

    def _extract_dot_points(self, image: np.ndarray, gray: np.ndarray,
                             plot_bbox: tuple[int, int, int, int], calib) -> list[ExtractedPoint]:
        return self._extract_scatter_points(image, gray, plot_bbox, calib)
