# SAMYAK: Making Chart Images Machine-Readable for Accessibility

**Project Code:** AIML-72 | **Institution:** KL University (KLEF), Dept. of CSE-2  
**A Confidence-Gated Chart Data Extraction Pipeline for Screen-Reader Users**

Charts embedded in textbooks, research papers, and reports convey quantitative insights visually, leaving blind and low-vision screen-reader users without access to the underlying numbers. Existing automated chart extraction tools always return numerical guesses even when visual segmentation or OCR is ambiguous. **SAMYAK** introduces an explicit **Confidence-Gated Abstention Layer**: *a confidently wrong number is worse than no number.*

---

## Architecture

```mermaid
flowchart LR
    A["Chart Image<br/>(PNG / JPG)"] --> B["Stage 1: Structure Detection<br/>(OpenCV / Swappable IChartClassifier)"]
    B --> C["Stage 2: Axis Calibration<br/>(Tesseract OCR + Scale Fitting)"]
    C --> D["Stage 3: Series Extraction<br/>(Contour & Keypoint Tracing)"]
    D --> E["Stage 4: Confidence Gate<br/>(Residual + Detection + OCR)"]
    E --> F{"Score >= Threshold?"}
    F -- "Yes" --> G["Reported Values<br/>(Numeric Data)"]
    F -- "No" --> H["Withheld / Abstained<br/>(Nullified & Flagged)"]
    G --> I["JSON + Accessible Text Summary + Annotated PNG"]
    H --> I
```

### Repository Structure (Monorepo)

```text
samyak-chart-accessibility/
├── backend/                  # Python 3.11, FastAPI, OpenCV, Tesseract OCR, Pytest
├── frontend/                 # React 18, Vite, TypeScript (WCAG AA accessible UI)
├── .github/workflows/ci.yml  # GitHub Actions CI (Pytest + Vite build)
├── docker-compose.yml        # Runs backend (8000) and frontend (5173)
├── .gitignore
└── README.md
```

---

## Confidence Scoring Formula

Every extracted point $i$ receives a composite reliability score $C_i \in [0.0, 1.0]$ in `backend/app/pipeline/confidence_gate.py`:

$$C_i = w_{\text{cal}} \cdot S_{\text{cal}} + w_{\text{det}} \cdot S_{\text{det}, i} + w_{\text{ocr}} \cdot S_{\text{ocr}}$$

- **$w_{\text{cal}} = 0.30$** — $S_{\text{cal}} = \max(0, 1 - \text{residual}) \times \text{status\_multiplier}$ (`OK=1.0`, `WARN=0.8`, `FAILED=0.4`)
- **$w_{\text{det}} = 0.50$** — $S_{\text{det}, i} \in [0, 1]$, point-level geometric confidence (e.g., boundary containment, baseline alignment)
- **$w_{\text{ocr}} = 0.20$** — $S_{\text{ocr}} \in [0, 1]$, mean Tesseract OCR confidence over tick labels

Points with $C_i < \theta$ (default $\theta = 0.60$) are marked `"withheld"`, their numeric values are suppressed to `null`, and the accessible summary explicitly reports how many values were withheld and why.

---

## How to Run

### Option 1: Docker Compose (Recommended)

```bash
docker compose up --build
```

- **Frontend:** `http://localhost:5173`
- **Backend Swagger Docs:** `http://localhost:8000/docs`

### Option 2: Local (Non-Docker)

#### Prerequisites: Tesseract OCR
For non-Docker runs, **Tesseract OCR** must be installed locally:
- **Windows:** Download the installer from [UB-Mannheim Tesseract at GitHub](https://github.com/UB-Mannheim/tesseract/wiki). Install to `C:\Program Files\Tesseract-OCR\` (auto-detected by `backend/app/core/config.py`) and optionally add `C:\Program Files\Tesseract-OCR` to your system `PATH`.
- **Ubuntu/Debian:** `sudo apt-get install tesseract-ocr`
- **macOS:** `brew install tesseract`

#### 1. Start the Backend (Port 8000)
```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate  |  Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
python sample_charts/generate_samples.py
uvicorn app.main:app --reload --port 8000
```

#### 2. Start the Frontend (Port 5173)
```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service health and Tesseract OCR availability |
| `GET` | `/api/samples` | Lists built-in sample charts (`sample_bar`, `sample_scatter`, `sample_line`, `sample_dot`) |
| `GET` | `/api/samples/{sample_id}/image` | Serves the PNG image for a built-in sample chart |
| `POST` | `/api/analyze` | Multipart upload (`file`: PNG/JPG/BMP max 10 MB, optional `threshold`: 0.0–1.0) |

---

## Running Tests & Verification

```bash
# Backend Pytest suite (Stage 1-4 unit tests + E2E API tests)
cd backend
pytest -v tests

# Frontend TypeScript check & production build
cd frontend
npm run build
```

---

## Known Limitations

- Numerical accuracy against external ground truth has not yet been formally validated across the full Benetech Kaggle dataset (an evaluation script `backend/evaluation/evaluate_benetech.py` is provided for ground-truth CSVs when supplied).
- Stage 1 currently uses an OpenCV heuristic classifier (`HeuristicOpenCVClassifier`), designed behind `IChartClassifier` for future replacement with a trained CNN/ViT model.
- Complex multi-panel layouts, 3D charts, and heavily overlapping/rotated tick labels are outside current scope.

---

## Project Credits

- **Team Members:**
  - Vangavolu Sai Keerthi
  - Shaik Mansoor Saleem
  - Kancheti Revanthnadh Chowdary
  - Badina Venkata Durga Aravindh
- **Faculty Guide:** Dr. Penubaka Balaji
- **Department:** Dept. of CSE-2, KL University (KLEF)
- **Project Code:** AIML-72
