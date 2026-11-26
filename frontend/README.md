# SAMYAK Frontend (React 18 + Vite + TypeScript)

An exemplary, WCAG AA accessible web interface for **SAMYAK: Making Chart Images Machine-Readable for Accessibility (AIML-72)**.

## Features

- **Drag-and-Drop & Keyboard-Accessible Upload**: Supports PNG, JPG, JPEG, and BMP chart images (max 10 MB) with instant preview and a built-in **Try a sample chart** selector.
- **Confidence Threshold Slider**: Real-time adjustment ($0.00 \text{ to } 1.00$, default `0.60`) to re-run analysis and inspect abstention sensitivity.
- **Four-Stage Pipeline Progress**: Visual and `aria-live` status indicators for Structure Detection, Axis Calibration, Series Extraction, and Confidence Gate.
- **Accessible Results View**:
  - Prominent abstention banner (`"N of M values withheld due to low confidence."`)
  - Semantic data table (`<caption>`, `<th scope="col">`) distinguishing Reported vs. Withheld by both text/icons and color.
  - Annotated chart PNG preview with descriptive `alt` text and download button.
  - Plain-language accessible summary with one-click Copy and JSON export.
- **Accessibility First**: Skip-to-content link, landmark regions, visible focus rings, `prefers-reduced-motion` support, and a **High Contrast** mode toggle.

## Local Setup (Non-Docker)

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. Ensure the backend is running on `http://localhost:8000` (configured via `VITE_API_URL` in `.env`).

## Production Build

```bash
npm run build
```
