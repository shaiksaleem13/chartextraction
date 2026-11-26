import pytest
from app.pipeline.axis_calibration import AxisCalibrator
from app.pipeline.series_extraction import SeriesExtractor

def test_stage3_vertical_bar_extraction(synthetic_bar_image):
    plot_bbox = (60, 50, 390, 300)
    calibrator = AxisCalibrator()
    calib = calibrator.calibrate(synthetic_bar_image, plot_bbox, chart_type="vertical_bar")
    
    extractor = SeriesExtractor()
    points = extractor.extract(synthetic_bar_image, "vertical_bar", plot_bbox, calib)
    
    assert len(points) >= 3
    # Check that points have pixel coordinates and non-zero detection confidence
    for p in points:
        assert p.pixel_x > 0
        assert p.pixel_y > 0
        assert p.det_confidence > 0.0

def test_stage3_line_extraction(synthetic_line_image):
    plot_bbox = (60, 50, 390, 300)
    calibrator = AxisCalibrator()
    calib = calibrator.calibrate(synthetic_line_image, plot_bbox, chart_type="line")
    
    extractor = SeriesExtractor()
    points = extractor.extract(synthetic_line_image, "line", plot_bbox, calib)
    
    assert len(points) >= 50
    assert points[0].det_confidence >= 0.80

def test_stage3_scatter_extraction(synthetic_scatter_image):
    plot_bbox = (60, 50, 390, 300)
    calibrator = AxisCalibrator()
    calib = calibrator.calibrate(synthetic_scatter_image, plot_bbox, chart_type="scatter")
    
    extractor = SeriesExtractor()
    points = extractor.extract(synthetic_scatter_image, "scatter", plot_bbox, calib)
    
    assert len(points) >= 15
    for p in points:
        assert p.x_val is not None
        assert p.y_val is not None
