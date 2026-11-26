import sys
from pathlib import Path
import pytest
import numpy as np
import cv2

# Ensure backend root is on sys.path
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

@pytest.fixture
def sample_charts_dir():
    return backend_dir / "sample_charts" / "images"

@pytest.fixture
def synthetic_bar_image():
    # 400x500 synthetic vertical bar chart image
    img = np.ones((400, 500, 3), dtype=np.uint8) * 255
    # Draw plot box
    cv2.rectangle(img, (60, 50), (450, 350), (0, 0, 0), 2)
    # Draw 3 bars
    cv2.rectangle(img, (100, 150), (160, 350), (70, 130, 180), -1)
    cv2.rectangle(img, (220, 200), (280, 350), (70, 130, 180), -1)
    cv2.rectangle(img, (340, 100), (400, 350), (70, 130, 180), -1)
    return img

@pytest.fixture
def synthetic_scatter_image():
    # 400x500 synthetic scatter image
    img = np.ones((400, 500, 3), dtype=np.uint8) * 255
    cv2.rectangle(img, (60, 50), (450, 350), (0, 0, 0), 2)
    np.random.seed(10)
    for _ in range(25):
        cx = np.random.randint(80, 430)
        cy = np.random.randint(70, 330)
        cv2.circle(img, (cx, cy), 5, (0, 180, 0), -1)
    return img

@pytest.fixture
def synthetic_line_image():
    img = np.ones((400, 500, 3), dtype=np.uint8) * 255
    cv2.rectangle(img, (60, 50), (450, 350), (0, 0, 0), 2)
    pts = []
    for x in range(70, 440, 5):
        y = int(200 + 80 * np.sin(x / 30.0))
        pts.append((x, y))
    for i in range(len(pts) - 1):
        cv2.line(img, pts[i], pts[i+1], (0, 0, 220), 2)
    return img
