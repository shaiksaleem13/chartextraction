import pytest
import numpy as np
from app.pipeline.axis_calibration import AxisCalibrator

def test_stage2_linear_axis_calibration(synthetic_scatter_image):
    calibrator = AxisCalibrator()
    plot_bbox = (60, 50, 390, 300)
    
    result = calibrator.calibrate(synthetic_scatter_image, plot_bbox, chart_type="scatter")
    info = result.axis_info
    
    assert info.x_scale == "linear"
    assert info.y_scale == "linear"
    assert info.status in ["OK", "WARN"]
    assert info.residual >= 0.0
    
    # Test coordinate mapping
    val_y_top = result.pixel_to_val_y(50)
    val_y_bottom = result.pixel_to_val_y(350)
    # Higher pixel y means lower chart value in standard plots
    assert val_y_top > val_y_bottom

def test_stage2_categorical_axis_calibration(synthetic_bar_image):
    calibrator = AxisCalibrator()
    plot_bbox = (60, 50, 390, 300)
    
    result = calibrator.calibrate(synthetic_bar_image, plot_bbox, chart_type="vertical_bar")
    info = result.axis_info
    
    assert info.x_scale == "categorical"
    assert info.y_scale == "linear"
    assert info.status == "OK"

def test_stage2_logarithmic_scale_fit():
    calibrator = AxisCalibrator()
    # Mock exponential values along pixel Y
    ticks = [
        (300.0, 1.0),
        (200.0, 10.0),
        (100.0, 100.0),
        (0.0, 1000.0)
    ]
    scale, fn, residual, status = calibrator._fit_y_axis(ticks, 0, 300, 350)
    assert scale == "logarithmic"
    assert status == "OK"
    assert abs(fn(200.0) - 10.0) < 1.0
