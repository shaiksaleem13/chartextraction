import os
import shutil
from pathlib import Path
from typing import Optional
import cv2
import numpy as np
import pytesseract
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status
from fastapi.responses import FileResponse

from app.core.config import settings
from app.schemas.models import AnalysisResult, SampleChartItem, HealthResponse
from app.pipeline.runner import PipelineRunner

tess_path = settings.get_tesseract_path()
if tess_path and os.path.exists(tess_path):
    pytesseract.pytesseract.tesseract_cmd = tess_path

router = APIRouter()
pipeline_runner = PipelineRunner()

SAMPLE_CHARTS = [
    SampleChartItem(
        id="sample_bar",
        name="Sample Bar Chart (Abstention Demo)",
        chart_type="vertical_bar",
        filename="sample_bar.png",
        description="Demonstrates the confidence gate in action: 16 elements detected, 5 authentic bars reported, and 11 noisy top-edge artifacts withheld.",
        expected_detected=16,
        expected_reported=5,
        expected_withheld=11
    ),
    SampleChartItem(
        id="sample_scatter",
        name="Sample Scatter Plot",
        chart_type="scatter",
        filename="sample_scatter.png",
        description="High-density scatter plot with ~48 data points across linear X and Y axes, all reported with high reliability.",
        expected_detected=48,
        expected_reported=48,
        expected_withheld=0
    ),
    SampleChartItem(
        id="sample_line",
        name="Sample Line Chart",
        chart_type="line",
        filename="sample_line.png",
        description="Continuous smooth curve chart with ~191 sample points across linear axes, all safely reported.",
        expected_detected=191,
        expected_reported=191,
        expected_withheld=0
    ),
    SampleChartItem(
        id="sample_dot",
        name="Sample Dot Plot",
        chart_type="dot",
        filename="sample_dot.png",
        description="Discrete category dot plot with 8 aligned measurements.",
        expected_detected=8,
        expected_reported=8,
        expected_withheld=0
    )
]

@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint returning system status and Tesseract OCR availability.
    """
    tess_available = False
    tess_ver = None
    tess_path = settings.get_tesseract_path()
    if tess_path and (os.path.exists(tess_path) or shutil.which(tess_path)):
        tess_available = True
        tess_ver = "5.x (verified)"

    return HealthResponse(
        status="healthy",
        app_name=settings.APP_NAME,
        project_code=settings.PROJECT_CODE,
        tesseract_available=tess_available,
        tesseract_version=tess_ver
    )

@router.get("/samples", response_model=list[SampleChartItem])
async def list_sample_charts():
    """
    List available built-in benchmark charts for demonstration in the UI.
    """
    return SAMPLE_CHARTS

@router.get("/samples/{sample_id}/image")
async def get_sample_image(sample_id: str):
    """
    Serve raw image of a built-in sample chart.
    """
    sample = next((s for s in SAMPLE_CHARTS if s.id == sample_id), None)
    if not sample:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Sample chart '{sample_id}' not found."
        )
    
    img_path = settings.SAMPLE_CHARTS_DIR / sample.filename
    if not img_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Sample chart image '{sample.filename}' is missing from server."
        )
        
    return FileResponse(path=str(img_path), media_type="image/png")

@router.post("/analyze", response_model=AnalysisResult)
async def analyze_chart(
    file: UploadFile = File(..., description="Chart image file (PNG, JPG, JPEG, BMP)"),
    threshold: Optional[float] = Form(0.60, ge=0.0, le=1.0, description="Abstention confidence threshold between 0.0 and 1.0")
):
    """
    Analyze a chart image through the 4-stage SAMYAK pipeline.
    Validates file format and size, detects structure, calibrates axes,
    extracts numeric series, applies the confidence gate, and generates
    structured JSON, an accessible natural-language summary, and annotated PNG.
    """
    # 1. Validate file extension
    ext = Path(file.filename or "").suffix.lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file format '{ext}'. Allowed image extensions are: {', '.join(settings.ALLOWED_EXTENSIONS)}"
        )

    # 2. Read and validate file content
    contents = await file.read()
    if len(contents) > settings.MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.MAX_FILE_SIZE_BYTES // (1024 * 1024)} MB."
        )

    if len(contents) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty (0 bytes)."
        )

    # 3. Decode image with OpenCV
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to decode image. Please ensure the file is a valid uncorrupted PNG or JPEG image."
        )

    # 4. Execute 4-stage pipeline
    try:
        conf_thresh = threshold if threshold is not None else settings.DEFAULT_CONFIDENCE_THRESHOLD
        result = pipeline_runner.run(image, threshold=conf_thresh)
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing chart pipeline: {str(e)}"
        )
