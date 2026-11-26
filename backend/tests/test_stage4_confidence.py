import pytest
from app.pipeline.confidence_gate import ConfidenceGate
from app.pipeline.series_extraction import ExtractedPoint

def test_stage4_confidence_gate_abstention_behavior():
    gate = ConfidenceGate(w_cal=0.30, w_det=0.50, w_ocr=0.20)
    
    # Create 3 points: one high confidence, one medium, one low (out-of-bounds artifact)
    extracted = [
        ExtractedPoint(id=1, pixel_x=100, pixel_y=200, label="Bar 1", x_val=1.0, y_val=25.0, det_confidence=0.90, det_reason="Clear bar"),
        ExtractedPoint(id=2, pixel_x=200, pixel_y=150, label="Bar 2", x_val=2.0, y_val=35.0, det_confidence=0.85, det_reason="Clear bar"),
        ExtractedPoint(id=3, pixel_x=50, pixel_y=10, label=None, x_val=None, y_val=55.0, det_confidence=0.15, det_reason="Boundary violation artifact")
    ]
    
    # Calib residual = 0.02 (S_cal = 0.98), Status = "OK" (mult = 1.0)
    # OCR conf = 0.85 (S_ocr = 0.85)
    # Point 1: 0.30*0.98 + 0.50*0.90 + 0.20*0.85 = 0.294 + 0.450 + 0.170 = 0.914 >= 0.60 -> REPORTED
    # Point 2: 0.30*0.98 + 0.50*0.85 + 0.20*0.85 = 0.294 + 0.425 + 0.170 = 0.889 >= 0.60 -> REPORTED
    # Point 3: 0.30*0.98 + 0.50*0.15 + 0.20*0.85 = 0.294 + 0.075 + 0.170 = 0.539 < 0.60 -> WITHHELD
    
    points, counts = gate.evaluate(
        extracted_points=extracted,
        calib_residual=0.02,
        calib_status="OK",
        ocr_confidence=0.85,
        threshold=0.60
    )
    
    assert counts.detected == 3
    assert counts.reported == 2
    assert counts.withheld == 1
    
    # Point 1 is reported
    assert points[0].status == "reported"
    assert not points[0].abstained
    assert points[0].y == 25.0
    
    # Point 3 is withheld and its value is safely suppressed to None!
    assert points[2].status == "withheld"
    assert points[2].abstained is True
    assert points[2].y is None
    assert "Boundary violation" in points[2].withhold_reason

def test_stage4_dynamic_threshold_adjustment():
    gate = ConfidenceGate()
    extracted = [
        ExtractedPoint(id=1, pixel_x=100, pixel_y=200, det_confidence=0.60, det_reason="Marginal point")
    ]
    
    # At strict threshold 0.85, point should be withheld
    _, counts_strict = gate.evaluate(extracted, 0.05, "OK", 0.70, threshold=0.85)
    assert counts_strict.reported == 0
    assert counts_strict.withheld == 1
    
    # At lenient threshold 0.40, point should be reported
    _, counts_lenient = gate.evaluate(extracted, 0.05, "OK", 0.70, threshold=0.40)
    assert counts_lenient.reported == 1
    assert counts_lenient.withheld == 0
