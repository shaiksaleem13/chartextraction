# SAMYAK Backend (FastAPI + OpenCV + Tesseract OCR)

The backend service for **SAMYAK: Making Chart Images Machine-Readable for Accessibility (AIML-72)**.

## Architecture & Four-Stage Pipeline

1. **Stage 1: Structure Detection** (`app/pipeline/structure_detection.py`)
   - Detects plot region bounding box, axis lines, and legend bounds.
   - Classifies chart type (`vertical_bar`, `horizontal_bar`, `line`, `scatter`, `dot`).
   - Built on the swappable `IChartClassifier` interface (`app/pipeline/interfaces.py`) so a trained CNN/ViT model can replace the OpenCV heuristic classifier.

2. **Stage 2: Axis Calibration** (`app/pipeline/axis_calibration.py`)
   - Extracts numeric tick labels and categorical labels via `pytesseract`.
   - Fits `linear`, `logarithmic`, or `categorical` pixel-to-value transformations.
   - Returns scale type, fit residual ($1 - R^2$), and calibration status (`OK` / `WARN` / `FAILED`).

3. **Stage 3: Data-Series Extraction** (`app/pipeline/series_extraction.py`)
   - Uses contour, morphological, and keypoint tracing to extract bar tops, line curve samples, and scatter/dot centroids.
   - Maps pixel coordinates to calibrated numerical data values.

4. **Stage 4: Confidence-Gated Abstention** (`app/pipeline/confidence_gate.py`)
   - Computes a composite reliability score $C_i \in [0.0, 1.0]$ for every extracted point:
     $$C_i = 0.30 \cdot S_{\text{cal}} + 0.50 \cdot S_{\text{det}, i} + 0.20 \cdot S_{\text{ocr}}$$
     where $S_{\text{cal}}$ is derived from axis fit residual and calibration status, $S_{\text{det}, i}$ is the point's geometric detection confidence, and $S_{\text{ocr}}$ is the mean OCR tick confidence.
   - Points with $C_i < \theta$ (default `0.60`) are marked `"withheld"`, their numeric values are nullified (`null`), and an explicit abstention notice is generated.

## Local Setup (Non-Docker)

### Prerequisites
- Python 3.11+
- **Tesseract OCR** installed locally:
  - **Windows:** Download from [UB-Mannheim Tesseract Wiki](https://github.com/UB-Mannheim/tesseract/wiki). Default install path `C:\Program Files\Tesseract-OCR\tesseract.exe` is detected automatically, or add it to your system `PATH`.
  - **Linux:** `sudo apt-get install tesseract-ocr`
  - **macOS:** `brew install tesseract`

### Running the Server
```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/macOS:
# source venv/bin/activate

pip install -r requirements.txt
python sample_charts/generate_samples.py
uvicorn app.main:app --reload --port 8000
```

Interactive API docs will be available at: `http://localhost:8000/docs`

## Running Tests
```bash
pytest -v tests
```

## Evaluation Script (Benetech Format)
Evaluate against ground truth CSVs when available (no accuracy numbers are hardcoded or fabricated):
```bash
python evaluation/evaluate_benetech.py sample_charts/images/sample_bar.png --gt sample_charts/images/sample_bar_gt.csv
```
