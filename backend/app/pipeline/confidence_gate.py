from typing import Optional
from app.schemas.models import PointData, PointStatus, Counts
from app.pipeline.series_extraction import ExtractedPoint

class ConfidenceGate:
    """
    Stage 4: Confidence-Gated Abstention Layer
    Computes a composite reliability score for every extracted point
    combining:
      (a) Axis calibration fit quality (S_cal)
      (b) Geometric detection confidence (S_det)
      (c) OCR recognition confidence (S_ocr)

    SCORING FORMULA:
      C_i = w_cal * S_cal + w_det * S_det_i + w_ocr * S_ocr
      where:
        w_cal = 0.30 (Axis Calibration weight)
        w_det = 0.50 (Geometric Detection weight)
        w_ocr = 0.20 (OCR Confidence weight)
        (w_cal + w_det + w_ocr = 1.00)

    ABSTENTION RULE:
      If C_i >= threshold:
        status = 'reported', abstained = False
      If C_i < threshold:
        status = 'withheld', abstained = True, value suppressed to None.
    """
    def __init__(self, w_cal: float = 0.30, w_det: float = 0.50, w_ocr: float = 0.20):
        self.w_cal = w_cal
        self.w_det = w_det
        self.w_ocr = w_ocr

    def evaluate(
        self,
        extracted_points: list[ExtractedPoint],
        calib_residual: float,
        calib_status: str,
        ocr_confidence: float,
        threshold: float = 0.60
    ) -> tuple[list[PointData], Counts]:
        # 1. Compute S_cal (Axis Calibration Quality)
        status_mult = 1.0 if calib_status == "OK" else (0.8 if calib_status == "WARN" else 0.4)
        s_cal = max(0.0, min(1.0, 1.0 - calib_residual)) * status_mult
        
        # 2. Compute S_ocr (OCR Confidence)
        s_ocr = max(0.0, min(1.0, ocr_confidence))

        processed_points: list[PointData] = []
        reported_count = 0
        withheld_count = 0
        scores = []

        for pt in extracted_points:
            s_det = max(0.0, min(1.0, pt.det_confidence))
            
            # Composite Reliability Score
            composite_score = (
                self.w_cal * s_cal +
                self.w_det * s_det +
                self.w_ocr * s_ocr
            )
            composite_score = round(float(composite_score), 4)
            scores.append(composite_score)

            if composite_score >= threshold:
                status: PointStatus = "reported"
                abstained = False
                reported_count += 1
                reason = None
                x_val = pt.x_val
                y_val = pt.y_val
            else:
                status: PointStatus = "withheld"
                abstained = True
                withheld_count += 1
                reason = f"Score ({composite_score:.2f}) < threshold ({threshold:.2f}): {pt.det_reason}"
                # Withheld values are nullified to prevent screen-reader hallucination
                x_val = None
                y_val = None

            processed_points.append(PointData(
                id=pt.id,
                label=pt.label,
                x=x_val,
                y=y_val,
                pixel_x=pt.pixel_x,
                pixel_y=pt.pixel_y,
                confidence=composite_score,
                status=status,
                abstained=abstained,
                withhold_reason=reason
            ))

        mean_conf = round(float(sum(scores) / len(scores)), 4) if scores else 0.0

        counts = Counts(
            detected=len(extracted_points),
            reported=reported_count,
            withheld=withheld_count,
            mean_confidence=mean_conf
        )

        return processed_points, counts
