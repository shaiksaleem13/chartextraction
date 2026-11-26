import pytest
import numpy as np
from app.pipeline.structure_detection import StructureDetector, HeuristicOpenCVClassifier
from app.pipeline.interfaces import IChartClassifier, ChartClassificationResult

class MockViTClassifier(IChartClassifier):
    """Demonstrates swappable classifier interface (e.g. Vision Transformer)"""
    def classify(self, image, plot_bbox=None):
        return ChartClassificationResult("scatter", 0.95, "Mock ViT model prediction")

def test_stage1_plot_bbox_detection(synthetic_bar_image):
    detector = StructureDetector()
    res = detector.detect(synthetic_bar_image)
    
    assert "plot_bbox" in res
    px, py, pw, ph = res["plot_bbox"]
    assert pw > 100
    assert ph > 100
    assert res["chart_type"] == "vertical_bar"
    assert res["type_confidence"] >= 0.50

def test_stage1_swappable_classifier_interface(synthetic_bar_image):
    # Verify that a custom classifier interface can be plugged in seamlessly
    vit_classifier = MockViTClassifier()
    detector = StructureDetector(classifier=vit_classifier)
    res = detector.detect(synthetic_bar_image)
    
    assert res["chart_type"] == "scatter"
    assert res["type_confidence"] == 0.95
    assert "Mock ViT" in res["description"]

def test_stage1_empty_image_handling():
    detector = StructureDetector()
    empty = np.array([])
    res = detector.detect(empty)
    assert res["chart_type"] == "unknown"
    assert res["type_confidence"] == 0.0
