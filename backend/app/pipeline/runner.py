import base64
import cv2
import numpy as np

from app.schemas.models import AnalysisResult, PointData
from app.pipeline.structure_detection import StructureDetector
from app.pipeline.axis_calibration import AxisCalibrator
from app.pipeline.series_extraction import SeriesExtractor
from app.pipeline.confidence_gate import ConfidenceGate
from app.services.summary import generate_accessible_summary

class PipelineRunner:
    """
    Orchestrates the 4-stage chart data extraction pipeline:
      Stage 1: Structure Detection (OpenCV / swappable classifier)
      Stage 2: Axis Calibration (OCR tick parsing & scale fit)
      Stage 3: Data-Series Extraction (geometric keypoint / contour tracing)
      Stage 4: Confidence-Gated Abstention (composite reliability evaluation)
    """
    def __init__(
        self,
        structure_detector: StructureDetector = None,
        axis_calibrator: AxisCalibrator = None,
        series_extractor: SeriesExtractor = None,
        confidence_gate: ConfidenceGate = None
    ):
        self.structure_detector = structure_detector or StructureDetector()
        self.axis_calibrator = axis_calibrator or AxisCalibrator()
        self.series_extractor = series_extractor or SeriesExtractor()
        self.confidence_gate = confidence_gate or ConfidenceGate()

    def run(self, image: np.ndarray, threshold: float = 0.60) -> AnalysisResult:
        if image is None or image.size == 0:
            raise ValueError("Invalid or empty chart image provided.")

        # --- Stage 1: Structure Detection ---
        struct_res = self.structure_detector.detect(image)
        plot_bbox = struct_res["plot_bbox"]
        chart_type = struct_res["chart_type"]
        type_confidence = struct_res["type_confidence"]

        # --- Stage 2: Axis Calibration ---
        calib_res = self.axis_calibrator.calibrate(image, plot_bbox, chart_type)
        axis_info = calib_res.axis_info

        # --- Stage 3: Data-Series Extraction ---
        extracted_pts = self.series_extractor.extract(image, chart_type, plot_bbox, calib_res)

        # --- Stage 4: Confidence-Gated Abstention ---
        points, counts = self.confidence_gate.evaluate(
            extracted_points=extracted_pts,
            calib_residual=axis_info.residual,
            calib_status=axis_info.status,
            ocr_confidence=calib_res.ocr_confidence,
            threshold=threshold
        )

        # --- Accessible Screen-Reader Summary ---
        accessible_summary = generate_accessible_summary(
            chart_type=chart_type,
            type_confidence=type_confidence,
            axis_info=axis_info,
            points=points,
            counts=counts,
            threshold=threshold
        )

        # --- Visual Annotation (Annotated PNG) ---
        annotated_b64 = self._create_annotated_image(image, plot_bbox, points, chart_type)

        return AnalysisResult(
            chart_type=chart_type,
            type_confidence=type_confidence,
            axis_info=axis_info,
            points=points,
            counts=counts,
            accessible_summary=accessible_summary,
            annotated_image=annotated_b64,
            threshold_applied=threshold
        )

    def _create_annotated_image(
        self,
        image: np.ndarray,
        plot_bbox: tuple[int, int, int, int],
        points: list[PointData],
        chart_type: str
    ) -> str:
        vis = image.copy()
        px, py, pw, ph = plot_bbox

        # Draw calibrated plot bounding box (Blue)
        cv2.rectangle(vis, (px, py), (px + pw, py + ph), (220, 120, 30), 2)
        cv2.putText(vis, f"Plot Bounds", (px + 5, py + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (220, 120, 30), 1, cv2.LINE_AA)

        # Draw points
        reported_pts = [pt for pt in points if pt.status == "reported"]
        withheld_pts = [pt for pt in points if pt.status != "reported"]

        if chart_type == "line" and len(reported_pts) > 15:
            # Draw a clean thin green trace along all sampled curve points
            curve_coords = np.array(
                [[int(round(p.pixel_x)), int(round(p.pixel_y))] for p in reported_pts],
                dtype=np.int32
            )
            cv2.polylines(vis, [curve_coords], isClosed=False, color=(0, 180, 0), thickness=2, lineType=cv2.LINE_AA)

            # Use approxPolyDP to find only the key vertices (peaks, valleys, start, end)
            approx = cv2.approxPolyDP(curve_coords.reshape(-1, 1, 2).astype(np.float32), epsilon=10.0, closed=False)
            key_coords = [(float(p[0][0]), float(p[0][1])) for p in approx]

            # Match each key coordinate to its nearest reported PointData and merge points within 22px
            label_pts = []
            for kx, ky in key_coords:
                nearest = min(reported_pts, key=lambda p: (p.pixel_x - kx) ** 2 + (p.pixel_y - ky) ** 2)
                if all(((nearest.pixel_x - lp.pixel_x) ** 2 + (nearest.pixel_y - lp.pixel_y) ** 2) > 22 ** 2 for lp in label_pts):
                    label_pts.append(nearest)
        else:
            label_pts = reported_pts

        # Track placed label boxes to avoid overlapping text
        placed_labels: list[tuple[int, int, int, int]] = []

        for pt in label_pts:
            cx = int(round(pt.pixel_x))
            cy = int(round(pt.pixel_y))
            cv2.circle(vis, (cx, cy), 5, (0, 180, 0), -1, cv2.LINE_AA)
            cv2.circle(vis, (cx, cy), 7, (0, 255, 0), 1, cv2.LINE_AA)
            val_to_show = pt.x if chart_type in ("horizontal_bar", "dot") and pt.x is not None else pt.y
            if val_to_show is not None:
                txt = f"{pt.label}:{val_to_show:.1f}" if pt.label else f"{val_to_show:.1f}"
                tx, ty = cx - 10, max(15, cy - 10)
                # Shift label down if it overlaps a previously placed label
                for lx, ly, lw, lh in placed_labels:
                    if abs(tx - lx) < lw and abs(ty - ly) < lh:
                        ty = cy + 18
                        break
                cv2.putText(vis, txt, (tx, ty), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 130, 0), 1, cv2.LINE_AA)
                placed_labels.append((tx, ty, len(txt) * 9, 16))

        for pt in withheld_pts:
            cx = int(round(pt.pixel_x))
            cy = int(round(pt.pixel_y))
            cv2.drawMarker(vis, (cx, cy), (0, 0, 220), cv2.MARKER_TILTED_CROSS, 12, 2, cv2.LINE_AA)
            cv2.putText(vis, "WITHHELD", (cx - 20, cy - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 200), 1, cv2.LINE_AA)

        # Encode to base64 PNG
        success, buffer = cv2.imencode(".png", vis)
        if not success:
            return ""
        b64_str = base64.b64encode(buffer).decode("utf-8")
        return f"data:image/png;base64,{b64_str}"
